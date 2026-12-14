import tempfile
import unittest
import csv
import sqlite3
from pathlib import Path
from core import analyze, compare, scan
from main import build


class TestScope(unittest.TestCase):
    def parse(self, text):
        return analyze(text, "m.py")

    def status(self, a, b):
        return next(compare(self.parse(a), self.parse(b)))[1]

    def test_layout(self):
        self.assertEqual(self.status("def f(): return 1", "\n# test\ndef f():\n 'note'\n return 1"), "未变")

    def test_expression(self):
        self.assertEqual(self.status("def f(): return 1", "def f(): return 2"), "结构变化")

    def test_default(self):
        self.assertEqual(self.status("def f(a=0): pass", "def f(a=1): pass"), "指标变化")

    def test_scope(self):
        r = self.parse("def f():\n def g():\n  if x: raise Error\n return 1 if x else 2")
        self.assertEqual(len(r), 1)
        self.assertEqual((r["m.py:f"]["branch"], r["m.py:f"]["raises"]), (1,0))

    def test_handlers(self):
        r = self.parse("async def f():\n try: pass\n except Exception: raise")["m.py:f"]
        self.assertEqual((r["handlers"],r["raises"]), (1,1))

    def test_duplicate(self):
        r = self.parse("class C:\n def x(self): pass\n def x(self,v): pass")
        self.assertIn("m.py:C.x#2", r)

    def test_remove(self):
        self.assertEqual(self.status("def f(): pass",""), "移除")

    def test_invalid(self):
        with self.assertRaises(SyntaxError):
            self.parse("def !")

    def test_hash(self):
        with tempfile.TemporaryDirectory() as d:
            (Path(d)/"requests-2.25.1-test.whl").write_bytes(b"bad")
            with self.assertRaisesRegex(ValueError,"SHA-256"):
                scan("2.25.1",Path(d))

    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            build(p)
            page = build(p).read_text(encoding="utf8")
            self.assertIn("RequestsJSONDecodeError",page)
            self.assertEqual(page.count("data-kind="),230)
            with (p/"comparison.csv").open(encoding="utf-8-sig",newline="") as f:
                self.assertEqual(len(list(csv.DictReader(f))),230)
            db = sqlite3.connect(p/"qwerty.db")
            self.assertEqual(db.execute("select count(*) from functions").fetchone()[0],451)
            db.close()
