"""Offline client XI handoff. Run from the repository root with python3 -B."""
import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import re
import subprocess
import sys

ROOT = Path.cwd()
HERE = Path(__file__).resolve().parent
BASE = ROOT / "server/acceptance/v010/matrix"
CLIENT = "b46401c55126d71504ab93ebf8507bb7b4f7e5dd"
REPORTS = {
    "CLIENT-ROADMAP.md": "ef7ff32f48ec23eb31f1ae4ba8cca946fcb1a66b596b4beb1d478770cb69b2a0",
    "evidence/client-7-10-review.md": "dc7ceba0bbbf632bdd94dfcbb1bffaeb1c43d7ea9596f640690cf4876da8a535",
    "evidence/client-phase-7/stage-acceptance.md": "18189dfff3319a919ba4efa5b8e09c3709270eef65820d36637eb87bb1a4fdff",
    "evidence/client-phase-8/stage-acceptance.md": "48d3b70dc8c330a96c01a78f7774eff5dfab175d042d0dbfa8ec1d76dd5098b4",
    "evidence/client-phase-9/stage-acceptance.md": "049266c5d3cd0d74431c06bec3539c1b508d3af5b1d52f99eb1c7ff79026a6b7",
    "evidence/client-phase-10/stage-acceptance.md": "f8b429619458851c775e630348459a62029b1825f74a0803a8a407e059bf17e7",
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def table(file, key="id"):
    with file.open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f, delimiter="\t"))
    indexed = {r[key]: r for r in rows}
    require(len(indexed) == len(rows), f"duplicate {key} in {file}")
    return indexed


def catalog(root):
    data = (root / "server/content/v010.json").read_bytes()
    c = json.loads(data)["catalog"]
    p, m = c["companions"], c["market"]
    enemies = {x["Kind"] for x in c["encounters"]}
    bosses = {x["Zone"] for x in c["encounters"] if x["Boss"]}
    require(len(c["maps"]) == 81 and sum(len(v or []) for v in c["gates"].values()) == 106, "maps")
    require(len(c["encounters"]) == 270 and len(enemies) == 249 and len(bosses) == 15
            and {"035", "085", "114"} <= bosses, "encounters")
    require(len(p["pets"]) == len(enemies | set(map(int, p["pets"]))) == 250
            and len(p["cores"]) == 248 and len(p["books"]) == 6, "species")
    require(len({tuple(r[:2]) for r in p["recipes"]}) == 120
            and any(r[:3] == [2, 85, 53] for r in p["recipes"])
            and p["iv_bound"] == 8 and p["mix_pity"] == 3, "pets")
    require(len(m["items"]) == 401 and len(m["gear"]) == 310 and len(m["sets"]) == 22
            and m["enhancement"]["pity"] == 5, "market")
    require(len({s["Key"] for s in c["skills"]}) == 30, "skills")
    require(Counter(q["category"] for q in c["quests"]) ==
            dict(main=40, side=16, challenge=15, bounty=9), "quest classes")
    quests = {q["id"]: q for q in c["quests"]}
    require(len(quests) == 80 and {201, 202, 401, 405} <= quests.keys() and quests[405]["repeat"], "quests")
    return hashlib.sha256(data).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--candidate", type=Path, default=ROOT)
    parser.add_argument("--git", action="store_true", help="check local pinned client report blobs")
    parser.add_argument("--rows", action="store_true", help="emit unsigned TSV to stdout")
    args = parser.parse_args()
    matrix = table(BASE / "matrix.tsv")
    flows = table(BASE / "flows.tsv", "flow")
    cases = table(HERE / "handoff.tsv", "case")
    require(len(matrix) == 352 and matrix.keys() == table(ROOT / "research/s0/e/features.tsv").keys(), "S0")
    require(set(flows) == {f"F{i:02}" for i in range(1, 17)}, "flows")
    require(set(cases) == {f"11{stage}{i:02}" for stage, n in zip("ABCD", (22, 4, 2, 2))
                           for i in range(1, n + 1)}, "XI cases")
    links = defaultdict(list)
    decisions = set()
    for name, case in cases.items():
        require(None not in case and all(case.values()) and case["flow"] in flows, name)
        ids = case["ids"].split(",")
        require(len(ids) == len(set(ids)) and set(ids) <= matrix.keys(), name + " ids")
        require(case["scope"] in {"变更", "沿用", "边界", "验收"}, name + " scope")
        for key in ids:
            links[key].append(name)
        decisions.update(case["decisions"].split(","))
        for ref in case["refs"].split(","):
            path, _, anchor = ref.partition("@")
            require(path.startswith(("server/internal/", "web/")) and ".." not in Path(path).parts, ref)
            require(anchor in (args.candidate / path).read_text(encoding="utf-8"), ref)
    for flow, row in flows.items():
        case = cases["11A" + flow[1:]]
        require(case["flow"] == flow and set(row["core_cases"].split(",")) <= set(case["ids"].split(",")), flow)
    require({matrix[k]["h"] for k in links} == {f"H{i:02}" for i in range(1, 36)}, "H rules")
    prompt = (ROOT / "server/prompts/V0.10.md").read_text(encoding="utf-8")
    require(decisions == set(re.findall(r"^\| (\d\d) \|", prompt, re.M)) ==
            {f"{i:02}" for i in range(1, 23)}, "decisions")
    if args.git:
        for path, sha in REPORTS.items():
            blob = subprocess.check_output(["git", "show", CLIENT + ":docs/" + path])
            require(hashlib.sha256(blob).hexdigest() == sha, path)
    sha = catalog(args.candidate)
    changed = {k for k, names in links.items() if any(cases[n]["scope"] == "变更" for n in names)}
    print(f"S0={len(matrix)} direct={len(links)} change_scenario={len(changed)} "
          f"H=35 F=16 decisions=22 cases={len(cases)} reports={len(REPORTS) if args.git else 0} "
          f"catalog_sha256={sha} runtime=unverified", file=sys.stderr)
    if args.rows:
        out = csv.writer(sys.stdout, delimiter="\t", lineterminator="\n")
        fields = "id name h flow phase v010_policy original_case owner".split()
        out.writerow(fields + ["direct_cases", "flow_case", "direct_decisions", "candidate", "result", "proof"])
        for key, row in matrix.items():
            names = links.get(key, [])
            ds = sorted({d for n in names for d in cases[n]["decisions"].split(",")})
            out.writerow([row[f] for f in fields] +
                         [",".join(names), "11A" + row["flow"][1:], ",".join(ds), "", "待验", ""])


if __name__ == "__main__":
    main()
