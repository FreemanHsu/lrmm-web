"""Only frozen880 providers from isolated var; no product-source replacement."""
import hashlib,json,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.dont_write_bytecode=True
DEP=ROOT/'var/t1315-dependency';expected=json.loads((ROOT/'var/t1315/dependency-sha256.json').read_text())
for name,sha in expected.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha
sys.path[:0]=[str(DEP),str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
import enchant_profiles,enchant_purchase_profiles
assert Path(enchant_profiles.__file__).parent==Path(enchant_purchase_profiles.__file__).parent==DEP
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_refined_accuracy_assets','test_refined_attack_assets','test_refined_evasion_assets','test_refined_strength_assets','test_refined_agility_assets'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
for name,sha in expected.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha
raise SystemExit(not result.wasSuccessful())
