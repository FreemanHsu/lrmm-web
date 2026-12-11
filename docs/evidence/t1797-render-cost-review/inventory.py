from pathlib import Path
import re,json,struct,hashlib
web=Path('web'); out=Path('docs/evidence/t1797-render-cost-review')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
html=(web/'index.html').read_text();scripts=re.findall(r'<script src="([^"]+)"',html)
rows=[{'path':s,'bytes':(web/s).stat().st_size,'sha256':sha(web/s)} for s in scripts]
def assigned(name):
 t=(web/name).read_text();return json.loads(t[t.index('=')+1:].strip().rstrip(';'))
def png(name):
 p=web/name;b=p.read_bytes()[:24];assert b[:8]==b'\x89PNG\r\n\x1a\n';w,h=struct.unpack('>II',b[16:24]);return {'path':name,'bytes':p.stat().st_size,'width':w,'height':h,'rgba8_bytes':w*h*4}
actors={**assigned('gameplay-assets.js'),**assigned('npc-assets.js')}
images=[png(n) for n in sorted(set(a['atlas'] for a in actors.values()))]
maps=[]
for s in scripts:
 if not s.endswith('world-data.js'):continue
 p=web/s;t=p.read_text();raw=t[t.index(' = {')+3:].strip().rstrip(';');d=json.JSONDecoder().raw_decode(raw)[0]
 atlases=[png(d[k]) for k in ['ground_atlas','objects_atlas']]
 maps.append({'map':d['map'],'script':s,'script_bytes':p.stat().st_size,'ground_count':len(d['ground']),'objects':len(d['objects']),'textures':len(d['textures']),
 'marked_textures':sum(v.get('render_kind')=='marked-rgb565-v1' for v in d['textures']),'atlas':atlases})
result={'scope':'static sizes only; rgba8_bytes is uncompressed 4-byte pixel capacity, not measured browser allocation/RSS',
 'scripts':sorted(rows,key=lambda r:-r['bytes']),'scripts_bytes':sum(r['bytes'] for r in rows),
 'eager_actor_entries':len(actors),'eager_actor_images':images,'eager_actor_rgba8_bytes':sum(r['rgba8_bytes'] for r in images),
 'maps':maps,'map_script_bytes':sum(m['script_bytes'] for m in maps)}
(out/'inventory.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k not in ['scripts','eager_actor_images','maps']},ensure_ascii=False))
print('actor_largest',sorted(images,key=lambda r:-r['rgba8_bytes'])[:5])
print('daily_maps',[m for m in maps if m['map'] in ['023','006','003','057']])
