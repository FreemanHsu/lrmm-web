"""T1513 narrow7/5 adoption adapter; original T1482 compare/recover unchanged."""
from pathlib import Path
from copy import deepcopy
import importlib.util,hashlib
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'var/t1482/completed_assets.py'
assert hashlib.sha256(P.read_bytes()).hexdigest()=='38713403ba07662f7d4a879b10941c1d0ef6baa897412d5c357d1199bef0df56'
s=importlib.util.spec_from_file_location('t1513_original_completed',P);base=importlib.util.module_from_spec(s);s.loader.exec_module(base)
from owner_pet_positive_assets import OwnerPetPositiveAssets
compare=base.compare
class CompletedOwnerPetAssets(base.CompletedOwnerPetAssets):
 def __init__(self,*args,**kwargs):
  receipt=kwargs['receipt']
  base.require(type(receipt.get('skill'))is int and type(receipt.get('level'))is int and receipt['skill']==7 and receipt['level']==5,'Only actual completed7/5 receipt')
  super().__init__(*args,**kwargs)
 def _adopt(self,fresh,rows,start):
  self.guard=OwnerPetPositiveAssets(fresh,rows,skill=7,level=5)
  self.guard._requests=self._http
  self.entry_start=deepcopy(start)
