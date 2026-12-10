"""Finite offline model/helper composition; no root wrapper or live main."""
from pathlib import Path
import hashlib,importlib.util,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
DEP=ROOT/'var/t1316-dependency'
PINS={'enchant_profiles.py': '6e8e1d60c4647278ab3006fb001fe40ced70303ab8139f4f977d8476b9c9939e', 'enchant_purchase_profiles.py': 'af6b1df20544eb606a7e23f40f853d35ca36215f5431f97b5e44babcb24976d6', 'refined_attack_assets.py': '59041a485d6d51dabf9828ce82e3ce368c576bf9cd0532e3ea63508be2f9a026', 'test_refined_accuracy_assets.py': '3e709ef6ff9a0e13bac37bd65df9b65432d48afd112694150c9bad13249938e5'}
for name,sha in PINS.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tools')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec)
 sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
# Explicit cached modules survive tests/_paths reordering without baseline fallback.
for name in ('enchant_profiles','enchant_purchase_profiles','refined_attack_assets'):load(name,DEP/(name+'.py'))
f=load('t1315_fixture',DEP/'test_refined_accuracy_assets.py')
before,after,records=f.acquired();f.check(before,before,after,records)
p=f.prepared();out,record=f.enchant(p);f.check(p,p,out,[record],mode='prepared')
print('Frozen T1315 acquisition and prepared real-model fixtures accepted',flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_refined_accuracy_live','test_refined_attack_live','test_refined_evasion_live','test_refined_strength_live','test_refined_agility_live'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
for name,sha in PINS.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
raise SystemExit(0 if result.wasSuccessful() else 1)
