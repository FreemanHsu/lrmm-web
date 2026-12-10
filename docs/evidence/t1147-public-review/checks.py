"""Finite production API and fixture check only; no browser harness execution."""
import hashlib,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web');OUT=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT/'tests/unit'),str(ROOT/'tests/browser'),str(ROOT/'gateway')]
paths=['gateway/standalone.py','gateway/pet_equipment_session.py','gateway/pet_unequip_intent.py','web/world-player.js','web/index.html','web/pet-unequip-ui.js','web/pet-equipment-ui.js','web/live-connection.js','web/inventory-transfer-ui.js','web/shop-ui.js','web/npc-ui.js','web/pet-ui.js','web/gameplay-ui.js','web/play-shell.css','scripts/test.sh','tests/unit/test_pet_unequip_dispatch.py','tests/browser/test_pet_unequip_offline.py','docs/tasks/T1142-pet-unequip-shared-contract.md']
h=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
before={n:h(ROOT/n) for n in paths}
import test_pet_unequip_offline as offline
f=offline.fixture()
assert [s['operation']['status'] for s in f['stages']]==['pending','pending','pending','confirmed']
assert len(f['pets'])==8 and f['pets']['1:5']['equipment_items'][0]==3709
assert f['stages'][-1]['operation']['observations']['inventory']['item']==f['item']
assert f['item']['option']==3 and f['stages'][-1]['operation']['hidden_source_fields_verified'] is False
(OUT/'synthetic_fixture.json').write_text(json.dumps(f,ensure_ascii=False)+'\n')
suite=unittest.defaultTestLoader.loadTestsFromName('test_pet_unequip_dispatch')
result=unittest.TextTestRunner(verbosity=2).run(suite)
after={n:h(ROOT/n) for n in paths}
assert before==after,'reviewed source changed during check'
(OUT/'source-sha256.json').write_text(json.dumps(before,indent=2)+'\n')
print(json.dumps({'fixture':'actual_lifecycle_and_intent_generated_synthetic_four_stages','browser_executed':False,'api_tests':result.testsRun,'sources_stable':before==after}))
raise SystemExit(0 if result.wasSuccessful() else 1)
