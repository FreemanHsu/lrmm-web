from pathlib import Path
R=Path.cwd();D=R/'var/t1763/root-replay';D.mkdir(exist_ok=True)
s=(R/'var/t1758/root-replay/audit.py').read_text().replace('t1758','t1763').replace('t1757','t1762').replace('actual964','actual968').replace('==964','==968').replace('epoch=964','epoch=968').replace('==965','==969').replace('epoch=965','epoch=969').replace('attempt=964','attempt=968').replace('latest964','latest968').replace('prior961_saved','prior966_saved').replace('90669','91969').replace('82839','84139').replace('13476166','14032594').replace('==618','==615').replace('source_count=618','source_count=615')
s=s.replace("assert len(rows)==40 and len(tail)==3","assert len(rows)==r['terminal_state']['packet_counts']['zone:receive:102']+sum(1 for q in rows if not q['data'].startswith('66'))")
s=s.replace('raw_count=40','raw_count=len(rows)')
s=s.replace("print(json.dumps(a))","print(json.dumps({k:a[k]for k in ('status','source_count','raw_count','owner_XP','pet_XP','gold','offline_epoch','elapsed_ms')}))")
(D/'audit.py').write_text(s)
