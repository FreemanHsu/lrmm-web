"""Offline two-flow probe; argument is the already-integrated T1167 helper path."""
import sys, hashlib, tempfile
from pathlib import Path
from unittest.mock import patch
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'tests/unit'),str(root/'gateway'),str(root/'tests/browser')]
import test_refined_attack_live as t
helper=Path(sys.argv[1]).resolve()
assert hashlib.sha256(helper.read_bytes()).hexdigest()=='d7140c19ad7b3048dc4c1483770572fbd0c0d2b4f6efd35b4db9a6453620e7f2'
sys.path.append(str(helper.parent))
import refined_attack_assets
for prepared in (False,True):
 with tempfile.TemporaryDirectory() as folder:
  raw=Path(folder)/'raw';raw.write_text('');x=t.Owned(t.fresh(prepared=prepared),raw)
  with patch.object(t.d,'refined_entry_proof',return_value={'fixture_entry_mock':True}),patch.object(t.d,'source_hashes',return_value={}),patch.object(t.d,'npc',return_value=x.s['world']['entities']['5:8']):
   (t.d.run_refined_prepared if prepared else t.d.run_refined_acquisition)(x,raw,0)
  print('prepared',prepared,'requests',[r['path'] for r in x.report['requests']],'real_asset_observations',len(x.report['refined_asset_observations']))
