"""T849 root-owned fixed configuration SELECT; no gameplay or database writes."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'gateway'))
from ordinary_purchase_family import CONFIGURATION_FIELDS
from check_inventory_save import load_credentials
from owned_console_query import run_fixed_query

SOURCE = 'docs/evidence/t846-delayed-source/delayed-consumables-source.json'
SOURCE_SHA = '25de3aeeb281be6736efc7c9989632184c6430ee59730a8082b353876dfa2c79'
raw = (ROOT/SOURCE).read_bytes()
if hashlib.sha256(raw).hexdigest() != SOURCE_SHA:
    raise ValueError('Pinned delayed candidate source changed')
CANDIDATES = json.loads(raw)['accepted']
IDS = tuple(p['item'] for p in CANDIDATES)
if len(IDS) != 56 or tuple(sorted(set(IDS))) != IDS:
    raise ValueError('Expected exactly the fixed56 candidates')
names = ','.join(map(str, IDS))
QUERY = ('SELECT '+','.join(CONFIGURATION_FIELDS)+' FROM S_Data.s_item WHERE idx IN ('+names+') ORDER BY idx LIMIT 57; '
         'SELECT item_idx,effective_type,effective_sub_type,effective_value FROM S_Data.s_ItemEffectiveData WHERE item_idx IN ('+names+') ORDER BY item_idx,effective_type,effective_sub_type,effective_value LIMIT 57;')

def compare(rows):
    if (type(rows) is not list or len(rows) != 112
            or any(type(r) is not list or len(r) not in (4,22)
                   or any(type(v) is not int for v in r) or r[0] not in IDS for r in rows)):
        raise ValueError('Expected56 complete numeric item rows and56 complete effects')
    items=[r for r in rows if len(r)==22];effects=[r for r in rows if len(r)==4]
    if len(items)!=56 or len(effects)!=56:
        raise ValueError('Configuration family cardinality changed')
    result=[]
    for p in CANDIDATES:
        item=p['item'];actual=[r for r in items if r[0]==item];effect=[r for r in effects if r[0]==item]
        wanted=[p['purchase_full22'][f] for f in CONFIGURATION_FIELDS]
        result.append(dict(item=item,matches=actual==[wanted] and effect==[[item,*p['effect']]],configuration=actual,effects=effect))
    return result

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('setup-doc','output','root-lease'):parser.add_argument('--'+name,required=True,type=Path)
    args=parser.parse_args();out=args.output.resolve();lease=args.root_lease.resolve()
    if out.parent!=ROOT/'var' or out.exists() or lease.parent!=ROOT/'var':parser.error('Fresh root var output and existing root lease required')
    def own():
        s=json.loads(lease.read_text())
        if s.get('holder')!='root' or s.get('status')!='active' or not s.get('purpose','').startswith('T849') or s.get('game_session')!='none':
            raise ValueError('Root read-only configuration lease required')
    own()
    paths=(str(Path(__file__).relative_to(ROOT)),SOURCE,'tools/owned_console_query.py','tools/check_starter_reward_save.py','tools/check_inventory_save.py','gateway/ordinary_purchase_family.py')
    hashes={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r=dict(read_only=True,actual_game_server=False,query=QUERY,source_sha256=hashes,
           source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
           observed_at_utc=datetime.now(timezone.utc).isoformat(),complete=False,console_logged_out=False,
           limits=['Current database configuration only; not loaded process memory or item use.',
                   'Use and merchant provider activation remain separate root integration steps.'])
    try:
        result=run_fixed_query(load_credentials(args.setup_doc),QUERY,allowed_queries=(QUERY,))
        r.update(rows=result.get('tabular_rows',[]),console_logged_out=result['console_logged_out'],diagnostic=result.get('diagnostic'))
        checks=compare(r['rows']);r['comparisons']=checks;r['complete']=r['console_logged_out'] is True and all(x['matches']for x in checks)
        own()
    except Exception as e:r.update(complete=False,error_type=type(e).__name__)
    r['source_hashes_stable']=hashes=={n:hashlib.sha256((ROOT/n).read_bytes()).hexdigest()for n in paths}
    r['complete']=r['complete']and r['source_hashes_stable'];out.write_text(json.dumps(r,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:r[k]for k in ('complete','console_logged_out','source_hashes_stable')}))
    return 0 if r['complete']else 1

if __name__=='__main__':raise SystemExit(main())
