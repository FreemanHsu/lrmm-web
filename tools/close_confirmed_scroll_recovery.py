"""T361 one owned logout after observed automatic T354 recovery; no game action.

Fixed predecessor receipt/hash, gateway PID and full asset comparison. Token is
memory-only. This does not replay scroll use or claim the failed browser passed.
"""
import sys,json,hashlib,subprocess,urllib.request
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tests/browser'))
import test_pet_revive_scroll_live as prior
require=prior.require
P=ROOT/'var/t354-pet-revive-scroll-live-01/report.json'
H='045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d'
OUT=ROOT/'var/t361-owned-recovery-close-01.json'

def validate(s,r):
    e=s.get('epoch');require(type(e) is int and 36<=e<=45 and s.get('retry')==e-35,'Observed auto-recovery lineage')
    require(s['phase']=='online' and s['ready'] is True and s['connected'] is True,'Complete current owner required')
    t=s['transport'];require(t['zone_connections']==1 and t['zone_port']==20167 and t['handoffs']==[]
        and t['last_close']==dict(epoch=e-1,complete=True,roles=['login','manager','zone']),'Connection lineage changed')
    a=json.loads(json.dumps(r['after_public']));b={k:json.loads(json.dumps(s['epoch'] if k=='epoch' else s['world'][k])) for k in prior.reward.FIELDS}
    require(all(b[k] is True for k in prior.reward.FIELDS[-3:]),'Incomplete current snapshots')
    require(b['player']['name']=='1707120701' and b['player']['type']==0 and b['map']=='057','Owner changed')
    require(set(a['pets'])==set(b['pets']),'Pet count changed')
    for key,old in a['pets'].items():
        new=b['pets'][key];raw=bytearray.fromhex(old['origin']['record_hex'])
        if key=='1:1':
            require(old['variant']==0 and raw[30]==1,'Original A4 required')
            raw[30]=0;raw[82:86]=raw[86:90]
        require(new['record_hex']==bytes(raw).hex(),'Saved pet bytes changed')
        require(new['variant']==(0 if key=='1:1' else 1) and new['stats_current'] is True,'Pet state differs')
    for v in (a,b):v.pop('epoch');v.pop('pets');v['player'].pop('entity_id')
    require(prior.digest(a)==prior.digest(b),'Other complete assets changed')
    receipt=dict(r['confirmation_evidence']['receipt'],prior_session=True)
    require(s['pet_revive_scroll_operation']==receipt and s['pet_revive_scroll_operations']==[],'Previous receipt changed')
    require(s['packet_counts'].get('zone:send:195',0)==0,'Current recovery sent a scroll')
    require(prior.digest(prior.base.original_receipt(s))==prior.digest(r['original_receipt_before']),'Reward changed')
    return e

def main():
    require(sys.argv[1:]==['--exclusive-root-lease','--close-observed-own-recovery'],'Explicit bounded close required')
    require(not OUT.exists() and hashlib.sha256(P.read_bytes()).hexdigest()==H,'Evidence/output changed')
    row=subprocess.check_output(['ps','-p','43715','-o','pid=,ppid=,command='],text=True).strip()
    require(row.split()[:2]==['43715','43709'] and 'gateway/standalone.py' in row,'Owned gateway changed')
    r=json.loads(P.read_text());report=dict(tool='T361',tool_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),status='running',predecessor_sha256=H,requests=[],started_utc=datetime.now(timezone.utc).isoformat(),actual_game_server=True,synthetic_events=False,consumption_repeated=False,ended_offline=False)
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self,*a,**kw):return None
    op=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect())
    def get(path):
        with op.open(prior.ORIGIN+path,timeout=5) as reply:
            require(reply.status==200 and reply.geturl()==prior.ORIGIN+path,'Response identity')
            raw=reply.read(4*1024**2+1)
        require(len(raw)<=4*1024**2,'Bounded snapshot')
        return json.loads(raw,object_pairs_hook=prior.creation.unique_pairs)
    try:
        s=get('/api/state');e=validate(s,r);report.update(owned_epoch=e,retry=s['retry'],before_state=s)
        config=get('/api/config');token=config.get('token');require(type(token) is str and token,'Token unavailable')
        require(validate(get('/api/state'),r)==e,'Connection changed before own logout')
        report['requests'].append({'method':'POST','path':'/api/logout'})
        OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
        req=urllib.request.Request(prior.ORIGIN+'/api/logout',data=b'{}',method='POST',headers={'Content-Type':'application/json','X-Bridge-Token':token})
        with op.open(req,timeout=5) as reply:require(reply.status==200,'Logout unknown')
        token=None;config.clear();final=get('/api/state')
        require(final['phase']=='offline' and final['world'] is None and final['connected'] is False and final['ready'] is False
            and final['epoch']==e+1 and final['retry']==e-35
            and final['transport']['last_close']==dict(epoch=e,complete=True,roles=['login','manager','zone']),'Own closure not confirmed')
        report.update(status='observed',ended_offline=True,final_state=final)
    except Exception as error:report.update(status='failed',error=prior.safe_error(error))
    finally:
        report['finished_utc']=datetime.now(timezone.utc).isoformat();OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report.get(k) for k in ['status','owned_epoch','ended_offline','error']}))
    return 0 if report['status']=='observed' else 1
if __name__=='__main__':raise SystemExit(main())
