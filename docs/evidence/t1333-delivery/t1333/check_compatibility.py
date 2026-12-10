from pathlib import Path
import json,sys,subprocess
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'gateway'))
from enchant_profiles import enchant_capabilities
from enchant_purchase_profiles import profiles
old=json.loads((root/'var/t1333/old-profiles.json').read_text())
assert enchant_capabilities()['profiles'][:8]==old['capabilities']['profiles']
p=profiles();del p['881'];assert p==old['purchase_profiles']
for name in ('gateway/equipment_enchant.py','gateway/equipment_enchant_session.py','gateway/standalone.py','gateway/shop_purchase.py','gateway/shop_purchase_session.py'):
 assert (root/name).read_bytes()==subprocess.check_output(['git','show','05aa53f284de063e8af88c0a7f162c07d29fdc69:'+name],cwd=root)
print('Full old eight capability objects and all old purchase objects equal; five shared source files byte-identical to base.')
