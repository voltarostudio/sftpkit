"""Write the public API of pysftp 0.2.9 to tests/guard/pysftp_0.2.9_api.json.

The source is read from the repository's first commit, which holds pysftp
0.2.9 unchanged, and parsed with `ast`, so the broken original is never
imported. Run from the repository root:

    python tools/snapshot_api.py
"""
import ast
import json
import pathlib
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "tests" / "guard" / "pysftp_0.2.9_api.json"
FILES = ["__init__.py", "helpers.py", "exceptions.py"]


def first_commit():
    out = subprocess.check_output(
        ["git", "rev-list", "--max-parents=0", "HEAD"], cwd=ROOT, text=True)
    return out.split()[0]


def signature(fn):
    a = fn.args
    params = [p.arg for p in a.posonlyargs + a.args]
    defaults = [ast.unparse(d) for d in a.defaults]
    padded = [None] * (len(params) - len(defaults)) + defaults
    sig = [[name, default] for name, default in zip(params, padded)]
    if a.vararg:
        sig.append(["*" + a.vararg.arg, None])
    for kw, d in zip(a.kwonlyargs, a.kw_defaults):
        sig.append([kw.arg, ast.unparse(d) if d is not None else None])
    if a.kwarg:
        sig.append(["**" + a.kwarg.arg, None])
    return sig


def public(name):
    return not name.startswith("_") or name in {
        "__init__", "__enter__", "__exit__"}


def describe(tree):
    result = {}
    for node in tree.body:
        if isinstance(node, ast.FunctionDef) and public(node.name):
            result[node.name] = {"kind": "function", "sig": signature(node)}
        elif isinstance(node, ast.ClassDef) and public(node.name):
            members = {}
            for item in node.body:
                if isinstance(item, ast.FunctionDef) and public(item.name):
                    decos = [ast.unparse(d) for d in item.decorator_list]
                    if "property" in decos:
                        members[item.name] = {"kind": "property"}
                    elif any(d.endswith(".setter") for d in decos):
                        members[item.name]["settable"] = True
                    else:
                        members[item.name] = {"kind": "method",
                                              "sig": signature(item)}
                elif isinstance(item, ast.Assign):
                    for t in item.targets:
                        if isinstance(t, ast.Name) and public(t.id):
                            members[t.id] = {"kind": "alias",
                                             "of": ast.unparse(item.value)}
            result[node.name] = {
                "kind": "class",
                "bases": [ast.unparse(b) for b in node.bases],
                "members": members,
            }
    return result


def main():
    commit = first_commit()
    api = {"_source": f"commit {commit}: pysftp 0.2.9 unchanged",
           "_generated_by": "tools/snapshot_api.py (never edit by hand)"}
    for name in FILES:
        src = subprocess.check_output(
            ["git", "show", f"{commit}:sftpkit/{name}"], cwd=ROOT, text=True)
        api[name] = describe(ast.parse(src))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(api, indent=2, sort_keys=True) + "\n")
    print(f"wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
