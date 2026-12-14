"""Static analysis of Python modules. Never import the sample."""
import ast
import hashlib
import zipfile
from pathlib import Path

HASHES = {
    "2.25.1": "c210084e36a42ae6b9219e00e48287def368a26d03a048ddad7bfee44f75871e",
    "2.32.3": "70761cfe03c773ceb22aa2f671b4757976145175cdfca038c02654d061d6dcc6",
}


class Counts(ast.NodeVisitor):
    def __init__(self):
        self.branch = self.handlers = self.raises = 0

    def generic_visit(self, node):
        if isinstance(node, (ast.If, ast.IfExp, ast.For, ast.AsyncFor, ast.While)):
            self.branch += 1
        self.handlers += isinstance(node, ast.ExceptHandler)
        self.raises += isinstance(node, ast.Raise)
        super().generic_visit(node)

    def visit_FunctionDef(self, node):
        pass  # Nested scopes have their own control flow.

    visit_AsyncFunctionDef = visit_ClassDef = visit_Lambda = visit_FunctionDef


def analyze(source, path):
    tree = ast.parse(source, filename=path)
    rows = {}

    def walk(body, prefix):
        for node in body:
            if isinstance(node, ast.ClassDef):
                walk(node.body, prefix + node.name + ".")
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            key = path + ":" + prefix + node.name
            # Preserve duplicate declarations such as property getters and setters.
            base, index = key, 1
            while key in rows:
                index += 1
                key = f"{base}#{index}"
            counts = Counts()
            for stmt in node.body:
                counts.visit(stmt)
            sig = ("async " if isinstance(node, ast.AsyncFunctionDef) else "")
            sig += "(" + ast.unparse(node.args) + ")"
            original = ast.unparse(node)
            if ast.get_docstring(node, clean=False) is not None:
                node.body = node.body[1:]
            digest = hashlib.sha256(ast.dump(node).encode()).hexdigest()
            rows[key] = dict(code=original, digest=digest, line=node.lineno, sig=sig, branch=counts.branch,
                             handlers=counts.handlers, raises=counts.raises)
    walk(tree.body, "")
    return rows


def scan(version, folder=Path(__file__).parent / "samples"):
    wheel, = folder.glob(f"requests-{version}-*.whl")
    if hashlib.sha256(wheel.read_bytes()).hexdigest() != HASHES[version]:
        raise ValueError("SHA-256 mismatch: " + wheel.name)
    rows = {}
    with zipfile.ZipFile(wheel) as z:
        paths = sorted(p for p in z.namelist() if p.startswith("requests/") and p.endswith(".py"))
        for path in paths:
            rows.update(analyze(z.read(path), path))
    return paths, rows


def compare(old, new):
    for key in sorted(old.keys() | new.keys()):
        a, b = old.get(key), new.get(key)
        if a is None or b is None:
            status = "新增" if a is None else "移除"
        else:
            status = "指标变化" if any(a[k] != b[k] for k in a if k not in ("line", "digest", "code")) else ("结构变化" if a["digest"] != b["digest"] else "未变")
        yield key, status, a, b


