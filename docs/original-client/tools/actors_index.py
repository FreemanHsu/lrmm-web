"""Build only actors-*.tsv from local 1707 resource files and reviewed source literals."""
from pathlib import Path
from collections import defaultdict, Counter
import argparse, ast, csv, hashlib, json

parser = argparse.ArgumentParser()
parser.add_argument("data", type=Path, help="1707 data directory")
parser.add_argument("repo", type=Path, help="read-only main 4de48598 checkout")
parser.add_argument("output", type=Path, help="resources output directory")
parser.add_argument("manifests", type=Path, help="external manifest directory")
args = parser.parse_args()
data = args.data
script = {x.stem.lower(): x for x in (data / "script").glob("*.sct")}
sprites = {x.name.lower() for x in (data / "sprite").iterdir()}
sounds = {x.name.lower() for x in (data / "effect").iterdir()}
table = bytes(json.loads((args.repo / "gateway/cipher-table.json").read_text()))
sources = {}


def rows(key):
    path = script[key.lower()]
    raw = path.read_bytes()
    plain = bytes(v ^ table[511 - 2 * (i & 255)] ^ table[247] ^ table[500]
                  for i, v in enumerate(raw))
    lines = plain.splitlines()
    sources[path.name] = [len(lines), len(raw), hashlib.sha256(raw).hexdigest()]
    return lines


def tab(key, width):
    records = [x.decode("gb18030").split("\t") for x in rows(key)]
    assert all(len(r) == width for r in records), key
    return records


def write(label, columns, lines, external=False):
    dest = args.manifests if external else args.output
    dest.mkdir(parents=True, exist_ok=True)
    path = dest / ("actors-" + label + ".tsv")
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.writer(file, delimiter="\t", lineterminator="\n")
        writer.writerow(columns.split())
        n = 0
        for row in lines:
            assert len(row) == len(columns.split()), (label, row)
            writer.writerow(row)
            n += 1
    print(path.name, n, path.stat().st_size, hashlib.sha256(path.read_bytes()).hexdigest())


def literal(module, name):
    src = (args.repo / "gateway" / (module + ".py")).read_text()
    return next(ast.literal_eval(a.value) for a in ast.parse(src).body
                if isinstance(a, ast.Assign) and isinstance(a.targets[0], ast.Name)
                and a.targets[0].id == name)


def pair(base):
    return "".join(str(int((base + ext) in sprites)) for ext in (".an", ".ina"))


race = {int(i): n for i, n in tab("race", 2)}
table_monsters = tab("monster", 13)
names = {int(m[0]): m[1] for m in table_monsters}
assert len(names) == len(table_monsters) == 1545
monsters = []
for line, row in enumerate(table_monsters, 1):
    actor = "mh%03d" % int(row[2])
    family = int(row[4])
    monsters.append([line, *row, race[family], actor, pair(actor),
                     family, family + 8, family + 16])
write("monsters", "line id name sprite portrait race c5 c6 c7 effect c9 c10 c11 c12 race_name mh an_ina pocket ground_nonzero ground_zero", monsters)
print("sprite gaps", [r[1] for r in monsters if r[-4] != "11"])

recipes = []
for line, row in enumerate(tab("mix", 5), 1):
    mode, a, b, c, last = map(int, row)
    assert mode in (0, 1, 2)
    keys = [(race if mode < 2 else names).get(a), (race if mode == 0 else names).get(b), names.get(c)]
    recipes.append([line, mode, a, b, c, last, *(x or "?" for x in keys),
                    ",".join(k for k,v in zip(("main","sub","result"), keys) if v is None) or "-"])
write("mix", "line mode main sub result c4 main_E4 sub_E4 result_E4 unresolved_E4", recipes)
print("mix keys", Counter(r[-1] for r in recipes))
write("techniques", "index c1 c2 c3 c4 c5 c6 c7", tab("MixSkillBase", 8))
pairs = literal("pet_synthesis_recipes", "_PAIRS")
write("web-pairs", "main sub result main_name sub_name result_name exact_mix_sct_line",
      ([a,b,c,names[a],names[b],names[c], next((r[0] for r in recipes if r[1:5] == [2,a,b,c]), "-")]
       for (a,b),c in pairs.items()))

skills = tab("skillinfo", 21)
explain = tab("skillexplain", 3)
profiles = literal("skill_allocation_profiles", "_PROFILES")
links = defaultdict(list)
levels = []
assert len(skills) == len(explain) == 31
for line, (r, e) in enumerate(zip(skills, explain), 1):
    assert r[:2] == e[:2] and int(r[0]) == line
    refs = [int(v) for v in r[3:10] if v != "-1"]
    assert len(refs) == int(r[2])
    for level, n in enumerate(refs, 1):
        links["spl%03d" % n].append("%s/%s" % (line,level))
    levels.append([line, r[1], "pet?" if 14 <= line <= 22 else "hero", r[2], ",".join(map(str,refs)),
                   ",".join(r[10:20]),r[20],e[2],",".join(map(str,profiles[line]["thresholds"]))])
write("skills", "id name scope_E4 c2 spl_ids flags_c10_19 skillinfo skillexplain sp_table_E5", levels)
print("skill links", len(links), "missing", sorted(set(links) - set(script)))
slots, casts = [], []
for key in sorted(k for k in script if k.startswith(("spl","wpspl")) or k == "wpsbspl"):
    raw = rows(key)
    head = raw[0].split(b"\t")
    block = [list(map(int,r.split())) for r in raw[1:13]]
    assert all(len(r)==6 for r in block)
    active = []
    for slot, rec in enumerate(zip(*block)):
        ef, sound = "ef%03d" % rec[11], "%04d.wav" % rec[10]
        if rec[0]:
            active.append(f"{slot}/{ef}/{rec[10]}")
        slots.append([key,slot,*rec,pair(ef) if rec[0] else "-",
                      int(sound in sounds) if rec[0] and rec[10] else "-"])
    casts.append([key, ",".join(links.get(key,[])) or "-", int(head[0]), ",".join(x.decode("ascii") for x in head[2:]), ",".join(active) or "-"])
write("scripts", "stem skill_level header_id header_c2_to_end active_slot_ef_sound", casts)
for external in (False, True):
    write("slots", "stem slot active trigger binding r4 pass action timer r8 r9 offset sound effect ef_an_ina wav_by_number", slots, external)
print("spl slots", Counter((r[-2], r[-1]) for r in slots if r[2]))
items = tab("item", 28)
candidates = []
for line, r in enumerate(items, 1):
    flags = []
    if r[9] == "7":
        flags.append("c9=7")
    if "宠物道具" in r[22]:
        flags.append("pet_text")
    if any(k in r[1] for k in ("宠物","合成","性别","复活","技能重置")) or "合成道具" in r[22]:
        flags.append("keyword")
    if flags:
        candidates.append([line, ",".join(flags), r[0],r[1],r[4],r[9],r[13],*r[22:25]])
write("items","line candidate id name icon c9 c13 c22 c23 c24",candidates)
for k in ["h001","h003","h004","h008","h011","h012","h014","h015","h016","h017",
          "h018","h019","h031","h032","h037","h038","h042","h044","h046","h047",
          "h049","etcMessage","gamemessage","N0016","N0017","N0028","N0267","N0256"]:
    rows(k)
write("sources", "file lines bytes sha256", ([k,*v] for k,v in sorted(sources.items())))
