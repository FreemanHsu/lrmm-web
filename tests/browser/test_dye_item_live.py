"""Opt-in one existing ordinary806 via normal UI, FC/85, recovery and relogin.
No purchase, replacement item, speculative retry or fabricated server event.
"""
import argparse,hashlib,json,subprocess,sys
from copy import deepcopy
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import differences
from test_area_stun_live import assets as skill_assets
EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','tests/browser/test_fireball_live.py','tests/browser/test_area_stun_live.py','docs/evidence/t784-dye-config-01.json')

def assets(world):
    result=skill_assets(world);result['player']['stats']=deepcopy(world['player']['stats']);return result

def choose(s):
    require(complete(s),'Fresh complete owner required')
    w=s['world'];p=w['player'];profiles=s.get('dye_item_capabilities',{}).get('profiles',[])
    require(sum(q.get('item')==806 and q.get('color')==8569 and q.get('quantity')==1 and q.get('target')==3 for q in profiles)==1,'Current fixed806 capability required')
    require(type(p.get('color'))is int and 0<=p['color']<=65535 and p['hp']>0 and p.get('status')!=1,'Current living owner color required')
    rows=[r for r in w['inventory']['pocket'].values()if r['item']==806 and r['count']==1 and all(r[k]==0 for k in ('option','option_level','duration','synergy','synergy_level'))]
    require(rows,'Existing ordinary806 absent; do not buy or substitute')
    return deepcopy(min(rows,key=lambda r:r['slot']))

def proofs(rows,epoch,item):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from gameplay import inventory_delta
        source=[];color=[]
        for row in rows:
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b[:1]==b'\x85' and inventory_delta(b)==(item['slot'],None):source.append(row)
            if b==b'\xfc\x00'+(8569).to_bytes(2,'little'):color.append(row)
        return {'source85':source,'colorFC':color}
    finally:sys.path.pop(0)

def run(x,raw):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.dyeItemUI')
    x.select_owned_character(0,'arlen1707');s=x.wait(complete);x.snapshot('fresh_entry',s);item=choose(s);x.panel('bag')
    def preview(item):
        p.locator('#bag-grid [data-slot="'+str(item['slot'])+'"]').click();p.locator('#inventory-use-dye').click()
    count=len(x.report['requests']);preview(item);x.shot('preview');p.locator('#dye-item-cancel').click()
    require(len(x.report['requests'])==count,'Cancel sent a request');x.report['cancel_zero_POST']=True
    before=x.snapshot('before_use');entry=before['epoch'];item=choose(before);preview(item);color=before['world']['player']['color']
    offset=raw.stat().st_size;counts=writes(before)
    x.click('#dye-item-confirm','/api/inventory/use-dye',dict(epoch=entry,source_slot=item['slot'],expected=item,expected_color=color),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('inventory_operation')or{}).get('request_id')==rid and (s.get('world')or{})['inventory_operation']['status']!='pending')
    x.snapshot('use_result',s);op=deepcopy(s['world']['inventory_operation']);x.report['use_receipt']=op;x.shot('result')
    require(op['kind']=='use_dye' and op['request_id']==rid and op['item']==item and op['source_slot']==item['slot'] and op['state_before']=={'color':color} and op['expected_after']=={'color':8569},'Receipt intent mismatch')
    require(s['epoch']==entry,'Original entry lost; unique84 not verified')
    require(writes(s)==counts|{'zone:send:132':counts.get('zone:send:132',0)+1},'Expected exactly one84 and no other game command')
    with raw.open('rb')as f:f.seek(offset);rows=[json.loads(line)for line in f if line.strip()]
    x.report['raw_proofs']=proofs(rows,entry,item);x.report['same_color_sample']=color==8569;x.report['unique_actual84']=True;x.save()
    if op['status']=='confirmed':
        require(op['observed']=={'source':True,'color':8569} and all(x.report['raw_proofs'].values()),'Actual dual FC/85 proof missing')
        require(s['world']['player']['color']==8569 and str(item['slot'])not in s['world']['inventory']['pocket'],'Actual color/source state mismatch')
    if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed an operation')
    x.report['recovery_differences']=differences(assets(before['world']),assets(s['world']));x.shot('recovered');x.snapshot('pre_logout');x.close()
    x.report['completed_logouts']=[deepcopy(x.report['terminal_state'])];x.save()
    x.select_owned_character(0,'arlen1707',label='relogin');s=x.wait(complete);x.snapshot('relogged',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Relog replayed an operation')
    if op['status']=='confirmed':require(s['world']['player']['color']==8569 and str(item['slot'])not in s['world']['inventory']['pocket'],'Relog color/source persistence mismatch')
    x.report['relogin_differences']=differences(assets(before['world']),assets(s['world']));x.shot('relogged');x.snapshot('final_assets');x.close()
    require(len([q for q in x.report['requests']if q['path']=='/api/inventory/use-dye'])==1,'More than one dye use')
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',required=True,type=int);a=p.parse_args()
    require(a.execute and a.gateway_pid>0,'Explicit root owned execution required');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t784-dye-actual'),'Fresh dedicated output required');out.mkdir(exist_ok=False)
    r=dict(status='running',actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,ended_offline=False,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One existing806; same-color use is not actual change-color evidence.','No pending cut, actual refusal, duplicate-ID live probe, other dyes or Windows claim.','Full asset differences require root review; SQL is separate.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists()else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright()as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,r,extra_sources=EXTRA)
        try:run(x,raw)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200]if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb')as f:f.seek(offset);data=f.read()
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k)for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_')else 1
if __name__=='__main__':raise SystemExit(main())
