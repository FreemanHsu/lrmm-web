from pathlib import Path
import sys,json
R=Path.cwd();sys.path[:0]=[str(R/'tests/unit'),str(R/'tests/browser'),str(R/'gateway')]
from test_slot2_completed_growth_reference import config,CASES
cfg=config(next(c for c in CASES if c[1]=='t1758'))
(R/'var/t1759/reference.json').write_text(json.dumps(cfg,indent=2)+'\n')
s=(R/'var/t1753/reentry_assets.py').read_text().replace('actual959','actual964').replace('t1753','t1759').replace(' / CONFIG).read_text()))',' / CONFIG).read_text()), flow=\'recall_only\')')
assert "flow='recall_only'"in s
(R/'var/t1759/reentry_assets.py').write_text(s)
