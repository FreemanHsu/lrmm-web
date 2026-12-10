"""Bounded offline JSON/cache inspection only; no production imports or I/O services."""
import json,gzip,hashlib,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1368'; sources={}
def data(path):
 p=ROOT/path;b=p.read_bytes();sources[path]=hashlib.sha256(b).hexdigest();return b
def js(path):return json.loads(data(path))
def report(path):return json.loads(gzip.decompress(data(path))) if path.endswith('.gz') else js(path)
catalog=json.loads(data('web/avatar-assets.js').decode().removeprefix('window.LRMM_AVATARS=').removesuffix(';\n'))
result={'synthetic':False,'new_game_actions':False,'current_server_state_not_read':True,'characters':{},'cache':{}}
for slot,path,step,epoch in [(2,'var/t1360-learning01/report.json','recovered',849),(0,'docs/evidence/t1337-prepared01/actual/report.json.gz','refined_before_close',845)]:
 r=report(path);s=next(v['state'] for v in r['steps'] if v['step']==step);w=s['world'];p=w['player'];eq=w['inventory']['equipment'];assert s['epoch']==epoch and w['pets_snapshot_complete'] is True
 weapon=eq.get('1',{}).get('item',0);armor=eq.get('3',{}).get('item',0);key=f"{p['type']}:{weapon}:{armor}:23017";current=f"{p['type']}:{weapon}:{armor}:{p['color']}";assert key in catalog and current in catalog and p['color']!=23017
 assert all(type(v) is int for v in (p['type'],p['color'],weapon,armor))
 petactive=[k for k,v in w['pets'].items() if v['storage']==0];assert not petactive
 inv=w['inventory']; timers=[{'group':g,'slot':k,'item':v['item'],'duration':v['duration']} for g,rows in inv.items() if isinstance(rows,dict) for k,v in rows.items() if isinstance(v,dict) and v.get('duration',0)>0]
 result['characters'][str(slot)]={'report':path,'step':step,'epoch':epoch,'map':w['map'],'name':p['name'],'type':p['type'],'color':p['color'],'appearance':p['appearance'],'level':p['level'],'cell_historical_only':p['cell'],'gold':p['gold'],'weapon':weapon,'armor':armor,'equipment':eq,'pet_count':len(w['pets']),'active_pets':petactive,'bag_count':len(inv['pocket']),'historical_first_empty_not_next_action':next(i for i in range(80) if str(i) not in inv['pocket']),'dye807_existing':[v for v in inv['pocket'].values() if v['item']==807],'positive_timers':timers,'target_cache_key':key,'current_cache_key':current,'fresh_visible283_historical_only':[{'key':v['key'],'cell':v['cell']} for v in w['entities'].values() if v.get('kind')==5 and v.get('resource')==283]}
 for ck in [key,current]:
  pack=catalog[ck];assert pack['supported'] and pack['render_profile']=='hair-layer4-v2' and pack['color_rendering']['layer']==4
  atlas='web/'+pack['atlas'];png=data(atlas);assert png[:8]==b'\x89PNG\r\n\x1a\n';dims=list(struct.unpack('>II',png[16:24]));assert dims[0]>0 and dims[1]>0
  actorpath=str(Path(atlas).with_name('avatar.json'));actor=js(actorpath)
  for field in ('key','equipment','color','render_profile','supported','color_rendering'):assert actor[field]==pack[field]
  assert len(pack['clips'])==72
  result['cache'][ck]={'atlas':atlas,'sha256':sources[atlas],'bytes':len(png),'png_dimensions':dims,'actor_json':actorpath,'actor_sha256':sources[actorpath],'clips':len(pack['clips']),'limitations':pack['limitations']}
 assert result['cache'][key]['sha256']!=result['cache'][current]['sha256']
route=report('docs/evidence/t1068-route02/report.json.gz');steps=route['steps'];transition=next(x['state'] for x in steps if x['step']=='npc283_transfer_before_assertions');before=next(x['state'] for x in steps if x['step']=='npc300_before_read_283_1');assert before['world']['map']=='057' and transition['world']['map']=='111'
reqs=[{'path':q['path'],'body':q['body']} for q in route['requests'] if q.get('body',{}).get('expected_resource')==283];assert [q['path'] for q in reqs]==['/api/npc/open','/api/npc/select'] and reqs[-1]['body']['choice']==2
raw=[json.loads(x) for x in gzip.decompress(data('docs/evidence/t1068-route02/packets.ndjson.gz')).splitlines()];segment=[x for x in raw if before['bridge_ms']<=x['received_ms']<=transition['bridge_ms']];ops={op:sum(x['data'][:2]==op for x in segment) for op in ('a7','b0','66','67','68','43','44')};assert ops['b0']==1 and ops['66']==1 and ops['67']==8 and ops['68']==1
result['historical283']={'before_epoch':before['epoch'],'after_epoch':transition['epoch'],'requests':reqs,'raw_interval_counts':ops,'not_new_navigation_authority':True}
for path in ['var/t1366/REVIEW.md','var/t1366/evidence.json','docs/FEATURES.md','docs/CONTRACTS.md','web/avatar.js','gateway/dye_profiles.py','gateway/dye_item.py','gateway/dye_item_session.py','gateway/shop.py','gateway/shop_purchase.py','gateway/shop_purchase_profile.py','gateway/shop_purchase_session.py','web/dye-item-ui.js','web/shop-ui.js','tests/browser/test_dye_item_live.py','tests/browser/test_shop_purchase_live.py','tests/browser/test_equipment_enchant_live.py','tests/browser/live_owned_session.py','tests/browser/npc300_guidance_flow.py','tests/browser/tree_handoff_flow.py','tests/browser/counter_learning_assets.py','tests/assets/test_dye_avatar_cache.py','tools/build_supported_avatars.py']:
 data(path)
(OUT/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');(OUT/'source-sha256.json').write_text(json.dumps(sources,indent=2)+'\n')
print(json.dumps({'status':'passed','roles':{k:{f:v[f] for f in ('epoch','type','color','weapon','armor','appearance','target_cache_key')} for k,v in result['characters'].items()},'cache_files_verified':len(result['cache']),'historical283':ops},ensure_ascii=False))
