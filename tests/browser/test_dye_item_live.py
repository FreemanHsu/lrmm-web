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

# T1376: explicit root-owned mode; old806 entry points above stay unchanged.
EXTRA807 = EXTRA + (
    'docs/evidence/t1368-preparation/REVIEW.md',
    'docs/tasks/T1371-dye807-shared-contract.md',
    'docs/tasks/T1385-dye807-prepared-contract.md',
    'docs/tasks/T1386-dye807-prepared-flow.md',
    'docs/tasks/T1396-dye808-shared-contract.md',
    'docs/tasks/T1399-dye808-flow.md',
    'tests/unit/test_dye807_live_driver.py',
    'tests/browser/counter_learning_assets.py',
    'tests/browser/dye807_assets.py',
    'tests/unit/test_dye807_assets.py',
    'docs/tasks/T1375-dye807-assets.md',
    'docs/evidence/t1360-learning01/report.json.gz',
    'docs/evidence/t1360-learning01/packets.ndjson',
    'tests/browser/live_navigation.js',
    'tests/browser/live_owned_session.py',
    'tests/browser/npc300_guidance_flow.py',
    'tests/browser/owner_weaken_assets.py',
    'tests/browser/pet_equipment_flow.py',
    'tests/browser/quickbar_member_item_flow.py',
    'tests/browser/refined_attack_assets.py',
    'tests/browser/synergy_upgrade_assets.py',
    'tests/browser/test_area_stun_live.py',
    'tests/browser/test_dye_item_live.py',
    'tests/browser/test_equipment_enchant_live.py',
    'tests/browser/test_fireball_live.py',
    'tests/browser/test_map113_live.py',
    'tests/browser/test_mp_consumable_live.py',
    'tests/browser/test_owner_weaken_live.py',
    'tests/browser/test_pet_heal_live.py',
    'tests/browser/test_pet_target_live.py',
    'tests/browser/test_quest2_017_live.py',
    'tests/browser/test_quest2_leaf_route_live.py',
    'tests/browser/test_quest2_return_submit_live.py',
    'tests/browser/test_return_scroll_live.py',
    'tests/browser/test_self_effect_family_live.py',
    'tests/browser/tree_handoff_flow.py',
)
DYE807_PROFILE = dict(profile_id='ordinary-dye-807-v1', item=807,
                     name='棕色染色药-头发', target=3, quantity=1, color=23017)
DYE807_PURCHASE = dict(profile_id='ordinary-807-v1', item=807, max_count=1,
                       generation='ordinary-zero-v1')


DYE808_PROFILE = dict(profile_id='ordinary-dye-808-v1', item=808,
                     name='橄榄绿染色药-头发', target=3, quantity=1, color=22176)
DYE808_PURCHASE = dict(profile_id='ordinary-808-v1', item=808, max_count=1,
                       generation='ordinary-zero-v1')

def _mode807(item,prepared=False):
    require(type(item) is int and item in (807,808) and type(prepared) is bool
            and not (item==808 and prepared), 'Only closed807/808 modes; no prepared808')
    return (DYE807_PROFILE,DYE807_PURCHASE,8569) if item==807 else (DYE808_PROFILE,DYE808_PURCHASE,23017)


def _same807(left, right):
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def _fresh807(s,*,prepared=False,item=807):
    profile,purchase,old_color=_mode807(item,prepared)
    require(type(prepared) is bool, 'Explicit807 preparation mode required')
    require(complete(s) and s['phase']=='online', 'Fresh complete807 owner required')
    w=s['world']; p=w['player']
    require(p['name']=='1707120702' and type(p['type']) is int and p['type']==0
            and w['map']==('111' if prepared or item==808 else '057') and type(p['color']) is int and p['color']==old_color
            and p['appearance']==0 and p['hp']>0 and not w['inventory']['equipment'],
            'Only fresh slot2 ordinary empty-equipment8569 owner allowed')
    require(len(w['pets'])==6 and all(type(v['storage']) is int and v['storage']==1 for v in w['pets'].values()),
            'Six pocket pets; no active pets')
    require(sum(_same807(v,profile) for v in s.get('dye_item_capabilities',{}).get('profiles',[]))==1,
            'Exact current807 dye capability required')
    if item==808:
        require(type(p['gold']) is int and p['gold']==7982724 and type(p['level']) is int and p['level']==20,
                'Fresh808 exact level20/GP7982724 required')
    if prepared:
        item=dict(slot=13,item=807,count=1,option=0,option_level=0,duration=0,synergy=0,synergy_level=0)
        require(type(p['gold']) is int and p['gold']==7982724
                and _same807(w['inventory']['pocket'].get('13'),item)
                and sum(v['item']==807 for v in w['inventory']['pocket'].values())==1,
                'Prepared807 requires actual GP7982724 and unique ordinary source13')
    else:
        require(any(str(slot) not in w['inventory']['pocket'] for slot in range(80))
                and not any(v['item']==item for v in w['inventory']['pocket'].values()),
                'One fresh empty bag slot and no existing807 required')
    return s


def _quote807(s,*,item=807):
    profile,purchase,old_color=_mode807(item)
    c=s['shop_session']['catalog']
    require(c and type(c['resource']) is int and c['resource']==66 and type(c['mode']) is int and c['mode']==0
            and type(c['tax_ratio']) is int and c['tax_ratio']==100, 'Current66 mode0 tax100 catalog required')
    require(_same807(s.get('shop_capabilities',{}).get('66',{}).get('purchase_profiles',{}).get(str(item)),purchase),
            'Current reviewed ordinary807 purchase capability required')
    rows=[]
    for i,row in enumerate(c['items']):
        require(type(row) is dict and set(row)=={'slot','kind','resource','base_price'}
                and all(type(v) is int for v in row.values()) and row['slot']==i, 'Complete wire-ordered catalog required')
        if row['kind']==2 and row['resource']==item:rows.append(row)
    require(rows, 'Current807 is not offered; stop')
    row=deepcopy(rows[0])  # Preserve duplicate offers and their actual wire slots.
    require(0<row['base_price']<=500 and s['world']['player']['gold']>=row['base_price'], '807 quote exceeds finite GP budget')
    quote=dict(kind=2,resource=item,base_price=row['base_price'],tax_ratio=100,quantity=1,
               total=row['base_price'],profile_id=purchase['profile_id'])
    return quote,row


def _terminal807(s,field,rid,epoch):
    require(complete(s) and s['epoch']==epoch, 'Entry lost during807 result; no retry')
    op=s['world'].get(field)
    if not op or op.get('request_id')!=rid or op.get('status')=='pending':return False
    require(op.get('status')=='confirmed' and not op.get('prior_session'), '807 result unresolved/rejected; stop without follow-up')
    return True


def _budget807(requests,elapsed,*,prepared=False,item=807):
    _mode807(item,prepared)
    require(type(prepared) is bool, 'Explicit807 preparation mode required')
    require(type(elapsed) in (int,float) and 0<=elapsed<=(300 if prepared or item==808 else 600), '807 finite mode time budget')
    caps={'/api/login':1,'/api/characters/select':1,'/api/move':24,'/api/npc/open':1,
          '/api/npc/select':1,'/api/shop/open':1,'/api/shop/buy':1,'/api/shop/close':1,
          '/api/inventory/use-dye':1,'/api/resync':1}
    if prepared:caps={p:caps[p] for p in ('/api/login','/api/characters/select','/api/inventory/use-dye','/api/resync')}
    if item==808:
        caps.pop('/api/npc/open');caps.pop('/api/npc/select');caps['/api/move']=12
    counts={}
    for r in requests:
        path=r['path'];require(path in caps, 'Unexpected807 mode request')
        counts[path]=counts.get(path,0)+1;require(counts[path]<=caps[path], '807 request budget exhausted')
    return counts


class _Dye807Flow:
    """Finite composition using existing normal UI/navigation and pure assets."""
    def __init__(self,x,raw,*,prepared=False,item=807):
        import time
        from dye807_assets import Dye807Assets, purchase_proof, dye_proof
        from quickbar_member_item_flow import packet_rows
        require(callable(getattr(x,'dye807_boundary',None)), 'Root807 trusted ownership boundary required before any write')
        require(type(prepared) is bool, 'Explicit807 preparation mode required')
        profile,purchase,self.old_color=_mode807(item,prepared)
        self.item=item;self.avatar_key=f"0:0:0:{profile['color']}"
        self.prepared=prepared
        self.x=x;self.p=x.page;self.raw=raw;self.started=time.monotonic();self.clock=time.monotonic
        self.packet_rows=packet_rows;self.purchase_proof=purchase_proof;self.dye_proof=dye_proof
        if item==808:
            from functools import partial
            self.purchase_proof=partial(purchase_proof,item=808);self.dye_proof=partial(dye_proof,item=808)
        self.offset=x.report.get('raw_offset');require(type(self.offset) is int and self.offset>=0,'Root complete entry capture offset required')
        fresh=x.snapshot(self.label('fresh'));x.dye807_boundary('fresh',fresh,fresh)
        _fresh807(fresh,prepared=prepared,item=item)
        if item==808:self.guard=Dye807Assets(fresh,self.rows(),prepared=False,item=808)
        elif prepared:self.guard=Dye807Assets(fresh,self.rows(),prepared=True)
        else:self.guard=Dye807Assets(fresh,self.rows())
        self.epoch=fresh['epoch'];self.initial=deepcopy(fresh)
        self.check(fresh);self.ready()
        require(self.p.evaluate('''key=>{const p=window.LRMM_AVATARS?.[key];return p?.supported===true&&p.render_profile==='hair-layer4-v2'}''',self.avatar_key),
                'Exact807 target avatar unavailable')

    def label(self,suffix):return f'dye{self.item}_{suffix}'

    def rows(self):return self.packet_rows(self.raw,self.offset,self.raw.stat().st_size)

    def ready(self):
        self.p.wait_for_function('()=>window.worldPreview?.live?.ready&&!!window.dyeItemUI&&!!window.shopUI&&!!window.npcUI',timeout=20000)

    def avatar(self):
        self.p.wait_for_function("key=>{const a=window.liveAvatar,p=window.LRMM_AVATARS?.[key];return !!p&&a?.selectionKey===key&&a.current===p&&p.render_profile==='hair-layer4-v2'&&a.image?.complete===true&&a.image.naturalWidth>0}",arg=self.avatar_key,timeout=20000)

    def check(self,s=None):
        s=self.x.state() if s is None else s
        _budget807(self.x.report['requests'],self.clock()-self.started,prepared=self.prepared,item=self.item)
        require(s['epoch']==self.epoch, 'Unadopted807 entry change')
        self.guard.observe(s,self.rows(),requests=self.x.report['requests'])
        return s

    def idle(self,s):
        self.check(s);m=s['latest'][0]
        require(len(s['latest'])==1 and type(m['slot']) is int and m['slot']==0 and m['position_valid'] is True
                and not m.get('position_requires_resync') and s['pending'] is None,
                'Idle complete authoritative owner motion required')
        return s

    def approach(self,resource,hint):
        from live_owned_session import npc, navigation
        self.x.approach(resource,hint,lambda s,m:self.check(s),limit=12)
        s=self.idle(self.x.state());n=npc(s,resource,near=True)
        # Existing bounded pacing is a timing estimate, never an arrival ACK.
        # Preserve the actual75 C/T/deadline and recheck the full reported path.
        pacing=navigation(s,n,pacing=True)
        if pacing['remaining_ms']:
            self.p.wait_for_timeout(pacing['remaining_ms']+250)
        s=self.idle(self.x.state());npc(s,resource,near=True);return s

    def transfer(self):
        require(self.item==807 and not self.prepared, 'Transfer belongs only to original807 acquisition')
        from live_owned_session import npc
        from npc300_guidance_flow import npc_dialog, one_a6
        s=self.approach(283,[159,101]);n=npc(s,283,near=True)
        require(0<s['world']['player']['level']<201 and s['world']['map']=='057' and s['npc_session']['dialog'] is None,'Normal283 entry required')
        self.x.panel('npc');self.p.locator('#npc-list').select_option(n['key'])
        self.x.click('#npc-open','/api/npc/open',dict(epoch=self.epoch,npc_key=n['key'],expected_resource=283),fresh=True)
        rid=self.x.report['requests'][-1]['body']['request_id']
        after=self.x.wait(lambda v:v['epoch']!=self.epoch or v['npc_session']['uncertain'] or
            not v['npc_session']['pending'] and v['npc_session']['dialog'] and v['npc_session']['dialog']['request_id']==rid)
        self.idle(after);one_a6(s,after);d=after['npc_session']['dialog']
        packets=[bytes.fromhex(v['data']) for v in self.rows() if v['epoch']==self.epoch and s['bridge_ms']<v['received_ms']<=after['bridge_ms']]
        menus=[npc_dialog(b) for b in packets if b[0]==0xa7]
        require(len(menus)==1 and d and not after['npc_session']['pending'] and not after['npc_session']['uncertain']
                and d['npc']==n['id'] and d['resource']==283 and npc(after,283,near=True)['key']==n['key']
                and all(_same807(d[k],menus[0][k]) for k in ('npc','text','text_encoding_valid','options'))
                and menus[0]['text_encoding_valid'] is True and all(v['text_encoding_valid'] for v in menus[0]['items'])
                and sum(v['id']==2 for v in menus[0]['options'])==1, 'Actual current283 option2 required')
        self.x.dye807_boundary('transfer_before',after,after)
        self.x.click('#npc-options [data-choice="2"]','/api/npc/select',dict(epoch=self.epoch,npc_key=n['key'],expected_resource=283,revision=d['revision'],choice=2),fresh=True)
        new=self.x.wait(lambda v:complete(v) and v['epoch']!=after['epoch'],timeout=60)
        self.x.snapshot(self.label('transferred_before_validation'),new)
        self.x.dye807_boundary('transferred',after,new)  # Root authenticates/owns before any new entry checks.
        require(new['world']['map']=='111','Only283 to111 allowed')
        self.epoch=new['epoch'];self.check(new);return new

    def cancel(self,preview,selector,label):
        before=self.idle(self.x.state());count=len(self.x.report['requests']);preview();self.x.shot(label)
        self.p.locator(selector).click();after=self.idle(self.x.state())
        require(count==len(self.x.report['requests']) and writes(before)==writes(after),'Cancel emitted807 mode write')
        self.x.report[label+'_zero_POST']=True;self.x.save()

    def result(self,field,body,before,label):
        # Save a candidate before any terminal/asset/raw validation can reject it.
        # This intentionally bypasses a host snapshot override that runs guards;
        # every success still passes terminal, raw proof, flow and root guards.
        def terminal(s):
            op=(s.get('world') or {}).get(field)
            if s.get('epoch')!=self.epoch or (op and op.get('request_id')==body['request_id'] and op.get('status')!='pending'):
                self.x.report.setdefault(self.label('candidates'),[]).append(dict(
                    step=label,validated=False,before=deepcopy(before),body=deepcopy(body),
                    request_count=len(self.x.report['requests'])))
                OwnedSession.snapshot(self.x,label,s)
            return _terminal807(s,field,body['request_id'],self.epoch)
        return self.x.wait(terminal)

    def purchase(self):
        from live_owned_session import npc
        from test_equipment_enchant_live import raw_proofs, one_command
        s=self.approach(66,[175,120]);n=npc(s,66,near=True);self.x.panel('shop')
        self.p.locator('#shop-list').select_option(n['key'])
        self.x.click('#shop-open','/api/shop/open',dict(epoch=self.epoch,npc_key=n['key'],expected_resource=66),fresh=True)
        rid=self.x.report['requests'][-1]['body']['request_id']
        after=self.x.wait(lambda v:v['epoch']!=self.epoch or v['shop_session']['uncertain'] or not v['shop_session']['pending'] and v['shop_session']['catalog'])
        self.idle(after);c=after['shop_session']['catalog']
        require(c and c['request_id']==rid and c['npc']==n['id'] and npc(after,66,near=True)['key']==n['key']
                and not after['shop_session']['uncertain'] and not after['shop_session']['pending'],'Current66 catalog required')
        interval=[v for v in self.rows() if v['epoch']==self.epoch and s['bridge_ms']<v['received_ms']<=after['bridge_ms']]
        require(len(raw_proofs(interval,catalog=c)['catalog9C'])==1,'One actual complete9C required')
        quote,row=_quote807(after,item=self.item)
        def preview():
            self.p.locator('#shop-items > div').nth(row['slot']).get_by_role('button',name='选择购买',exact=True).click()
            q=self.p.locator('#shop-buy-quantity');require(q.is_disabled() and q.input_value()=='1','Fixed nonstack quantity1 required')
        self.cancel(preview,'#shop-buy-cancel',self.label('buy_cancel'));preview()
        before=self.idle(self.x.snapshot(self.label('before_buy')));require(_same807(_quote807(before,item=self.item),(quote,row)),'807 quote changed after preview')
        require(_same807(before['shop_session']['catalog'],c),'Catalog changed after preview')
        self.x.click('#shop-buy-confirm','/api/shop/buy',dict(epoch=self.epoch,npc_key=n['key'],expected_resource=66,revision=c['revision'],slot=row['slot'],expected=quote),fresh=True)
        body=self.x.report['requests'][-1]['body'];after=self.result('shop_operation',body,before,self.label('purchase_candidate_unvalidated'))
        proof=self.purchase_proof(before,after,body,self.rows());require(proof['receipt']['status']=='confirmed','Purchase incomplete')
        one_command(before,after,157);self.guard.purchase=deepcopy(proof);self.x.report[self.label('purchase')]=deepcopy(proof)
        self.check(after);self.x.snapshot(self.label('purchased'),after);self.x.shot(self.label('purchased'))
        slot=proof['receipt']['slot'];item=deepcopy(after['world']['inventory']['pocket'][str(slot)])
        self.x.click('#shop-close','/api/shop/close',dict(epoch=self.epoch,request_id=c['request_id']))
        after=self.x.wait(lambda v:v['epoch']!=self.epoch or v['shop_session']['catalog'] is None)
        self.idle(after);require(not after['shop_session']['pending'] and not after['shop_session']['uncertain'],'Shop not cleanly closed')
        return item

    def dye(self,item):
        from test_equipment_enchant_live import one_command
        self.x.panel('bag')
        def preview():
            self.p.locator('#bag-grid [data-slot="'+str(item['slot'])+'"]').click();self.p.locator('#inventory-use-dye').click()
        self.cancel(preview,'#dye-item-cancel',self.label('use_cancel'));preview()
        before=self.idle(self.x.snapshot(self.label('before_use')))
        require(before['world']['player']['color']==self.old_color and _same807(before['world']['inventory']['pocket'].get(str(item['slot'])),item),'Purchased807/color preimage changed')
        require(before['shop_session']['catalog'] is None and before['npc_session']['dialog'] is None,'Services must close before dye')
        self.x.click('#dye-item-confirm','/api/inventory/use-dye',dict(epoch=self.epoch,source_slot=item['slot'],expected=item,expected_color=self.old_color),fresh=True)
        body=self.x.report['requests'][-1]['body'];after=self.result('inventory_operation',body,before,self.label('use_candidate_unvalidated'))
        proof=self.dye_proof(before,after,body,self.rows());require(proof['receipt']['status']=='confirmed','Dye incomplete')
        one_command(before,after,132);self.guard.dye=deepcopy(proof);self.x.report[self.label('dye')]=deepcopy(proof)
        self.check(after);self.x.snapshot(self.label('dyed'),after)
        self.avatar()
        self.x.shot(self.label('changed_color'));return after

    def finish(self):
        before=self.idle(self.x.snapshot(self.label('before_reload')));count=len(self.x.report['requests'])
        self.p.reload(wait_until='domcontentloaded');self.ready();after=self.idle(self.x.snapshot(self.label('reloaded')))
        require(len(self.x.report['requests'])==count and writes(after)==writes(before)
                and _same807(after['world']['inventory_operation'],before['world']['inventory_operation']),'Reload replayed/changed dye receipt')
        self.x.report[self.label('reload_zero_POST')]=True
        self.x.dye807_boundary('resync_before',after,after)
        self.x.write('/api/resync',dict(epoch=self.epoch),lambda:self.p.evaluate('e=>window.worldPreview.live.post("/api/resync",{epoch:e})',self.epoch))
        recovered=self.x.wait(lambda v:complete(v) and v['epoch']!=after['epoch'],timeout=60)
        self.x.snapshot(self.label('recovered_before_validation'),recovered)
        self.x.dye807_boundary('recovered',after,recovered)
        self.epoch=recovered['epoch'];self.idle(recovered)
        require(writes(recovered)=={'zone:send:100':1,'zone:send:105':1},'Recovery replayed business')
        self.x.snapshot(self.label('final'),recovered);self.avatar();self.x.shot(self.label('recovered'))
        self.x.report[self.label('status')]=('observed_prepared_different_color_recovery_requires_root_review' if self.prepared else 'observed_purchase_different_color_recovery_requires_root_review');self.x.save()
        return recovered


def run807(x,raw):
    """Root supplies authenticated selected slot2, full RX offset and ownership hooks.

    No browser creation, login, CLI, retry, extra relogin or close here. Root owns cleanup.
    """
    require(callable(getattr(x,'dye807_boundary',None)), 'Root807 trusted ownership boundary required before any write')
    require(not x.report.get('dye807_started') and not x.report.get('dye808_started'), '807 mode is one-shot, including failed attempts')
    x.report['dye807_started']=True;x.save()
    flow=_Dye807Flow(x,raw);flow.transfer();item=flow.purchase();flow.dye(item);return flow.finish()


def run807_prepared(x,raw):
    """Explicit already-bought807 continuation; root owns auth, proof and close.

    No move, NPC, shop, purchase, CLI or synthetic purchase receipt. The original
    failed acquisition remains failed; this is a new bounded dye-only run.
    """
    require(callable(getattr(x,'dye807_boundary',None)), 'Root807 trusted ownership boundary required before any write')
    require(not x.report.get('dye807_started') and not x.report.get('dye808_started'), '807 mode is one-shot, including failed attempts')
    x.report.update(dye807_started=True,dye807_mode='prepared');x.save()
    flow=_Dye807Flow(x,raw,prepared=True)
    require(flow.guard.purchase is None, 'Prepared flow cannot invent a purchase receipt')
    item=deepcopy(flow.initial['world']['inventory']['pocket']['13'])
    flow.dye(item);return flow.finish()

def run808(x,raw):
    """Closed808 purchase/dye on111; root alone owns auth and normal close."""
    require(callable(getattr(x,'dye807_boundary',None)), 'Root ownership boundary required before any write')
    require(not x.report.get('dye807_started') and not x.report.get('dye808_started'), 'Dye flow is one-shot, including failed attempts')
    x.report.update(dye808_started=True);x.save()
    flow=_Dye807Flow(x,raw,item=808)
    item=flow.purchase();flow.dye(item);return flow.finish()

if __name__=='__main__':raise SystemExit(main())
