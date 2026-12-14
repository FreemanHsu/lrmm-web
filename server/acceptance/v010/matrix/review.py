"""Join frozen source-review records with S0 IDs. No network or runtime evidence."""
import argparse
import csv
from collections import Counter, defaultdict
from functools import lru_cache
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys

SERVER = "5b5631f225b2ddf9845a2b80471414f6b7e74686"
OLD = "b46401c55126d71504ab93ebf8507bb7b4f7e5dd"
CLIENT = "4ba71077d3eb715cdae5b548bd4f748f1e837546"
ANCESTOR = "363221f3cf364322b581f5256a0b88a53734c5d8"
BASE = Path("server/acceptance/v010/matrix")
HERE = Path(__file__).resolve().parent
FIELDS = ("id", "name", "h", "flow", "phase", "v010_policy", "finding", "case",
          "prior_cases", "decisions", "ref", "delta", "original_case", "web_result")


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def git(*cmd):
    return subprocess.check_output(["git", *cmd]).decode("utf-8")


def read(path, digest=None):
    raw = path.read_bytes()
    if digest:
        require(hashlib.sha256(raw).hexdigest() == digest, str(path) + " baseline changed")
    return list(csv.DictReader(io.StringIO(raw.decode("utf-8")), delimiter="\t"))


def client_check():
    def names(a, b, folder):
        return set(git("diff", "--name-only", a, b, "--", folder).splitlines())

    require(names(OLD, CLIENT, "web") == {
        "web/" + k + ".js" for k in ("avatar", "daily-route", "frontier", "guild-view",
                                    "map-object-renderer", "npc-ui", "social-ui", "world-player")}, "client web delta")
    require(names(OLD, CLIENT, "gateway") == {"gateway/guild_members.py", "gateway/npc_policy.py"},
            "gateway delta")
    require(names(ANCESTOR, SERVER, "web") & names(ANCESTOR, CLIENT, "web") ==
            {"web/" + k for k in ("battle-hud.js", "index.html", "minimap-ui.js", "world-player.js")},
            "common edits")
    for file, token in [
        ("web/npc-ui.js", "fieldReaders"), ("web/avatar.js", "compactClip"), ("web/world-player.js", "drawBase"),
        ("gateway/guild_members.py", "refresh_needed"), ("gateway/npc_policy.py", "FIELD_BASIS"),
        ("docs/evidence/client-phase-7/stage-acceptance.md", "7l-01"),
        ("docs/evidence/client-phase-8/stage-acceptance.md", "7l"),
        ("docs/evidence/client-phase-9/stage-acceptance.md", "050"),
        ("docs/evidence/client-phase-10/stage-acceptance.md", "7l-01"),
    ]:
        require(token in git("show", CLIENT + ":" + file), file)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--git", action="store_true", help="read pinned local Git objects for both branches")
    p.add_argument("--rows", action="store_true", help="emit unsigned 352-row TSV to stdout")
    args = p.parse_args()
    if args.git:
        client_check()

    @lru_cache(None)
    def source(path):
        return git("show", SERVER + ":" + path) if args.git else Path(path).read_text(encoding="utf-8")

    matrix = read(BASE / "matrix.tsv", "460511d309340333f86abba39b3306a0fb1138ab8d4fe613836657f1b7bc0548")
    handoff = read(BASE / "handoff.tsv", "e9cd8a102629358998f441be9e2fa5623f6d1e373b26581cdb372341e97dcc93")
    cases = {r["case"]: r for r in handoff}
    prior = defaultdict(list)
    for r in handoff:
        for key in r["ids"].split(","):
            prior[key].append(r["case"])
    require(len(prior) == 169 and len(cases) == len(handoff) == 30, "prior links")
    data = json.loads(source("server/content/v010.json"))["catalog"]
    skills = {x["Key"]: x["Name"] for x in data["skills"]}
    quests = {str(x["id"]): x for x in data["quests"]}
    require(len(skills) == 30 and len(quests) == 80, "content edition")
    require(quests["1"]["materials"][1] == quests["2"]["materials"][0] == [[354, 1], [355, 1], [356, 1]]
            and quests["1"]["consume"] == [False, False] and quests["2"]["previous"] == 1
            and quests["2"]["materials"][1] == [[357, 1]] and quests["2"]["consume"] == [True, True],
            "original quests")
    records = {}
    for r in read(HERE / "review.tsv"):
        require(None not in r and all(r.values()) and r["case"] in cases, r)
        require(r["finding"] in "沿用 变更 局部 待适配 重做 延期 取消".split(), r)
        path, key = r["ref"].split(":")
        if path == "skill":
            require(key in skills, key)
        elif path == "quest":
            require(quests[key]["title"] in r["delta"], key)
        else:
            require(path.startswith(("web/", "server/")) and ".." not in Path(path).parts, path)
            start, end = map(int, key.split("-"))
            lines = source(path).splitlines()
            require(1 <= start <= end <= len(lines) and any(lines[start-1:end]), r["ref"])
        for k in r["ids"].split(","):
            require(k not in records, "duplicate " + k)
            records[k] = r
    require(len(matrix) == len(records) == 352 and set(records) == {r["id"] for r in matrix}
            == {r["id"] for r in read(Path("research/s0/e/features.tsv"))}, "S0 join")
    require(set(prior) <= records.keys() and len(records.keys() - prior.keys()) == 183, "unlinked")
    require({r["h"] for r in matrix} == {f"H{i:02}" for i in range(1, 36)}, "rules")
    require({r["flow"] for r in matrix} == {f"F{i:02}" for i in range(1, 17)}, "flows")
    require({d for r in handoff for d in r["decisions"].split(",")} == {f"{i:02}" for i in range(1, 23)},
            "decisions")
    rows = []
    for old in matrix:
        k = old["id"]
        r = records[k]
        if {old["v010_policy"], r["finding"]} & {"延期", "取消"}:
            require(old["v010_policy"] == r["finding"], "unapproved change " + k)
        require(old["original_case"].strip(), k)
        links = set(prior.get(k, [])) | {r["case"]}
        ds = sorted({d for name in links for d in cases[name]["decisions"].split(",")})
        rows.append({**old, **r, "prior_cases": ",".join(prior.get(k, [])), "decisions": ",".join(ds),
                     "web_result": "待验"})
    print("S0=352 prior=169 added=183 H=35 F=16 decisions=22",
          dict(Counter(r["finding"] for r in rows)), "source=" + (SERVER if args.git else "checkout"),
          "client=" + (CLIENT if args.git else "unchecked"), "runtime=unverified", file=sys.stderr)
    if args.rows:
        out = csv.DictWriter(sys.stdout, fieldnames=FIELDS, extrasaction="ignore",
                             delimiter="\t", lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


if __name__ == "__main__":
    main()
