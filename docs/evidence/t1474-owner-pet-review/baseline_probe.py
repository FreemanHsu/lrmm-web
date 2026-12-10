"""In-memory old-method contrast only; never restore public source files."""
import ast
from pathlib import Path
import unittest
from unittest.mock import patch
import probe
import pet_heal_session
p=Path(__file__).with_name('baseline-pet-heal.py')
tree=ast.parse(p.read_text())
cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='PetHealSession')
method=next(n for n in cls.body if isinstance(n,ast.AsyncFunctionDef) and n.name=='cast_pet_heal')
module=ast.Module(body=[method],type_ignores=[]);ast.fix_missing_locations(module)
ns=dict(vars(pet_heal_session));exec(compile(module,str(p),'exec'),ns)
with patch.object(pet_heal_session.PetHealSession,'cast_pet_heal',ns['cast_pet_heal']):
    suite=unittest.defaultTestLoader.loadTestsFromName('OldHistoryRace.test_new_history_after_queue_with_cache_cleared_and_last_overwritten',probe)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() else 1)
