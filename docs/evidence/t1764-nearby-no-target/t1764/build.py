from pathlib import Path
import json,hashlib
R=Path.cwd();D=R/'docs/evidence/t1763-target-loss-save-recall';mapping=json.loads((D/'SOURCE-MAPPING.json').read_text())
original=dict(report='var/t1763-growth01/report.json',raw='var/t1763-growth01/packets.ndjson',archive='var/t1763-growth01/execution-sources.tar.gz',audit='var/t1763/root-audit.json',replay='var/t1763/root-replay/replayed.json',lease='var/t1763-lease01.json')
files={k:str((D/next(n for n,v in mapping.items()if v['source']==path)).relative_to(R))for k,path in original.items()}
config=dict(files=files,pins={p:hashlib.sha256((R/p).read_bytes()).hexdigest()for p in files.values()},online_epoch=968,offline_epoch=969,audit_status='root_actual968_strict_save_and_normal_recall_verified')
(R/'var/t1764/reference.json').write_text(json.dumps(config,indent=2)+'\n')
s=(R/'var/t1759/reentry_assets.py').read_text().replace('t1759','t1764').replace('actual964','actual968');(R/'var/t1764/reentry_assets.py').write_text(s)
s=(R/'var/t1760/growth_root.py').read_text().replace('t1760','t1764').replace('T1760','T1764').replace('t1759','t1764').replace('964','968').replace('965','969')
s=s.replace('ROOT_REVIEWED=True # Root reviewed completed968 shared endpoint and unchanged bounded growth business.','ROOT_REVIEWED=False # Pending explicit8 candidate/approach consistency and saved968 review.')
# Keep already executed source unchanged. Only the next finite wrapper chooses8.
s=s.replace("SELF='var/t1764/growth_root.py'", "CANDIDATE_MAX_DISTANCE=8\nSELF='var/t1764/growth_root.py'")
s=s.replace("self.segment.candidate_for('023')","self.segment.candidate_for('023',max_distance=CANDIDATE_MAX_DISTANCE)")
s=s.replace("checkpoint=cycle_index>0,map_id='023',wounded023_growth=True)","checkpoint=cycle_index>0,map_id='023',wounded023_growth=True,candidate_max_distance=CANDIDATE_MAX_DISTANCE)")
s=s.replace("distance:Math.max(Math.abs(a.cell.x-e.cell[0]),Math.abs(a.cell.y-e.cell[1]))", "distances:[e.cell,...(e.target?[e.target]:[])].flatMap(p=>[a.cell,{x:m.cell[0],y:m.cell[1]}].map(start=>Math.max(Math.abs(start.x-p[0]),Math.abs(start.y-p[1]))))")
s=s.replace("e.distance<=24&&", "e.distances.every(d=>Number.isFinite(d)&&d<=8)&&")
s=s.replace('bounded approach at most4','explicit8 local/reported current/destination candidates; bounded approach at most4')
if 'ROOT_REVIEWED=False' not in s:
 s=s.replace(next(l for l in s.splitlines()if l.startswith('ROOT_REVIEWED=')),'ROOT_REVIEWED=False # Pending explicit8 candidate/approach consistency and saved968 review.')
(R/'var/t1764/growth_root.py').write_text(s)
s=(R/'var/t1760/inspect_closure.py').read_text().replace('t1760','t1764').replace('t1759','t1764');(R/'var/t1764/inspect_closure.py').write_text(s)
