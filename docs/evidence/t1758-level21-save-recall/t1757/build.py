from pathlib import Path
import hashlib,json
R=Path.cwd();s=(R/'var/t1749/reentry_assets.py').read_text();a=s.index('def load_reference():');b=s.index('\ndef compare_fresh(',a);s=s[:a]+(R/'var/t1757/load_reference_body.py').read_text()+s[b:]
s=s.replace('t1749','t1757').replace("CASE='var/t1744-growth01'","CASE='var/t1754-growth01'").replace("AUDIT='var/t1744/root-audit.json'","AUDIT='var/t1754/root-audit.json'").replace("LEASE='var/t1744-lease01.json'","LEASE='var/t1754-lease01.json'")
s=s.replace("'84169'","'90669'").replace('[73,15,73,15]','[76,15,76,15]').replace('actual955','actual961').replace('Actual955','Actual961').replace('fixed955','fixed961').replace('Fixed accepted observation955','Fixed bounded observation961').replace('old948 unresolved settlement retained','missing BA body retained').replace('>956','>962').replace('released956','released962').replace('HP73 MP15','HP76 MP15').replace('prior_epoch=955','prior_epoch=961')
s=s.replace('original_snapshots_modified=False,authorization_granted=False)', 'original_snapshots_modified=False,authorization_granted=False,historical_missing_BA_preserved=True,historical_full_RX_payload_coverage=False)')
(R/'var/t1757/reentry_assets.py').write_text(s)
paths=['var/t1754-growth01/report.json','var/t1754-growth01/packets.ndjson','var/t1754-growth01/execution-sources.tar.gz','var/t1754/root-audit.json','var/t1754/root-replay/postfailure-replayed.json','var/t1754-lease01.json']
sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
(R/'var/t1757/pins.json').write_text(json.dumps({p:sha(p)for p in paths},indent=2)+'\n')
s=(R/'var/t1749/entry_after_fresh.py').read_text().replace('t1749','t1757').replace('T1749','T1757');a=s.index('PINS=');b=s.index('\nfor path,want',a);s=s[:a]+'PINS='+repr({p:sha(p)for p in ('var/t1757/reentry_assets.py','var/t1757/pins.json')})+s[b:];(R/'var/t1757/entry_after_fresh.py').write_text(s)
