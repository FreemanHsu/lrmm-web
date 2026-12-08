"""Root opt-in: one3704 to injured own active pet, or --delayed existing4376.
Delayed mode: slot2 pocket0 summon, MP20/231ms once, recall, resync/relogin.

Normal UI preview/cancel/confirm, actual85+BD, completed recovery, normal logout
and fresh roster login. No movement, attacks, purchases or ambiguous-use retry.
"""
import argparse,hashlib,json,subprocess,sys
from copy import deepcopy
from live_owned_session import ROOT,ORIGIN,OwnedSession,require,stable_assets,source_hashes
from test_pet_heal_live import complete,writes
from test_fireball_live import differences
EXTRA=(__file__,'tests/browser/test_pet_heal_live.py','tests/browser/test_fireball_live.py','tests/unit/test_delayed_pet_live_driver.py')

def choose(s):
    require(complete(s),'Complete current world required')
    w=s['world'];profiles=w.get('pet_consumable_capabilities',{}).get('profiles',[])
    p=[p for p in profiles if p.get('item')==3704 and p.get('target')=='own_active_pet']
    require(len(p)==1 and p[0]['amount']==65535 and p[0]['stat_index']==10,'Current ordinary pet-HP capability required')
    items=[r for r in w['inventory']['pocket'].values() if r['item']==3704 and r['count']>0
           and all(r[k]==0 for k in ('option','option_level','duration','synergy','synergy_level'))]
    require(items,'No ordinary current3704; no purchase or substitute')
    pets=[r for r in w['pets'].values() if r['storage']==0 and r['variant']==0 and r.get('status',0)==0
          and r['stats_current'] and 0<r['hp']<r['max_hp'] and r['hp']==r['stats'][10] and r['max_hp']==r['stats'][12]]
    require(pets,'No current injured status0 own active pet; no consumption')
    item=min(items,key=lambda r:r['slot']);pet=min(pets,key=lambda r:r['slot'])
    return deepcopy(item),{k:pet[k] for k in ('slot','generation','resource')},dict(status=0,hp=pet['stats'][10],mp=pet['stats'][11],max_hp=pet['stats'][12],max_mp=pet['stats'][13])

def proofs(rows,epoch,item,target,maximum):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from gameplay import inventory_delta
        consumed=[];restored=[];expected=dict(item,count=item['count']-1) if item['count']>1 else None
        for row in rows:
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b[0]==0x85:
                slot,value=inventory_delta(b)
                if slot==item['slot'] and value==expected:consumed.append(row)
            if b==bytes([0xbd,target['slot'],10])+maximum.to_bytes(2,'little'):restored.append(row)
        return dict(source85=consumed,pet_hp_BD=restored)
    finally:sys.path.pop(0)

def run(x,raw,*,normal_logout_first=False):
    p=x.page;p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.petStatItemUI')
    x.select_owned_character(0,'arlen1707');s=x.wait(complete);x.snapshot('fresh_entry',s)
    item,target,pet=choose(s);x.panel('bag')
    def preview(item,target):
        p.locator('#pet-stat-item-source').select_option(str(item['slot']))
        p.locator('#pet-stat-item-target').select_option(str(target['slot']))
        p.locator('#pet-stat-item-select').click()
    before_requests=len(x.report['requests']);preview(item,target);x.shot('preview');p.locator('#pet-stat-item-cancel').click()
    require(len(x.report['requests'])==before_requests,'Cancel sent a request');x.report['cancel_zero_POST']=True
    before=x.snapshot('before_use');entry=before['epoch'];item,target,pet=choose(before);preview(item,target)
    offset=raw.stat().st_size;counts=writes(before)
    x.click('#pet-stat-item-confirm','/api/inventory/use-pet-stat',dict(epoch=entry,source_slot=item['slot'],expected=item,target=target,expected_pet=pet),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:((s.get('world')or{}).get('inventory_operation')or{}).get('request_id')==rid and (s.get('world')or{})['inventory_operation']['status']!='pending')
    x.snapshot('use_result',s);op=deepcopy(s['world']['inventory_operation']);x.report['use_receipt']=op;x.shot('server-result')
    with raw.open('rb')as f:f.seek(offset);rows=[json.loads(line)for line in f if line.strip()]
    x.report['raw_proofs']=proofs(rows,entry,item,target,pet['max_hp'])
    require(op['kind']=='use_pet_stat' and op['target']==target and op['item']==item,'Unrelated receipt')
    if op['status']=='confirmed':
        require(op['observed']['source'] and op['observed']['stat'] and op['observed']['value']==pet['max_hp'],'Dual proof absent')
        require(all(x.report['raw_proofs'].values()),'Actual85/BD missing')
        require(writes(s)==(counts|{'zone:send:132':counts.get('zone:send:132',0)+1}),'Unexpected game command')
    x.save()
    if not normal_logout_first:
        if s['epoch']==entry and s['ready']:x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
        s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
        require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed a command')
        x.report['recovery_differences']=differences(stable_assets(before['world']),stable_assets(s['world']))
        x.shot('recovered')
    else:
        require(s['epoch']==entry and s['ready'] and op['status']=='confirmed','Direct normal exit needs current confirmed result; no uncertain retry')
        require(not any(q['path']=='/api/resync' for q in x.report['requests']),'Unexpected recovery before normal exit')
    x.snapshot('pre_logout');x.close()
    x.report['completed_logouts']=[deepcopy(x.report['terminal_state'])];x.save()
    x.select_owned_character(0,'arlen1707',label='relogin');s=x.wait(complete);x.snapshot('relogged',s)
    require(writes(s)=={'zone:send:100':1,'zone:send:105':1},'Relog replayed a command')
    if op['status']=='confirmed':
        expected=dict(item,count=item['count']-1) if item['count']>1 else None
        require(s['world']['inventory']['pocket'].get(str(item['slot']))==expected,'Persisted source consumption differs')
    x.report['relogged_pet_observation']=deepcopy(s['world']['pets'].get('0:'+str(target['slot'])))
    x.report['relogin_differences']=differences(stable_assets(before['world']),stable_assets(s['world']));x.shot('relogged');x.snapshot('final_assets');x.close()
    require(len([q for q in x.report['requests']if q['path']=='/api/inventory/use-pet-stat'])==1,'More than one use')
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser error or source drift')
    x.report.update(status='observed_'+op['status']+'_requires_asset_review',source_hashes_stable=True);x.save()

DELAYED_PROFILE='ordinary-own-active-pet-stat-delayed-v1'
DELAYED_ITEM=dict(slot=19,item=4376,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
DELAYED_PATHS=['/api/login','/api/characters/select','/api/pets/summon','/api/inventory/use-pet-stat',
               '/api/pets/recall','/api/resync','/api/logout','/api/login','/api/characters/select','/api/logout']


def delayed_choose(s, *, active=False):
    require(complete(s),'Complete fresh world required')
    w=s['world'];owner=w['player']
    require(w['map']=='057' and owner['name']=='1707120702' and owner.get('status',0)==0
            and 0<owner['stats'][10]<=owner['stats'][12], 'Fresh owned stationary map057 required')
    require(w['inventory']['pocket'].get('19')==DELAYED_ITEM
            and sum(r['count'] for r in w['inventory']['pocket'].values() if r['item']==4376)==1,
            'Exactly existing ordinary4376 slot19 x1 required; no purchase/substitute')
    expected=dict(profile_id=DELAYED_PROFILE,item=4376,target='own_active_pet',quantity=1,
                  stat='mp',stat_index=11,maximum_stat='max_mp',amount=20,client_delay_ms=231)
    profiles=[p for p in w.get('pet_consumable_capabilities',{}).get('profiles',[]) if p.get('item')==4376]
    require(len(profiles)==1 and all(type(profiles[0].get(k)) is type(v) and profiles[0][k]==v for k,v in expected.items()),
            'Exact delayed pet4376 capability required')
    key='0:0' if active else '1:0';pet=w['pets'].get(key)
    require(pet and pet['storage']==(0 if active else 1) and pet['slot']==0 and pet['resource']==269
            and pet['level']==16 and pet['variant']==0 and pet.get('status',0)==0 and pet['stats_current']
            and type(pet['generation']) is int and pet['generation']>0
            and 0<pet['hp']==pet['stats'][10]<=pet['max_hp']==pet['stats'][12]
            and 0<=pet['stats'][11]<pet['stats'][13], 'Fresh alive pocket0/resource269 lv16 with MP room required')
    require({k for k,p in w['pets'].items() if p['storage']==0}==({'0:0'} if active else set())
            and (not active or '1:0' not in w['pets']), 'Unexpected active roster or occupied recall destination')
    motions=s['latest'];require({r['slot'] for r in motions}==({0,1} if active else {0}), 'Unexpected owned actor')
    require(all(r.get('position_valid') is True and r['cell']==r['target'] for r in motions)
            and not s.get('pending') and not w.get('combat',{}).get('target'), 'Stationary idle owner/pet required')
    if active:require(next(r for r in motions if r['slot']==1)['generation']==pet['generation'], 'Pet motion generation differs')
    return deepcopy(DELAYED_ITEM),deepcopy(pet)


def delayed_budget(s, *, summoned=0, used=0, recalled=0):
    expected={'zone:send:100':1,'zone:send:105':1}
    for opcode,count in ((141,summoned),(132,used),(140,recalled)):
        require(type(count) is int and count in (0,1),'Single-action budget required')
        if count:expected['zone:send:'+str(opcode)]=count
    require(writes(s)==expected,'Unexpected command: no move/combat/NPC/purchase/other use')


def delayed_rows(raw, offset, epoch):
    require(0<=offset<=raw.stat().st_size,'Raw capture truncated')
    with raw.open('rb') as f:
        f.seek(offset);rows=[json.loads(line) for line in f if line.strip()]
    # Authentication packet98 never enters public proof/report bodies.
    return [r for r in rows if r['epoch']==epoch and r['data'] and bytes.fromhex(r['data'])[0]!=0x98]


def delayed_use_proof(rows, epoch, item, target, value):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from gameplay import inventory_delta
        source=[];stat=[]
        require(item==DELAYED_ITEM and target['slot']==0 and type(value) is int and 0<=value<=65535,'Fixed reviewed use required')
        for row in rows:
            if row['epoch']!=epoch:continue
            b=bytes.fromhex(row['data'])
            if b and b[0]==0x85 and inventory_delta(b)==(19,None):source.append(row)
            if b==bytes((0xbd,0,11))+value.to_bytes(2,'little'):stat.append(row)
        require(source and stat,'Actual source85 clear plus exact own-pet MP BD required')
        return dict(source85=source,pet_mp_BD=stat)
    finally:sys.path.pop(0)


def delayed_summon_proof(rows, epoch):
    sys.path.insert(0,str(ROOT/'gateway'))
    try:
        from pet_control import parse_pet_control
        conversion=None
        for row in rows:
            b=bytes.fromhex(row['data'])
            if row['epoch']!=epoch or not b or b[0] not in (0x8f,0xbc):continue
            e=parse_pet_control(b)
            if e['opcode']==0x8f and e['pocket_slot']==0 and e['active_slot']==0:conversion=row
            if conversion and e['opcode']==0xbc and e['active_slot']==0:
                return dict(conversion8F=conversion,fullBC=row)
        raise AssertionError('Ordered actual pocket0/active0 8F then BC required')
    finally:sys.path.pop(0)


def delayed_assets(world):
    result=stable_assets(world)
    result['player']['stats']=deepcopy(world['player']['stats'])  # include owner MP too
    result['synthesis_techniques']=deepcopy(world['synthesis_techniques'])
    result['section44']=deepcopy(world['initial_sections']['0x44'])
    return result


def delayed_asset_check(x, reference, s, label, *, used=False, active=False):
    require(complete(s) and s['world'].get('synthesis_techniques_complete') is True,'Full assets/44 required')
    actual=delayed_assets(s['world']);expected=deepcopy(reference)
    if used:expected['inventory']['pocket'].pop('19')
    if active:
        pet=expected['pets'].pop('1:0');pet.update(storage=0,slot=0);expected['pets']['0:0']=pet
    key='0:0' if active else '1:0'
    require(key in actual['pets'],'Target pet missing')
    view=s['world']['pets'][key]
    require(view['hp']==view['stats'][10] and view['max_hp']==view['stats'][12], 'Target HP aliases disagree')
    before=expected['pets'][key]['stats'][10:12];after=actual['pets'][key]['stats'][10:12]
    x.report.setdefault('asset_differences',{})[label]=differences(reference,actual)
    history=x.report.setdefault('pet_vitals',{})
    previous=next(reversed(history.values()))['current'] if history else before
    if any(a<b for a,b in zip(after,previous)):
        x.report.setdefault('partial_reasons',[]).append(label+': target HP/MP decreased; natural recovery cannot explain this; requires review')
    history[label]=dict(before_fresh=before,current=after,
        note='HP/MP separately observed; changes do not prove natural regeneration or durable saving')
    x.save()  # retain every difference even if the strict check fails
    for index in (10,11):
        require(type(actual['pets'][key]['stats'][index]) is int and
                0<=actual['pets'][key]['stats'][index]<=actual['pets'][key]['stats'][index+2],'Invalid target vitals')
        expected['pets'][key]['stats'][index]=actual['pets'][key]['stats'][index]
    require(actual==expected,'Non-target asset/GP/44 differs; stop')


def delay_positive(state, epoch):
    value=(state or {}).get('remaining_ms',{}).get('4376')
    return ((state or {}).get('profile_id')=='same-item-client-delay-v1' and state.get('epoch')==epoch
            and type(value) is int and 0<value<=232)


def run_delayed(x, raw):
    p=x.page;require(raw.exists(),'Existing reviewed raw capture required')
    p.goto(ORIGIN+'/',wait_until='domcontentloaded');p.wait_for_function('!!window.petStatItemUI && !!window.petUI')
    x.select_owned_character(2,'1707120702');s=x.wait(complete);x.snapshot('fresh_entry',s)
    item,pocket=delayed_choose(s);delayed_budget(s);entry=s['epoch'];reference=delayed_assets(s['world'])
    x.report.update(mode='delayed',fresh_baseline=True,historical_baseline_used=False,baseline_assets=reference,
                    limits=['One existing4376; no purchase/move/combat/NPC/other medicine or ambiguous retry.',
                            'HP/MP changes and T747 save rollback separately reviewed; no full-save claim.'])
    delayed_asset_check(x,reference,s,'fresh');x.panel('pets')
    p.locator('#pet-summon-source').select_option('0');p.locator('#pet-summon-target').select_option('0')
    x.shot('summon-preview');s=x.snapshot('before_summon');_,pocket=delayed_choose(s)
    require(s['epoch']==entry,'Entry changed before summon');offset=raw.stat().st_size
    x.click('#pet-summon-confirm','/api/pets/summon',dict(epoch=entry,pocket_slot=0,active_slot=0,expected_source=pocket,expected_target=None),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    def terminal(s,field,rid):
        op=(s.get('world') or {}).get(field) or {}
        return s['epoch']!=entry or op.get('request_id')==rid and op.get('status')!='pending'
    s=x.wait(lambda s:terminal(s,'pet_operation',rid),timeout=12);x.snapshot('summon_result',s)
    op=(s.get('world') or {}).get('pet_operation') or {}
    require(s['epoch']==entry and op.get('request_id')==rid and op.get('status')=='confirmed'
            and op.get('kind')=='pet_summon' and op.get('source_generation')==pocket['generation']
            and op.get('active_slot')==op.get('pocket_slot')==0,'Summon unknown; stop without retry')
    x.report['summon_raw_proof']=delayed_summon_proof(delayed_rows(raw,offset,entry),entry)
    delayed_budget(s,summoned=1);delayed_asset_check(x,reference,s,'summoned',active=True)
    x.panel('bag')
    def preview():
        p.locator('#pet-stat-item-source').select_option('19');p.locator('#pet-stat-item-target').select_option('0')
        p.locator('#pet-stat-item-select').click()
    count=len(x.report['requests']);preview();x.shot('use-preview');p.locator('#pet-stat-item-cancel').click()
    require(len(x.report['requests'])==count,'Cancel sent POST');x.report['cancel_zero_POST']=True
    preview();p.wait_for_function('!document.getElementById("pet-stat-item-confirm").disabled',timeout=5000)
    before=x.snapshot('before_use');item,pet=delayed_choose(before,active=True)
    require(before['epoch']==entry,'Entry changed before use');delayed_budget(before,summoned=1)
    delayed_asset_check(x,reference,before,'before_use',active=True)
    target={k:pet[k] for k in ('slot','generation','resource')}
    expected_pet=dict(status=0,hp=pet['stats'][10],mp=pet['stats'][11],max_hp=pet['stats'][12],max_mp=pet['stats'][13])
    p.evaluate('''() => { const original=gameplay.event; window.t857DelayObserved=[];
      gameplay.event=function(event,...args) { if(event.type==='consumable_delay_state' && t857DelayObserved.length<20)
        t857DelayObserved.push(structuredClone(event)); return original.call(this,event,...args); };
      window.t857RestoreDelayObserver=()=>{gameplay.event=original;}; }''')
    offset=raw.stat().st_size
    x.click('#pet-stat-item-confirm','/api/inventory/use-pet-stat',dict(epoch=entry,source_slot=19,expected=item,target=target,expected_pet=expected_pet),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id']
    s=x.wait(lambda s:terminal(s,'inventory_operation',rid),timeout=12);x.snapshot('use_result',s)
    op=(s.get('world') or {}).get('inventory_operation') or {};x.report['use_receipt']=deepcopy(op)
    require(s['epoch']==entry and op.get('status')=='confirmed' and op.get('request_id')==rid
            and op.get('kind')=='use_pet_stat' and op.get('target')==target and op.get('item')==item
            and op.get('profile_id')==DELAYED_PROFILE and op.get('stat_index')==11 and op.get('stat')=='mp'
            and op.get('source_slot')==19 and op.get('pet_before')==expected_pet and not op.get('prior_session')
            and op.get('observed',{}).get('source') is True and op['observed'].get('stat') is True,
            'Economic result unknown/mismatched; stop immediately without recall or use retry')
    value=op['observed']['value'];floor=min(pet['stats'][13],pet['stats'][11]+20)
    require(type(value) is int and floor<=value<=pet['stats'][13],'Confirmed MP outside bounded effect/natural-recovery range')
    x.report['raw_proofs']=delayed_use_proof(delayed_rows(raw,offset,entry),entry,item,target,value)
    x.report['effect_observation']=dict(before_mp=pet['stats'][11],confirmed_mp=value,minimum_expected=floor,
        note='Actual85+MP BD; natural regeneration may overlap, not an isolated +20 measurement')
    events=p.evaluate('() => {t857RestoreDelayObserver();return t857DelayObserved;}')
    x.report['delay_events']=events;x.report['delay_snapshot']=deepcopy(s['world'].get('consumable_delay_state'))
    x.report['delay_positive_verified']=delay_positive(x.report['delay_snapshot'],entry) or any(
        e.get('epoch')==entry and delay_positive(e.get('state'),entry) for e in events)
    x.report.setdefault('partial_reasons',[])
    if not x.report['delay_positive_verified']:
        x.report['partial_reasons'].append('Positive same-ID delay missed; never repeat use for sampling')
    delayed_budget(s,summoned=1,used=1);delayed_asset_check(x,reference,s,'used',used=True,active=True);x.shot('use-confirmed')
    x.panel('pets');p.locator('#pet-recall-source').select_option('0')
    s=x.snapshot('before_recall');delayed_asset_check(x,reference,s,'before_recall',used=True,active=True)
    pet=deepcopy(s['world']['pets']['0:0']);require(s['epoch']==entry and pet['generation']==target['generation'],'Recall identity changed')
    offset=raw.stat().st_size
    x.click('#pet-recall-confirm','/api/pets/recall',dict(epoch=entry,active_slot=0,expected_source=pet),fresh=True)
    rid=x.report['requests'][-1]['body']['request_id'];s=x.wait(lambda s:terminal(s,'pet_operation',rid),timeout=12)
    x.snapshot('recall_result',s);op=(s.get('world') or {}).get('pet_operation') or {}
    require(s['epoch']==entry and op.get('request_id')==rid and op.get('status')=='confirmed'
            and op.get('kind')=='pet_recall' and op.get('source_generation')==pet['generation']
            and op.get('active_slot')==op.get('pocket_slot')==0,'Recall unknown; no retry')
    x.report['recall_raw']=delayed_rows(raw,offset,entry)
    delayed_budget(s,summoned=1,used=1,recalled=1);delayed_asset_check(x,reference,s,'recalled',used=True)
    saved_vitals=deepcopy(s['world']['pets']['1:0']['stats'][10:12]);x.shot('recalled')
    x.write('/api/resync',dict(epoch=entry),lambda:p.evaluate('e=>worldPreview.live.post("/api/resync",{epoch:e})',entry))
    s=x.wait(lambda s:complete(s) and s['epoch']>entry,timeout=60);x.snapshot('recovered',s)
    delayed_budget(s);delayed_asset_check(x,reference,s,'recovered',used=True)
    if s['world']['pets']['1:0']['stats'][10:12]!=saved_vitals:
        x.report['partial_reasons'].append('Recovery HP/MP differs from confirmed recall; T747-class persistence debt requires review')
    x.close();x.report['completed_logouts']=[deepcopy(x.report['terminal_state'])];x.save()
    x.select_owned_character(2,'1707120702',label='relogin');s=x.wait(complete);x.snapshot('relogged',s)
    delayed_budget(s);delayed_asset_check(x,reference,s,'relogged',used=True)
    if s['world']['pets']['1:0']['stats'][10:12]!=saved_vitals:
        x.report['partial_reasons'].append('Relogin HP/MP differs from confirmed recall; do not claim full save')
    x.shot('relogged');x.close()
    require([q['path'] for q in x.report['requests']]==DELAYED_PATHS,'Unexpected HTTP budget')
    require(not x.report['errors'] and source_hashes(x.extra_sources)==x.source,'Browser errors/source drift')
    x.report.update(status='observed_partial' if x.report['partial_reasons'] else 'observed_confirmed_finite_scope',
                    source_hashes_stable=True,full_save_claim=False);x.save()

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--delayed',action='store_true',help='T857 existing4376 MP20/231ms to pocket0 via normal summon/use/recall/recovery');p.add_argument('--normal-logout-first',action='store_true');p.add_argument('--output',required=True);p.add_argument('--gateway-pid',required=True,type=int);a=p.parse_args()
    require(a.execute and a.gateway_pid>0 and not (a.delayed and a.normal_logout_first),'Explicit root-owned execution required; delayed has fixed recovery order');out=(ROOT/a.output).resolve();require(out.parent==ROOT/'var' and out.name.startswith('t857-delayed-pet-actual' if a.delayed else 't747-pet-item-actual'),'Fresh output required');out.mkdir(exist_ok=False)
    r=dict(status='running',normal_logout_first=a.normal_logout_first,actual_game_server=True,synthetic_events=False,gateway_pid_attested=a.gateway_pid,source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),limits=['One3704/one current injured own active pet; no ambiguous retry.','All asset differences retained for review; no SQL or MP item sample.'])
    if a.delayed:r.update(mode='delayed',target_item=4376,quantity_used=1,quantity_bought=0,full_save_claim=False,
        limits=['Existing ordinary4376 slot19 x1 only; normal summon/use/recall/resync/relogin.',
                'No move/combat/NPC/purchase/other use; HP/MP and T747 persistence debt require separate review.'])
    raw=ROOT/'var/transition-packets.ndjson';offset=raw.stat().st_size if raw.exists()else 0
    from playwright.sync_api import sync_playwright
    with sync_playwright()as pw:
        browser=pw.chromium.launch(executable_path='/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',headless=True);r['browser']=browser.version;x=OwnedSession(browser.new_page(viewport={'width':1440,'height':1100}),out,r,extra_sources=EXTRA)
        try:
            if a.delayed:run_delayed(x,raw)
            else:run(x,raw,normal_logout_first=a.normal_logout_first)
        except Exception as e:
            r.update(status='failed',failure={'type':type(e).__name__,'message':str(e)[:200]if type(e)is AssertionError else ''})
            try:x.snapshot('failed_current')
            except Exception:pass
        finally:
            try:
                if a.delayed and r['requests'] and r['requests'][-1]['path']=='/api/logout':
                    require(r.get('ended_offline') is True,'Logout already sent; inspect without retry')
                else:x.close()
            except Exception as e:r['cleanup_error']=type(e).__name__
            if raw.exists():
                with raw.open('rb')as f:f.seek(offset);data=f.read()
                if a.delayed:data=b''.join(line+b'\n' for line in data.splitlines() if bytes.fromhex(json.loads(line)['data'])[0]!=0x98)
                (out/'packets.ndjson').write_bytes(data);r['raw_sha256']=hashlib.sha256(data).hexdigest()
            x.save();browser.close()
    print(json.dumps({k:r.get(k)for k in ('status','failure','ended_offline','cleanup_error')},ensure_ascii=False));return 0 if r['status'].startswith('observed_')else 1
if __name__=='__main__':raise SystemExit(main())
