"""One read-only transfer receipt across automatic recovery, never a retry log."""
from copy import deepcopy
from inventory_transfer import InventoryTransfer
from ordinary_pickup import OrdinaryPickup
from consumables import StatItemUse
from dye_item import DyeItemUse
from equipment_enchant import EquipmentEnchant
from synergy_upgrade import SynergyUpgrade
from pet_stat_consumables import PetStatItemUse


class InventoryHistory:
 def init_inventory_history(self):
  self._inventory_previous=None
  self._inventory_history_context=None

 def inventory_history_owner(self):
  player=(self.world or {}).get('player',{})
  character=getattr(self.client,'character',None) or {}
  name,slot=player.get('name'),character.get('slot')
  if not isinstance(name,str) or not name or type(slot)is not int or not 0<=slot<=255:return None
  if character.get('name')!=name:return None
  return name,slot

 def start_inventory_history(self,operation):
  owner=self.inventory_history_owner()
  self._inventory_history_context=(operation,self.epoch,owner) if isinstance(operation,(InventoryTransfer,OrdinaryPickup,StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) and owner else None

 def remember_inventory_history(self,operation,result):
  context=self._inventory_history_context
  uncertain=result.get('status') in ('unconfirmed','conflict') or isinstance(operation,OrdinaryPickup) and result.get('recovery_required') is True
  if not context or context[0] is not operation or not uncertain:return
  # The first terminal receipt is immutable even if later snapshots match.
  if self._inventory_previous and self._inventory_previous[1]['original_epoch']==context[1] and self._inventory_previous[1]['operation']['request_id']==result['request_id']:return
  self._inventory_previous=(context[2],dict(original_epoch=context[1],prior_session=True,operation=deepcopy(result)))

 def restore_inventory_history(self):
  self.world['inventory_previous']=None
  previous=self._inventory_previous
  if previous:
   if previous[0]!=self.inventory_history_owner():
    self._inventory_previous=None
   elif previous[1]['original_epoch']<self.epoch:
    self.world['inventory_previous']=deepcopy(previous[1])
  self._inventory_history_context=None
