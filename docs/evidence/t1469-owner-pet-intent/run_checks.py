"""Load the isolated candidate, then ordinary test module; no product mutation."""
import importlib.util
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tests/unit'))
spec=importlib.util.spec_from_file_location('owner_pet_positive_intent',
    ROOT/'var/t1469/gateway/owner_pet_positive_intent.py')
m=importlib.util.module_from_spec(spec);sys.modules[spec.name]=m;spec.loader.exec_module(m)
spec=importlib.util.spec_from_file_location('test_owner_pet_positive_intent',
    ROOT/'var/t1469/tests/unit/test_owner_pet_positive_intent.py')
t=importlib.util.module_from_spec(spec);spec.loader.exec_module(t)
result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(t))
raise SystemExit(not result.wasSuccessful())
