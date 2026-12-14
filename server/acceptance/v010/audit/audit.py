"""Render read-only PostgreSQL or verify aggregate-only v010 evidence. No DB client."""
import argparse, hashlib, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLES = """character_assets progress positions binding_openings gp_ledger revival_ledger
item_ledger pet_ledger pet_progress_ledger adventure_ledger collection_ledger reward_grants
kill_rewards kill_settlements settlement_drops pickups trade_orders trade_sides trade_moves receipts""".split()
FORMAT = 'lrmm-v010-audit-1'
FIELDS = ('checks', 'stats', 'hashes')


def parse():
    chunks = re.split(r'^-- (check|stat) (\w+)\s*$', (ROOT/'audit.sql').read_text(), flags=re.M)
    groups = {'checks': {}, 'stats': {}}
    for k, name, expr in zip(chunks[1::3], chunks[2::3], chunks[3::3]):
        if name in groups[k+'s'] or ';' in expr:
            raise ValueError
        groups[k+'s'][name] = '(' + expr.strip() + ')'
    return chunks[0], groups


def values(rows):
    if not rows or any(type(n) is not int or n < 0 or n > 2147483647 for row in rows for n in row):
        raise ValueError
    return 'VALUES ' + ','.join('('+','.join(map(str, row))+')' for row in rows)


def config(catalog, equipment):
    data = json.loads(Path(catalog).read_bytes())['catalog']
    pets = data['companions']
    gear = json.loads(Path(equipment).read_bytes())['gear']
    if len(gear) != 310 or len(pets['pets']) != 250 or len(pets['recipes']) != 120 or data['market']['gear'] != {str(g['id']):g for g in gear} or pets['cores']['195'][1]!=100:
        raise ValueError
    defs = {int(k): (x['level'], x.get('quality',0)) for k,x in data['market']['items'].items() if x['part']}
    defs.update({x['id']:(x['level'],x['quality']) for x in gear})
    rows = []
    for k,(lv,q) in sorted(defs.items()):
        rank = 1 + sum(lv > n for n in (20,50,100,150))
        q = q or rank
        rows.append((k,(8*q*rank + lv//3), (5407,5401,5403,5400,5414)[rank-1], q+(rank-1)//2))
    return {'SPECIES':values([(int(k),v[1]) for k,v in pets['pets'].items()]),
            'QUESTS':values([(x['id'],int(x['repeat'])) for x in data['quests']]),
            'CORES':values([(int(k),v[1]) for k,v in pets['cores'].items()]),
            'RECIPES':values(pets['recipes']), 'ENHANCE':values(rows),
            'CRAFT':values([(x['id'],x['fee'],k,n) for x in gear for k,n in x['needs']])}


def fingerprint(name):
    # Keep sort keys small even for large JSONB rows. Session and auth tables excluded.
    table = name if name != 'receipts' else "(SELECT character_id, version, kind, digest, result, request_id FROM receipts WHERE kind='game')"
    return f"""(SELECT encode(sha256(convert_to(coalesce(string_agg(h,'' ORDER BY h COLLATE "C"),''),'UTF8')),'hex')
    FROM (SELECT encode(sha256(convert_to(to_jsonb(t)::text,'UTF8')),'hex') h FROM {table} t) s)"""


def render(catalog, equipment):
    head, groups = parse()
    for key,value in config(catalog, equipment).items():
        head = head.replace('@'+key+'@', value)
    groups['hashes'] = {k:fingerprint(k) for k in TABLES}
    groups['hashes']['rules'] = "'"+hashlib.sha256(head.encode() + (ROOT/'audit.sql').read_bytes() + Path(catalog).read_bytes() + Path(equipment).read_bytes()).hexdigest()+"'::text"
    fields = [f"'format','{FORMAT}'"]
    for label, expressions in groups.items():
        pieces = [f"('{k}',to_jsonb({expr}))" for k,expr in expressions.items()]
        fields.append(f"'{label}',(SELECT jsonb_object_agg(k,v) FROM (VALUES\n" + ',\n'.join(pieces) + ') t(k,v))')
    return head + '\nSELECT jsonb_build_object(' + ',\n'.join(fields) + ')::text;\nCOMMIT;\n'


def unique(pairs):
    d = dict(pairs)
    if len(d) != len(pairs):
        raise ValueError
    return d


def read(path):
    raw = Path(path).read_bytes()
    if len(raw)>65536:
        raise ValueError
    d = json.loads(raw, object_pairs_hook=unique)
    if not isinstance(d,dict) or set(d) != {'format',*FIELDS} or d['format'] != FORMAT:
        raise ValueError
    _, schema = parse()
    schema['hashes'] = [*TABLES,'rules']
    for field in FIELDS:
        if not isinstance(d[field],dict) or set(d[field]) != set(schema[field]):
            raise ValueError
        for v in d[field].values():
            if field == 'hashes':
                if not isinstance(v,str) or not re.fullmatch('[0-9a-f]{64}',v):
                    raise ValueError
            elif type(v) is not int or not 0 <= v < 10**30:
                raise ValueError
    return d


def verify(d, require, fresh=False):
    bad = [k for k,v in d['checks'].items() if v]
    for k in ('characters','operations',*require):
        if k not in d['stats']:
            raise ValueError
        if not d['stats'][k]:
            bad.append('missing.'+k)
    if fresh:
        for k in ('mix_without_history','historical_kills_without_split'):
            if d['stats'][k]:
                bad.append('unexplained.'+k)
    return bad


def main(argv):
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest='cmd',required=True)
    r = sub.add_parser('render')
    r.add_argument('catalog')
    r.add_argument('equipment')
    for cmd in ('verify','compare'):
        q = sub.add_parser(cmd)
        q.add_argument('first')
        q.add_argument('--fresh',action='store_true')
        if cmd=='compare':
            q.add_argument('second')
        q.add_argument('--require',action='append',default=[])
    args = p.parse_args(argv)
    if args.cmd=='render':
        print(render(args.catalog,args.equipment))
        return 0
    a = read(args.first)
    bad = verify(a,args.require,args.fresh)
    if args.cmd=='compare':
        b = read(args.second)
        bad += verify(b,args.require,args.fresh)
        bad += ['changed.'+k for f in FIELDS for k,v in a[f].items() if b[f][k]!=v]
    print(json.dumps({'pass':not bad,'failures':sorted(set(bad)),'stats':a['stats']},sort_keys=True))
    return int(bool(bad))


if __name__=='__main__':
    try:
        sys.exit(main(sys.argv[1:]))
    except (OSError,ValueError,KeyError,TypeError,IndexError,AttributeError):
        print('Invalid input or configuration',file=sys.stderr)
        sys.exit(2)
