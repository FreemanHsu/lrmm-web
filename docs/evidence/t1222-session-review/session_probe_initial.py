"""Finite actual Standalone dispatcher checks using existing synthetic fixtures."""
import ast, copy, hashlib, json, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[2]; OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'gateway')]
tempfile.tempdir=str(OUT/'temp')
import standalone,synergy_upgrade_session
import test_synergy_upgrade_session as new
import test_equipment_enchant_session as old
FILES=['gateway/synergy_upgrade_session.py','gateway/standalone.py','gateway/inventory_history.py','gateway/synergy_upgrade.py','tests/unit/test_synergy_upgrade_session.py','tests/unit/test_equipment_enchant_session.py']
def hashes():return {p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in FILES}
def method(path,name,namespace):
    tree=ast.parse(path.read_text()); node=next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name)
    scope=dict(namespace);exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope);return scope[name]
class Reverse(old.EquipmentEnchantSessionTests):
    async def test_late_kind2_preserves_old_enchant_conflict(self):
        await self.use()
        await self.b.on_packet(self.update(19,dict(self.target,option=2,option_level=1)),100)
        self.assertEqual(self.result()['status'],'conflict')
        result=copy.deepcopy(self.result());history=copy.deepcopy(self.b._inventory_previous)
        await self.b.on_packet(bytes.fromhex('c4000213'),101)
        self.assertEqual(self.result(),result);self.assertEqual(self.b._inventory_previous,history)
        self.assertEqual(len(self.sent),1)
NAMES=['test_request_lock_and_actual_writer_revalidate','test_late_cross_kind_preserves_conflict']
def run(name,original=False):
    suite=unittest.TestSuite(new.SynergyUpgradeSessionTests(n) for n in NAMES)
    if not original:suite.addTest(Reverse('test_late_kind2_preserves_old_enchant_conflict'))
    with (OUT/(name+'.log')).open('w') as log:
        result=unittest.TextTestRunner(stream=log,verbosity=2).run(suite)
    return dict(run=result.testsRun,failures=[n.id() for n,_ in result.failures],errors=[n.id() for n,_ in result.errors],successful=result.wasSuccessful())
before=hashes()
with patch.object(synergy_upgrade_session.SynergyUpgradeSession,'_synergy_idle',method(OUT/'draft01/synergy_upgrade_session.py','_synergy_idle',vars(synergy_upgrade_session))),patch.object(standalone.StandaloneBridge,'on_packet',method(OUT/'draft01/standalone.py','on_packet',vars(standalone))):
    original=run('original-session01',True)
current=run('current-session01')
after=hashes()
result=dict(scope='Real Standalone methods, real pure models, existing synthetic transport fixtures; no network, no live result, no full suite',original=original,current=current,source_before=before,source_after=after,source_stable=before==after)
(OUT/'session-probe01.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
assert original['run']==2 and len(original['failures'])==2 and not original['errors'],original
assert current['successful'] and before==after,result
