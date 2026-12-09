import sys,json,hashlib,importlib.util
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
sys.dont_write_bytecode=True
ROOT=Path('/Users/jun/Repos/lrmm-web')
sys.path[:0]=[str(ROOT/'tests/browser'),str(ROOT/'gateway')]
spec=importlib.util.spec_from_file_location('t1098_patched_offline',Path(__file__).parent/'patched_driver.py');d=importlib.util.module_from_spec(spec);spec.loader.exec_module(d)
r=json.loads((ROOT/'var/t1090-pet18-other-actual01/report.json').read_text());a=next(q['state'] for q in r['steps'] if q['step']=='failed_current')
results=[]
def check(name,offset=None,*,same=False,flag=True,self_pet=True,mp=False,expect=True):
 b=deepcopy(a);b['epoch']+=not same;b['bridge_ms']+=1
 if offset is not None:
  p=b['world']['pets']['1:1'];raw=bytearray.fromhex(p['origin']['record_hex']);raw[offset]^=1
  p['origin']['record_hex']=raw.hex();p['origin']['raw_hash']=hashlib.sha256(raw).hexdigest()
 if mp:b['world']['pets']['1:1']['stats'][11]-=1
 x=SimpleNamespace(report={},save=lambda:None);before=deepcopy(a);after=deepcopy(b)
 try:
  d.positive_compare(x,a,b,name,before_key='0:0',after_key='0:0',self_pet=self_pet,allow_cross_entry_packet_fields=flag)
  passed=True
 except (AssertionError,ValueError):passed=False
 assert passed==expect,(name,passed,expect)
 assert a==before and b==after,'Input/raw mutated'
 record=x.report['positive_asset_observations'][name]
 if offset is not None and self_pet:
  assert record['pet_wire_changes'][0]['offsets']==[offset]
 results.append({'case':name,'accepted':passed,'expected':expect,'inputs_unmodified':True})
check('cross_entry96',96)
check('cross_entry99',99)
check('default_strict96',96,flag=False,expect=False)
check('same_entry96',96,same=True,expect=False)
check('protected92',92,expect=False)
check('address0',0,expect=False)
check('other_byte100',100,expect=False)
check('decoded_otherMP',96,mp=True,expect=False)
check('not_self_mode',96,self_pet=False,expect=False)
print(json.dumps(results,indent=2))
