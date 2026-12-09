"""Fixed selected8593 owned save check after normal logout; no DB mutations."""
import argparse,hashlib,json,subprocess
from datetime import datetime,timezone
from pathlib import Path
from check_inventory_save import load_credentials
from check_enchant_result_save import offline,require
from owned_console_query import run_fixed_query
ROOT=Path(__file__).resolve().parents[1]
FIELDS=('item','count','option','option_level','duration','synergy','synergy_level')
DB_FIELDS=('item_idx','count','opt','opt_level','duration','synergy','synergy_level')
TARGET='i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.socket_type=0 AND i.socket_num=1'
QUERY=('SELECT h.id_idx,h.hero_order,h.hero_type,h.gold,'
 '(SELECT COUNT(*) FROM gamedata.u_hero x WHERE x.id_idx=1 AND x.hero_order=2),'
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE '+TARGET+'),'+
 ','.join('COALESCE((SELECT i.`'+f+'` FROM gamedata.u_item i WHERE '+TARGET+' LIMIT 1),-1)'for f in DB_FIELDS)+','
 '(SELECT COUNT(*) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593),'
 '(SELECT COALESCE(SUM(i.`count`),0) FROM gamedata.u_item i WHERE i.id_idx=h.id_idx AND i.hero_order=h.hero_order AND i.item_idx=8593)'
 " FROM gamedata.u_hero h WHERE h.id_idx=1 AND h.hero_order=2 AND h.hero_type=0 AND BINARY h.name=BINARY '1707120702' LIMIT 2;")

def expected(r):
    require(r['status']=='observed_confirmed_requires_root_asset_review' and r['actual_game_server'] is True
        and r['synthetic_events'] is False and r['ended_offline'] is True and r['normal_close_verified'] is True
        and r['source_hashes_stable'] is True and r['errors']==[], 'Genuine completed finite return source required')
    labels=[x['step']for x in r['steps']];require(len(labels)==len(set(labels)),'Unique steps required')
    states={x['step']:x['state']for x in r['steps']};op=r['use_receipt'];before=states['before_use'];item=op['item']
    require(op['kind']=='use_return_scroll' and op['status']=='confirmed' and not op.get('prior_session')
        and op['character']=='1707120702' and op['epoch']==before['epoch']
        and op['source_slot']==1 and item==before['world']['inventory']['pocket']['1']
        and item['slot']==1 and item['item']==8593 and type(item['count'])is int and 1<=item['count']<=999
        and all(type(item[k])is int and item[k]==0 for k in FIELDS[2:]),'Exact confirmed ordinary source required')
    after=None if item['count']==1 else dict(item,count=item['count']-1)
    require(op['expected_after']=={'source':after} and op['observed']['transition'] is True
        and op['observed']['entry_inventory'] is True and op['to']['epoch']>op['epoch'], 'Consumption and normal entry required')
    require(len([q for q in r['requests']if q['path']=='/api/inventory/use-return-scroll'])==1,'One actual use only')
    gold=before['world']['player']['gold']
    require(type(gold)is int and 0<=gold<=4200000000,'Owned GP required')
    for label in ('use_result','recovered','relogged','final_assets'):
        s=states[label];w=s['world'];p=w['player'];inv=w['inventory']
        require(s['ready']is True and s['phase']=='online' and p['name']=='1707120702' and type(p['type'])is int and p['type']==0
            and p['gold']==gold and inv['pocket'].get('1')==after,'Final selected full record/GP mismatch')
        scrolls=[i for container in inv.values()for i in container.values()if i['item']==8593]
        require(scrolls==([]if after is None else [after]),'Unique selected scroll required')
    terminal=r['terminal_state'];require(terminal['phase']=='offline' and terminal['world']is None
        and terminal['connected']is False and terminal['transport']['zone_connections']==0
        and terminal['transport']['last_close']['complete']is True,'Normal offline required')
    if after is None:return [1,2,0,gold,1,0]+[-1]*7+[0,0]
    return [1,2,0,gold,1,1]+[after[k]for k in FIELDS]+[1,after['count']]


def matching(rows,want):
    return type(rows)is list and len(rows)==1 and type(rows[0])is list and all(type(v)is int for v in rows[0]) and rows[0]==want

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--report',required=True,type=Path);p.add_argument('--setup-doc',required=True,type=Path);p.add_argument('--output',required=True,type=Path);a=p.parse_args()
    out=a.output.resolve();require(out.is_relative_to(ROOT/'var') and not out.exists(),'Fresh var output required')
    source=a.report.resolve();data=source.read_bytes();r=json.loads(data);want=expected(r)
    raw=source.with_name('packets.ndjson').read_bytes();require(hashlib.sha256(raw).hexdigest()==r['raw_sha256'],'Raw source drift')
    terminal=r['terminal_state']['epoch'];offline(terminal)
    paths=('tools/check_return_scroll_save.py','tools/check_enchant_result_save.py','tools/owned_console_query.py','tools/check_inventory_save.py','tools/check_starter_reward_save.py')
    hashes={k:hashlib.sha256((ROOT/k).read_bytes()).hexdigest()for k in paths}
    result=dict(read_only=True,actual_game_server=False,query=QUERY,expected=want,complete=False,
        console_logged_out=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        source_sha256=hashes,report_sha256=hashlib.sha256(data).hexdigest(),raw_sha256=r['raw_sha256'],
        observed_at_utc=datetime.now(timezone.utc).isoformat(),limits=['Only owned slot1/full8593 count and GP; not full database save or a new use.','No reconnect snapshot can acknowledge an unresolved operation.'])
    try:
        observed=run_fixed_query(load_credentials(a.setup_doc),QUERY,allowed_queries=(QUERY,))
        result.update(rows=observed.get('tabular_rows',[]),console_logged_out=observed['console_logged_out'])
        offline(terminal);result['complete']=result['console_logged_out']is True and matching(result['rows'],want)
    except Exception as e:result['error_type']=type(e).__name__
    result['source_hashes_stable']=hashes=={k:hashlib.sha256((ROOT/k).read_bytes()).hexdigest()for k in paths}
    result['report_stable']=source.read_bytes()==data and source.with_name('packets.ndjson').read_bytes()==raw
    result['complete']=result['complete'] and result['source_hashes_stable'] and result['report_stable']
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k]for k in ('complete','console_logged_out','source_hashes_stable','report_stable')}));return 0 if result['complete']else 1
if __name__=='__main__':raise SystemExit(main())
