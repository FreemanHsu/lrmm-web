"""Pin selected original windows and map rows; only var/t1457 outputs."""
import ast,hashlib,json,struct
from pathlib import Path
R=Path('/Users/jun/Repos/lrmm-web');O=R/'var/t1457';C=Path('/Users/jun/Documents/lrmm/client-test/猎人mm客户端')
exe=(C/'MixMaster.exe').read_bytes();asm=Path('/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt').read_text().splitlines()
def sha(v):return hashlib.sha256(v).hexdigest()
t=ast.parse((R/'tools/research_inventory.py').read_text());ns={'struct':struct};exec(compile(ast.Module(body=[n for n in t.body if isinstance(n,ast.FunctionDef)and n.name=='virtual_read'],type_ignores=[]),'<pure-PE-reader>','exec'),ns)
read=lambda a,n:ns['virtual_read'](exe,a,n)
ranges={
 'map_sct_loader':(0x4254f4,0x425670),'worldmap_toggle':(0x433190,0x4331b7),
 'mode2_resource':(0x430f40,0x430fa4),'map_draw':(0x431020,0x431151),
 'worldmap_local_input_stubs':(0x431160,0x4311c0),'worldmap_close':(0x4311c0,0x43120f),
 'key32_toggle':(0x47682a,0x476865),'key32_alternate':(0x476af2,0x476b29),
 'other_panel_closes_worldmap':(0x486a69,0x486a81),
 'loader_type_switch':(0x45ae87,0x45ae9e),'loader_type12':(0x45b126,0x45b150),
 'background_draw_no_AN_origin':(0x457150,0x4571a3),
 'cursor_draw_AN_origin':(0x455070,0x4550b2),'frame_index_bound':(0x45ba3e,0x45ba5f),
 'map_open_scene_input_gate':(0x47ba49,0x47ba67)}
code={name:{'start':hex(a),'end_exclusive':hex(b),'hex':read(a,b-a).hex(),'asm':[l for l in asm if f'{a:08x}'<=l[:8]<f'{b:08x}']}for name,(a,b)in ranges.items()}
rows=[]
for line in (O/'map.txt').read_text().splitlines():
 if not line.strip():continue
 v=line.split('\t');assert len(v)==8;row={'id':int(v[0]),'name':v[1],'marker_x':int(v[2]),'marker_y':int(v[3]),'remaining_original_columns':[int(x)for x in v[4:]]};rows.append(row)
assert len({r['id']for r in rows})==len(rows)
assert all(0<=r['marker_x']<800 and 0<=r['marker_y']<600 for r in rows)
ina=json.loads((O/'et009.json').read_text());an=(C/'data/sprite/et009.an').read_bytes();count=int.from_bytes(an[:4],'little')
assert count==1 and ina['enabled']==[1,0,0,0,0,0,0,0] and ina['names'][0]=='et009'
assert [(a['id'],a['steps'][0]['layers'][0]['frame'])for a in ina['actions']]==[(0,0),(1,1)]
assert int.from_bytes(read(0x45b72c+12*4,4),'little')==0x45b126
assert read(0x51d26c,10)==b'et%03d.ina'
assert read(0x51bf0c,15)==b'.\\Data\\sprite\\\0'
result={'status':'bounded_original_source_verified_not_runtime','code':code,'loader':{'type':12,'id':9,'format':'et%03d.ina','folder':'data/sprite','background_action':0,'cursor_action':1},'canvas':[800,600],'native_background_top_left':[112,84],'map_rows':rows,'cursor_asset_gap':{'ina_action1_frame':1,'an_frame_count':count,'out_of_range_draw_is_rejected':True},'examples':{str(r['id']).zfill(3):r for r in rows if r['id']in(3,17,23,57,59,111,112,113,114,130,176)},'unknown_marker_rule':'native x==0 skips marker; never use fake center/player cell'}
(O/'evidence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
sources=json.loads((O/'inventory.json').read_text())['source_sha256']
for p in [C/'data/sprite/et009.ina',C/'data/sprite/et009.an',R/'tools/research_inventory.py',R/'tools/research_core_icons.py',R/'tools/ina.py',R/'gateway/protocol.py',R/'gateway/cipher-table.json',R/'gateway/entry.py',R/'web/play-shell.js',R/'web/minimap-ui.js',R/'docs/tasks/T684-minimap.md',R/'docs/FEATURES.md',R/'docs/CONTRACTS.md']:
 sources[str(p)]=sha(p.read_bytes())
(O/'sources.json').write_text(json.dumps(sources,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'status':result['status'],'bounded_windows':len(code),'map_rows':len(rows),'zero_x_unmarked':sum(r['marker_x']==0 for r in rows),'cursor_frame_missing':True,'sources':len(sources)},indent=2))
