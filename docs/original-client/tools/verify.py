"""Offline audit checks. Does not contact a server or open a client."""
import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path
import re
import subprocess
import sys
import tempfile

base = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--lab', type=Path, help='local lrmm root for evidence and resource checks')
parser.add_argument('--rebuild', action='store_true', help='compare resource exports in a temporary directory')
parser.add_argument('--find', help='search the feature catalog')
args = parser.parse_args()
repo = base.parents[1]
errors = []
revision = '4de48598847141171bafcf382d46399ce4b58abd'


def snapshot(name):
    # Historical line numbers and resource lists belong to this revision only.
    try:
        return subprocess.check_output(
            ['git', 'cat-file', 'blob', f'{revision}:{name}'], cwd=repo)
    except (FileNotFoundError, subprocess.CalledProcessError):
        sys.exit(f'Full audit requires local Git history for {revision}:{name}')



def require(ok, why):
    if not ok:
        errors.append(str(why))


def rows(path):
    with path.open(encoding='utf-8', newline='') as f:
        reader = csv.DictReader(f, delimiter='\t')
        for line, row in enumerate(reader, 2):
            require(None not in row and None not in row.values(), (path, line))
            yield row


def compare(path, digest):
    require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest, path)


tables = {p.stem: list(rows(p)) for p in sorted(base.rglob('*.tsv'))}
records = [row for p in sorted((base/'systems').glob('*.tsv')) for row in tables[p.stem]]
ids = {r['id'] for r in records}
for field in ['id', 'name']:
    for k, count in Counter(r[field] for r in records).items():
        require(count == 1, ('duplicate', field, k))
for r in records:
    require(list(r) == 'id name entry behavior exceptions source web gap priority check'.split(), r['id'])
    require(all(str(v).strip() for v in r.values()), r['id'])
    require(re.fullmatch('[BILKVW][0-9]{2,3}', r['id']), r['id'])
    require(re.fullmatch('P[0-3]', r['priority']), r['id'])
    require(re.search(r'E[1-5]|\bU\b', r['source']), r['id'])
    if args.find and args.find.casefold() in '\t'.join(r.values()).casefold():
        print('\t'.join(r.values()))

print(len(ids), 'features', Counter(k[0] for k in ids), Counter(r['priority'] for r in records))
print('Sources, nonexclusive', Counter(g for r in records for g in set(re.findall(r'E[1-5](?!\d)', r['source']))))
for path in base.rglob('*'):
    if not path.is_file() or '__pycache__' in path.parts:
        continue
    require(path.stat().st_size < 1000000 and path.suffix in {'.py','.md','.tsv','.swift'}, path)
    content = path.read_text()
    require(not re.search(r'(?i)(password|passwd|access_token|api_key|secret|authorization)\s*["\x27]?\s*[:=]\s*\S+|-----BEGIN [A-Z ]+ PRIVATE KEY-----', content), ('sensitive', path))
    if path.suffix == '.md':
        for link in re.findall(r'\]\(([^)#\s]+)', content):
            if '://' not in link:
                require((path.parent/link).exists(), (path.name, link))
        for filename, fragment in re.findall(r'\]\(([^)#\s]*)#([^)\s]+)\)', content):
            dest = path.parent / filename if filename else path
            if dest.suffix == '.md' and dest.is_file():
                text = dest.read_text()
                # Evidence reports also link to source lines. Accept only a
                # section start, so inserted paragraphs cannot silently retarget it.
                if re.fullmatch(r'L[1-9][0-9]*', fragment):
                    lines = text.splitlines()
                    index = int(fragment[1:]) - 1
                    require(index < len(lines) and re.match(r'^#{1,6} +\S', lines[index]),
                            (path.name, filename, fragment))
                    continue
                headings = re.findall(r'^#{1,6} +(.+)$', text, re.M)
                require(fragment in {h.strip().lower().replace(' ', '-') for h in headings},
                        (path.name, filename, fragment))

for label, grade in [('history', 'E2'), ('live', 'E1')]:
    evidence = tables.get(label, [])
    require(len(evidence) == len({row['id'] for row in evidence}), label)
    for row in evidence:
        require(row['grade'] == grade and row['scope'].strip(), row['id'])
        require(row['features'] and set(row['features'].split()) <= ids, (row['id'], row['features']))
        if args.lab:
            path = (args.lab / row['path']).resolve()
            require(path.is_relative_to(args.lab.resolve()), path)
            compare(path, row['sha256'])
    print(label, len(evidence))
live_ids = {k for r in tables.get('live', []) for k in r['features'].split()}
print('live-linked', len(live_ids))
for row in tables.get('live', []):
    key = row['id']
    require(re.fullmatch(r'[RCA][0-9]{2,}', key), key)
    require(Path(row['path']).stem == key, (key, row['path']))
    require(len(set(row['features'].split())) == len(row['features'].split()), key)
    require(re.fullmatch('[a-f0-9]{64}', row['sha256']), key)
    if key.startswith('C'):
        require(0 < float(row['duration_s']), key)
    require(row['path'].startswith('original-client-research/'), key)
for row in records:
    if re.search(r'E1(?!\d)', row['source']):
        require(row['id'] in live_ids, ('missing E1', row['id']))
        references = re.findall(r'(?<![A-Za-z0-9])[RAC]\d{2,}', row['source'].split('；')[0])
        links = {r['id'] for r in tables['live'] if row['id'] in r['features'].split()}
        require(set(references) == links, ('E1 reference mismatch', row['id'], references))
    elif row['id'] in live_ids:
        require(False, ('missing live mention', row['id']))

for title, total in {'history':21, 'interface-panels':228,'interface-controls':1128,
                     'world-maps':231,'world-quests':228,'world-npcs':1596,
                     'actors-skills':31,'items':4624,'audio':230}.items():
    require(len(tables[title]) == total, title)
for row in tables['motion']:
    require(int(row['steps']) == len(row['frames'].split(',')), row['ina'])
if 'panel-map' in tables:
    def panel_key(r):
        return r['ace'], r['panel'], r['index'], r['id'], r['children']
    require(Counter(map(panel_key,tables['panel-map'])) == Counter(map(panel_key,tables['interface-panels'])), 'panels')
    for row in tables['panel-map']:
        require(set(row['functions'].split(',')) <= ids, row['family'])
if 'crosswalk' in tables:
    matrix = (repo/'docs/FEATURES.md').read_text()
    web = re.findall(r'^\|([A-I]\d+[a-zA-Z0-9-]*) ', matrix, re.M)
    current = matrix.splitlines()
    baseline = snapshot('docs/FEATURES.md').decode().splitlines() if args.lab else None
    mapped = []
    linked = set()
    for r in tables['crosswalk']:
        key, features = list(r.values())[:2]
        mapped.append(key)
        if features != '-':
            linked.update(features.split(','))
        require(set(r['dimensions'].split(',')) <= {str(n) for n in range(1,13)}, key)
        heading = '|'+key+' '+r['feature']+'|'
        require(any(line.startswith(heading) for line in current), ('current', key))
        if baseline is not None:
            number = int(r['main_source'].split(':L')[1])
            require(0 < number <= len(baseline) and baseline[number-1].startswith(heading),
                    ('baseline', key, number))
        require(features == '-' or set(features.split(',')) <= ids, (key, features))
    require(Counter(mapped) == Counter(web), ('web', set(mapped)^set(web)))
    require(linked == ids, ('unmapped', ids-linked))
    print('matrix', len(web), 'linked', len(linked))
    pairs = [(r['web'], k) for r in tables['crosswalk'] if r['research'] != '-'
             for k in r['research'].split(',')]
    require(len(pairs) == len(set(pairs)), 'duplicate mapping')
    print('pairs', len(set(pairs)), 'unmapped WEB', len(web)-len({w for w,k in pairs}))

if args.lab:
    client = args.lab / 'client-test/猎人mm客户端'
    data = client / 'data'
    for row in tables['audio']:
        compare(data / row['data_path'], row['sha256'])
    for row in tables['actors-sources']:
        compare(data / 'script' / row['file'], row['sha256'])
    for row in tables['world-inputs']:
        prefix, name = row['path'].split('/', 1)
        if prefix == 'main':
            require(hashlib.sha256(snapshot(name)).hexdigest() == row['sha256'], name)
        else:
            require(prefix == 'client', prefix)
            compare(client / name, row['sha256'])
elif args.rebuild:
    parser.error('--rebuild requires --lab')

if args.rebuild:
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        resources = out/'resources'
        manifests = out/'manifests'
        manifests.mkdir()
        frozen = out/'baseline'
        for name in (
            'gateway/cipher-table.json', 'gateway/protocol.py',
            'gateway/pet_synthesis_recipes.py', 'gateway/skill_allocation_profiles.py',
            'tools/ina.py', 'tools/effect.py', 'tools/build_world.py', 'tools/build_npc_assets.py',
            'docs/evidence/t924-map-frontier/source.json', 'docs/evidence/t942-map014-source.json',
        ):
            target = frozen/name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(snapshot(name))
        for name, params in [
            ('baseline', [args.lab, frozen, out]),
            ('world_index', ['--client', client, '--base', frozen, '--out', resources]),
            ('actors_index', [data, frozen, resources, manifests]),
            ('interface_index', [data, frozen/'gateway/cipher-table.json', resources, manifests])
        ]:
            subprocess.run([sys.executable, '-B', base/'tools'/(name+'.py'), *params], check=True)
        exports = list(out.rglob('*.tsv'))
        for path in exports:
            target = args.lab/'original-client-research' if path.parent == manifests else base
            require((target/path.relative_to(out)).read_bytes() == path.read_bytes(), ('drift', path.name))
        print('rebuilt', len(exports))
if errors:
    sys.exit(f'{len(errors)} issues: {errors[:20]}')
print('OK')
