"""Finite offline composition; no root wrapper, browser or live main."""
from pathlib import Path
import hashlib,importlib.util,sys,unittest
ROOT=Path(__file__).resolve().parents[2]
DEP=ROOT/'var/t1335-dependency'
PINS={'enchant_profiles.py': 'ed068fbda2db628a681db5b9f4bb4d1a2ea6d5f8cba2f10564e5e998d0a577c8', 'enchant_purchase_profiles.py': '27d2b7dde23cdcc6c1e964bd9060fdb770da69231bd07dc4a689978b34f898e6', 'refined_attack_assets.py': '96d201e517e0f5da0df69153746a8f735c8cfe5a7d6be5713c221052d596cb9c', 'test_refined_wisdom_assets.py': 'a967e20fe61dadf34e2145971deb8d2a92b4a94b27ee7e3f82b75eaee0fe819a'}
for name,sha in PINS.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tools')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);mod=importlib.util.module_from_spec(spec)
 sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
# Explicit cache registration prevents _paths from selecting baseline dependencies.
for name in ('enchant_profiles','enchant_purchase_profiles','refined_attack_assets'):load(name,DEP/(name+'.py'))
f=load('t1334_fixture',DEP/'test_refined_wisdom_assets.py')
before,after,records=f.acquired();f.check(before,before,after,records)
p=f.prepared();out,record=f.enchant(p);f.check(p,p,out,[record],mode='prepared')
print('Frozen T1334 actual-model acquisition/prepared fixtures accepted',flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames(['test_refined_wisdom_live','test_refined_attack_live','test_refined_evasion_live','test_refined_strength_live','test_refined_agility_live','test_refined_accuracy_live'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
for name,sha in PINS.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
raise SystemExit(0 if result.wasSuccessful() else 1)
