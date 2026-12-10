"""T1404 completed ordinary808 offline audit. Import is inert; never imports a root/live wrapper.

CLI reads completed local artifacts only and writes a NEW file in var/t1404.
No actual807 result is embedded. Production source drift fails closed.
"""
from copy import deepcopy
from collections import Counter
from datetime import datetime
import argparse, hashlib, json, math, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'var/t1404'
SEND={'/api/move':114,'/api/npc/open':166,'/api/npc/select':166,
      '/api/shop/open':155,'/api/shop/buy':157,'/api/inventory/use-dye':132}
FIXED=['/api/login','/api/characters/select','/api/npc/open','/api/npc/select',
       '/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync','/api/logout']


def require(value,message):
    if not value:raise AssertionError(message)


def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def same(a,b):return canonical(a)==canonical(b)
def digest(data):return hashlib.sha256(data).hexdigest()


def request_prefix(state,requests,fresh,recovered_epoch):
    """Infer only already observed writes, never give fresh the final log.

    Ordinary B0 retains send counters; the completed resync resets them.
    Shop close has no wire write: its closed public catalog is the boundary.
    """
    require([q['path'] for q in requests[:2]]==FIXED[:2],'Missing root auth prefix')
    if state['epoch']==recovered_epoch:
        end=next(i for i,q in enumerate(requests) if q['path']=='/api/resync')+1
        return deepcopy(requests[:end])
    require(state['epoch'] in (fresh['epoch'],fresh['epoch']+1),'Unmapped observation epoch')
    consumed=Counter();prefix=deepcopy(requests[:2]);bought=False
    for q in requests[2:]:
        path=q['path']
        if path in SEND:
            opcode=SEND[path];key='zone:send:'+str(opcode)
            available=state['packet_counts'].get(key,0)-fresh['packet_counts'].get(key,0)
            require(type(available)is int and available>=0,'Invalid observed send count')
            if q['body']['epoch']>state['epoch'] or consumed[opcode]>=available:break
            consumed[opcode]+=1;prefix.append(deepcopy(q));bought|=path=='/api/shop/buy'
        elif path=='/api/shop/close':
            if not bought or state['shop_session']['catalog'] is not None:break
            prefix.append(deepcopy(q))
        else:break  # resync/logout have not happened in this online entry.
    return prefix


def validate_request_log(requests,fresh,recovered_epoch):
    require(all(set(q)=={'path','body','http_status'} and type(q['http_status'])is int and q['http_status']==200 for q in requests),'Complete HTTP journal')
    require([q['path'] for q in requests]==['/api/login','/api/characters/select','/api/shop/open','/api/shop/buy','/api/shop/close','/api/inventory/use-dye','/api/resync','/api/logout'],'Exact prepared requests only')
    require(same(requests[0]['body'],{'select_character':True}),'Exact login')
    b=requests[1]['body'];require(set(b)=={'epoch','selection_id','slot','name'} and type(b['slot'])is int and b['slot']==2 and b['name']=='1707120702' and b['epoch']==fresh['epoch'],'Exact own slot2')
    require(same(requests[6]['body'],dict(epoch=fresh['epoch'])) and same(requests[7]['body'],{}),'Exact recovery/logout')
    return Counter()


def replay(report,rows):
    """Audit a COMPLETED actual report; returned evidence never mutates inputs."""
    original=(digest(canonical(report).encode()),digest(canonical(rows).encode()))
    require(report.get('status')=='passed' and report.get('actual_game_server')is True
            and report.get('synthetic_events')is False and report.get('normal_close_verified')is True
            and report.get('ended_offline')is True and report.get('source_hashes_stable')is True
            and report.get('root_action_required')is False and not report.get('errors'), 'Completed actual root report required')
    require(not any(report.get(k) for k in ('failure','cleanup_error','raw_archive_error','source_audit_error')),'Original failure requires separate review; never relabel it')
    sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
    from dye807_assets import Dye807Assets,purchase_proof,dye_proof,natural,common
    def one(label):
        values=[x['state'] for x in report['steps'] if x['step']==label]
        require(len(values)==1,'Exactly one required snapshot: '+label);return values[0]
    fresh=one('dye808_fresh');final=one('root_final808');reloaded=one('dye808_reloaded');before_reload=one('dye808_before_reload')
    boundaries=report.get('dye807_boundary_states',[])
    require([b['stage'] for b in boundaries]==['fresh','resync_before','recovered'], 'Complete three original boundary records required')
    bystage={b['stage']:b for b in boundaries};recovered=bystage['recovered']['after'];epochs=[fresh['epoch'],recovered['epoch']]
    require(all(type(e)is int for e in epochs) and epochs==list(range(epochs[0],epochs[0]+2)), 'Exactly two immediate complete entries required')
    require([fresh['world']['map'],recovered['world']['map']]==['111','111'], 'Wrong prepared maps')
    requests=report['requests'];moves=validate_request_log(requests,fresh,recovered['epoch'])
    require(len(request_prefix(fresh,requests,fresh,recovered['epoch']))==2,'Fresh must not see future requests')
    proofs={};all_proofs=[]
    for name,fn,path in [('purchase',purchase_proof,'/api/shop/buy'),('dye',dye_proof,'/api/inventory/use-dye')]:
        body=next(q['body'] for q in requests if q['path']==path)
        variants=[report['dye808_'+name],report['root_'+name+'_proof']]
        for v in variants:
            require(same(v['body'],body),'Root/flow proof must bind actual unique body')
            rebuilt=fn(v['before'],v['after'],body,rows,item=808)
            require(same(v,rebuilt),'Stored proof differs from original packet replay')
        require(same(variants[0]['receipt'],variants[1]['receipt']),'Root/flow business facts differ')
        proofs[name]=min(variants,key=lambda v:v['after']['bridge_ms']);all_proofs+=variants
    # Include exact boundary before states: do not manufacture the A7 menu snapshot.
    observations=[]
    for step in report['steps']:
        s=step['state']
        if s.get('ready')is True and s.get('world') and s['epoch'] in epochs and s['bridge_ms']>=fresh['bridge_ms']:
            observations.append((step['step'],s))
    for b in boundaries:
        require(type(b['request_count'])is int and b['request_count']==len(request_prefix(b['after'],requests,fresh,recovered['epoch'])), 'Boundary count disagrees with observed request prefix')
        for side in ('before','after'):observations.append(('boundary_'+b['stage']+'_'+side,b[side]))
    for i,p in enumerate(all_proofs):
        for side in ('before','after'):observations.append(('proof_'+str(i)+'_'+side,p[side]))
    observations.sort(key=lambda v:v[1]['bridge_ms'])
    guard=Dye807Assets(fresh,rows,item=808);checks=[];seen=set()
    for label,s in observations:
        key=canonical(s)
        if key in seen:continue
        seen.add(key)
        for name in ('purchase','dye'):
            if s['bridge_ms']>=proofs[name]['after']['bridge_ms']:setattr(guard,name,deepcopy(proofs[name]))
        prefix=request_prefix(s,requests,fresh,recovered['epoch'])
        checked=guard.observe(s,rows,requests=prefix)
        checks.append(dict(label=label,epoch=s['epoch'],request_count=len(prefix),raw_count=checked['raw_count'],pet_wire_changes=checked['pet_wire_changes']))
    require(guard.previous['epoch']==final['epoch']==recovered['epoch'] and guard.purchase and guard.dye,'Incomplete final asset proof')
    for k in ('dye808_buy_cancel_zero_POST','dye808_use_cancel_zero_POST','dye808_reload_zero_POST'):
        require(report.get(k)is True,'Missing UI zero-POST evidence: '+k)
    require(same(before_reload['packet_counts'],reloaded['packet_counts'])
            and same(before_reload['world']['inventory_operation'],reloaded['world']['inventory_operation']), 'Reload replayed/changed receipt')
    spent=fresh['world']['player']['gold']-final['world']['player']['gold']
    require(type(spent)is int and spent==100 and final['world']['player']['gold']==7982624 and spent==proofs['purchase']['receipt']['total_price'], 'Actual bounded GP debit differs')
    require(final['world']['player']['color']==22176 and fresh['world']['player']['color']==23017,'Different final color required')
    # Historical metadata ownership proof, independently checked without a wrapper import.
    transition=[b for b in report.get('root_boundaries',[]) if b.get('stage')=='transition']
    recovery=[b for b in report.get('root_boundaries',[]) if b.get('stage')=='post_resync']
    require(not transition and len(recovery)==1,'No transition and exactly one recovery')
    pr=recovery[0]['proof'];origin=recovery[0]['origin_close']
    require(pr.get('accepted')is True and pr.get('epoch')==epochs[1] and pr.get('extra_used')is False,'Accepted exact recovery required')
    require(origin.get('complete')is True and pr.get('actual_closes',{}).get(str(origin['epoch']))==origin,'Recovery origin close missing')
    require(any(v.get('result')==1 and v.get('epoch')==epochs[1] for v in pr.get('manager_results',[])),'Recovery manager acceptance missing')
    terminal=report['terminal_state'];transport=terminal['transport']
    require(terminal['epoch']==final['epoch']+1 and terminal['phase']=='offline' and terminal['ready']is False
            and terminal['connected']is False and terminal['world']is None and terminal['pending']is None and terminal['latest']==[], 'Normal owned terminal state required')
    require(same(transport,dict(manager_login_result=None,zone_connections=0,zone_port=None,handoffs=[],last_close=dict(epoch=pr['epoch'],complete=True,roles=['login','manager','zone']))),'Complete normal transport close differs')
    require(datetime.fromisoformat(report['observed_start_utc'])<=datetime.fromisoformat(report['observed_end_utc']),'Observation UTC order differs')
    # Tail is interpreted, never inserted into a fabricated snapshot or old receipt.
    last=guard.previous;tail=[x for x in rows if x['received_ms']>last['bridge_ms']];tail_owner=deepcopy(last['world']['player']);tail_evidence=[]
    for row in tail:
        require(row['epoch']==last['epoch'],'Late retired-entry tail')
        b=bytes.fromhex(row['data'])
        if b[0]==0xbd:natural(tail_owner,b)
        else:require(b[0] in common.VISIBILITY,'Unclassified/economic close tail requires separate review')
        tail_evidence.append(dict(epoch=row['epoch'],opcode=b[0],received_ms=row['received_ms'],data=row['data']))
    require(original==(digest(canonical(report).encode()),digest(canonical(rows).encode())),'Audit mutated source inputs')
    return dict(status='offline_actual_evidence_verified',actual_report_status=report['status'],epochs=epochs,
                offline_epoch=terminal['epoch'],request_count=len(requests),moves=sum(moves.values()),
                raw_rows=len(rows),gold_before=fresh['world']['player']['gold'],gold_after=final['world']['player']['gold'],gp_spent=spent,
                color_before=23017,color_after=22176,source_slot=proofs['dye']['receipt']['source_slot'],
                snapshots_checked=checks,tail=tail_evidence,tail_owner_stats=tail_owner['stats'],
                source_archive_verified_here=False,lease_release_verified_here=False,sql_save_observed=False,
                active_pet_vital_debt_resolved=False,
                limitations=['Uses production pure parsers/model; no independent network capture.',
                             'Authentication/close is checked against filtered recorded metadata.',
                             'Browser zero-POST evidence is the request journal, not network capture.',
                             'Runtime/lease/source archive/Git binding is a separate final audit step.'])


def load(path,limit):
    p=Path(path);require(p.is_file() and not p.is_symlink() and p.stat().st_size<=limit,'Bounded regular local input required')
    return p.read_bytes()


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--report',required=True);parser.add_argument('--raw',required=True);parser.add_argument('--output',required=True)
    args=parser.parse_args(argv);target=Path(args.output).resolve()
    require(target.parent==OUT and not target.exists(),'New exclusive var/t1404 output required')
    raw_report=load(args.report,128*1024*1024);raw=load(args.raw,32*1024*1024)
    require(raw.endswith(b'\n'),'Complete raw line boundary required')
    report=json.loads(raw_report);require(digest(raw)==report.get('raw_sha256'),'Raw/report SHA binding differs')
    # Never silently replay an old report using changed parser/model source.
    sources=report.get('source_sha256',{});required={'tests/browser/dye807_assets.py','tests/browser/counter_learning_assets.py'}
    require(required<=set(sources),'Missing execution parser pins')
    for path,pin in sources.items():
        rel=Path(path);require(not rel.is_absolute() and '..' not in rel.parts,'Invalid source path')
        if True:
            require(digest(load(ROOT/rel,128*1024*1024))==pin,'Execution parser drift; use reviewed archived source isolation')
    result=replay(report,[json.loads(line) for line in raw.splitlines()])
    result.update(report_sha256=digest(raw_report),raw_sha256=digest(raw),audit_script_sha256=digest(Path(__file__).read_bytes()))
    target.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:result[k] for k in ('status','report_sha256','raw_sha256','request_count','moves')}))

if __name__=='__main__':main()
