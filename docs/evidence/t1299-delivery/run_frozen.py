"""Finite offline composition. No browser, HTTP, root wrapper or live main."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys
import unittest

ROOT=Path(__file__).resolve().parents[2]
DEP=ROOT/'var/t1299-dependency'
PINS={
 'enchant_profiles.py':'7d5ab09ec6e88c4ebc48150a6e6247de7c92b71ef5941922f8c49cec425e0b1d',
 'enchant_purchase_profiles.py':'ab2365b97bef3819d7c1f7e3e53a28511a6f13366b773eaec426a39dce507d24',
 'refined_attack_assets.py':'9092d650701007a39ce8d04a9d4807471b438e873307c74ea885e7b0efc9b70b',
 'test_refined_agility_assets.py':'ceadfa58070126483d431e59896a53e76947d8c80562bab37c52e6cf7c64d206'}
for name,sha in PINS.items():
 assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway'),str(ROOT/'tools')]
# Explicit cached modules prevent tests/_paths from selecting the baseline helper.
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path)
 mod=importlib.util.module_from_spec(spec);sys.modules[name]=mod;spec.loader.exec_module(mod);return mod
for name in ('enchant_profiles','enchant_purchase_profiles','refined_attack_assets'):
 load(name,DEP/(name+'.py'))
f=load('t1298_fixture',DEP/'test_refined_agility_assets.py')
before,after,records=f.acquired();f.check(before,before,after,records)
p=f.prepared();out,record=f.enchant(p);f.check(p,p,out,[record],mode='prepared')
print('Frozen T1298 actual-model acquisition and prepared fixtures accepted',flush=True)
suite=unittest.defaultTestLoader.loadTestsFromNames([
 'test_refined_agility_live','test_refined_attack_live','test_refined_evasion_live','test_refined_strength_live'])
result=unittest.TextTestRunner(verbosity=2).run(suite)
for name,sha in PINS.items():assert hashlib.sha256((DEP/name).read_bytes()).hexdigest()==sha,name
raise SystemExit(0 if result.wasSuccessful() else 1)
