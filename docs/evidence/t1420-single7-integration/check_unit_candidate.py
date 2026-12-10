"""Offline dependency injection only; candidate test itself has normal imports."""
from pathlib import Path
import importlib.util,sys,unittest
ROOT=Path(__file__).resolve().parents[2];sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
def load(name,path):
 spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
load('counter_learning_assets',ROOT/'var/t1420/counter_learning_assets.py')
m=load('test_counter_learning_seven',ROOT/'var/t1420/test_counter_learning_seven_unit.py')
suite=unittest.defaultTestLoader.loadTestsFromModule(m)
assert suite.countTestCases()==5,'Do not duplicate old imported test classes'
r=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if r.wasSuccessful() else 1)
