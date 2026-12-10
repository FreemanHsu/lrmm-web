"""Bounded in-repository evidence extraction, no provider or live-tool imports."""
import ast,hashlib,json
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1366'
paths=['docs/tasks/T783-dye-item-mechanism.md','docs/tasks/T784-dye-root-integration.md','docs/tasks/T787-dye-avatar-cache.md','docs/tasks/T789-dye-page-check.md','docs/research/t783-dye-item-mechanism.md','docs/research/shop66-purchase-candidate.md','docs/tasks/T099-shop-purchase-live.md','docs/evidence/t783-dye-item-source.json','docs/evidence/t784-dye-config-01.json','docs/evidence/t089-bumai-shop-context.json','docs/evidence/t090-shop-catalog-live.json','docs/evidence/t092-shop806-context.json','docs/evidence/t099-shop-purchase-live.json','docs/evidence/t1354-next-learning-selection/REVIEW.md','gateway/shop_purchase_profile.py','gateway/ordinary_purchase_family.py','gateway/enchant_purchase_profiles.py','gateway/delayed_consumable_provider.py','gateway/dye_profiles.py','gateway/dye_item.py','gateway/dye_item_session.py','gateway/skill_learning_profiles.py']
sha=lambda b:hashlib.sha256(b).hexdigest()
pins={p:sha((R/p).read_bytes()) for p in paths}
read=lambda p:json.loads((R/p).read_text())
a=read('docs/evidence/t099-shop-purchase-live.json');b=read('docs/evidence/t090-shop-catalog-live.json');c=read('docs/evidence/t089-bumai-shop-context.json');d=read('docs/evidence/t784-dye-config-01.json');src=read('docs/evidence/t783-dye-item-source.json')
checks=[]
def ck(name,v):
 assert v,name
 checks.append(name)
ck('T099_actual',a['status']=='passed' and a['actual_game_server'] is True and a['synthetic_events'] is False and a['source_hashes_stable'] is True)
cat=a['catalog'];found=[q for q in cat['items'] if q['resource']==807]
ck('T099_two807_rows',cat['resource']==66 and cat['mode']==0 and cat['tax_ratio']==100 and found==[dict(slot=1,kind=2,resource=807,base_price=100),dict(slot=14,kind=2,resource=807,base_price=100)])
ck('T099_map111',a['steps'][0]['map']=='111')
cats=[dict(event_index=i,epoch=e['epoch'],catalog=e['state']['catalog']) for i,e in enumerate(b['events']) if e.get('type')=='shop_session' and e.get('state',{}).get('catalog')]
ck('T090_actual_catalogs',b['status']=='passed' and b['actual_game_server'] is True and b['synthetic_events'] is False and len(cats)==3 and all([q for q in e['catalog']['items'] if q['resource']==807]==found for e in cats))
ck('T089_sale_duplicates',len([q for q in c['rows'] if q==[2,66,2,807,50,0,0]])==2 and c['console_logged_out'] is True)
config=[q for q in d['rows'] if q[0]==807];ck('T784_effect_configuration',d['complete'] is True and d['source_hashes_stable'] is True and d['console_logged_out'] is True and config==[[807,2,0,0,0,0,0,0,0,0,0,807,5,200,23017,1,1]])
row=next(q for q in src['rows'] if q['item']==807)
tree=ast.parse((R/'gateway/ordinary_purchase_family.py').read_text());fields=next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='CONFIGURATION_FIELDS' for t in n.targets))
full22={k:int(row['item_row'][k]) for k in fields}
ck('original_purchase22',len(full22)==22 and full22['idx']==807 and full22['price']==200 and full22['type']==2 and all(v==0 for k,v in full22.items() if k not in ('idx','price','type')))
ck('static_effect',row['effect_row'][2:5]==['5','200','23017'] and row['synthetic_not_observed_response']=='fc00e959')
ck('sources_stable',pins=={p:sha((R/p).read_bytes()) for p in paths})
result=dict(status='historical807_merchant_source_established_current_purchase_pending',checks=checks,correction='T1354 limited no-source finding superseded by directly referenced T090/T099 catalogs and T089 sale rows',source_pins=pins,historical_catalog=dict(path='docs/evidence/t099-shop-purchase-live.json',json_pointer='/catalog',map='111',catalog=cat),historical_repeated_catalogs=[dict(event_index=x['event_index'],epoch=x['epoch'],npc=x['catalog']['npc'],resource=x['catalog']['resource'],revision=x['catalog']['revision'],rows807=found) for x in cats],historical_npc_config_rows=[q for q in c['rows'] if q[0]==1],original807=dict(item_offset=row['item_offset'],item_row_sha256=sha(bytes.fromhex(row['item_hex'])),effect_offset=row['effect_offset'],effect_row_sha256=sha(bytes.fromhex(row['effect_hex'])),purchase_fields22=full22,unique_effect=[5,200,23017]),historical_current_effect17=config[0],current_availability_proven=False,new_acquisition_or_use_proven=False,raw9c_hex_present_in_selected_catalog_reports=False)
(O/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps(dict(status=result['status'],checks=len(checks),original22=full22,npc_rows=result['historical_npc_config_rows']),ensure_ascii=False,indent=2))
