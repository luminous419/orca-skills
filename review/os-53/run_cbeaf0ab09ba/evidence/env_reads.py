#!/usr/bin/env python3
"""Stdlib-only AST sweep: every `os.environ` read in production code whose KEY resolves
to an ORCA_* name -- written as a literal OR through a module-level constant.

Iteration 1 used a regex that matched only a literal key immediately after the bracket,
which silently missed every read via a constant (e.g. turn_boundary's ORCA_COMMAND_ENV).
This recomputes it properly.  Reads no environment and executes none of the analysed code.
"""
import ast
import glob
import re
import sys

SKIP = re.compile(r"(^scripts/test_|^scripts/os37_r10|^scripts/os48_|orca_fake_agent|^scripts/fake_)")


def sweep(paths):
    rows = []
    for path in sorted(paths):
        if SKIP.search(path):
            continue
        tree = ast.parse(open(path, encoding="utf-8").read(), path)
        consts = {}
        for node in tree.body:                      # module-level NAME = "ORCA_..."
            if (isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant)
                    and isinstance(node.value.value, str)
                    and node.value.value.startswith("ORCA_")):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        consts[target.id] = node.value.value
        for node in ast.walk(tree):
            key = None
            if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                    and node.func.attr in ("get", "pop") and node.args):
                owner = node.func.value
                if isinstance(owner, ast.Attribute) and owner.attr == "environ":
                    key = node.args[0]
            elif isinstance(node, ast.Subscript):
                owner = node.value
                if isinstance(owner, ast.Attribute) and owner.attr == "environ":
                    key = node.slice
            if key is None:
                continue
            if (isinstance(key, ast.Constant) and isinstance(key.value, str)
                    and key.value.startswith("ORCA_")):
                rows.append((path, node.lineno, key.value, "literal"))
            elif isinstance(key, ast.Name) and key.id in consts:
                rows.append((path, node.lineno, consts[key.id], f"via {key.id}"))
    return rows


if __name__ == "__main__":
    targets = sys.argv[1:] or (glob.glob("scripts/*.py")
                               + glob.glob("scripts/deterministic_workflow/*.py"))
    found = sweep(targets)
    print("| path:line | ORCA_* name | how |")
    print("| --- | --- | --- |")
    for path, line, name, how in found:
        print(f"| `{path}:{line}` | `{name}` | {how} |")
    print(f"\ntotal reads: {len(found)}   distinct names: "
          f"{sorted({row[2] for row in found})}")
