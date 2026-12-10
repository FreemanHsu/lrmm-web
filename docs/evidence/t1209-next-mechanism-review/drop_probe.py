"""T1209 three fixed original static tables, bounded byte/field inventory only."""
import json,re,sys,hashlib,struct
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from source_probe import RawExt,ROOT_IMAGE,lookup,OUT
fs=RawExt(ROOT_IMAGE);rows=[]
try:
 for table in ('s_mobitem','s_event_drop','s_ItemBox'):
  parts={ext:fs.content(lookup(fs,'var/lib/mysql/S_Data/'+table+'.'+ext))for ext in ('frm','MYD')}
  b=parts['MYD'];tokens=re.findall(rb'[A-Za-z_][A-Za-z_0-9]*',parts['frm']);start=next((i for i,t in enumerate(tokens)if t in (b'idx',b'item_idx',b'mob_idx')),None)
  fields=[t.decode()for t in tokens[start:]]if start is not None else [t.decode()for t in tokens]
  hits=[m.start()for m in re.finditer(rb'8114',b)]
  rows.append(dict(table=table,bytes=len(b),sha256={ext:hashlib.sha256(v).hexdigest()for ext,v in parts.items()},frm_tokens=fields,ascii8114_offsets=hits,u16le8114_offsets=[m.start()for m in re.finditer(re.escape(struct.pack('<H',8114)),b)],u32le8114_offsets=[m.start()for m in re.finditer(re.escape(struct.pack('<I',8114)),b)],contexts=[dict(offset=i,hex=b[max(0,i-50):i+70].hex())for i in hits]))
finally:fs.f.close()
(OUT/'drop-probe.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(rows,ensure_ascii=False,indent=2))
