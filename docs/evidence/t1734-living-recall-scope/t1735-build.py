from pathlib import Path
import json,hashlib
R=Path.cwd();D=R/'var/t1735';sha=lambda p:hashlib.sha256((R/p).read_bytes()).hexdigest()
base=(R/'var/t1707/reentry_assets.py').read_text();after=(R/'var/t1713/entry_after_fresh.py').read_text()
(D/'original-t1707.py').write_text(base);(D/'original-t1713.py').write_text(after)
body=base[:base.index('def load_reference():')]
body=body.replace('Fixed accepted actual939 -> fresh023 active208. No auth/sender; strict HP180.','Fixed observed actual948 -> fresh023 active208. No auth/sender; strict75/17; unresolved settlement retained.')
body=body.replace("CASE='var/t1703-growth01'","CASE='var/t1730-growth01'").replace("AUDIT='var/t1703/root-audit.json'","AUDIT='var/t1730/root-audit.json'").replace("LEASE='var/t1703-lease01.json'","LEASE='var/t1730-lease01.json'").replace('var/t1707/reentry_assets.py','var/t1735/reentry_assets.py').replace('var/t1707/pins.json','var/t1735/pins.json')
body=body.replace("active['level']==20 and active['stats'][10:14]==[180,58,182,58] and active['experience']=='75069'","active['level']==21 and active['stats'][10:14]==[75,17,196,60] and active['experience']=='82869'")
body=body.replace('Fixed actual939 active208 HP180/MP58/XP75069','Fixed actual948 active208 Lv21 HP75/MP17/XP82869')
(D/'reentry_assets.py').write_text(body)
paths=[p for p in json.loads((R/'var/t1707/pins.json').read_text())if p.startswith(('gateway/','tests/'))]
paths+=['var/t1707/reentry_assets.py','var/t1713/entry_after_fresh.py','var/t1735/original-t1707.py','var/t1735/original-t1713.py']
paths+=['var/t1730-growth01/'+n for n in ('report.json','packets.ndjson','growth-safe-events.json','execution-sources.tar.gz')]
paths+=['var/t1730/root-audit.json','var/t1730/root-replay/replayed.json','var/t1730/root-replay/audit.py','var/t1730-lease01.json','var/t1730/collect_failed_events.py','var/t1730/growth_root.py']
paths+=['var/t1730/post-failure-review/'+n for n in ('collection.json','growth-safe-events.json','growth_journal_boundary.json')]
paths+=['var/t1732/'+n for n in ('audit.json','REVIEW.md','replayed.json','manifest.json')]
r=json.loads((R/'var/t1730-growth01/report.json').read_text());paths+=list(r['opaque_evidence_sha256'])
(D/'pins.json').write_text(json.dumps({p:sha(p)for p in sorted(set(paths))},indent=2)+'\n')
