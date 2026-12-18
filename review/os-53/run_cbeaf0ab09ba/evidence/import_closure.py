#!/usr/bin/env python3
"""Stdlib-only Python import closure computer (OS-53 ANALYSIS evidence).

Walks the AST of a root module and follows every intra-package import that
resolves to a file inside the given search roots. Reports, per reached module:
  * whether it imports `orca_runtime_harness` or `orca_adapter`
  * whether its source contains a literal `orca ` CLI invocation string
No third-party imports; no code from the analysed tree is executed.
"""
import ast
import json
import os
import re
import sys

ORCA_MODULES = ("orca_runtime_harness", "orca_adapter")
# A literal `orca <verb>` CLI string, not merely the substring "orca".
ORCA_CLI_RE = re.compile(r"""["'](?:\$\{?[A-Za-z_]+\}?/)?orca["']|["']orca\s+[a-z][a-z-]*""")


def module_candidates(name, roots):
    rel = name.replace(".", os.sep)
    for root in roots:
        for cand in (os.path.join(root, rel + ".py"),
                     os.path.join(root, rel, "__init__.py")):
            if os.path.isfile(cand):
                return cand
    return None


def imports_of(path, pkg):
    """Return (absolute-ish module names imported, raw import statements)."""
    with open(path, "r", encoding="utf-8") as fh:
        src = fh.read()
    tree = ast.parse(src, filename=path)
    names, raw = [], []
    # Mark every import node that sits inside a function body: those are
    # DEFERRED (lazy) imports, not module-load-time requirements.
    deferred = set()
    for fn in ast.walk(tree):
        if isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for sub in ast.walk(fn):
                if isinstance(sub, (ast.Import, ast.ImportFrom)):
                    deferred.add(id(sub))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                names.append((a.name, id(node) in deferred))
                raw.append("%simport %s" % ("[deferred] " if id(node) in deferred else "", a.name))
        elif isinstance(node, ast.ImportFrom):
            if node.level:  # relative
                base = pkg
                for _ in range(node.level - 1):
                    base = base.rsplit(".", 1)[0] if "." in base else ""
                mod = (base + "." + node.module) if node.module else base
            else:
                mod = node.module or ""
            names.append((mod, id(node) in deferred))
            for a in node.names:
                names.append((mod + "." + a.name, id(node) in deferred))
            raw.append("%sfrom %s%s import %s" % ("[deferred] " if id(node) in deferred else "",
                                               "." * node.level, node.module or "",
                                               ", ".join(a.name for a in node.names)))
    return names, raw, src


def closure(entry, roots):
    """BFS over modules reachable from `entry` (a file path)."""
    seen = {}
    pkg_of = {}

    def pkg_for(path):
        d = os.path.dirname(path)
        parts = []
        while os.path.isfile(os.path.join(d, "__init__.py")):
            parts.insert(0, os.path.basename(d))
            d = os.path.dirname(d)
        base = os.path.splitext(os.path.basename(path))[0]
        if base == "__init__":
            return ".".join(parts)
        return ".".join(parts + [base]) if parts else base

    queue = [entry]
    while queue:
        path = queue.pop(0)
        path = os.path.abspath(path)
        if path in seen:
            continue
        mod = pkg_for(path)
        pkg = mod.rsplit(".", 1)[0] if "." in mod else ""
        try:
            names, raw, src = imports_of(path, pkg)
        except SyntaxError as exc:
            seen[path] = {"module": mod, "error": str(exc)}
            continue
        local, external = [], []
        eager_only = os.environ.get("CLOSURE_EAGER_ONLY") == "1"
        for n, is_deferred in names:
            if eager_only and is_deferred:
                continue
            cand = module_candidates(n, roots)
            if cand:
                local.append((n, os.path.abspath(cand)))
                queue.append(cand)
            else:
                top = n.split(".")[0]
                if top:
                    external.append(top)
        seen[path] = {
            "module": mod,
            "local_imports": sorted({n for n, _ in local}),
            "external_tops": sorted(set(external)),
            "imports_orca_module": sorted({m for m in ORCA_MODULES
                                           if any(m == n or n.startswith(m + ".")
                                                  or n.endswith("." + m) for n, _ in names)}),
            "orca_cli_string_hits": len(ORCA_CLI_RE.findall(src)),
            "raw_import_lines": raw,
        }
    return seen


def main():
    roots = sys.argv[2:] or [os.path.dirname(os.path.abspath(sys.argv[1]))]
    result = closure(sys.argv[1], [os.path.abspath(r) for r in roots])
    repo = os.getcwd()
    out = {}
    for path, info in sorted(result.items(), key=lambda kv: kv[1].get("module", "")):
        rel = os.path.relpath(path, repo)
        out[rel] = info
    print(json.dumps({"entry": os.path.relpath(os.path.abspath(sys.argv[1]), repo),
                      "roots": [os.path.relpath(os.path.abspath(r), repo) for r in roots],
                      "module_count": len(out),
                      "modules": out}, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
