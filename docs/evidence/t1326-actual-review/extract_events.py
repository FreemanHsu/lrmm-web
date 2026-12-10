"""Bounded read-only existing SSE journal extraction; no wrappers or IO transport."""
from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'var/t1326'
wanted={'shop_operation','inventory_operation','inventory_delta','gold','vitals','phase','protocol','login_status','transport_close','transport_closed','character_selection'}
bounds={}
for phase in ('acquire','prepared'):
 r=json.loads((ROOT/f'var/t1318-{phase}01/report.json').read_text());start=r['authentication_journal_offset'];end=start;digest=hashlib.sha256();selected=[]
 with (ROOT/'var/standalone-events.ndjson').open('rb')as f:
  f.seek(start)
  while line:=f.readline():
   assert f.tell()-start<=32*1024*1024,'Finite journal bound'
   q=json.loads(line)
   if q.get('bridge_ms',0)>r['terminal_state']['bridge_ms']:break
   digest.update(line);end=f.tell()
   if q.get('type')in wanted:selected.append(q)
 assert selected[-1]['id']==r['terminal_state']['last_event_id'] and selected[-1]['type']=='phase' and selected[-1]['phase']=='offline'
 (OUT/f'{phase}-events.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2)+'\n')
 bounds[phase]=dict(start=start,end=end,sha256=digest.hexdigest(),selected_events=len(selected),last_id=selected[-1]['id'])
(OUT/'journal-bounds.json').write_text(json.dumps(bounds,indent=2)+'\n');print(json.dumps(bounds,indent=2))
