"""Offline S8.1 cross-check. Run from a source checkout, never from the game."""
import argparse
from collections import Counter
import csv
import hashlib
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
BASE = "889a142027bb1c142293758a13a895bdc0dbe8df"
CLIENT = "78c520b4c6fb2af6c66259f56235727b554be180"
REPORTS = {
    "CLIENT-ROADMAP.md": "ef7ff32f48ec23eb31f1ae4ba8cca946fcb1a66b596b4beb1d478770cb69b2a0",
    "evidence/client-7-10-review.md": "a038ed5d0a6100b7389359a67b0d913ccaea9fb7486e47a9e1331afecb42cb34",
    "evidence/client-phase-7/stage-acceptance.md": "511bdf5d1de21ed7dc6db75a54fe7823b774d1d83fa6354cb16d2db492db3408",
    "evidence/client-phase-8/stage-acceptance.md": "4f3e2b2b5b55d904739fbb0ae2203150ba154b6419e06e49ddc5c44348011121",
    "evidence/client-phase-9/stage-acceptance.md": "f304b959317c52d77dcf99a6e6f24c3dd31e07d50cd1a2b9ca79aa9214ab3883",
    "evidence/client-phase-10/stage-acceptance.md": "063425972514093b41f914abb47698adab27303d9d11384b774feea592563725",
}
STATES = set("已实现 缺验证 仅数据 待适配 重做 延期 取消".split())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(path, key="id"):
    data = {}
    with (ROOT / path).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE)
        for row in reader:
            require(None not in row and all((v or "").strip() for v in row.values()),
                    f"{path}:{reader.line_num}: malformed or empty field")
            require(row[key] not in data, f"{path}: duplicate {row[key]}")
            data[row[key]] = row
    return data


def check(git=False):
    matrix = read(HERE / "matrix.tsv")
    flows = read(HERE / "flows.tsv", "flow")
    phases = read(HERE / "phases.tsv", "phase")
    original = read("research/s0/e/features.tsv")
    coverage = read("research/s0/h/coverage.tsv")
    rules = read("server/design/rules.tsv")
    doc = ROOT / "docs/original-client"
    names = dict(re.findall(r"^## (F\d\d) (.+)$", (doc / "PLAYER-FLOWS.md").read_text(encoding="utf-8"), re.M))
    require(len(matrix) == 352 and matrix.keys() == original.keys() == coverage.keys(), "S0 coverage")
    require(rules.keys() == {f"H{i:02}" for i in range(1, 36)}, "H01–35")
    require(len(flows) == 16 and {k: v["name"] for k, v in flows.items()} == names, "F01–16")
    require(phases.keys() == {str(n) + c for n in range(7, 11)
                              for c in ("ABC" if n == 10 else "ABCD")}, "phases 7–10")
    for field, table in (("phase", phases), ("flow", flows), ("h", rules)):
        require({r[field] for r in matrix.values()} == table.keys(), f"missing/unknown {field}")
    for k, f in flows.items():
        require(set(f["core_cases"].split(",")) <= matrix.keys(), k + " invalid case")
        require(set(f["phases"].split(",")) <= phases.keys(), k + " invalid phase")
    sources = {}
    for p in sorted((doc / "systems").glob("*.tsv")):
        for line, (k, entry) in enumerate(read(p).items(), 2):
            require(k not in sources, f"{p}: duplicate {k}")
            sources[k] = (f"REPO:{p.relative_to(ROOT).as_posix()}#L{line}", entry)
    require(sources.keys() == matrix.keys(), "raw catalogue")
    files = set()
    for k, r in matrix.items():
        src, entry = sources[k]
        h, e = coverage[k], original[k]
        require(e["source"] == r["source"] == src and entry["name"] == r["name"] == e["name"], k + " source")
        require(entry["source"] == r["original"] and entry["web"] == r["legacy_web_s0"], k + " evidence")
        require(e["check"] == r["original_case"], k + " case")
        require(h["decision_id"] == r["h"] and h["decision"] == r["h_policy"] ==
                rules[r["h"]]["decision"], k + " policy")
        require(r["legacy_web_7_10"] and r["v010_policy"] in {"保留", "修复", "重做", "延期", "取消"},
                k + " missing client scope or current decision")
        require(r["state"] in STATES and r["owner"] in {"S8.2", "S8.3", "S8.4", "S8.6", "联调", "客户端", "后置"},
                k + " disposition")
        require(re.fullmatch(r"[a-z]+/[a-z_]+\.go", r["go"]) and
                re.fullmatch(r"[a-z-]+\.js", r["new_web_ui"]) and
                re.fullmatch(r"s[1-8][a-f]?", r["report"]), k + " invalid path")
        files.update(["server/internal/" + r["go"], "web/" + r["new_web_ui"],
                      "server/acceptance/" + r["report"] + "/ACCEPTANCE.md"])
    counts = Counter(r["state"] for r in matrix.values())
    require(counts.keys() == STATES, "missing status")
    for path in files:
        require((ROOT / path).is_file(), "missing " + path)
    if git:
        for path, digest in REPORTS.items():
            raw = subprocess.check_output(["git", "show", f"{CLIENT}:docs/{path}"], cwd=ROOT)
            require(hashlib.sha256(raw).hexdigest() == digest, "client " + path)
        tracked = subprocess.check_output(["git", "ls-tree", "-r", "--name-only", BASE,
                                           "--", *sorted(files)], cwd=ROOT, text=True)
        require(files == set(tracked.splitlines()), "v0.9 references")
        print("Pinned client documents:", len(REPORTS), "v0.9 files:", len(files))
    print("S0", len(matrix), "H", len(rules), "F", len(flows), "phase groups", len(phases), dict(counts))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--git", action="store_true", help="also verify the pinned client and server references")
    check(parser.parse_args().git)
