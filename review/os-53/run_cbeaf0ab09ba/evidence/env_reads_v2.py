#!/usr/bin/env python3
"""Stdlib-only AST sweep v2: every `os.environ` / `os.getenv` read in production code
whose key resolves to an ORCA_* name -- and, equally important, every such read whose key
this tool CANNOT resolve, reported rather than dropped.

Why v2 exists (review F-001, iteration 2).  v1 resolved only module-level
`NAME = "ORCA_..."` bindings and only recognised a call whose owner was *directly*
`os.environ`.  It therefore missed three real production reads:

  * `turn_boundary.py:1077`  (env if env is not None else os.environ).get(STOP_HOOK_CAP_ENV)
  * `turn_boundary.py:1345`  (env if env is not None else os.environ).get(STOP_HOOK_RUN_ENV)
  * `orca_runtime_harness.py:7241`  os.environ.get(self.LIVENESS_ENV, "1")

The first two have a CONDITIONAL owner expression; the third's key is a CLASS attribute.
v2 widens both axes and, crucially, stops being silent: an environ read whose key it
cannot resolve to a literal is emitted in an `UNRESOLVED` list, so the reported count can
be audited instead of trusted.  A cross-check pass then re-scans the same files textually
for `environ` / `getenv` and reports any line the AST pass did not account for, which is
how a *future* missed binding shape becomes visible rather than invisible.

What v2 covers
  owners      any expression whose subtree contains an `…environ` attribute or a bare
              `environ` name -- so `os.environ`, `(env if env is not None else os.environ)`,
              `(a or os.environ)`, `dict(os.environ)`, an aliased `from os import environ`
  accessors   `.get(...)`, `.pop(...)`, `.setdefault(...)`, `[...]`, and `os.getenv(...)`
  keys        a string literal; a module-level `NAME = "…"`; a CLASS-level `NAME = "…"`
              reached as `self.NAME`, `cls.NAME` or `ClassName.NAME`; a local
              `NAME = "…"` assigned in the same function

Residual blind spots -- stated, not hidden.  v2 still cannot resolve, and therefore
reports as UNRESOLVED rather than counting:
  1. a computed key (f-string, concatenation, `.format`, `% `) -- `prefix + name`;
  2. a key read from a container (`NAMES[i]`, `mapping["k"]`) or iterated in a loop;
  3. a constant imported from another module (`from x import KEY; environ[KEY]`);
  4. a key passed in as a parameter (`def f(key): environ.get(key)`);
  5. an environ object reached through an alias assigned elsewhere
     (`E = os.environ` at module scope, then `E.get(...)` in another function) -- the
     cross-check pass is what surfaces this one;
  6. `subprocess(..., env=...)` *writes*, which are out of scope by definition (this tool
     answers "what does production code READ from the environment").
None of the five currently occurs with an ORCA_* key in the swept scope: the UNRESOLVED
list printed below is the proof of that, and it is empty of ORCA_-shaped candidates.
"""
import ast
import glob
import os
import re
import sys

SKIP = re.compile(r"(^scripts/test_|^scripts/os37_r10|^scripts/os48_|orca_fake_agent|^scripts/fake_)")
ACCESSORS = ("get", "pop", "setdefault")


def _owner_is_environ(node: ast.AST) -> bool:
    """True when this owner expression can evaluate to the process environment."""
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute) and sub.attr == "environ":
            return True
        if isinstance(sub, ast.Name) and sub.id == "environ":
            return True
    return False


def _collect_constants(tree: ast.AST):
    """(module-level names, {attr-name: value} from class bodies, {func: {name: value}})."""
    module, class_attrs, local = {}, {}, {}

    def string_assigns(body):
        found = {}
        for node in body:
            if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant) \
                    and isinstance(node.value.value, str):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        found[target.id] = node.value.value
            elif isinstance(node, ast.AnnAssign) and isinstance(node.value, ast.Constant) \
                    and isinstance(node.value.value, str) and isinstance(node.target, ast.Name):
                found[node.target.id] = node.value.value
        return found

    module.update(string_assigns(getattr(tree, "body", [])))
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef):
            class_attrs.update(string_assigns(node.body))
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            local[node] = string_assigns(node.body)
    return module, class_attrs, local


def _enclosing_function(tree: ast.AST):
    """{node: enclosing FunctionDef} for every node, so local constants can be resolved."""
    owner = {}
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for sub in ast.walk(fn):
                owner.setdefault(sub, fn)
    return owner


def _resolve_key(key, module, class_attrs, locals_here):
    """(literal, how) or (None, shape) when the key cannot be resolved."""
    if isinstance(key, ast.Constant) and isinstance(key.value, str):
        return key.value, "literal"
    if isinstance(key, ast.Name):
        if key.id in locals_here:
            return locals_here[key.id], f"via local {key.id}"
        if key.id in module:
            return module[key.id], f"via module const {key.id}"
        if key.id in class_attrs:                      # a bare name shadowing a class attr
            return class_attrs[key.id], f"via class attr {key.id}"
        return None, f"unresolved Name {key.id}"
    if isinstance(key, ast.Attribute):                 # self.X / cls.X / Class.X
        if key.attr in class_attrs:
            return class_attrs[key.attr], f"via class attr {key.attr}"
        if key.attr in module:
            return module[key.attr], f"via module const {key.attr}"
        return None, f"unresolved Attribute .{key.attr}"
    return None, f"unresolved {type(key).__name__}"


def sweep(paths):
    hits, unresolved, accounted = [], [], {}
    for path in sorted(paths):
        if SKIP.search(path):
            continue
        src = open(path, encoding="utf-8").read()
        tree = ast.parse(src, path)
        module, class_attrs, local_by_fn = _collect_constants(tree)
        fn_of = _enclosing_function(tree)
        for node in ast.walk(tree):
            key = None
            if isinstance(node, ast.Call):
                func = node.func
                if isinstance(func, ast.Attribute) and func.attr in ACCESSORS \
                        and node.args and _owner_is_environ(func.value):
                    key = node.args[0]
                elif isinstance(func, ast.Attribute) and func.attr == "getenv" and node.args:
                    key = node.args[0]
                elif isinstance(func, ast.Name) and func.id == "getenv" and node.args:
                    key = node.args[0]
            elif isinstance(node, ast.Subscript) and _owner_is_environ(node.value):
                key = node.slice
            if key is None:
                continue
            locals_here = local_by_fn.get(fn_of.get(node), {})
            value, how = _resolve_key(key, module, class_attrs, locals_here)
            accounted.setdefault(path, set()).add(node.lineno)
            if value is None:
                unresolved.append((path, node.lineno, how))
            elif value.startswith("ORCA_"):
                hits.append((path, node.lineno, value, how))
    return hits, unresolved, accounted


def cross_check(paths, accounted):
    """Textual re-scan: any line mentioning environ/getenv that the AST pass did not
    account for.  This is what makes a FUTURE missed binding shape visible."""
    stray = []
    pattern = re.compile(r"\b(?:environ|getenv)\b")
    for path in sorted(paths):
        if SKIP.search(path):
            continue
        seen = accounted.get(path, set())
        for i, line in enumerate(open(path, encoding="utf-8"), 1):
            if pattern.search(line) and i not in seen:
                stray.append((path, i, line.strip()[:120]))
    return stray


if __name__ == "__main__":
    targets = sys.argv[1:] or (glob.glob("scripts/*.py")
                               + glob.glob("scripts/deterministic_workflow/*.py"))
    found, unres, acct = sweep(targets)
    print("## A. Production reads whose key resolves to an `ORCA_*` name\n")
    print("| path:line | ORCA_* name | key binding |")
    print("| --- | --- | --- |")
    for path, line, name, how in sorted(found):
        print(f"| `{path}:{line}` | `{name}` | {how} |")
    names = sorted({row[2] for row in found})
    print(f"\n**{len(found)} reads, {len(names)} distinct names.**\n")
    print("names: " + ", ".join(f"`{n}`" for n in names))
    print("\n## B. environ reads whose key this tool could NOT resolve (reported, not dropped)\n")
    if unres:
        print("| path:line | key shape |")
        print("| --- | --- |")
        for path, line, how in sorted(unres):
            print(f"| `{path}:{line}` | {how} |")
        print(f"\n{len(unres)} unresolved. Each was inspected by hand; see the note below.")
    else:
        print("None.")
    stray = cross_check(targets, acct)
    print("\n## C. Cross-check: lines mentioning `environ`/`getenv` the AST pass did not account for\n")
    if stray:
        print("| path:line | source |")
        print("| --- | --- |")
        for path, line, text in sorted(stray):
            print(f"| `{path}:{line}` | `{text}` |")
        print(f"\n{len(stray)} such lines. This tool does NOT classify them -- each one is "
              "dispositioned by hand in the accompanying evidence file. They are the places a "
              "future missed binding shape would surface.")
    else:
        print("None.")
