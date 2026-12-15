"""Check the evidence register and optionally join case notes to the S0 review."""
import argparse
from collections import Counter
import csv
import io
from pathlib import Path
import subprocess
import sys

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[3]
CLIENT = "09fcedacf506fc68fd7ab5197327013d2b67c5b3"
SERVER = "eab8ea657e42b758b370b8365f247a6164ac1a54"


def read(name):
    with (BASE/name).open(encoding="utf8") as source:
        return list(csv.DictReader(source, delimiter="\t"))


def check(test, what):
    if not test:
        raise ValueError(what)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--rows", action="store_true")
    cli.add_argument("--git", action="store_true")
    args = cli.parse_args()
    if args.git:
        for commit in (CLIENT, SERVER):
            subprocess.run(["git", "cat-file", "-e", commit+"^{commit}"], cwd=ROOT, check=True)
        def paths(end):
            return set(subprocess.check_output(
                ["git", "diff", "--name-only", "363221f3", end, "--", "web"],
                cwd=ROOT, text=True).splitlines())
        check(paths(SERVER) & paths(CLIENT) == {
            "web/"+f for f in ("battle-hud.js", "index.html", "minimap-ui.js", "world-player.js")
        }, "shared web paths changed")
    cmd = [sys.executable, "-B", str(BASE/"review.py"), "--rows"]
    if args.git:
        cmd.append("--git")
    proof = subprocess.check_output(cmd, cwd=ROOT, text=True)
    rows = list(csv.DictReader(io.StringIO(proof), delimiter="\t"))
    cases = read("runtime.tsv")
    handoff = read("handoff.tsv")
    index = {row["case"]: row for row in cases}
    check(len(index) == len(cases) == 30 and
          [r["case"] for r in cases] == [r["case"] for r in handoff], "case coverage")
    check({r["flow"] for r in handoff} == {f"F{i:02}" for i in range(1,17)}, "flows")
    for r in cases:
        check(None not in r and all(r.values()) and
              r["status"] in {"通过","部分","待验","延期","失败"}, r)
        for ref in r["evidence"].split(","):
            p = (BASE.parents[1] if ref == "V0.10.md" else BASE.parent)/ref
            check(p.suffix == ".md" and p.resolve().is_relative_to(BASE.parents[1]) and p.is_file(), ref)
    check(len(rows) == 352 and all(r["case"] in index and r["web_result"] == "待验" for r in rows),
          "unsigned S0 rows")
    print("case notes", dict(Counter(r["status"] for r in cases)), "S0=352", file=sys.stderr)
    if args.rows:
        cols = [k for k in cases[0] if k != "case"]
        out = csv.DictWriter(sys.stdout, fieldnames=list(rows[0])+["case_"+k for k in cols],
                             delimiter="\t", lineterminator="\n")
        out.writeheader()
        for row in rows:
            out.writerow({**row, **{"case_"+k:index[row["case"]][k] for k in cols}})


if __name__ == "__main__":
    main()
