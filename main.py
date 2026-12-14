"""Build an offline report and a queryable snapshot."""
import csv
from difflib import unified_diff
import sqlite3
import webbrowser
from collections import Counter
from html import escape
from pathlib import Path
import argparse
from core import HASHES, scan, compare

FIELDS = ("line", "sig", "branch", "handlers", "raises", "digest")


def build(folder):
    snapshots = [scan(v)[1] for v in HASHES]
    changes = list(compare(*snapshots))
    folder.mkdir(exist_ok=True, parents=True)
    with sqlite3.connect(folder / "qwerty.db") as db:
        db.execute("BEGIN")
        db.execute("DROP TABLE IF EXISTS functions")
        db.execute("""CREATE TABLE functions(version TEXT, name TEXT, status TEXT,
            line INTEGER, sig TEXT, branch INTEGER, handlers INTEGER, raises INTEGER,
            digest TEXT, PRIMARY KEY(version,name))""")
        for name, status, a, b in changes:
            for version, row in zip(HASHES, (a, b)):
                if row:
                    db.execute("INSERT INTO functions VALUES(?,?,?,?,?,?,?,?,?)",
                               (version, name, status, *(row[k] for k in FIELDS)))
    db.close()
    with (folder / "comparison.csv").open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["位置", "分类"] + [v+"_"+k for v in HASHES for k in FIELDS])
        for name, status, a, b in changes:
            writer.writerow([name, status] + [(row or {}).get(k) for row in (a,b) for k in FIELDS])
    counts = Counter(s for _, s, *_ in changes)
    cards = "".join(f'<button onclick="filterRows(this.value)" value="{s}">{s} <b>{n}</b></button>'
                    for s, n in counts.most_common())
    body = []
    for name, status, a, b in changes:
        def pair(field):
            return " → ".join(escape(str(r[field])) if r else "—" for r in (a,b))
        path, qual = name.split(":")
        cells = "".join("<td>"+pair(k)+"</td>" for k in ("line","branch","handlers","raises"))
        diff = ""
        if status != "未变":
            lines = [(r or {}).get("code","").splitlines() for r in (a,b)]
            delta = unified_diff(*lines, *HASHES, lineterm="")
            diff = "<pre>" + escape("\n".join(delta)) + "</pre>"
        body.append(f'<tr data-kind="{status}"><td>{status}</td><td><small>{path}</small><br>'
                    f'<details><summary>{qual}</summary>{pair("sig")}{diff}</details></td>{cells}</tr>')
    page = Path(__file__).with_name("template.html").read_text(encoding="utf-8-sig")
    target = (folder / "index.html").resolve()
    target.write_text(page.replace("@cards",cards).replace("@rows","".join(body)),encoding="utf8")
    print(dict(counts), target)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("results"))
    parser.add_argument("--open", action="store_true")
    args = parser.parse_args()
    target = build(args.out)
    if args.open:
        webbrowser.open(target.as_uri())

