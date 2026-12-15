"""Loopback web gateway owning its own game session; no Windows/native relay."""
import asyncio,copy,base64,contextlib,json,time,struct
from pathlib import Path
from bridge import AttackTargetRejected,Bridge,HTTP_PORT,ROOT,now
from settings import WEB,RUNTIME
from client import GameClient,ProtocolError,LoginRejected,AccountRejected
from entry import map_entry,pet_entry,entity_entry,npc_dialog,entity_motion
from remote_presence import VISIBLE_SLOTS,capture_allowed,remote_equipment_delta
from protocol import movement,decode_update
from gameplay import remote_skill_observation,inventory_entry,inventory_delta,ground_entry,attack_request,attack_event
from gameplay import observe_combat_entry,bind_combat_actor,bind_attack_event,incoming_miss,counter_context
from equipment import equipment_event
from skills import skill_list,skill_points
from skill_packet_capture import skill_capture
from battle_feedback import decode_battle_feedback
from skill_cast import skill_broadcast
from area_broadcast import remote_area_observation
from skill_learning import learned_skill
from shop import gold_update
from area_damage_session import AreaDamageSession
from pet_heal_profiles import profile as pet_heal_profile
from owner_pet_positive_intent import PROFILE as OWNER_PET_POSITIVE_PROFILE, owner_pet_positive_profile
from owner_snatcher_verified import profile as owner_snatcher_profile
from owner_cleanse_verified import profile as owner_cleanse_profile
from fireball_profiles import profile as fireball_profile
from monster_stun_profiles import profile as monster_stun_profile
from owner_weaken_verified import profile as owner_weaken_profile
from owner_bind_verified import profile as owner_bind_profile
from area_stun_profiles import profile as area_stun_profile
from area_heal_profiles import profile as area_heal_profile
from area_damage_profiles import profile as area_damage_profile
from self_effect_profiles import profile as self_effect_profile
from owner_speed_verified import profile as owner_speed_profile
from owner_haste_verified import profile as owner_haste_profile
from evasion_profile import profile as evasion_profile
from skill_effect_session import SkillEffectSession
from shop_session import ShopSession,shop_capabilities
from npc300_guidance_session import NPC300GuidanceSession
from quest_action_profile import menu_allowed
from skill_learning_profiles import profile as skill_learning_profile,paths as skill_learning_paths
from skill_allocation import allocation_result
from skill_allocation_profiles import profile as skill_allocation_profile
from player_growth import player_growth_notice,level_alarm
from equipment_profiles import profile as equipment_profile, hero_mask as equipment_hero_mask
from pet_equipment_profiles import profile as pet_equipment_profile
from shop_sale_price import profile as shop_sale_price
from inventory_ops import InventoryMove,move_request
from inventory_transfer_profiles import transfer_capability
from inventory_transfer import InventoryTransfer
from inventory_transfer_session import InventoryTransferSession
from inventory_history import InventoryHistory
from consumables import HpItemUse,hp_use_request,StatItemUse
from dye_item import DyeItemUse,character_color
from dye_profiles import dye_profiles
from dye_item_session import DyeItemSession
from equipment_enchant import EquipmentEnchant,enchant_result
from equipment_enchant_session import EquipmentEnchantSession
from synergy_upgrade import SynergyUpgrade,synergy_result,synergy_capability,synergy_capabilities
from synergy_upgrade_session import SynergyUpgradeSession
from enchant_profiles import enchant_capability,enchant_capabilities
from stat_item_session import StatItemSession,capabilities as consumable_capabilities
from pet_stat_session import PetStatItemSession,capabilities as pet_consumable_capabilities
from pet_stat_consumables import PetStatItemUse
from chat_session import ChatSession
from social_party_session import SocialPartySession
from guild_charter import Charter, GuildCharter
from guild_members import GuildMembers
from guild_admission import pin as admission_pin
from player_trade_session import PlayerTradeSession
from hero_revival_session import HeroRevivalSession
from return_scroll_session import ReturnScrollSession
from pet_target_session import PetTargetSession
from pet_positive_session import PetPositiveSession
from pet_positive_skill import profile as pet_positive_profile
from npc import npc_request,system_message
from dialogs import DialogSession
from npc_policy import POLICY,capabilities,field_read_current,trial_page_current,TRIAL_READS
from npc_policy import INQUIRIES, inquiry_choices, inquiry_route
from region_travel import prepare_travel,arrival_matches,project_region_menu
from fare_session import FARES, FareSession
from trial_gift import TrialGift
from kelly_quest import KellyQuest
from profession_live import ProfessionLive, mentor_read, mentor_error
from navigation_blocks import apply_npc_block
from pet_snapshot import PetSnapshot
from owner_pet_session import OwnerPetSession
from pet_pocket_move_session import PetPocketMoveSession
from pet_revive_session import pet_revive_capabilities
from pet_synthesis_session import pet_synthesis_capabilities
from pet_synthesis_execution_session import PetSynthesisExecutionSession
from pet_synthesis_journal import SynthesisJournal
from quest_action_journal import QuestActionJournal
from pet_revive_scroll_session import PetReviveScrollSession
from pet_revive_price import quote as pet_revive_price
from pet_synthesis_recipes import synthesis_profile
from quest_session import QuestSession
from character_selection_session import CharacterSelectionSession
from character_creation_session import CharacterCreationSession,CreationNotSubmitted
from owner_move_plan import build_owner_move_plan
from core_pickup import CorePickup,core_pickup_request
from ordinary_pickup import OrdinaryPickup
from ordinary_pickup_session import OrdinaryPickupSession
from movement_guard import reported_near
from map_collision import MapCollisionSession
from starter_reward_snapshot_adapter import StarterRewardSnapshotAdapter
from starter_reward_session import StarterRewardSession
from storage_item_session import StorageItemSession
from storage_purchase_session import StoragePurchaseSession
from storage_gold_session import StorageGoldSession
from storage_pet_session import StoragePetSession
from owner_motion_commands import OwnerMotionCommands
from selected_move_plan import build_selected_move_plan
from subset_move_plan import build_subset_move_plan

# These sections precede the original client's map-loaded 0x69 acknowledgment.
REQUIRED={0x66,0x68,0x4a,0x46,0x44,0xce}
class StandaloneBridge(PetPositiveSession,PetTargetSession,ReturnScrollSession,HeroRevivalSession,ChatSession,SocialPartySession,PlayerTradeSession,PetStatItemSession,SynergyUpgradeSession,EquipmentEnchantSession,DyeItemSession,StatItemSession,PetSynthesisExecutionSession,OrdinaryPickupSession,StoragePetSession,StorageGoldSession,StoragePurchaseSession,StorageItemSession,MapCollisionSession,StarterRewardSession,StarterRewardSnapshotAdapter,PetReviveScrollSession,QuestSession,PetPocketMoveSession,CharacterCreationSession,CharacterSelectionSession,OwnerPetSession,InventoryHistory,InventoryTransferSession,NPC300GuidanceSession,ShopSession,SkillEffectSession,AreaDamageSession,Bridge):
 def __init__(self,capture_packets=False):
  super().__init__();self.log=RUNTIME/'standalone-events.ndjson'
  self.epoch=0;self.phase='offline';self.world=None;self.client=None;self.runner=None
  self.desired=False;self.ready=False;self.retry=0;self.seen=set();self.loaded=False;self.entry_generation=0
  self.packet_counts={};self.fault_until=0;self.request_lock=asyncio.Lock();self.move_timeout=None
  self.dropped_old_updates=0;self.characters=[];self.last_connection_close=None
  self.transition=None;self.transitions=[];self.dialog=None;self.dialog_session=DialogSession()
  self.capture_packets=capture_packets
  self.inventory_intent=None;self.inventory_requests={}
  self.init_ordinary_pickup()
  self.init_inventory_history();self.init_character_selection()
  self.init_character_creation(WEB/"character-name-policy"/"character-name-policy.json",RUNTIME/"character-creation-journal.json")
  self.pet_snapshot=PetSnapshot();self.skill_change_resync=False;self.init_skill_session();self.init_skill_effects();self.init_owner_pet_session()
  self.init_quest_session();self.init_map_collision();self.init_storage_session()
  self.init_starter_snapshot_adapter();self.starter_snapshot_error=None
  self.synthesis_journal=SynthesisJournal(RUNTIME/'pet-synthesis-journal.json')
  self.quest_action_journal=QuestActionJournal(RUNTIME/'quest-action-journal.json')
  self.gold_context=None;self.init_shop_session();self.init_shop_purchase();self.init_pet_summon_session();self.init_pet_revive_session();self.init_pet_synthesis_session()
  self.motion_proof=True;self.motion_seen_targets=set();self.motion_refresh=None;self.motion_attack_tainted=False
  self._attack_target_identity=None
  self.owner_motion_commands=OwnerMotionCommands();self.owner_motion_context=None
  self.init_starter_reward_session(RUNTIME/'starter-reward-journal.json',directory=RUNTIME/'starter-reward-characters')
  self.init_quest_handoff(RUNTIME/'tree-handoff-journal')
  synthesis_epoch=max((row['receipt']['epoch'] for row in self.synthesis_journal.slots.values()),default=0)
  self.epoch=max(self.epoch,self.starter_reward_epoch_high_water,self.quest_handoff_epoch_high_water,synthesis_epoch,self.quest_action_journal.epoch)
  if self.epoch>0:self.advance_owned_epoch()
  self._starter_reward_last_summary=copy.deepcopy(self.starter_reward_summary())
  self.social_allowed_names=frozenset()
  self.local_chat_enabled=False
  self.init_chat_session()
  self.init_social_party()
  self.charter=GuildCharter(RUNTIME/'guild-charter-journal.json')
  self.guild_members=GuildMembers(RUNTIME/'guild-duty-journal.json')
  self.init_player_trade(RUNTIME/'player-trade-journal.json')
  self.profession=ProfessionLive(RUNTIME/'profession-journal.json')
  self.fare=FareSession(RUNTIME/'fare-journal.json')
  self.trial=TrialGift(RUNTIME/'trial-gift-journal.json')
  self.kelly=KellyQuest(RUNTIME/'kelly-quest-journal.json')
  self.init_hero_revival()
  self.init_return_scroll()
  self.init_pet_target();self.init_pet_positive()
  self.init_stat_item_delays()
 def advance_owned_epoch(self):
  self.advance_starter_reward_epoch();self.advance_quest_handoff_epoch()
 def _hero_revival_other_idle(self):
  # Death ends local movement/combat, but never bypasses pending asset owners.
  self.check_return_scroll_idle();self.check_pet_target_idle();self.check_pet_positive_idle()
  self.check_skill_idle();super().check_shop_idle();self.check_pet_summon_idle();self.check_pet_revive_idle();self.check_pet_synthesis_idle();self.check_starter_reward_idle();self.check_storage_idle()
  if (self.inventory_intent is not None or self.world['pickup_pending']
      or self.dialog_session.pending is not None or self.dialog_session.uncertain):
   raise ValueError('请先等待物品或NPC操作结果同步')
 def _starter_reward_close_menu(self):
  super()._starter_reward_close_menu();self.publish_dialog()
 def _starter_reward_publish(self):
  state=self.starter_reward_summary()
  if state!=getattr(self,'_starter_reward_last_summary',None):
   self._starter_reward_last_summary=copy.deepcopy(state)
   self.emit('starter_reward',state=state)
 def record_starter_snapshot(self,body):
  # This new feature's evidence failure must not roll back authoritative state
  # or interrupt a server-side compound reward/handoff already in progress.
  try:
   if body[0]==0x66:
    self.reset_starter_snapshot_entry(body);self.starter_snapshot_error=None;self.reset_starter_reward_entry()
   elif self.starter_snapshot_error is None:self.observe_starter_snapshot_packet(body)
  except ValueError:
   self.invalidate_starter_snapshot_context();self.starter_snapshot_error='entry_evidence_unavailable'
   self.emit('starter_snapshot_unavailable',reason=self.starter_snapshot_error,opcode=body[0])
 def check_skill_idle(self,*,trade_owner=None):
  self.synthesis_journal.check_idle(self)
  self.fare.check_idle();self.profession.check_idle();self.trial.check_idle();self.kelly.check_idle()
  if trade_owner is None or trade_owner is not getattr(self,'_trade',None):self.check_player_trade_idle()
  self.check_pet_target_idle();self.check_pet_positive_idle()
  super().check_skill_idle()
 def check_shop_idle(self):
  self.fare.check_idle();self.profession.check_idle();self.trial.check_idle();self.kelly.check_idle()
  self.check_player_trade_idle()
  # Historical shop gate is shared by all mutually exclusive asset/actions.
  super().check_shop_idle();self.check_pet_summon_idle();self.check_pet_revive_idle();self.check_pet_synthesis_idle();self.check_starter_reward_idle();self.check_storage_idle();self.check_hero_revival_idle();self.check_return_scroll_idle();self.check_pet_target_idle();self.check_pet_positive_idle()
 def _storage_policy(self,resource,mapid):
  # T461 observed deployment + T459 original native type3 menu. Runtime still
  # requires the actual current kind5 object and the server's acceptance.
  return type(resource) is int and self._storage_locations.get(resource)==mapid and mapid is not None
 _storage_locations={84:'057',86:'060',88:'067',89:'111'}
 _storage_items=(5904,5917,8115)
 _storage_pets=(197,208,278,327,341)
 def storage_capabilities_view(self):
  return {str(resource):{'map':mapid,'open':True,'gold':True,'max_gold':4200000000,'pet_transfer':True,'pet_ids':list(self._storage_pets),'item_ids':list(self._storage_items),'stack_limits':{'8115':999}}
    for resource,mapid in self._storage_locations.items()}
 def _storage_item_policy(self,item):
  # T378/T1797/T494 configuration; original IsStored tests restrict bit0x08.
  return type(item)is int and item in self._storage_items
 def _storage_stack_limit(self,item):
  # T494 three fixed SELECTs: type4/maxCnt999/duration0/type0/restrict262,
  # synergy0. T490 original insertion rules; server still owns both results.
  return 999 if type(item)is int and item==8115 else None
 def _storage_pet_policy(self,resource):
  # T228 + 8H s_monster row 10740 and T519 Store_Hench conditions.
  # Internal bounded support; never take eligibility from the HTTP caller.
  if type(resource)is int and resource in self._storage_pets:
   return dict(duration_type=0,duration=0,restrict_type=2)
  return None
 def _storage_item_before(self,obj):
  before=super()._storage_item_before(obj);source=obj['expected_source']
  limit=self._storage_stack_limit(source['item'])
  if (any(source[k]!=0 for k in ('option','option_level','duration','synergy','synergy_level'))
      or (limit is None and (source['count']!=1 or obj['quantity']!=1))
      or (limit is not None and not 1<=obj['quantity']<=source['count']<=limit)):
   raise ValueError('请选择已支持的普通物品及有效存取数量')
  if not self.world.get('pets_snapshot_complete') or not self._owner_pet_current():
   raise ValueError('请等待宠物资产完整同步')
  return before
 def _storage_item_assets(self):
  assets=super()._storage_item_assets()
  # Stable ownership/origin and equipment are invariant; natural HP/MP updates
  # are not pet transfers and must not create false conflicts.
  assets['pets']={key:{'generation':row['generation'],'origin':row['projection']['origin'],
    'view':{name:row['projection']['view'].get(name) for name in ('resource','storage','slot','variant','equipment_slots','equipment_items')}}
    for key,row in self.owner_pets.snapshot()['records'].items()}
  return assets
 def check_storage_shared_idle(self,*,trade_owner=None):
  # Skip only our own storage lock; check all other shared owners, including
  # movement, at preparation AND the real Connection write guard.
  self.check_return_scroll_idle();self.check_pet_target_idle();self.check_pet_positive_idle();super().check_shop_idle()
  if trade_owner is None:self.check_skill_idle()
  else:self.check_skill_idle(trade_owner=trade_owner)
  self.check_pet_summon_idle();self.check_pet_revive_idle();self.check_pet_synthesis_idle();self.check_starter_reward_idle()
  if (not self.world or self.pending is not None or self.world['combat']['target']
      or self.inventory_intent is not None or self.world['pickup_pending']
      or self.dialog_session.pending is not None or self.dialog_session.uncertain):
   raise ValueError('请先等待移动、战斗及其他操作结束')
 def _pet_summon_other_idle(self):
  super()._pet_summon_other_idle();self.check_pet_revive_idle();self.check_pet_synthesis_idle();self.check_starter_reward_idle();self.check_storage_idle()
 def _starter_reward_other_idle(self):
  self.check_return_scroll_idle();self.check_pet_target_idle();self.check_pet_positive_idle();super()._starter_reward_other_idle();self.check_pet_synthesis_idle()
 def _pet_revive_other_idle(self):
  super()._pet_revive_other_idle();self.check_pet_synthesis_idle();self.check_starter_reward_idle();self.check_storage_idle()
 def _evasion_profile(self):
  return evasion_profile()
 def _monster_stun_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==4]
  return monster_stun_profile(rows[0].get('level')) if len(rows)==1 else None
 def _owner_weaken_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==9]
  return owner_weaken_profile(rows[0].get('level')) if len(rows)==1 else None
 def _owner_bind_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==10]
  return owner_bind_profile(rows[0].get('level')) if len(rows)==1 else None
 def _area_damage_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==13]
  return area_damage_profile(rows[0].get('level')) if len(rows)==1 else None
 def _area_heal_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==12]
  return area_heal_profile(rows[0].get('level')) if len(rows)==1 else None
 def _area_stun_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==11]
  return area_stun_profile(rows[0].get('level')) if len(rows)==1 else None
 def _pet_positive_profile(self,caster):
  # T1015 current fixed27-column18/3 +278 race5 matched original T923.
  # Deployment-bound permission; not arbitrary runtime skills/configuration.
  return pet_positive_profile(caster)
 def _owner_cleanse_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==25]
  return owner_cleanse_profile(rows[0].get('level')) if len(rows)==1 else None
 def _owner_snatcher_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==5]
  return owner_snatcher_profile(rows[0].get('level')) if len(rows)==1 else None
 def _fireball_profile(self):
  world=self.world or {}
  if world.get('skills_snapshot_complete') is not True or type(world.get('skills')) is not list:return None
  rows=[row for row in world['skills'] if type(row) is dict and type(row.get('skill')) is int and row['skill']==8]
  return fireball_profile(rows[0].get('level')) if len(rows)==1 else None
 def _pet_heal_profile(self):
  return pet_heal_profile()
 def _owner_pet_positive_profile(self):
  # T1466 adds relation2/own-pet semantics to the already trusted T697 row.
  # A self capability alone is not permission for arbitrary targets/levels.
  value=self_effect_profile(2,7)
  expected=dict(skill=2,level=7,target='self',mp_cost=60,effect=2,cooldown_ms=4500,duration_ms=4500)
  if (type(value)is not dict or value.keys()!=expected.keys()
      or any(type(value[k])is not type(v)or value[k]!=v for k,v in expected.items())):return None
  return copy.deepcopy(OWNER_PET_POSITIVE_PROFILE)
 def _owner_pet_positive_profiles(self):
  # T1498 independently verifies relation2 and the same pet effect-slot path.
  # Each fixed row still needs the existing pinned configuration provider.
  result=[]
  for skill,level in ((2,7),(7,5)):
   profile=owner_pet_positive_profile(skill,level)
   value=self_effect_profile(skill,level)
   expected=dict(skill=skill,level=level,target='self',mp_cost=profile['mp_cost'],
    effect=profile['effect'],cooldown_ms=profile['cooldown_ms'],duration_ms=profile['duration_ms'])
   if (type(value)is dict and value.keys()==expected.keys()
       and all(type(value[k])is type(v)and value[k]==v for k,v in expected.items())):
    result.append(profile)
  return result
 def _self_effect_profile(self,skill,level):
  if type(skill) is int and skill==29:return owner_haste_profile(skill,level)
  if type(skill) is int and skill==28:return owner_speed_profile(skill,level)
  return self_effect_profile(skill,level)
 def _skill_learning_profile(self,skill):
  return skill_learning_profile(skill)
 def _skill_learning_paths(self):
  return skill_learning_paths()
 def _skill_allocation_profile(self,skill):
  return skill_allocation_profile(skill)
 def skill_allocation_capabilities_view(self):
  return {'skills':{str(skill):skill_allocation_profile(skill) for skill in range(1,32) if skill_allocation_profile(skill) is not None}}
 def resync_skill_state(self,preserve_rows=False):
  self.skill_change_resync=True;self.seen.difference_update({0x4a,0x46})
  if self.world:self.world.update(skills=self.world['skills'] if preserve_rows else [],skill_points=None,skills_snapshot_complete=False)
  self.emit('skills_state',skills=copy.deepcopy(self.world['skills']) if self.world else [],skill_points=None,complete=False,owner_cleanse_capability=self.owner_cleanse_capability_view(),owner_snatcher_capability=self.owner_snatcher_capability_view(),fireball_capability=self.fireball_capability_view(),monster_stun_capability=self.monster_stun_capability_view(),owner_weaken_capability=self.owner_weaken_capability_view(),owner_bind_capability=self.owner_bind_capability_view(),area_stun_capability=self.area_stun_capability_view(),area_heal_capability=self.area_heal_capability_view(),area_damage_capability=self.area_damage_capability_view())
  self.set_phase('reconnecting',reason='Skill change requires authoritative resync')
  if self.client and self.client.zone:self.client.zone.writer.transport.abort()
 def _pet_equipment_profile(self,item):
  return pet_equipment_profile(item)
 def _equipment_profile(self,item):
  return equipment_profile(item)
 def _equipment_hero_mask(self,hero_type):
  return equipment_hero_mask(hero_type)
 def _shop_sale_profile(self,item):
  return shop_sale_price(item)
 def _pet_synthesis_profile(self,main,sub,result):
  return synthesis_profile(main,sub,result)
 def _pet_revive_quote(self,level,tax):
  return pet_revive_price(level,tax)
 def invalidate_shop_npc(self,key):
  super().invalidate_shop_npc(key);self.invalidate_pet_revive_npc(key);self.invalidate_pet_synthesis_npc(key)
 def observe_npc_service(self,body,t):
  sale_pending=self.shop_sale_session['pending'] is not None
  if sum((sale_pending,self.pet_synthesis_flow.pending is not None,self.pet_revive_flow.pending is not None,self.shop_session.pending is not None))>1:
   raise ValueError("Conflicting pending NPC services")
  if self.pet_synthesis_flow.pending is not None:
   if self.pet_synthesis_flow.pending['kind']=='open':
    result=self.observe_pet_synthesis(body,t)
    if result is not None and self.capture_packets:
     with (RUNTIME/'transition-packets.ndjson').open('a')as f:
      f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':body.hex()})+'\n')
    return result
   self._recover_pet_synthesis(self._pet_synthesis_context,self.pet_synthesis_flow.pending['request_id'])
   return
  if len(body)>2 and body[2]==1:
   result=self.receive_shop_sale_offer(body)
   if result is not None and self.capture_packets:
    with (RUNTIME/"transition-packets.ndjson").open("a")as f:
     f.write(json.dumps({"epoch":self.epoch,"received_ms":t,"data":body.hex()})+"\n")
   return
  if sale_pending:return  # A mode-zero catalog cannot satisfy a sale service.
  if self.pet_revive_flow.pending is not None:
   if self.shop_session.pending is not None:raise ValueError("Conflicting pending NPC services")
   result=self.observe_pet_revive_service(body,t)
   if result is not None and self.capture_packets:
    with (RUNTIME/"transition-packets.ndjson").open("a")as f:
     f.write(json.dumps({"epoch":self.epoch,"received_ms":t,"data":body.hex()})+"\n")
  else:self.observe_shop_catalog(body,t)
 def observe_owner_pet(self,body,t):
  before=self.owner_pets;context=self.owner_pet_context
  inventory=copy.deepcopy(self.world['inventory']) if self.world and self.pet_revive_scroll_pending is not None else None
  parsed=super().observe_owner_pet(body,t)
  after=self.owner_pets
  if (after is not before and context is self.owner_pet_context and self._owner_pet_current()
      and after.snapshot()['last_sequence']==self.skill_rx_seq):
   self.observe_pet_target_owner(body,before,after)
   self.observe_pet_positive_owner(body,before,after)
   self.observe_pet_heal_owner(body,before,after)
   self.observe_owner_pet_positive_owner(body,before,after)
   self.observe_area_heal_owner(body,before,after)
   self.observe_pet_stat_owner(body,before,after)
   self.observe_storage_pet_owner(body,before,after)
   self.observe_pet_summon(body,before,after)
   gold=self.world['player'].get('gold')
   self.observe_pet_revive_payment(body,before,after,gold,gold)
   self.observe_pet_synthesis_execution(body,before,after,gold,gold)
   if inventory is not None:
    self.observe_pet_revive_scroll(body,before,after,gold,gold,inventory_before=inventory,inventory_after=self.world['inventory'])
   self.publish_pet_revive_quotes()
  return parsed
 def observe_battle_feedback(self,body,t):
  # Notifications only: no asset mutation, intent completion, or recovery.
  try:feedback=decode_battle_feedback(body)
  except ValueError:
   self.emit('battle_feedback_ignored',opcode=body[0],bytes=len(body));return
  if self.capture_packets:
   with (RUNTIME/'transition-packets.ndjson').open('a')as f:
    f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':body.hex()})+'\n')
  if (self.phase!='online' or self.ready is not True or not self.world
      or not self._owner_pet_current() or self.owner_pets is None
      or self.pet_snapshot.complete is not True):return
  snapshot=self.owner_pets.snapshot()
  if snapshot['epoch']!=self.epoch:return
  if feedback['kind']=='pet_level_limit':
   slot=feedback['active_slot'];record=snapshot['records'].get(f'0:{slot}')
   if record is None:return
   view=record['projection']['view']
   if view['storage']!=0 or view['slot']!=slot:return
   feedback={**feedback,'resource':view['resource'],'generation':record['generation'],'name':view['name']}
  self.emit('battle_feedback',entry_generation=self.entry_generation,received_ms=t,feedback=feedback)
 def emit(self,kind,**data):
  if kind=='skill_operation':data['skill_cooldown_until']=self.skill_cooldown_until
  # The SSE queue may drain after another entry, movement or removal. Freeze
  # the entry snapshot at its serial so later events cannot rewrite it.
  if kind=='snapshot':data['state']=copy.deepcopy(data['state'])
  return super().emit(kind,epoch=self.epoch,**data)
 def set_phase(self,phase,**data):
  if phase!='online':self.invalidate_quest_handoff()
  self.pet_target_phase(phase);self.pet_positive_phase(phase)
  self.fare.phase(self,phase);self.profession.phase(self,phase)
  if phase!='online':self.trial.finish(self,'unknown');self.trial.offer=None
  if phase!='online':self.kelly.finish(self,'unknown');self.kelly.offer=None
  self.return_scroll_phase(phase)
  self.hero_revival_phase(phase)
  if phase!='online':self.invalidate_map_collision();self.invalidate_starter_reward('disconnected')
  if phase!='online':self.invalidate_starter_snapshot_context()
  if phase!='online':self.invalidate_pet_summon();self.invalidate_pet_revive_payment();self.invalidate_pet_synthesis_execution();self.invalidate_quest_context();self.invalidate_storage_phase()
  if phase!='selecting':self.invalidate_character_selection()
  if phase!='online':self.invalidate_chat_context();self.invalidate_party_context();self.invalidate_player_trade();self.charter.clear()
  if phase!='online':self.guild_members.clear()
  self.phase=phase
  if phase!='online':
   self.entry_generation+=1
   self.invalidate_owner_pet_context()
   operation=self.inventory_intent
   if operation is not None and self.inventory_requests.get(getattr(operation,'request_id',None),{}).get('status')=='pending':self.finish_inventory('unconfirmed')
   self.init_ordinary_pickup()
   self.invalidate_shop_purchase();self.invalidate_shop_phase();self.invalidate_pet_revive_phase();self.invalidate_pet_synthesis_phase()
   self.gold_context=None
   self.invalidate_skill()
   self.invalidate_skill_effects();self.invalidate_monster_observations()
   self.ready=False;self.pending=None;self.pet_snapshot=PetSnapshot();self.skill_change_resync=True
   if self.world:
    self.world['pets_snapshot_complete']=False
    self.world['skills_snapshot_complete']=False
  self.emit('phase',phase=phase,retry=self.retry,**data)
  self._starter_reward_publish()
  self.publish_hero_revival()
 def state(self):
  if self.world:self.world['owner_motion_eligibility']=self.owner_motion_state()
  if self.world:self.world['consumable_delay_state']=self.stat_item_delay_state()
  return {**self.fare.view(self),**self.profession.view(self),**self.guild_members.view(self),'mode':'standalone','ready':self.ready,'connected':self.client is not None,'phase':self.phase,
   'epoch':self.epoch,'entry_generation':self.entry_generation,'retry':self.retry,'chat':self.chat_snapshot(),'party':self.party_snapshot(),'charter':self.charter.view(self),'player_trade':self.player_trade_snapshot(),'hero_revival':self.hero_revival_snapshot(),'world':self.world,'characters':self.characters,
   'inventory_transfer_capability':transfer_capability(),'inventory_transfer_capability_v2':transfer_capability(version=2),'enchant_capability':enchant_capability(),'enchant_capabilities':enchant_capabilities(),'synergy_upgrade_capability':synergy_capability(),'synergy_upgrade_capabilities':synergy_capabilities(),'dye_item_capabilities':{'profiles':dye_profiles()},'pet_target_capabilities':self.pet_target_capability_view(),'pet_target_operation':self.pet_target_operation_view(),'pet_positive_capabilities':self.pet_positive_capability_view(),'pet_positive_operation':self.pet_positive_operation_view(),'return_scroll_capabilities':self.return_scroll_capability_view(),'return_scroll_operation':self.return_scroll_operation_view(),'starter_reward':self.starter_reward_summary(),'evasion_capability':self.evasion_capability_view(),'self_effect_capabilities':self.self_effect_capability_view(),'pet_heal_capability':self.pet_heal_capability_view(),'owner_pet_positive_capability':self.owner_pet_positive_capability_view(),'owner_pet_positive_capabilities':self.owner_pet_positive_capabilities_view(),'owner_cleanse_capability':self.owner_cleanse_capability_view(),'owner_snatcher_capability':self.owner_snatcher_capability_view(),'fireball_capability':self.fireball_capability_view(),'monster_stun_capability':self.monster_stun_capability_view(),'owner_weaken_capability':self.owner_weaken_capability_view(),'owner_bind_capability':self.owner_bind_capability_view(),'area_stun_capability':self.area_stun_capability_view(),'area_heal_capability':self.area_heal_capability_view(),'area_damage_capability':self.area_damage_capability_view(),
   'storage_session':self.storage_session_view(),'storage_capabilities':self.storage_capabilities_view(),
   'storage_operation':self.storage_operation_view(),'storage_operations':self.storage_operations_view(),
   'storage_purchase_operation':self.storage_purchase_operation_view(),'storage_purchase_operations':self.storage_purchase_operations_view(),
   'storage_gold_operation':self.storage_gold_operation_view(),'storage_gold_operations':self.storage_gold_operations_view(),
   'storage_pet_operation':self.storage_pet_operation_view(),'storage_pet_operations':self.storage_pet_operations_view(),
   'pet_equipment_capabilities':self.pet_equipment_capabilities_view(),'pet_equipment_operation':self.pet_equipment_operation_view(),'pet_equipment_operations':self.pet_equipment_operations_view(),
   'pet_unequip_capabilities':self.pet_unequip_capabilities_view(),'pet_unequip_operation':self.pet_unequip_operation_view(),'pet_unequip_operations':self.pet_unequip_operations_view(),
   'equipment_capabilities':self.equipment_capabilities_view(),'equipment_operation':self.equipment_operation_view(),'equipment_operations':self.equipment_operations_view(),
   'skill_learning':self.skill_learning_view(),'quest_action':self.quest_action_view(),'quest_handoff':self.quest_handoff_view(),'npc300_guidance':self.npc300_guidance_view(),
   'skill_allocation_capabilities':self.skill_allocation_capabilities_view(),'skill_allocation_operation':self.skill_allocation_operation_view(),'skill_allocation_operations':self.skill_allocation_operations_view(),
   'growth_operation':self.growth_operation_view(),'growth_operations':self.growth_operations_view(),
   'shop_sale_session':self.shop_sale_session_view(),'shop_sale_operation':self.shop_sale_operation_view(),'shop_sale_operations':self.shop_sale_operations_view(),
   'character_selection':copy.deepcopy(self.character_selection),
   'creation_operation':copy.deepcopy(self.creation_operation),**self.creation_summary(),
   'latest':list(self.latest.values()),'bridge_ms':now(),'skill_cooldown_until':self.skill_cooldown_until,'map':self.world['map']if self.world else None,
   'delay_ms':self.delay_ms,'pending':self.pending,'metrics':self.metrics[-40:],
   'last_event_id':self.serial,'dropped_old_updates':self.dropped_old_updates,
   'transition':self.transition,'transitions':self.transitions,'dialog':self.dialog,'npc_session':self.kelly.snapshot(self,self.trial.snapshot(self)),'npc_capabilities':capabilities(),'shop_session':self.shop_session.view(),'shop_capabilities':shop_capabilities(),'pet_synthesis_service':self.pet_synthesis_service_view(),'pet_synthesis_operation':self.pet_synthesis_operation_view(),'pet_synthesis_operations':self.pet_synthesis_operations_view(),'pet_synthesis_capabilities':pet_synthesis_capabilities(execution=True),'pet_revive_service':self.pet_revive_service_view(),'pet_revive_operation':self.pet_revive_operation_view(),'pet_revive_operations':self.pet_revive_operations_view(),'pet_revive_all_operation':self.pet_revive_all_operation_view(),'pet_revive_all_operations':self.pet_revive_all_operations_view(),'pet_revive_scroll_operation':self.pet_revive_scroll_operation_view(),'pet_revive_scroll_operations':self.pet_revive_scroll_operations_view(),'pet_revive_capabilities':pet_revive_capabilities(single_revive=True,all_revive=True),'packet_counts':self.packet_counts,
   'transport':{'last_close':copy.deepcopy(self.last_connection_close),'manager_login_result':getattr(self.client,'manager_login_result',None),'zone_port':getattr(self.client,'zone_port',None),'zone_connections':getattr(self.client,'zone_connections',0),'handoffs':getattr(self.client,'handoffs',[])}}
 def trace(self,direction,role,opcode,size):
  # No packet contents, session IDs, passwords, or tickets in logs/API.
  key=f'{role}:{direction}:{opcode}';self.packet_counts[key]=self.packet_counts.get(key,0)+1
  if role!='zone' or opcode in (0x65,0x64,0x66,0x69,0xa6,0xa7,0xb0,0xb1):self.emit('protocol',direction=direction,role=role,opcode=opcode,bytes=size)
 async def login(self,select_character=False):
  if type(select_character)is not bool:raise ValueError('无效选角登录方式')
  async with self.request_lock:
   if self.runner and not self.runner.done():
    if select_character!=self._manual_character_selection:raise ValueError('已有连接正在使用，请先正常退出')
    return
   self.invalidate_character_selection();self._selected_character=None
   self._manual_character_selection=select_character
   self.init_inventory_history()
   self.desired=True;self.runner=asyncio.create_task(self.run_session())
 async def logout(self,selection_guard=None):
  async with self.request_lock:
   if selection_guard is not None:
    obj=selection_guard;context=self._character_selection_context
    if (type(obj)is not dict or set(obj)!={'epoch','selection_id'}
        or type(obj['epoch'])is not int or type(obj['selection_id'])is not int
        or obj['epoch']!=self.epoch or not self._character_selection_current(context)
        or obj['selection_id']!=context[2]):raise ValueError('旧选角窗口不能取消当前连接，请同步状态')
   self.invalidate_quest_handoff();self.invalidate_chat_context();self.invalidate_party_context();self.invalidate_player_trade();self.invalidate_starter_reward('logout');self.invalidate_starter_snapshot_context();self.invalidate_pet_summon();self.invalidate_pet_revive_payment();self.invalidate_pet_synthesis_execution();self.invalidate_quest_context()
   self.desired=False;self.epoch+=1;self.advance_owned_epoch();self.invalidate_character_selection()
   if self.runner:
    self.runner.cancel();await asyncio.gather(self.runner,return_exceptions=True);self.runner=None
   self._selected_character=None;self._manual_character_selection=False
   self.client=None;self.world=None;self.latest={};self.metrics=[];self.delay_ms=0
   self.dialog=None;self.dialog_session=DialogSession()
   self.set_phase('offline')
   self.clear_storage_pet_history()
   self.init_inventory_history()
 async def run_session(self):
  failures=0
  while self.desired:
   if now()<self.fault_until:await asyncio.sleep((self.fault_until-now())/1000)
   self.invalidate_quest_handoff();self.invalidate_chat_context();self.invalidate_party_context();self.invalidate_player_trade();self.invalidate_starter_reward('disconnected');self.invalidate_starter_snapshot_context();self.invalidate_pet_summon();self.invalidate_pet_revive_payment();self.invalidate_pet_synthesis_execution();self.invalidate_quest_context()
   self.epoch+=1;self.advance_owned_epoch();self.world=None;self.latest={};self.metrics=[];self.seen=set();self.loaded=False
   self.packet_counts={};self.pending=None;self.ready=False
   self.gold_context=None
   self.inventory_intent=None;self.inventory_requests={}
   self.dialog=None;self.dialog_session=DialogSession();self.transition=None
   # Bind each callback to its own attempt; the loop's client variable is
   # reassigned on retry and must not make an old callback appear current.
   packet_owner=[]
   async def packet(b,t,owner=packet_owner):
    if owner and self.client is owner[0]:await self.on_packet(b,t)
   attempt_epoch=self.epoch
   client=GameClient(packet,self.set_phase,self.trace);self.client=client
   client.login_epoch=attempt_epoch
   packet_owner.append(client)
   if self._manual_character_selection:
    async def selector(rows,owner=client,epoch=self.epoch):
     if self.client is not owner or self.epoch!=epoch or not self.desired:raise ProtocolError('Character selection session changed')
     return await self.choose_character(owner,rows)
    client.character_selector=selector
   def login_status(data,owner=packet_owner):
    if owner and self.client is owner[0]:self.emit('login_status',**data)
   client.on_login_status=login_status
   try:
    await client.connect()
   except AccountRejected:
    self.desired=False
    self.set_phase('failed',reason='account_rejected')
    break
   except asyncio.CancelledError:raise
   except (OSError,EOFError,asyncio.IncompleteReadError,TimeoutError,ValueError,ProtocolError) as error:
    was_online=self.loaded;failures=1 if was_online else failures+1;self.retry+=1
    self.set_phase('reconnecting',reason=type(error).__name__,attempt=failures)
   except Exception as error:
    import traceback
    traceback.print_exc();self.desired=False
    self.set_phase('failed',reason='Internal '+type(error).__name__);break
   finally:
    closed=False
    try:
     await client.close();closed=getattr(client,'_close_wait_incomplete',True) is False
    finally:
     if self.client is client:
      roles=[getattr(c,'role',None) for c in getattr(client,'connections',[])]
      self.last_connection_close={'epoch':attempt_epoch,'complete':closed,
       'roles':[r for r in roles if r in ('login','manager','zone')]}
      self.client=None
   if failures>=6:
    self.desired=False;self.set_phase('failed',reason='Repeated login or transport failures');break
   if self.desired:await asyncio.sleep(min(8,2**(failures-1)))
 def begin_transition(self,t):
  if self.transition and not self.loaded:return
  self.invalidate_quest_handoff();self.invalidate_chat_context();self.invalidate_party_context();self.invalidate_player_trade();self.invalidate_starter_reward('entry_changed');self.invalidate_starter_snapshot_context();self.invalidate_pet_summon();self.invalidate_pet_revive_payment();self.invalidate_pet_synthesis_execution();self.invalidate_quest_context()
  if self.inventory_intent and self.inventory_requests.get(self.inventory_intent.request_id,{}).get('status')=='pending':self.finish_inventory('unconfirmed')
  self._travel_arrival=getattr(self.dialog_session,'travel_observation',None) if self.dialog_session.pending else None
  self.transition={'from_map':self.world['map']if self.world else None,'started_ms':t,'previous_epoch':self.epoch}
  self.epoch+=1;self.advance_owned_epoch();self.world=None;self.latest={};self.seen=set();self.loaded=False;self.metrics=[];self.dialog=None
  self.inventory_intent=None;self.inventory_requests={};self.dialog_session=DialogSession()
  self.set_phase('transitioning');self.emit('map_leave',**self.transition)
 async def on_packet(self,b,t):
  if b and (b[0] in (0x7d,0x7e,0x7f,0xf6) or b[:2]==b'\xc9\x0a'):
   self.observe_chat(b);return
  if b and b[0]==0xc9:self.observe_party(b);return
  if b and b[0]==0xc8:
   self.charter.observe(self,b);self.guild_members.observe(self,b);return
  if b and b[0] in (0xaa,0xac):self.observe_player_trade(b);return
  # BE is an absolute balance. Validate before changing any session state.
  parsed_gold=gold_update(b) if b[0]==0xbe else None
  parsed_enchant=None;parsed_synergy=None
  if b[0]==0xc4:
   try:
    if len(b)>=3 and b[2]==2:parsed_synergy=synergy_result(b)
    else:parsed_enchant=enchant_result(b)
   except ValueError:
    self.emit('enchant_result_ignored',reason='unsupported_or_malformed',length=len(b),prefix=b[:4].hex())
    operation=self.inventory_intent
    if (isinstance(operation,EquipmentEnchant) and self.enchant_current(operation)
        and self.inventory_requests.get(operation.request_id,{}).get('status')=='pending'):
     self.finish_inventory('unconfirmed');self.reconcile_inventory()
    elif (isinstance(operation,SynergyUpgrade) and self.synergy_current(operation)
        and getattr(operation,'_gateway_write_gate_passed',False)
        and self.inventory_requests.get(operation.request_id,{}).get('status')=='pending'):
     self.finish_inventory('unconfirmed');self.reconcile_inventory()
    return
  parsed_color=None
  if b[0]==0xfc:
   try:parsed_color=character_color(b)
   except ValueError:
    self.emit('character_color_ignored',reason='unsupported_or_malformed')
    operation=self.inventory_intent
    if (isinstance(operation,DyeItemUse) and self.dye_item_current(operation)
        and self.inventory_requests.get(operation.request_id,{}).get('status')=='pending'):
     self.finish_inventory('unconfirmed');self.reconcile_inventory()
    return
  self.skill_rx_seq+=1
  self.observe_return_scroll_packet(b)
  if b[0] in (0x92,0x5f):
   self.observe_battle_feedback(b,t);return
  # Non-authentication fixtures for reproducible map/visibility parser checks.
  if self.capture_packets:
   if b[0]==0xba:
    try:level_alarm(b)
    except ValueError:self.emit('level_alarm_ignored',opcode=b[0],bytes=len(b))
    else:
     with (RUNTIME/'transition-packets.ndjson').open('a')as f:
      f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':b.hex()})+'\n')
   safe_skill=skill_capture(b,fireball_level=self.fireball_capture_level(b),snatcher_level=self.owner_snatcher_capture_level(b))
   if safe_skill is not None:
    with (RUNTIME/'transition-packets.ndjson').open('a')as f:
     f.write(json.dumps({'epoch':self.epoch,'received_ms':t,**safe_skill})+'\n')
  if self.capture_packets and capture_allowed(b,self.world) and b[0] in (0x3d,0x4b,0x4c,0x4e,0x53,0x66,0x67,0x8e,0x8f,0xa4,0xa3,0x44,0x46,0x6a,0x6b,0x6c,0x6d,0x6e,0x78,0xa7,0xb0,0x68,0x70,0x71,0x75,0x76,0x77,0x7b,0x7c,0x85,0x86,0x87,0x8a,0x8b,0x91,0xb6,0xb8,0xbc,0xbd,0xbe,0xc2,0xf8,0xfc,0xc4,0x9c):
   with (RUNTIME/'transition-packets.ndjson').open('a')as f:
    f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':b.hex()})+'\n')
  if b[0] in (0xb0,0xb1):
   self.fare.transition(self,b)
   self.return_scroll_transition(b[0])
   self.hero_revival_transition(b[0])
   self.begin_transition(t)
   if b[0]==0xb1:self.transition['new_zone_connection']=True
   return
  if b[0]==0x66 and self.world:self.begin_transition(t)
  op=b[0]
  pet_equipment_before=None
  if self.world and self.pet_equipment_pending is not None:
   pet_equipment_before=(self.world,self.owner_pet_context,copy.copy(self.owner_pets),copy.deepcopy(self.world['inventory']),self.world['player'].get('gold'))
  equipment_before=None
  if self.world and self.equipment_pending is not None:
   equipment_before=(self.world,self.owner_pet_context,copy.deepcopy(self.world['inventory']),self.world['player'].get('gold'))
  sale_before=None
  if self.world and self.shop_sale_pending is not None and op in (0xbe,0x68,0x85,0x8a,0x8b):
   sale_before=(self.world,self.owner_pet_context,copy.deepcopy(self.world['inventory']),self.world['player'].get('gold'))
  scroll_before=None
  if self.world and self.pet_revive_scroll_pending is not None and op in (0xbe,0x68,0x85,0x8a,0x8b):
   scroll_before=(self.world,self.owner_pet_context,self.owner_pets,copy.deepcopy(self.world['inventory']),self.world['player'].get('gold'))
  scroll_own=op not in (0x8a,0x8b)
  if op==0xbe:
   # A non-online phase latches old buffered balances out until a fresh 66.
   # Initial entry packets remain valid before the map-ready barrier.
   context=self.gold_context
   if not context or self.epoch!=context[0] or self.client is not context[1] or self.world is not context[2]:return
  # Uninitialized 4A tails never enter public state or packet captures. Validate
  # before counting a section toward the entry barrier.
  if op in (0x4a,0x46,0x47,0x49) and self.skill_change_resync:
   self.emit('skills_ignored',opcode=op,reason='Waiting for fresh entry after skill change');return
  parsed_skills=skill_list(b) if op==0x4a else None
  parsed_points=skill_points(b) if op==0x46 else None
  parsed_learning=None
  if op==0x49:
   try:
    parsed_learning=learned_skill(b)
    if (not self.world or not self.ready or self.phase!='online'
        or not self._skill_allocation_current(self._skill_allocation_context)
        or self.world.get('skills_snapshot_complete') is not True
        or any(row['skill']==parsed_learning['skill'] for row in self.world['skills'])):
     raise ValueError('Learning notification lacks complete current skill context')
   except ValueError:
    self.resync_skill_state();return
  parsed_allocation=None
  if op==0x47:
   operation=self.skill_allocation_pending
   try:
    parsed_allocation=allocation_result(b)
    if (not self._skill_allocation_operation_current(operation) or not operation['write_started']
        or self.skill_rx_seq<=operation['sequence'] or not self.world
        or not {row['skill'] for row in parsed_allocation['success']} <= {row['skill'] for row in self.world['skills']}):
     raise ValueError('Unowned or inconsistent skill allocation result')
   except ValueError:
    if operation is not None:self._finish_skill_allocation(operation,'conflict')
    self.resync_skill_state(preserve_rows=operation is not None);return
  if op==0x44 and not self.observe_synthesis_technique_snapshot(b):return
  if op in (0x42,0x43,0x57):
   # No request/ACK semantics: validate and apply only in this entry's context.
   # Invalid or stale packets cannot satisfy even the diagnostic seen set.
   if not self.observe_quest(b):return
   if self.capture_packets:
    with (RUNTIME/'transition-packets.ndjson').open('a')as f:
     f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':b.hex()})+'\n')
  if op==0xee:
   # Validate before seen/capture. No 54 response or entry-ready requirement.
   if not self.observe_map_collision(b):return
   if self.capture_packets:
    with (RUNTIME/'transition-packets.ndjson').open('a')as f:
     f.write(json.dumps({'epoch':self.epoch,'received_ms':t,'data':b.hex()})+'\n')
  if op in (0x6c,0x6e,0x78) and len(b)>=3 and int.from_bytes(b[1:3],'little')>>13==5:return
  if op in (0x6a,0x6b,0x6c):
   parsed_entity=entity_entry(b)
   if self.world and parsed_entity['kind']<=3 and parsed_entity['id']==self.world['player'].get('entity_id'):return
  self.seen.add(op)
  if op==0x66:
   self.seen={0x66};self.pet_snapshot=PetSnapshot();self.skill_change_resync=False
   new_world=map_entry(b,t)
   map_file=WEB/('world.json'if new_world['map']=='057'else f'maps/{new_world["map"]}/world.json')
   # Old deployments may have no optional region resources. Missing whole map
   # assets still fail the existing pre-69 readiness check below.
   data=json.loads(map_file.read_text()) if map_file.is_file() else {}
   self.world=new_world;self.characters=self.client.characters
   self.world['consumable_capabilities']=consumable_capabilities()
   self.world['pet_consumable_capabilities']=pet_consumable_capabilities()
   self.reset_chat_entry();self.reset_party_entry();self.reset_player_trade_entry()
   self.charter.clear();self.charter.recheck(self);self.guild_members.clear()
   self.reset_map_collision(data)
   self.gold_context=(self.epoch,self.client,self.world)
   self.world.update(inventory={'pocket':{},'equipment':{}},drops={},drop_generation=0,combat={'target':None,'events':[]},pickup_pending={},inventory_operation=None,npc_block_centers=[],pets_snapshot_complete=False,skills=[],skill_points=None,skills_snapshot_complete=False)
   self._attack_target_identity=None
   self._combat_entries={}
   self._skill_first_seen={}
   self.restore_inventory_history();self.init_ordinary_pickup()
   self.reset_skill_entry();self.reset_skill_effect_entry();self.reset_shop_entry();self.reset_shop_purchase_entry();self.reset_storage_entry()
   p=self.world['player'];p.update(hp=p['stats'][10],max_hp=p['stats'][12]);self.latest={0:{'slot':0,'cell':p['cell'],'target':p['cell'],'budget':p['budget'],'deadline':self.world['clock']['server_tick'],'received_ms':t,'delay_ms':0,'position_valid':True}}
   self.hero_revival_entry()
   self.motion_proof=True;self.motion_seen_targets={tuple(p['cell'])};self.motion_refresh=None;self.motion_attack_tainted=False
   self.owner_motion_context=(self.epoch,self.client,self.world,getattr(self.client,'zone',None),self.entry_generation)
   self.owner_motion_commands.reset(self.epoch,self.entry_generation,p['cell']);self.publish_owner_motion()
   self.reset_owner_pet_entry();self.reset_pet_summon_entry();self.reset_quest_entry();self.reset_pet_revive_entry();self.reset_pet_synthesis_entry()
   self.return_scroll_entry()
   self.pet_target_entry();self.pet_positive_entry()
   self.emit('entry',map=self.world['map'],cell=p['cell'],budget=p['budget'],entity_id=p['entity_id'],server_tick=self.world['clock']['server_tick'])
   self.emit('gold',gold=p['gold'],received_ms=t)
  elif op==0xf8 and self.world:
   self.observe_storage(b,t)
  elif op==0xbe:
   gold_before=self.world['player'].get('gold')
   self.world['player']['gold']=parsed_gold
   self.emit('gold',gold=parsed_gold,received_ms=t)
   self.charter.balance(self,parsed_gold)
   self.fare.balance(self,parsed_gold)
   self.observe_shop_purchase_gold(parsed_gold);self.observe_storage_purchase_gold(parsed_gold);self.observe_storage_gold(parsed_gold)
   self.observe_pet_revive_payment(b,self.owner_pets,self.owner_pets,gold_before,parsed_gold)
   self.observe_pet_synthesis_execution(b,self.owner_pets,self.owner_pets,gold_before,parsed_gold)
   self.publish_pet_revive_quotes()
  elif op in (0x4a,0x46) and self.world:
   if op==0x4a:self.world['skills']=parsed_skills
   else:self.world['skill_points']=parsed_points
   self.world['skills_snapshot_complete']={0x4a,0x46}.issubset(self.seen)
   self.emit('skills_state',skills=copy.deepcopy(self.world['skills']),skill_points=self.world['skill_points'],complete=self.world['skills_snapshot_complete'],owner_cleanse_capability=self.owner_cleanse_capability_view(),owner_snatcher_capability=self.owner_snatcher_capability_view(),fireball_capability=self.fireball_capability_view(),monster_stun_capability=self.monster_stun_capability_view(),owner_weaken_capability=self.owner_weaken_capability_view(),owner_bind_capability=self.owner_bind_capability_view(),area_stun_capability=self.area_stun_capability_view(),area_heal_capability=self.area_heal_capability_view(),area_damage_capability=self.area_damage_capability_view())
  elif op==0x47 and self.world:
   replacements={row['skill']:row for row in parsed_allocation['success']}
   self.world['skills']=[copy.deepcopy(replacements.get(row['skill'],row)) for row in self.world['skills']]
   self.emit('skills_state',skills=copy.deepcopy(self.world['skills']),skill_points=self.world['skill_points'],complete=self.world['skills_snapshot_complete'],owner_cleanse_capability=self.owner_cleanse_capability_view(),owner_snatcher_capability=self.owner_snatcher_capability_view(),fireball_capability=self.fireball_capability_view(),monster_stun_capability=self.monster_stun_capability_view(),owner_weaken_capability=self.owner_weaken_capability_view(),owner_bind_capability=self.owner_bind_capability_view(),area_stun_capability=self.area_stun_capability_view(),area_heal_capability=self.area_heal_capability_view(),area_damage_capability=self.area_damage_capability_view())
  elif op==0x49 and self.world:
   # Passive authoritative append only; this is not an NPC intent receipt.
   self.world['skills']=[*self.world['skills'],parsed_learning]
   self.emit('skills_state',skills=copy.deepcopy(self.world['skills']),skill_points=self.world['skill_points'],complete=True,owner_cleanse_capability=self.owner_cleanse_capability_view(),owner_snatcher_capability=self.owner_snatcher_capability_view(),fireball_capability=self.fireball_capability_view(),monster_stun_capability=self.monster_stun_capability_view(),owner_weaken_capability=self.owner_weaken_capability_view(),owner_bind_capability=self.owner_bind_capability_view(),area_stun_capability=self.area_stun_capability_view(),area_heal_capability=self.area_heal_capability_view(),area_damage_capability=self.area_damage_capability_view())
  elif self.world and (op in (0x3d,0x4b,0x4c,0x4e,0x67,0x53,0x8e,0x8f,0x90,0x91,0xa4)
                        or op in (0xbc,0xbd,0xb6,0xb8) and len(b)>1 and b[1]<3
                        or op==0xbc and len(b)>1 and 10<=b[1]<=29):
   pet=self.observe_owner_pet(b,t)
   if pet is not None and self.core_write_started():
    self.finish_core_observation(self.inventory_intent.observe_pet(pet))
   elif op in (0x53,0x8e,0x8f,0x91) and self._owner_pet_current() and isinstance(self.inventory_intent,CorePickup):
    # A concurrent container mutation is not proof of this core's acquisition.
    # Preserve the actual state, close the uncertain intent, then resync only.
    self.finish_inventory('unconfirmed');self.reconcile_inventory()
  elif op in (0x6a,0x6b,0x6c) and self.world:
   e=parsed_entity;e['received_ms']=t;previous=self.world['entities'].get(e['key'])
   if e['kind']==5 and previous:self.invalidate_shop_npc(e['key']);self.invalidate_quest_handoff_npc(e['key']);self.invalidate_npc300_guidance_npc(e['key']);self.invalidate_pet_revive_npc(e['key']);self.invalidate_pet_synthesis_npc(e['key']);self.invalidate_storage_npc(e['key'])
   if e['kind']==5 and previous and previous['resource']!=e['resource']:self.invalidate_npc(e['key'])
   if op==0x6a:self.observe_map_collision(b,e)
   self.world['entity_generation']=self.world.get('entity_generation',0)+1
   e['entry_generation']=self.world['entity_generation']
   if e['kind']<3:
    # Pet visibility is independent. Never bind a late hero entry to an old pet.
    owner=self.world['entities'].get(f"3:{e['id']}")
    e['owner_entry_generation']=owner.get('entry_generation') if owner else None
   if e['kind']==4:e['motion_revision']=0
   self.world['entities'][e['key']]=e
   if e['kind']<=4:self.__dict__.setdefault('_skill_first_seen',{}).setdefault(e['key'],e['entry_generation'])
   observe_combat_entry(self.__dict__.setdefault('_combat_entries',{}),e)
   if e['kind']==3:
    self.bind_party_entity(b,e);self.remember_trade_peer(e,b);self._publish_chat()
    if self.guild_members.invitation.config:self.guild_members.invitation.peer_changed(self,self.guild_members,previous or e)
   self.reset_monster_observation(e)
   if op==0x6a:self.remember_npc_block(e)
   self.emit('entity',entity=dict(e))
  elif op==0x78 and self.world:
   motion=entity_motion(b);e=self.world['entities'].get(motion['key'])
   if e and e['kind']==5:self.invalidate_shop_npc(e['key']);self.invalidate_pet_revive_npc(e['key']);self.invalidate_pet_synthesis_npc(e['key'])
   if e and e['kind']==4:e['motion_revision']=e['motion_revision']+1 if type(e.get('motion_revision')) is int and 0<=e['motion_revision']<=9007199254740991 else None
   if e:e.update(motion,received_ms=t);self.remember_npc_block(e);self.emit('entity',entity=dict(e))
  elif op==0x6e and self.world:
   if len(b)!=11:raise ValueError('Invalid entity state length')
   identity=int.from_bytes(b[1:3],'little');e=self.world['entities'].get(f'{identity>>13}:{identity&8191}')
   if identity>>13<3 and identity&8191==self.world['player']['entity_id']:
    self.observe_owner_pet(b,t)
   if identity==(3<<13|self.world['player']['entity_id']):
    self.world['player']['status']=b[3]
    if b[3]==1:self.world['player']['hp']=0
    self.observe_hero_death(b)
   if e:
    if e['kind']==5:self.invalidate_shop_npc(e['key']);self.invalidate_pet_revive_npc(e['key']);self.invalidate_pet_synthesis_npc(e['key'])
    if e['kind']==4:e['motion_revision']=e['motion_revision']+1 if type(e.get('motion_revision')) is int and 0<=e['motion_revision']<=9007199254740991 else None
    e.update(status=b[3],cell=list(b[4:6]),target=list(b[4:6]),received_ms=t)
    if e['kind']<=3:
     e.pop('deadline',None)
     if b[3]==0:e.pop('hp',None)  # Alive, but no current HP in this packet.
    self.remember_npc_block(e)
    if b[3]==1:e['hp']=0;self.invalidate_monster_observation(e)
    self.emit('entity',entity=dict(e))
    if b[3]==1 and self.world['combat']['target']==e['key']:self.world['combat']['target']=None
   if (identity>>13)>3 or (identity&8191)==self.world['player']['entity_id'] or e:
    generation={'entry_generation':e.get('entry_generation')} if e and e['kind']<=3 else {}
    self.emit('entity_state',key=f'{identity>>13}:{identity&8191}',status=b[3],cell=list(b[4:6]),**generation)
  elif op==0x6d and len(b)==3 and self.world:
   identity=int.from_bytes(b[1:3],'little')
   # 0x403040: same kind/id packing as 0x6a. Low bits do not identify an instance.
   key=f'{identity>>13}:{(identity>>3)&1023}';removed=self.world['entities'].pop(key,None)
   if (identity>>13)==3 and removed is not None:
    self.remove_party_entity(key);self._publish_chat()
    if self.guild_members.invitation.config:self.guild_members.invitation.peer_changed(self,self.guild_members,removed)
   if (identity>>13)<=3:
    if removed is not None:self.emit('entity_removed',key=key,entry_generation=removed.get('entry_generation'))
   else:
    self.remove_monster_observation(key);self.emit('entity_removed',key=key)
   if self.world['combat']['target']==key:self.world['combat']['target']=None
   self.invalidate_npc(key);self.invalidate_shop_npc(key)
  elif op==0x68 and self.world:
   inventory=inventory_entry(b)
   operation=self.pet_summon_pending
   self.world['inventory']=inventory
   self.pet_snapshot.finish();self.world['pets_snapshot_complete']=True
   self.world['initial_sections'][hex(op)]={'bytes':len(b)-1,'payload_hex':b[1:].hex()}
   self.emit('inventory',inventory=copy.deepcopy(self.world['inventory']))
   self.observe_inventory(full=True);self.observe_shop_purchase_inventory(full=True)
   if self.storage_item_pending is not None:self._recover_storage_item(self.storage_item_pending)
   if self.storage_purchase_pending is not None:self._recover_storage(self._storage_context,self.storage_purchase_pending)
   if self.storage_gold_pending is not None:self._recover_storage(self._storage_context,self.storage_gold_pending)
   if self.storage_pet_pending is not None:self._recover_storage(self._storage_context,self.storage_pet_pending)
   if operation is not None:
    self.finish_pet_summon(operation);self.recover_pet_summon(operation)
   self.abort_pet_revive_payment();self.abort_pet_synthesis_execution()
  elif op==0xc4:
   operation=self.inventory_intent
   if parsed_synergy is not None:
    if isinstance(operation,EquipmentEnchant) and self.enchant_current(operation) and getattr(operation,'_gateway_write_gate_passed',False) and self.inventory_requests.get(operation.request_id,{}).get('status')=='pending':
     self.finish_inventory('unconfirmed');self.reconcile_inventory()
    else:self.observe_synergy_result(parsed_synergy)
   else:
    if isinstance(operation,SynergyUpgrade) and self.synergy_current(operation) and getattr(operation,'_gateway_write_gate_passed',False) and self.inventory_requests.get(operation.request_id,{}).get('status')=='pending':
     self.finish_inventory('unconfirmed');self.reconcile_inventory()
    else:self.observe_enchant_result(parsed_enchant)
  elif op==0xfc:
   context=self.gold_context
   if (not self.ready or self.phase!='online' or not context or self.epoch!=context[0]
       or self.client is not context[1] or self.world is not context[2]):
    self.emit('character_color_ignored',reason='inactive_owner_context');return
   self.world['player']['color']=parsed_color['color']
   self.emit('character_color',**parsed_color)
   self.observe_dye_color(**parsed_color)
  elif op==0x85 and self.world:
   slot,item=inventory_delta(b);pocket=self.world['inventory']['pocket']
   before=pocket.get(str(slot))
   if item:pocket[str(slot)]=item
   else:pocket.pop(str(slot),None)
   if self.guild_members.vault.visit.ticket:
    self.guild_members.vault.observe(self,self.guild_members,bytes(b))
   self.emit('inventory_delta',slot=slot,item=item,before=before)
   self.observe_inventory(slot=slot);self.observe_shop_purchase_inventory(slot);self.observe_storage_pocket(b)
  elif op in (0x8a,0x8b):
   event=equipment_event(b)  # Validate the entire frame before any world mutation.
   if not self.world:
    self.emit('equipment_ignored',opcode=op,reason='no_world',received_ms=t)
   else:
    actor=event['actor'];key=f'3:{actor}';entity=self.world['entities'].get(key)
    if actor==self.world['player']['entity_id']:
     scroll_own=True
     scope='own';key=None;target=self.world['player'];equipment=self.world['inventory']['equipment']
    elif entity and entity.get('kind')==3 and entity.get('id')==actor:
     # Keep earlier entity events immutable, including nested equipment.
     scope='remote';target=entity
     if event['slot'] not in VISIBLE_SLOTS:
      if entity.get('appearance')!=event['appearance']:
       entity['appearance']=event['appearance']
       self.emit('entity',entity=dict(entity))
      return
     event=remote_equipment_delta(event,entity)
     equipment=entity['equipment_observed']=dict(entity.get('equipment_observed',{}))
    else:
     self.emit('equipment_ignored',opcode=op,reason='unknown_actor',received_ms=t)
     return
    slot=str(event['slot'])
    if event['item'] is None:equipment.pop(slot,None)
    else:equipment[slot]=event['item']
    target['appearance']=event['appearance']
    self.emit('equipment_delta',scope=scope,key=key,received_ms=t,**copy.deepcopy(event))
  elif op==0x70 and self.world:
   drop=ground_entry(b);self.world['drop_generation']=self.world.get('drop_generation',0)+1
   drop.update(received_ms=t,generation=self.world['drop_generation']);self.world['drops'][str(drop['id'])]=drop
   self.emit('drop',drop=drop)
   if isinstance(self.inventory_intent,CorePickup) and self.inventory_intent.public()['drop']['id']==drop['id']:
    self.finish_inventory('conflict');self.reconcile_inventory()
  elif op==0x77 and len(b)==3 and self.world:
   for key,drop in list(self.world['drops'].items()):
    if abs((drop['cell'][0]>>3)-b[1])>2 or abs((drop['cell'][1]>>3)-b[2])>2:
     self.world['drops'].pop(key,None);pending=self.world['pickup_pending'].pop(key,None);self.emit('drop_removed',drop_id=drop['id'])
     if pending is not None and not isinstance(self.inventory_intent,(CorePickup,OrdinaryPickup)):self.reconcile_inventory()
  elif op==0x71 and len(b)==3 and self.world:
   identity=int.from_bytes(b[1:3],'little')
   self.world['drops'].pop(str(identity),None);pending=self.world['pickup_pending'].pop(str(identity),None)
   self.emit('drop_removed',drop_id=identity)
   if pending is not None and not isinstance(self.inventory_intent,(CorePickup,OrdinaryPickup)):self.reconcile_inventory()
  elif op==0x87 and len(b)==5 and self.world:
   who,identity=struct.unpack_from('<HH',b,1)
   drop=self.world['drops'].get(str(identity))
   self.world['drops'].pop(str(identity),None);pending=self.world['pickup_pending'].pop(str(identity),None)
   self.emit('pickup',actor=f'{who>>13}:{who&8191}',drop_id=identity,drop_kind=drop.get('kind') if drop else None)
   if self.core_write_started():self.finish_core_observation(self.inventory_intent.observe_pickup(who>>13,who&8191,identity))
   elif pending is not None and not isinstance(self.inventory_intent,OrdinaryPickup) and who!=(3<<13|self.world['player']['entity_id']):self.reconcile_inventory()
  elif op==0x86 and len(b)==1 and self.world:
   if isinstance(self.inventory_intent,CorePickup):
    if self.core_write_started():self.finish_core_observation(self.inventory_intent.reject_ownership())
    else:self.finish_inventory('unconfirmed');self.reconcile_inventory()
   elif isinstance(self.inventory_intent,OrdinaryPickup) or self._ordinary_pickup_active_watch() is not None:pass
   elif len(self.world['pickup_pending'])==1:
    key=next(iter(self.world['pickup_pending']));self.world['pickup_pending'].clear()
    self.emit('pickup_unconfirmed',drop_id=int(key),message='服务器拒绝拾取：物品仍受归属保护。')
   else:self.emit('unattributed_pickup_rejection',opcode=op)
  elif op in (0x7b,0x7c) and self.world:
   event=attack_event(b,self.world['player']['entity_id']);event['received_ms']=t
   self.pet_target_combat(event['source']);self.pet_positive_combat(event['source'])
   e=bind_attack_event(event,self.world,getattr(self,'_combat_entries',{}))
   miss=incoming_miss(event,self.world,self.epoch,self.entry_generation,self._skill_effect_state)
   if miss:event['incoming_miss']=miss
   counter=counter_context(event,self.world,self.epoch,self.entry_generation,self._skill_effect_state)
   if counter:event['counter_context']=counter
   if e and e.get('hp')is not None:
    e['hp']=max(0,e['hp']-event['damage']);self.emit('entity',entity=dict(e))
   self.world['combat']['events']=(self.world['combat']['events']+[event])[-60:]
   self.emit('combat',**event)
  elif op==0x45:
   self.observe_pet_target_effect(b)
   self.observe_monster_skill_end(b)
   effect=self.observe_skill_effect_state(b)
   self.observe_evasion_effect(effect)
   self.observe_owner_cleanse_effect(b)
   self.observe_pet_positive_effect(b)
  elif op==0x95:
   observation=remote_area_observation(self.world,getattr(self,'_skill_first_seen',{}),b)
   if observation is not None:
    if observation:self.emit('skill_area_broadcast',entry_generation=self.entry_generation,**observation)
   else:
    skill=int.from_bytes(b[7:9],'little') if len(b)>=12 else None
    if skill==13:self.observe_area_damage_result(b)
    elif skill==12:self.observe_area_heal_result(b)
    elif skill==11:self.observe_area_stun_result(b)
    else:
     self.emit('skill_area_unsupported',skill=skill,length=len(b))
     if self._area_damage_active() is not None:self.observe_area_damage_result(b)
     elif self._area_heal_active() is not None:self.observe_area_heal_result(b)
     else:self.observe_area_stun_result(b)
  elif op==0x99:
   self.observe_pet_target_alarm(b)
   self.observe_pet_positive_alarm(b)
   self.observe_skill_alarm(b)
  elif op==0x9a:
   # Observe the broadcast separately. No value, local ACK, HP or cooldown.
   skill=skill_broadcast(b)
   observed=remote_skill_observation(self.world,getattr(self,'_skill_first_seen',{}),skill)
   self.emit('skill_broadcast',entry_generation=self.entry_generation,**skill,**observed)
  elif op==0xbd:
   if len(b)<2:raise ValueError('Truncated stats actor kind')
   if b[1]==3 and (len(b)!=5 or b[2]>=14):raise ValueError('Invalid player stats delta')
   if not self.world or len(b)not in (5,7):return
   kind,index,value=b[1],b[2],int.from_bytes(b[3:5],'little')
   actor=self.world['player']if kind==3 else self.world['pets'].get(f'0:{kind}')if kind<3 else self.world['entities'].get(f'4:{int.from_bytes(b[5:7],"little")}')
   if actor and index<14:
    if 'stats'in actor:actor['stats'][index]=value
    if index==10:actor['hp']=value
    if index==12:actor['max_hp']=value
    self.emit('vitals',actor_kind=kind,index=index,value=value,entity_id=actor.get('id'))
    if kind==3:
     if index==10:self.observe_item_hp(value);self.observe_owner_snatcher_hp(value)
     self.observe_item_stat(kind,index,value)
     self.observe_skill_stats({index:value})
  elif op==0xf3 and self.world:
   message=system_message(b)
   self.emit('system_message',**message,message=f"服务器系统提示 {message['message_id']}"+(f"（参数 {message['args']}）" if message['args'] else '')+'；操作结果仍以服务器同步为准。')
  elif op==0xa3 and self.world:
   gold=self.world['player'].get('gold')
   self.observe_pet_synthesis_execution(b,self.owner_pets,self.owner_pets,gold,gold)
   self.observe_synthesis_technique_result(b)
   self.emit('pet_synthesis_result',body_hex=b.hex(),received_ms=t)
  elif op==0xc2:self.observe_pet_synthesis(b,t)
  elif op==0x9c and self.world:self.observe_npc_service(b,t)
  elif op==0x52 and self.world:self.observe_shop_notice(b,t)
  elif op==0xa7 and self.world:
   if not self.route_quest_handoff_dialog(b,self.skill_rx_seq):
    parsed=npc_dialog(b);entity=self.world['entities'].get(f"5:{parsed['npc']}")
    result=self.dialog_session.receive(parsed,entity['resource'] if entity else None)
    if result is not None:
     project_region_menu(self,entity)
     if (entity and result['resource'] in TRIAL_READS and trial_page_current(self.dialog_session,entity)
         and field_read_current(self.world,entity,entity.get('entry_generation'))):
      self.dialog_session.dialog['speaker_generation']=entity['entry_generation']
     if result['resource'] in INQUIRIES and self.dialog_session.dialog:
      choices=inquiry_choices(self.dialog_session,entity)
      if choices:
       self.dialog_session.dialog.update(inquiry_choices=choices,speaker_generation=entity['entry_generation'])
      else:
       route=inquiry_route(self.dialog_session,entity,self.world)
       if route:
        self.dialog_session.dialog.update(inquiry_route=route,speaker_generation=entity['entry_generation'])
     self.publish_dialog(result)
     if result['resource']==269:self.profession.review_ditt(self,b)
    else:self.emit('npc_ignored',npc=parsed['npc'],reason='No matching visible pending dialog')
  elif op==0xbc:
   if len(b)<2:raise ValueError('Truncated stats actor kind')
   if b[1]==3:
    if len(b)!=33:raise ValueError('Invalid player stats length')
    stats=list(struct.unpack_from('<14H',b,2))
    update={'stats':stats,'free_points':int.from_bytes(b[30:32],'little'),'budget':b[32],'hp':stats[10],'max_hp':stats[12]}
    if self.world:
     self.world['player'].update(update)
     if 0 in self.latest:self.latest[0]['budget']=update['budget']
     self.emit('player_stats',actor_kind=3,received_ms=t,**copy.deepcopy(update))
     self.emit('speed',slot=0,budget=update['budget'])
     for index in (10,12):self.emit('vitals',actor_kind=3,index=index,value=stats[index],entity_id=None)
     self.observe_item_hp(update['hp'])
     self.observe_pet_stat_inventory(full=True)
     self.observe_evasion_owner_budget(update['budget'])
     self.observe_skill_stats(dict(enumerate(stats)))
  elif op in (0xb6,0xb8):
   update=player_growth_notice(b)
   if update is None:
    self.emit('growth_notice_unsupported',opcode=op,actor_kind=b[1],bytes=len(b))
   elif self.world:
    self.world['player'].update(update)
    self.emit('player_growth',actor_kind=3,received_ms=t,**copy.deepcopy(update))
    if op==0xb8:
     for index in (10,12):self.emit('vitals',actor_kind=3,index=index,value=update['stats'][index],entity_id=None)
  elif op in (0x75,0x76) and self.world:
   u=decode_update(b)
   if u is not None:await self.authoritative_update(u,t)
  elif self.world and op in REQUIRED:
   self.world['initial_sections'][hex(op)]={'bytes':len(b)-1,'payload_hex':b[1:].hex()}
  if self.world:
   if sale_before is not None and scroll_own and sale_before[0] is self.world and sale_before[1] is self.owner_pet_context:
    self.observe_shop_sale(b,inventory_before=sale_before[2],inventory_after=self.world['inventory'],gold_before=sale_before[3],gold_after=self.world['player'].get('gold'))
   self.check_shop_sale_continuity()
   if equipment_before is not None and equipment_before[0] is self.world and equipment_before[1] is self.owner_pet_context:
    self.observe_equipment(b,inventory_before=equipment_before[2],inventory_after=self.world['inventory'],gold_before=equipment_before[3],gold_after=self.world['player'].get('gold'))
   self.check_equipment_continuity()
   if pet_equipment_before is not None and pet_equipment_before[0] is self.world and pet_equipment_before[1] is self.owner_pet_context:
    self.observe_pet_equipment(b,pet_equipment_before[2],self.owner_pets,pet_equipment_before[4],self.world['player'].get('gold'),inventory_before=pet_equipment_before[3],inventory_after=self.world['inventory'])
   self.check_pet_equipment_continuity()
   self.observe_growth(b,self.skill_rx_seq)
   self.check_growth_continuity()
   self.observe_skill_allocation(b,self.skill_rx_seq)
   self.check_skill_allocation_continuity()
   self.observe_skill_learning(b,self.skill_rx_seq)
   self.check_skill_learning_continuity()
   self.check_quest_handoff_continuity()
   self.observe_ordinary_pickup(b);self.check_ordinary_pickup_continuity()
   self.observe_player_trade(b)
   self.check_pet_stat_continuity()
   self.check_pet_target_continuity();self.check_pet_positive_continuity()
   self.check_evasion_continuity();self.check_pet_heal_continuity();self.check_owner_pet_positive_continuity();self.check_owner_snatcher_continuity();self.check_owner_cleanse_continuity();self.check_fireball_continuity();self.check_monster_stun_continuity();self.check_area_stun_continuity();self.check_area_heal_continuity();self.check_area_damage_continuity();self.check_storage_item_continuity();self.check_storage_purchase_continuity();self.check_storage_gold_continuity();self.check_storage_pet_continuity()
   if scroll_before is not None and scroll_own and scroll_before[0] is self.world and scroll_before[1] is self.owner_pet_context:
    self.observe_pet_revive_scroll(b,scroll_before[2],self.owner_pets,scroll_before[4],self.world['player'].get('gold'),inventory_before=scroll_before[3],inventory_after=self.world['inventory'])
   self.check_pet_revive_scroll_continuity()
   self.check_pet_revive_payment_continuity();self.check_pet_synthesis_continuity()
   self.record_starter_snapshot(b)
   self.observe_starter_reward_packet(b)
   if self.starter_snapshot_error is None:self.compare_starter_reward_entry()
   self._starter_reward_publish()
   self.publish_hero_revival()
  if self.world:self.profession.observe(self,b);self.trial.observe(self,b);self.kelly.observe(self,b)
  if self.world and not self.loaded and self.pet_snapshot.complete and self.world['skills_snapshot_complete'] and REQUIRED.issubset(self.seen):
   if not self._entry_pet_motion_ready():return
   map_file=WEB/('world.json'if self.world['map']=='057'else f'maps/{self.world["map"]}/world.json')
   if not map_file.is_file():raise ProtocolError('Map assets not exported for current map')
   if self.collision_grid is None:
    data=json.loads(map_file.read_text());self.flags=bytearray(base64.b64decode(data['flags_b64']));self.height=data['height'];self.width=data['width']
    for cell in self.world['npc_block_centers']:apply_npc_block(self.flags,self.width,self.height,cell)
   epoch,client,world,zone=self.epoch,self.client,self.world,self.client.zone
   generation,snapshot=self.entry_generation,self.pet_snapshot
   current=lambda:self.epoch==epoch and self.client is client and self.world is world and getattr(client,'zone',None) is zone and self.entry_generation==generation and self.pet_snapshot is snapshot and snapshot.complete and world['skills_snapshot_complete'] and REQUIRED.issubset(self.seen) and self._entry_pet_motion_ready()
   await client.send_guarded(b'\x69',current)
   if not current():raise ProtocolError('Entry acknowledgment context changed')
   self.loaded=True;self.ready=True;self.phase='online'
   self.world['consumable_delay_state']=self.stat_item_delay_state()
   self.hero_revival_ready()
   self.return_scroll_ready()
   self.pet_target_ready();self.pet_positive_ready()
   if not current() or not self.ready or self.phase!='online':return
   if self.transition:
    self.transition.update(to_map=self.world['map'],cell=self.world['player']['cell'],epoch=self.epoch,completed_ms=now())
    travel=getattr(self,'_travel_arrival',None)
    if travel is not None:
     self.transition.update(expected_map=travel.route.destination,arrival_matches=arrival_matches(self,travel))
     self._travel_arrival=None
    self.transitions.append(dict(self.transition));self.transitions=self.transitions[-20:]
   self.fare.arrived(self)
   try:self.guild_members.departure.recheck_leave(self,self.guild_members.login_epoch(self))
   except (ValueError,OSError):pass
   self.emit('snapshot',state=self.state());self.emit('phase',phase='online',retry=self.retry)
 def _entry_pet_motion_ready(self):
  # The manager's selected-character roster is historical. Recall/summon can
  # change it before a same-connection map transfer; fresh67 owns this barrier.
  if not self._owner_pet_current():return False
  records=self.owner_pets.snapshot()['records']
  active={r['projection']['view']['slot']+1:r for r in records.values()
          if r['projection']['view']['storage']==0}
  return all(slot in self.latest and self.latest[slot].get('generation')==record['generation']
             for slot,record in active.items())
 def remember_npc_block(self,entity):
  if entity['kind']!=5 or self.collision_grid is not None:return
  centers=self.world.setdefault('npc_block_centers',[]);cell=entity['cell']
  if cell in centers:return
  centers.append(list(cell))
  if self.loaded:
   # Copy even when an offline test supplied immutable base flags.
   self.flags=bytearray(self.flags);apply_npc_block(self.flags,self.width,self.height,cell)
  self.emit('npc_blocks',centers=copy.deepcopy(centers))
 def owner_motion_current(self):
  c=self.owner_motion_context
  return c is not None and c[0]==self.epoch and c[1]is self.client and c[2]is self.world and c[3]is getattr(self.client,'zone',None) and c[4]==self.entry_generation
 def owner_motion_state(self):
  if not self.owner_motion_current():return None
  result=self.owner_motion_commands.view(self.latest.get(0))
  if result and (self.motion_proof is not True or self.motion_attack_tainted is not False):result.update(confirmed=False,motion_revision=None)
  return result
 def publish_owner_motion(self):
  if self.world is not None:
   self.world['owner_motion_eligibility']=self.owner_motion_state()
   self.emit('owner_motion_eligibility',state=copy.deepcopy(self.world['owner_motion_eligibility']))
 def reserve_owner_motion(self,kind):
  ticket=self.owner_motion_commands.reserve(kind);self.publish_owner_motion();return ticket
 async def authoritative_update(self,u,received):
  epoch=self.epoch;slot=u['slot'];p=self.pending
  if slot not in self.latest:return
  client,world,zone=self.client,self.world,getattr(self.client,'zone',None)
  entry_generation=self.entry_generation
  previous=self.latest[slot];generation=previous.get('generation')
  if generation is not None:
   u.update(generation=generation,motion_revision=previous.get('motion_revision',0)+1)
  if u['budget'] is None:u['budget']=self.world['player']['budget']
  if slot==0:
   target=tuple(u['target']);refresh=self.motion_refresh
   if not self.motion_attack_tainted and not self.motion_proof and refresh and target==refresh['target'] and received>=refresh['sent_ms']:
    self.motion_proof=True;self.motion_refresh=None
   self.motion_seen_targets.add(target);u['position_valid']=self.motion_proof;u['position_requires_resync']=self.motion_attack_tainted
  else:
   # An accepted current-slot 76 supplies its own coordinates. Only a stationary
   # wire position can authorize a targeted pet action; never infer arrival from
   # elapsed animation time. Pet combat attribution remains separately locked.
   u['position_valid']=u['cell']==u['target'];u['position_requires_resync']=False
   u['position_source']='wire_76'
  u.update(received_ms=received,delay_ms=self.delay_ms)
  if p and slot in p['slots'] and u['target']==p['targets'][p['slots'].index(slot)]:
   u['request_id']=p['id'];u['rtt_ms']=received-p['sent_ms']
   if slot==0:self.metrics.append({'request_id':p['id'],'rtt_ms':u['rtt_ms'],'received_ms':received,'server_tick':u['deadline'],'source':'standalone'})
   p['received'].append(slot)
   if set(p['received'])==set(p['slots']) and not p.get('sending'):self.pending=None
  self.latest[slot]=u;self.emit('wire_update',**u,entry_generation=entry_generation)
  if slot==0 and self.owner_motion_current():
   self.owner_motion_commands.observe(u['target'],u.get('motion_revision'));self.publish_owner_motion()
  async def deliver():
   await asyncio.sleep(u['delay_ms']/1000)
   current=self.latest.get(slot)
   if (epoch!=self.epoch or self.client is not client or self.world is not world
       or getattr(self.client,'zone',None) is not zone or self.entry_generation!=entry_generation
       or not self.ready or current is None
       or generation is not None and (current.get('generation')!=generation or current.get('motion_revision')!=u['motion_revision'])):
    self.dropped_old_updates+=1;return
   self.emit('update',**u,entry_generation=entry_generation,delivered_ms=now())
  self.task(deliver())
 async def send_motion_action(self,payload,guard=lambda:True,motion_ticket=None,*,after_guard=None):
  after_guard=guard if after_guard is None else after_guard
  if motion_ticket is None:motion_ticket=self.reserve_owner_motion('other')
  epoch,client,world,zone=self.epoch,self.client,self.world,self.client.zone
  entry_generation=self.entry_generation
  owned=lambda:self.epoch==epoch and self.client is client and self.world is world and getattr(client,'zone',None) is zone and self.entry_generation==entry_generation
  def write_gate():
   return owned() and self.ready and motion_ticket==self.owner_motion_commands.sequence and guard() and self.owner_motion_commands.gate(motion_ticket)
  try:await asyncio.wait_for(client.send_guarded(payload,write_gate),3)
  except (OSError,ProtocolError,TimeoutError,asyncio.CancelledError) as error:
   self.owner_motion_commands.fail(motion_ticket);self.publish_owner_motion()
   if owned():
    self.motion_proof=False;self.motion_refresh=None
    if 0 in self.latest:self.latest[0]['position_valid']=False
    self.set_phase('reconnecting',reason='Movement send requires authoritative resync')
    if client and client.zone:client.zone.writer.transport.abort()
   if isinstance(error,asyncio.CancelledError):raise
   raise ValueError('移动或攻击发送结果不明，正在重新同步') from error
  if owned() and self.ready and (not after_guard() or motion_ticket!=self.owner_motion_commands.sequence):
   # A changed participant or queued intent can invalidate a written move
   # before send_move installs its confirmation timeout. Do not strand pending.
   self.set_phase('reconnecting',reason='Movement context changed during send')
   zone.writer.transport.abort()
  if not owned() or not self.ready or not after_guard() or motion_ticket!=self.owner_motion_commands.sequence:raise ValueError('会话或动作成员已变化，旧移动或攻击结果已丢弃')
  self.owner_motion_commands.sent(motion_ticket);self.publish_owner_motion()
 def owner_move_plan(self,targets=None,actors=None):
  if not self._owner_pet_current():raise ValueError('宠物状态尚未同步')
  records=self.owner_pets.snapshot()['records']
  if actors is None:
   slots=[0]+[slot for slot in sorted(self.latest) if slot and records[f'0:{slot-1}']['projection']['view']['variant']==0]
   if targets is None:targets=[self.latest[slot]['target'] for slot in slots]
   if type(targets)is not list or len(targets)!=len(slots):raise ValueError('实体数量与当前出战状态不符')
   actors=[dict(slot=slot,generation=self.latest[slot]['generation'],target=target) for slot,target in zip(slots,targets)]
  return build_owner_move_plan(records,self.latest,actors)
 def owner_plan_current(self,plan):
  return self._owner_pet_current() and plan.matches(self.owner_pets.snapshot()['records'],self.latest)
 def selected_move_current(self,plan):
  if not self.owner_plan_current(plan):return False
  owner=self.world.get('player',{})
  if type(owner.get('hp'))is not int or owner['hp']<=0 or owner.get('status')==1:return False
  row=plan.public()['actors'][0];slot=row['slot'];motion=self.latest.get(slot,{})
  if slot:
   pet=self.world.get('pets',{}).get(f'0:{slot-1}',{})
   if pet.get('generation')!=row['generation'] or pet.get('variant')!=0 or type(pet.get('hp'))is not int or pet['hp']<=0 or pet.get('status')==1:return False
  # Reported C can lag actual C. A return to reported C during motion may be
  # ignored without75/76; neither wait for a guaranteed reply nor invent arrival.
  return not (row['target']==motion.get('cell') and motion.get('cell')!=motion.get('target'))
 async def send_move(self,targets=None,source='standalone',epoch=None,actors=None,selected_actor=None):
  single=selected_actor is not None
  if single and (targets is not None or actors is not None):raise ValueError('请选择一种明确移动意图')
  ticket=self.reserve_owner_motion('pet_move' if single and isinstance(selected_actor,dict) and selected_actor.get('slot')!=0 else 'move')
  async with self.request_lock:
   self.guild_members.vault.check_idle()
   if ticket!=self.owner_motion_commands.sequence:raise ValueError('移动意图已更新，请重新选择')
   if epoch is not None and epoch!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
   if not self.ready or not self.client:raise ValueError('独立会话尚未完成入图')
   self.check_skill_idle();self.check_shop_idle()
   if self.pending:raise ValueError('等待上一条服务器确认')
   if isinstance(self.inventory_intent,(CorePickup,OrdinaryPickup)):raise ValueError('请等待拾取结果同步')
   if isinstance(self.inventory_intent,InventoryTransfer):raise ValueError('请等待背包整理结果同步')
   if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
   plan=None
   if self.owner_pets is not None:
    if single:
     if not self._owner_pet_current():raise ValueError('宠物状态尚未同步')
     plan=build_selected_move_plan(self.owner_pets.snapshot()['records'],self.latest,selected_actor)
     if not self.selected_move_current(plan):raise ValueError('所选成员不可移动或目标存在歧义，请重新选择')
    else:
     if actors is None and not self.owner_roster_legacy_safe:raise ValueError('出战宠物已变化，请刷新页面后重新选择目标')
     plan=self.owner_move_plan(targets,actors)
    rows=plan.public()['actors'];slots=[row['slot'] for row in rows];targets=[row['target'] for row in rows];payload=plan.payload
   else:
    # Offline legacy fixtures do not have a real entry lifecycle. Production
    # always initializes it at 66; explicit versioned intents cannot bypass it.
    if actors is not None or single:raise ValueError('宠物状态尚未同步')
    slots=sorted(self.latest)
    if not isinstance(targets,list) or len(targets)!=len(slots) or any(not isinstance(p,list)or len(p)!=2 for p in targets):raise ValueError('实体数量与当前入图状态不符')
    payload=movement(targets)
   channel=1 if single and slots[0]>0 else 0
   if any(x>=self.width or y>=self.height or self.flags[x*self.height+y]&(1<<channel) for x,y in targets):raise ValueError('目标不可通行')
   has_owner=0 in slots
   if has_owner and not self.owner_motion_commands.prepare(ticket,targets[slots.index(0)]):raise ValueError('主人移动意图已变化')
   self.publish_owner_motion()
   e=self.emit('request',targets=targets,source=source,slots=slots)
   if has_owner and not self.motion_proof:
    target=tuple(targets[slots.index(0)])
    self.motion_refresh={'target':target,'sent_ms':e['bridge_ms']} if target not in self.motion_seen_targets else None
   changed=[(slot,target) for slot,target in zip(slots,targets) if target!=self.latest[slot]['target']]
   self.pending={'id':e['id'],'targets':[t for _,t in changed],'slots':[s for s,_ in changed],'received':[],'sent_ms':e['bridge_ms']} if changed else None
   sent_epoch,sent_client,sent_world=self.epoch,self.client,self.world
   collision_token=self.collision_move_token()
   await self.send_motion_action(payload,lambda:self.collision_move_current(collision_token) and (self.selected_move_current(plan) if single else plan is None or self.owner_plan_current(plan)),motion_ticket=ticket)
   if single:
    # Original73/74 clear only that member's attack reservation.
    self.emit('attack_stopped',actor=3 if slots[0]==0 else slots[0]-1)
   else:
    self.world['combat']['target']=None;self.emit('attack_stopped')
   async def expire():
    await asyncio.sleep(5)
    if self.epoch==sent_epoch and self.client is sent_client and self.world is sent_world and self.pending and self.pending['id']==e['id']:
     self.set_phase('reconnecting',reason='Movement confirmation timeout')
     if self.client and self.client.zone:self.client.zone.writer.transport.abort()
   self.task(expire());return {'request_id':e['id'],'epoch':self.epoch}
 def subset_move_current(self,plan):
  if not self.owner_plan_current(plan):return False
  owner=self.world.get('player',{})
  if type(owner.get('hp'))is not int or owner['hp']<=0 or owner.get('status')==1:return False
  for row in plan.public()['actors']:
   slot=row['slot'];motion=self.latest.get(slot,{})
   if slot:
    pet=self.world.get('pets',{}).get(f'0:{slot-1}',{})
    if pet.get('generation')!=row['generation'] or pet.get('variant')!=0 or type(pet.get('hp'))is not int or pet['hp']<=0 or pet.get('status')==1:return False
   if row['target']==motion.get('cell') and motion.get('cell')!=motion.get('target'):return False
  return True
 async def send_members(self,actors,epoch):
  # One public intent; individual original73/74 writes are not atomic.
  has_owner=type(actors)is list and any(type(a)is dict and a.get('slot')==0 for a in actors)
  ticket=self.reserve_owner_motion('move' if has_owner else 'pet_move')
  async with self.request_lock:
   self.guild_members.vault.check_idle()
   if ticket!=self.owner_motion_commands.sequence:raise ValueError('移动意图已更新，请重新选择')
   if epoch!=self.epoch or not self.ready or not self.client:raise ValueError('地图或会话已变化，请重新同步后操作')
   self.check_skill_idle();self.check_shop_idle()
   if self.pending:raise ValueError('等待上一条服务器确认')
   if isinstance(self.inventory_intent,(CorePickup,OrdinaryPickup,InventoryTransfer)):raise ValueError('请等待背包操作结果同步')
   if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
   if not self._owner_pet_current():raise ValueError('宠物状态尚未同步')
   plan=build_subset_move_plan(self.owner_pets.snapshot()['records'],self.latest,actors)
   if not self.subset_move_current(plan):raise ValueError('所选成员不可移动或目标存在歧义，请重新选择')
   rows=plan.public()['actors']
   for row in rows:
    x,y=row['target'];channel=1 if row['slot'] else 0
    if x>=self.width or y>=self.height or self.flags[x*self.height+y]&(1<<channel):raise ValueError('目标不可通行')
   if has_owner and not self.owner_motion_commands.prepare(ticket,rows[0]['target']):raise ValueError('主人移动意图已变化')
   self.publish_owner_motion()
   e=self.emit('request',targets=[r['target'] for r in rows],source='selected_members',slots=[r['slot'] for r in rows])
   pending=dict(id=e['id'],targets=[],slots=[],received=[],sent_ms=e['bridge_ms'],sending=True)
   self.pending=pending
   sent_epoch,client,world,zone,entry=self.epoch,self.client,self.world,self.client.zone,self.entry_generation
   collision=self.collision_move_token();attempted=[];written=[]
   def owned():
    return self.epoch==sent_epoch and self.client is client and self.world is world and getattr(client,'zone',None)is zone and self.entry_generation==entry
   def current():
    return owned() and self.ready and self.pending is pending and ticket==self.owner_motion_commands.sequence and self.collision_move_current(collision) and self.subset_move_current(plan)
   try:
    for row,payload in zip(rows,plan.payloads):
     slot=row['slot'];target=row['target']
     def gate():
      if not current():return False
      if slot not in attempted:
       # Synchronous with actual socket write: earlier matching75/76 cannot
       # acknowledge a member whose packet has not reached this gate.
       attempted.append(slot)
       if target!=self.latest[slot]['target']:
        pending['slots'].append(slot);pending['targets'].append(target)
       if slot==0 and not self.motion_proof:
        t=tuple(target);self.motion_refresh={'target':t,'sent_ms':now()} if t not in self.motion_seen_targets else None
      return True
     await self.send_motion_action(payload,gate,motion_ticket=ticket)
     written.append(slot)
     self.emit('attack_stopped',actor=3 if slot==0 else slot-1)
    pending['sending']=False
    if set(pending['received'])==set(pending['slots']):self.pending=None
    self.emit('members_move_sent',request_id=e['id'],attempted_slots=attempted[:],written_slots=written[:],atomic=False)
   except (Exception,asyncio.CancelledError) as error:
    # Includes cancellation and a failure between writes. A drain return is
    # only a written packet, never proof that every member reached its target.
    if self.epoch==sent_epoch and self.client is client and self.world is world:
     self.emit('members_move_unconfirmed',request_id=e['id'],attempted_slots=attempted[:],written_slots=written[:],atomic=False,entry_generation=entry)
    if owned():
     self.owner_motion_commands.fail(ticket);self.publish_owner_motion()
     self.motion_proof=False;self.motion_refresh=None
     if 0 in self.latest:self.latest[0]['position_valid']=False
     self.set_phase('reconnecting',reason='Selected member movement partially sent or unknown')
     zone.writer.transport.abort()
    if isinstance(error,asyncio.CancelledError):raise
    raise ValueError('所选成员移动可能部分发送，结果需重新同步；不会自动重发') from error
   async def expire():
    await asyncio.sleep(5)
    if owned() and self.pending is pending:
     self.set_phase('reconnecting',reason='Selected member movement confirmation timeout')
     zone.writer.transport.abort()
   self.task(expire())
   return dict(request_id=e['id'],epoch=sent_epoch,written_slots=written,waiting_slots=[slot for slot in pending['slots'] if slot not in pending['received']],atomic=False)
 def observe_inventory(self,slot=None,full=False):
  operation=self.inventory_intent
  if isinstance(operation,PetStatItemUse):return self.observe_pet_stat_inventory(slot,full)
  if not operation or isinstance(operation,(CorePickup,OrdinaryPickup)) or not self.world:return
  if self.inventory_requests.get(operation.request_id,{}).get('status')!='pending':return
  # Updates while queued for the socket write are state, not this request's ACK.
  if isinstance(operation,(InventoryTransfer,StatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) and not getattr(operation,'_gateway_write_gate_passed',False) and not (isinstance(operation,(StatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) and full):return
  if isinstance(operation,(StatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) and not full and self.skill_rx_seq<=getattr(operation,'_gateway_rx_floor',self.skill_rx_seq):return
  if isinstance(operation,DyeItemUse) and not self.dye_item_current(operation):return
  if isinstance(operation,EquipmentEnchant) and not self.enchant_current(operation):return
  if isinstance(operation,SynergyUpgrade) and not self.synergy_current(operation):return
  outcome=operation.observe(self.world['inventory']['pocket'],slot,full)
  if outcome is None:return
  self.finish_inventory(outcome)
  if outcome in ('conflict','unconfirmed'):self.reconcile_inventory()
 def observe_item_hp(self,value):
  operation=self.inventory_intent
  if not isinstance(operation,HpItemUse) or not self.world:return
  if self.inventory_requests.get(operation.request_id,{}).get('status')!='pending':return
  outcome=operation.observe_hp(self.world['inventory']['pocket'],value)
  if outcome is not None:
   self.finish_inventory(outcome)
   if outcome=='conflict':self.reconcile_inventory()
 def finish_inventory(self,status):
  operation=self.inventory_intent
  if not operation:return
  if isinstance(operation,(InventoryTransfer,OrdinaryPickup,StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) and status in ('unconfirmed','conflict'):operation.finish(status)
  if isinstance(operation,OrdinaryPickup):status=operation.status
  result={**operation.public(),'status':status}
  self.remember_inventory_history(operation,result)
  self.inventory_requests[operation.request_id]=result
  if self.world:self.world['inventory_operation']=result
  if self.world and isinstance(operation,(CorePickup,OrdinaryPickup)) and status!='pending':self.world['pickup_pending'].pop(str(operation.public()['drop']['id']),None)
  if status in ('confirmed','rejected'):self.inventory_intent=None
  self.emit('inventory_operation',operation=copy.deepcopy(result))
 def core_write_started(self):
  return isinstance(self.inventory_intent,CorePickup) and getattr(self.inventory_intent,'_gateway_write_gate_passed',False)
 def finish_core_observation(self,outcome):
  if outcome is None or self.world.get('inventory_operation',{}).get('status')!='pending':return
  self.finish_inventory(outcome)
  if outcome=='conflict':self.reconcile_inventory()
 def reconcile_inventory(self):
  # No economic retry. Reauthenticate to obtain a complete authoritative inventory.
  self.set_phase('reconnecting',reason='Inventory result requires authoritative resync')
  if self.client and self.client.zone:self.client.zone.writer.transport.abort()
 async def move_inventory(self,obj,kind='move'):
  async with self.request_lock:
   self.check_skill_idle();self.check_shop_idle()
   if obj.get('epoch')!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
   if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
   request_id=obj.get('request_id')
   if not isinstance(request_id,str) or not 1<=len(request_id)<=80 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id):raise ValueError('无效背包操作编号')
   if request_id in self.inventory_requests:
    previous=self.inventory_requests[request_id]
    if (kind,obj.get('source_slot'),obj.get('target_slot'),obj.get('expected'))!=(previous.get('kind','move'),previous.get('source_slot'),previous.get('target_slot'),previous.get('item')):raise ValueError('操作编号已用于另一请求')
    return copy.deepcopy(previous)
   if self.inventory_intent:raise ValueError('正在等待背包操作确认')
   if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
   if len(self.inventory_requests)>=256:raise ValueError('本次会话操作较多，请重新登录后继续整理')
   if self.world['pickup_pending']:raise ValueError('请等待拾取结果再整理背包')
   source,target=obj.get('source_slot'),obj.get('target_slot')
   # Validate before indexing; bool is not a protocol slot.
   if kind=='use_hp':
    if target is not None:raise ValueError('HP药水固定用于当前角色，不接受目标槽位')
    hp_use_request(source)
   else:move_request(source,target,1)
   pocket=self.world['inventory']['pocket'];item=pocket.get(str(source))
   if not item or item!=obj.get('expected'):raise ValueError('源槽物品已变化，请重新选择')
   if kind=='use_hp':
    hp,maximum=self.world['player'].get('hp'),self.world['player'].get('max_hp')
    if type(hp)is not int or type(maximum)is not int or not 0<hp<=maximum<=65535:raise ValueError('角色已死亡或生命状态尚未完整同步')
    operation=HpItemUse(request_id,source,item);payload=hp_use_request(source)
   else:
    if str(target) in pocket:raise ValueError('当前只支持将整堆物品移到空槽')
    payload=move_request(source,target,item['count'])
    operation=InventoryMove(request_id,source,target,item)
   return await self.submit_economic(operation,payload)
 async def submit_economic(self,operation,payload):
  # Caller holds request_lock. All asset intents share deduplication and recovery.
  self.retire_ordinary_pickup_watch()
  request_id=operation.request_id
  self.inventory_intent=operation
  if isinstance(operation,(InventoryTransfer,StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)):operation._gateway_write_gate_passed=False
  self.start_inventory_history(operation)
  result={**operation.public(),'status':'pending'}
  self.inventory_requests[request_id]=result;self.world['inventory_operation']=result
  self.emit('inventory_operation',operation=copy.deepcopy(result))
  epoch,client,world,zone=self.epoch,self.client,self.world,self.client.zone
  entry_generation=self.entry_generation
  core=isinstance(operation,CorePickup)
  if core:
   owner=self.owner_pet_context
   revision=self.owner_pets.snapshot()['revision']
   operation._gateway_write_gate_passed=False
  transfer_before=copy.deepcopy(world['inventory']['pocket']) if isinstance(operation,InventoryTransfer) else None
  def current():return self.epoch==epoch and self.client is client and self.world is world and getattr(self.client,'zone',None) is zone and (not isinstance(operation,(StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)) or self.entry_generation==entry_generation) and (not isinstance(operation,EquipmentEnchant) or self.enchant_current(operation)) and (not isinstance(operation,SynergyUpgrade) or self.synergy_current(operation))
  def writable():
   valid=(current() and self.ready and self.inventory_intent is operation
          and self.inventory_requests.get(request_id,{}).get('status')=='pending'
          and (transfer_before is None or world['inventory']['pocket']==transfer_before)
          and (not isinstance(operation,StatItemUse) or self.stat_item_writable(operation))
          and (not isinstance(operation,DyeItemUse) or self.dye_item_writable(operation))
          and (not isinstance(operation,EquipmentEnchant) or self.enchant_writable(operation))
          and (not isinstance(operation,SynergyUpgrade) or self.synergy_writable(operation))
          and (not isinstance(operation,PetStatItemUse) or self.pet_stat_item_writable(operation)))
   if valid and core:
    # The ground slot alone is not an identity. Recheck after waiting for
    # the socket lock, before any incoming 67/87 can count for this pickup.
    valid=(not self.core_write_started() and entry_generation==self.entry_generation
           and owner is self.owner_pet_context and self._owner_pet_current()
           and revision==self.owner_pets.snapshot()['revision']
           and self.core_writable(operation))
    if valid:operation._gateway_write_gate_passed=True
   # Connection.send calls this under its write lock, with no await before write.
   if valid and isinstance(operation,(InventoryTransfer,StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)):
    if isinstance(operation,(StatItemUse,PetStatItemUse)):self.mark_stat_delay_write(operation)
    operation._gateway_write_gate_passed=True
    if isinstance(operation,(StatItemUse,PetStatItemUse,DyeItemUse,EquipmentEnchant,SynergyUpgrade)):operation._gateway_rx_floor=self.skill_rx_seq
   return valid
  try:
   try:await asyncio.wait_for(client.send_guarded(payload,writable),3)
   finally:
    if isinstance(operation,(StatItemUse,PetStatItemUse)):self.finish_stat_delay_send(operation)
  except (OSError,ProtocolError,TimeoutError,asyncio.CancelledError) as error:
   captured=None
   if current() and self.inventory_intent is operation and self.inventory_requests.get(request_id,{}).get('status')=='pending':
    self.finish_inventory('unconfirmed');captured=copy.deepcopy(self.inventory_requests[request_id]);self.reconcile_inventory()
   if isinstance(error,asyncio.CancelledError):raise
   if captured is not None:return captured
   if not current():raise ValueError('会话已变化，旧操作结果以重新同步的背包为准') from error
   return copy.deepcopy(self.inventory_requests[request_id])
  if not current():raise ValueError('会话已变化，旧操作结果以重新同步的背包为准')
  async def expire():
   await asyncio.sleep(3)
   if current() and self.inventory_intent is operation and self.inventory_requests.get(request_id,{}).get('status')=='pending':
    self.finish_inventory('unconfirmed');self.reconcile_inventory()
  if self.inventory_intent is operation and self.inventory_requests.get(request_id,{}).get('status')=='pending':self.task(expire())
  return copy.deepcopy(self.inventory_requests[request_id])
 def core_writable(self,operation):
  w=self.world;p=w['player'];expected=operation.public()['drop'];key=str(expected['id'])
  drop=w['drops'].get(key)
  return (key in w['pickup_pending'] and drop is not None and all(drop.get(k)==v for k,v in expected.items())
          and p['entity_id']==operation.actor_id and type(p.get('hp')) is int and p['hp']>0 and p.get('status')!=1
          and w.get('pets_snapshot_complete') is True and not self.pending and not w['combat']['target']
          and not self.dialog_session.pending and not self.dialog_session.uncertain
          and self.motion_proof and reported_near(self.latest[0],expected['cell'],1,self.flags,self.width,self.height))
 async def pickup_core(self,obj):
  async with self.request_lock:
   self.check_skill_idle();self.check_shop_idle()
   if obj.get('epoch')!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
   if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
   request_id=obj.get('request_id');expected=obj.get('expected')
   if not isinstance(request_id,str) or not 1<=len(request_id)<=80 or not all(c.isascii() and (c.isalnum() or c in '-_') for c in request_id):raise ValueError('无效核心操作编号')
   if request_id in self.inventory_requests:
    previous=self.inventory_requests[request_id]
    if previous.get('kind')!='pickup_core' or previous.get('drop')!=expected:raise ValueError('操作编号已用于另一请求')
    return copy.deepcopy(previous)
   if self.inventory_intent or self.world['pickup_pending']:raise ValueError('请等待物品操作结果')
   if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
   if len(self.inventory_requests)>=256:raise ValueError('本次会话操作较多，请重新登录后继续')
   if not self.world.get('pets_snapshot_complete'):raise ValueError('宠物口袋尚未完整同步')
   fields=('id','kind','resource','variant','cell','generation')
   if not isinstance(expected,dict) or set(expected)!=set(fields):raise ValueError('请选择当前地面核心')
   identity=expected['id'];payload=core_pickup_request(identity)
   drop=self.world['drops'].get(str(identity))
   if not drop or drop.get('kind')!=1 or {k:drop.get(k) for k in fields}!=expected:raise ValueError('地面核心已变化，请重新选择')
   hp=self.world['player'].get('hp')
   if type(hp)is not int or hp<=0 or self.world['player'].get('status')==1:raise ValueError('角色生命状态尚未就绪')
   if self.pending or self.world['combat']['target']:raise ValueError('请先停止移动和战斗再拾取核心')
   if not self.motion_proof or not reported_near(self.latest[0],drop['cell'],1,self.flags,self.width,self.height):raise ValueError('请靠近核心并等待服务器位置确认')
   operation=CorePickup.from_lifecycle(request_id,expected,self.owner_pets,self.world['player']['entity_id'],self.epoch)
   self.world['pickup_pending'][str(identity)]=now()
   return await self.submit_economic(operation,payload)
 def publish_dialog(self,result=None):
  self.observe_skill_learning_dialog(result)
  self.dialog=copy.deepcopy(self.dialog_session.dialog)
  self._starter_reward_publish()
  self.emit('npc_session',state=self.kelly.snapshot(self,self.trial.snapshot(self)),result=result)
  if (self.dialog or {}).get('resource') in FARES:self.fare.publish(self)
  self.emit('dialog',dialog=copy.deepcopy(self.dialog))
 def invalidate_npc(self,key):
  self.invalidate_quest_handoff_npc(key)
  self.invalidate_npc300_guidance_npc(key)
  self.invalidate_storage_npc(key)
  flow=self.dialog_session;active=flow.pending or flow.dialog
  if not active or key!=f"5:{active['npc']}":return
  if flow.pending:
   result=flow.expire(flow.pending['request_id']);self.publish_dialog(result);self.reconcile_inventory()
  else:flow.close();self.publish_dialog()
 async def npc_action(self,path,obj):
  async with self.request_lock:
   if obj.get('epoch')!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
   if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
   if path!='/api/npc/close':self.check_skill_idle();self.check_shop_idle()
   flow=self.dialog_session
   if path=='/api/npc/close':
    # Closing only hides the local conversation; an in-flight request stays owned.
    active=flow.pending or flow.dialog
    if active and obj.get('request_id')!=active['request_id']:raise ValueError('旧对话已失效，不能关闭新窗口')
    if self.quest_handoff_pending is not None and active and active['request_id']==self.quest_handoff_pending['request']['request_id']:return {'closed':True}
    flow.close();self.publish_dialog();return {'closed':True}
   if not isinstance(obj.get('npc_key'),str) or type(obj.get('expected_resource'))is not int:raise ValueError('无效NPC身份')
   entity=self.world['entities'].get(obj.get('npc_key'))
   if not entity or entity['kind']!=5 or entity['resource']!=obj.get('expected_resource'):raise ValueError('NPC已离开或身份已变化')
   restricted=entity['resource'] in (265,269,322) or (
       entity['resource']==207 and (type(self.world['player'].get('type')) is not int or self.world['player']['type']!=3))
   if restricted and (flow.dialog or flow.pending or flow.uncertain or
       type(obj.get('epoch')) is not int or set(obj)!={'epoch','request_id','npc_key','npc_generation','expected_resource'}):
    raise ValueError('请结束当前对话，重新核对职业导师')
   proof=mentor_read(self,obj['npc_key'],obj.get('npc_generation'),obj['expected_resource']) if restricted else None
   if restricted and (not proof or path!='/api/npc/open'):
    raise ValueError(mentor_error(entity['resource'],self.world['player'].get('type')))
   policy=POLICY.get(entity['resource'])
   if not policy:raise ValueError('此NPC服务尚未完成行为核验')
   def current_speaker():
    return entity.get('resource')==obj['expected_resource'] and field_read_current(self.world,entity,obj.get('npc_generation'))
   if not current_speaker():raise ValueError('请在当前地图重新选择对话对象')
   if not menu_allowed(entity['resource'],self.world):raise ValueError('此NPC的后续任务阶段尚未开放；不会重复写入进度')
   choice=1 if path=='/api/npc/open' else obj.get('choice')
   revision=None if path=='/api/npc/open' else obj.get('revision')
   npc_request(entity['id'],choice)
   if path=='/api/npc/select' and (revision is None or choice not in policy['choices']):raise ValueError('此选项的结果尚未完成核验')
   if entity['resource'] in INQUIRIES and choice!=1 and choice not in inquiry_choices(flow,entity):
    raise ValueError('此处只可询问当前人物的首轮选项，请关闭后重新核对。')
   if entity['resource']==201 and not self.kelly.allow_read(self,entity,choice):
    raise ValueError('请先核实本次任务完成记录。')
   if entity['resource'] in TRIAL_READS and path=='/api/npc/select' and not trial_page_current(flow,entity):
    raise ValueError('体验道具分类已变化，请关闭后重新核对。')
   if self.inventory_intent or self.world['pickup_pending']:raise ValueError('请等待物品操作结果')
   if self.pending or self.world['combat']['target']:raise ValueError('请先停止移动和战斗')
   if not self.motion_proof or not reported_near(self.latest[0],entity['cell'],16,self.flags,self.width,self.height):raise ValueError('请靠近NPC并等待服务器位置确认')
   self.close_shop_sale_for_handoff()
   travel=prepare_travel(self,entity,obj.get('npc_generation'),choice,revision)
   result,send=flow.request(obj.get('request_id'),entity['id'],entity['resource'],choice,revision)
   if not send:return result
   if travel:
    flow.travel_binding=(result['request_id'],travel.contact)
    flow.travel_observation=travel.observation
   if entity['resource'] in FARES:flow.fare_speaker=(result['request_id'],entity.get('entry_generation'))
   if entity['resource'] in INQUIRIES:flow.inquiry_speaker=(result['request_id'],entity['entry_generation'])
   if entity['resource']==201:flow.kelly_page=(result['request_id'],entity['entry_generation'])
   if entity['resource'] in TRIAL_READS and choice==1:flow.trial_speaker=(result['request_id'],entity['entry_generation'])
   if entity['resource']==290 and choice==2:flow.trial_page=(result['request_id'],entity['entry_generation'])
   self.publish_dialog(result);epoch,client,world,zone=self.epoch,self.client,self.world,self.client.zone;request_id=result['request_id']
   owned=lambda:self.epoch==epoch and self.client is client and self.world is world and getattr(client,'zone',None) is zone and self.dialog_session is flow
   allowed=lambda:owned() and self.ready and current_speaker() and (not restricted or proof==mentor_read(self,obj['npc_key'],obj.get('npc_generation'),obj['expected_resource'])) and menu_allowed(entity['resource'],world) and world['entities'].get(obj['npc_key']) is entity and flow.pending is not None and flow.pending['request_id']==request_id and (not travel or travel.current(self,request_id))
   try:await asyncio.wait_for(client.send_guarded(npc_request(entity['id'],choice),allowed),3)
   except (OSError,ProtocolError,TimeoutError,asyncio.CancelledError) as error:
    if owned():
     uncertain=flow.expire(request_id)
     if uncertain:self.publish_dialog(uncertain);self.reconcile_inventory()
    if isinstance(error,asyncio.CancelledError):raise
    if not owned():raise ValueError('会话已变化，旧对话已失效') from error
    return copy.deepcopy(flow.requests[request_id])
   if self.epoch!=epoch or self.client is not client or self.world is not world or getattr(client,'zone',None) is not zone or self.dialog_session is not flow:raise ValueError('会话已变化，旧对话已失效')
   async def expire():
    await asyncio.sleep(3)
    if self.epoch==epoch and self.client is client and self.world is world and getattr(client,'zone',None) is zone and self.dialog_session is flow:
     uncertain=flow.expire(request_id)
     if uncertain:self.publish_dialog(uncertain);self.reconcile_inventory()
   self.task(expire());return copy.deepcopy(flow.requests[request_id])
 async def api_post(self,path,obj):
  if path not in ('/api/login','/api/logout','/api/characters/select','/api/characters/cancel',
                  '/api/characters/templates','/api/resync','/api/guild/members','/api/guild/store'):
   vault=self.guild_members.vault
   vault.check_idle()
   if vault.visit.mode and path not in ('/api/move','/api/move-members','/api/move-actor'):
    raise ValueError('本次仅办理公会仓库业务，请先完成核对。')
  if path not in ('/api/login','/api/logout','/api/characters/select','/api/characters/cancel',
                  '/api/characters/templates','/api/resync','/api/fault','/api/pets/synthesis/close'):
   self.synthesis_journal.check_idle(self)
   if path not in ('/api/npc/open','/api/npc/select','/api/npc/close','/api/quests/action',
                   '/api/chat/whisper','/api/chat/contact','/api/chat/channel','/api/guild/chat','/api/guild/members'):
    self.check_quest_recovery()
  if path not in ('/api/login','/api/logout','/api/characters/select','/api/characters/cancel','/api/characters/templates'):
   self.trial.check_idle();self.kelly.check_idle()
  if path=='/api/guild/charter':return await self.charter.action(self,obj)
  if path=='/api/guild/store':return await self.guild_members.vault.inspect(self,self.guild_members,obj)
  if path=='/api/guild/invite':return await self.guild_members.invitation.action(self,self.guild_members,obj)
  if path=='/api/guild/departure':return await self.guild_members.departure.action(self,self.guild_members,obj)
  if path=='/api/guild/admission':return await self.guild_members.admission.action(self,self.guild_members,obj)
  if path=='/api/guild/members':return await self.guild_members.query(self,obj)
  if path=='/api/guild/transfer':return await self.guild_members.transfer.action(self,self.guild_members,obj)
  if path=='/api/guild/duty':return await self.guild_members.duty.action(self,self.guild_members,obj)
  if path=='/api/guild/chat':return await self.guild_members.send(self,obj)
  if path not in ('/api/login','/api/logout','/api/characters/select','/api/characters/cancel','/api/characters/templates'):
   self.charter.check_idle()
  if path=='/api/quests/profession':return await self.profession.submit(self,obj)
  if path=='/api/quests/profession-preview':return await self.profession.preview(self,obj)
  if path=='/api/npc/fare':return await self.fare.submit(self,obj)
  if path=='/api/quests/kelly':return await self.kelly.submit(self,obj)
  if path=='/api/npc/trial-gift':return await self.trial.submit(self,obj)
  if path not in ('/api/login','/api/logout','/api/resync','/api/fault','/api/characters/select','/api/characters/cancel','/api/characters/templates'):
   self.fare.check_idle();self.profession.check_idle()
  if path=='/api/player-trade':return await self.player_trade(obj)
  if path=='/api/chat/channel':return await self.channel_chat(obj)
  if path=='/api/chat/contact':return await self.contact_chat(obj)
  if path not in ('/api/login','/api/logout','/api/fault','/api/resync','/api/chat/whisper','/api/npc/close') and not path.startswith('/api/characters/'):
   self.check_player_trade_idle()
  if path=='/api/party':return await self.party_action(obj)
  if (path.startswith("/api/skill/") and path!="/api/skill/pet-positive"
      and type(obj)is dict and type(obj.get("request_id"))is str
      and obj["request_id"] in self._pet_positive_requests):
   raise ValueError("其他技能操作编号不能重新使用")
  if path=='/api/player/revive':return await self.revive_hero(obj)
  if path=='/api/chat/whisper':return await self.whisper_chat(obj)
  if path=='/api/npc/starter-reward':return await self.starter_reward_action(obj)
  if path=='/api/characters/select':return await self.select_character(obj)
  if path=='/api/characters/templates':return await self.read_character_templates(obj)
  if path=='/api/characters/create':
   try:return await self.create_character(obj)
   except CreationNotSubmitted as error:return {'status':'not_submitted','message':str(error)}
  if path=='/api/characters/cancel':
   if type(obj)is not dict:raise ValueError('无效选角取消请求')
   await self.logout(selection_guard=obj);return {'offline':True,'epoch':self.epoch}
  if path=='/api/pets/revive/scroll':return await self.revive_pet_with_scroll(obj)
  if path=='/api/pets/revive/all':return await self.revive_all_pets(obj)
  if path=='/api/pets/revive/one':return await self.revive_one_pet(obj)
  if path=='/api/pets/synthesis/execute':return await self.execute_pet_synthesis(obj)
  if path in ('/api/pets/synthesis/open','/api/pets/synthesis/query','/api/pets/synthesis/close'):return await self.pet_synthesis_action(path,obj)
  if path in ('/api/pets/revive/open','/api/pets/revive/close'):return await self.pet_revive_action(path,obj)
  if path=='/api/pets/summon':return await self.summon_pet(obj)
  if path=='/api/pets/recall':return await self.recall_pet(obj)
  if path=='/api/pets/move':return await self.move_pocket_pet(obj)
  if path=='/api/pets/equipment/equip':return await self.equip_pocket_pet(obj)
  if path=='/api/pets/equipment/unequip':return await self.unequip_pocket_pet(obj)
  if path=='/api/equipment/equip':return await self.equip_item(obj)
  if path=='/api/equipment/unequip':return await self.unequip_item(obj)
  if path=='/api/quests/action':return await self.quest_action(obj)
  if path=='/api/quests/npc300-guidance':return await self.npc300_guidance_action(obj)
  if path=='/api/quests/tree-handoff':return await self.quest_handoff_action(obj)
  if path=='/api/skills/learn':return await self.skill_learning_action(obj)
  if path=='/api/skills/allocate':return await self.allocate_skill_points(obj)
  if path=='/api/player/allocate':return await self.allocate_player_stat(obj)
  if path=='/api/inventory/transfer':return await self.transfer_inventory(obj)
  if path=='/api/storage/purchase':return await self.purchase_storage(obj)
  if path=='/api/storage/item':return await self.transfer_storage_item(obj)
  if path=='/api/storage/gold':return await self.transfer_storage_gold(obj)
  if path=='/api/storage/pet':return await self.transfer_storage_pet(obj)
  if path in ('/api/storage/open','/api/storage/quote','/api/storage/detail','/api/storage/pet_detail','/api/storage/close'):return await self.storage_action(path,obj)
  if path=='/api/shop/sell/open':return await self.open_shop_sale(obj)
  if path=='/api/shop/sell/close':return await self.close_shop_sale(obj)
  if path=='/api/shop/sell/one':return await self.sell_shop_item(obj)
  if path=='/api/shop/buy-one':return await self.buy_shop_item(obj)
  if path=='/api/shop/buy':return await self.buy_ordinary_shop_item(obj)
  if path in ('/api/shop/open','/api/shop/close'):return await self.shop_action(path,obj)
  if path=='/api/skill/self-evasion':return await self.cast_self_evasion(obj)
  if path=='/api/skill/pet-positive':return await self.cast_pet_positive(obj)
  if path=='/api/skill/pet-target':return await self.cast_pet_target(obj)
  if path=='/api/skill/monster-stun':return await self.cast_monster_stun(obj)
  if path=='/api/skill/owner-weaken':return await self.cast_owner_weaken(obj)
  if path=='/api/skill/owner-bind':return await self.cast_owner_bind(obj)
  if path=='/api/inventory/enchant':return await self.enchant_inventory(obj)
  if path=='/api/inventory/synergy-upgrade':return await self.synergy_upgrade_inventory(obj)
  if path=='/api/inventory/use-dye':return await self.use_dye_inventory(obj)
  if path=='/api/inventory/use-return-scroll':return await self.use_return_scroll(obj)
  if path=='/api/skill/area-damage':return await self.cast_area_damage(obj)
  if path=='/api/skill/area-heal':return await self.cast_area_heal(obj)
  if path=='/api/skill/area-stun':return await self.cast_area_stun(obj)
  if path=='/api/skill/owner-cleanse':return await self.cast_owner_cleanse(obj)
  if path=='/api/skill/owner-snatcher':return await self.cast_owner_snatcher(obj)
  if path=='/api/skill/fireball':return await self.cast_fireball(obj)
  if path=='/api/skill/heal-pet':return await self.cast_pet_heal(obj)
  if path=='/api/skill/owner-pet-positive':return await self.cast_owner_pet_positive(obj)
  if path=='/api/skill/self-effect':return await self.cast_self_effect(obj)
  if path=='/api/skill/self-heal':return await self.cast_self_heal(obj)
  if path=='/api/resync':
   async with self.request_lock:
    if obj.get('epoch')!=self.epoch or not self.ready or not self.client:raise ValueError('会话已变化，请等待同步')
    self.check_skill_idle();self.check_shop_idle()
    if self.inventory_intent or self.world['pickup_pending'] or self.dialog_session.pending:raise ValueError('请等待当前操作结束后同步')
    self.set_phase('reconnecting',reason='Requested authoritative position resync')
    self.client.zone.writer.transport.abort()
    return {'resyncing':True,'epoch':self.epoch}
  if path in ('/api/move','/api/move-actor','/api/move-members','/api/teleporter','/api/attack','/api/stop','/api/pickup','/api/core/pickup','/api/inventory/move','/api/inventory/use-hp','/api/npc/open','/api/npc/select','/api/npc/close') and obj.get('epoch')!=self.epoch:
   raise ValueError('地图或会话已变化，请重新同步后操作')
  if path in ('/api/npc/open','/api/npc/select','/api/npc/close'):return await self.npc_action(path,obj)
  if path=='/api/move-members':
   if set(obj)!={'epoch','actors'} or type(obj['epoch'])is not int or type(obj['actors'])is not list:raise ValueError('无效多成员移动意图')
   return await self.send_members(obj['actors'],obj['epoch'])
  if path=='/api/move-actor':
   if set(obj)!={'epoch','actor'} or type(obj['epoch'])is not int or type(obj['actor'])is not dict:raise ValueError('无效单成员移动意图')
   return await self.send_move(epoch=obj['epoch'],selected_actor=obj['actor'])
  if path=='/api/move':
   if ('actors'in obj)==('targets'in obj):raise ValueError('请选择一种明确移动意图')
   if 'actors'in obj and type(obj['actors'])is not list:raise ValueError('无效移动成员')
   return await self.send_move(obj.get('targets'),epoch=obj['epoch'],actors=obj.get('actors'))
  if path=='/api/inventory/move':return await self.move_inventory(obj)
  if path=='/api/inventory/use-stat':return await self.use_stat_inventory(obj)
  if path=='/api/inventory/use-pet-stat':return await self.use_pet_stat_inventory(obj)
  if path=='/api/inventory/use-hp':return await self.move_inventory(obj,'use_hp')
  if path=='/api/core/pickup':return await self.pickup_core(obj)
  if path=='/api/pickup':return await self.pickup_item(obj)
  if path in ('/api/attack','/api/stop'):
   if path=='/api/attack':
    expected=obj.get('expected_target');key=obj.get('target')
    if (type(expected)is not dict or set(expected)!={'resource','entry_generation'}
        or type(expected['resource'])is not int or not 1<=expected['resource']<=65535
        or type(expected['entry_generation'])is not int or not 1<=expected['entry_generation']<=9007199254740991
        or type(key)is not str):raise ValueError('请提供当前怪物的完整目标身份')
    target_resource,target_generation=expected['resource'],expected['entry_generation']
   ticket=self.reserve_owner_motion('attack' if path=='/api/attack' else 'stop')
   async with self.request_lock:
    if ticket!=self.owner_motion_commands.sequence:raise ValueError('动作意图已更新，请重新选择')
    self.check_skill_idle();self.check_shop_idle()
    if obj.get('epoch')!=self.epoch:raise ValueError('地图或会话已变化，请重新同步后操作')
    if not self.ready or not self.world or not self.client:raise ValueError('请等待重新入图')
    if self.dialog_session.pending or self.dialog_session.uncertain:raise ValueError('请等待NPC对话结果同步')
    if isinstance(self.inventory_intent,(CorePickup,OrdinaryPickup)):raise ValueError('请等待拾取结果同步')
    if isinstance(self.inventory_intent,InventoryTransfer):raise ValueError('请等待背包整理结果同步')
    if path=='/api/attack':
     e=self.world['entities'].get(key)
     if (not e or type(e.get('id'))is not int or not 0<=e['id']<=1023
         or key!=f"4:{e['id']}" or e.get('kind')!=4):raise AttackTargetRejected('目标已死亡或离开视野',obj)
     target_id=e['id']
     def target_identity_current():
      current=self.world['entities'].get(key)
      return (current is e and type(current.get('id'))is int and current['id']==target_id
              and type(current.get('kind'))is int and current['kind']==4
              and type(current.get('resource'))is int and current['resource']==target_resource
              and type(current.get('entry_generation'))is int and current['entry_generation']==target_generation)
     def target_current():
      return target_identity_current() and type(e.get('hp'))is int and e['hp']>0 and e.get('status')!=1
     if not target_current():raise AttackTargetRejected('怪物身份或生命已变化，请重新选择',obj)
     # The public combat projection tracks one target for the entire party.
     # It can be joined, but not overwritten while another member may be fighting.
     identity=(key,target_resource,target_generation)
     def can_join():
      active=self.world['combat']['target']
      return active is None or (active==key and self._attack_target_identity in (None,identity))
     if not can_join():raise ValueError('请先停止当前战斗再更换攻击目标')
     actor=obj.get('actor',3)
     if type(actor)is not int or not 0<=actor<=3:raise ValueError('无效攻击成员')
     pet_generation=None
     if actor!=3:
      pet=self.world['pets'].get(f'0:{actor}')
      if pet is None:raise ValueError('宠物不在出战栏')
      if self.owner_pets is not None:
       pet_generation=pet['generation'];expected=obj.get('generation')
       if expected is None and self.owner_roster_legacy_safe:expected=pet_generation
       if type(expected)is not int or expected!=pet_generation:raise ValueError('出战宠物已变化，请重新选择')
     pet_current=lambda:pet_generation is None or self._owner_pet_current() and self.world['pets'].get(f'0:{actor}',{}).get('generation')==pet_generation
     def actor_alive():
      owner=self.world['player']
      if type(owner.get('hp'))is not int or owner['hp']<=0 or owner.get('status')==1:return False
      if actor==3:return True
      current=self.world['pets'].get(f'0:{actor}',{})
      return (type(current.get('variant'))is int and current['variant']==0
              and type(current.get('hp'))is int and current['hp']>0 and current.get('status')!=1)
     actor_current=lambda:target_current() and can_join() and pet_current() and actor_alive()
     actor_after=lambda:target_identity_current() and pet_current()
     if not actor_alive():raise ValueError('主人或出战宠物当前不可攻击，请重新选择')
     if actor==3:
      self.motion_proof=False;self.motion_refresh=None;self.motion_attack_tainted=True
      self.motion_seen_targets.add(tuple(self.latest[0]['target']));self.latest[0].update(position_valid=False,position_requires_resync=True)
     pet_motion_before=None
     def attack_write_guard():
      nonlocal pet_motion_before
      if not actor_current():return False
      if actor<3:pet_motion_before=self.latest.get(actor+1)
      return True
     await self.send_motion_action(attack_request(target_id,actor),attack_write_guard,motion_ticket=ticket,after_guard=actor_after)
     if actor<3:
      self.invalidate_pet_attack_position(actor,pet_generation,pet_motion_before)
      self.pet_target_attack(actor);self.check_pet_positive_continuity()
     # A normal same-identity death during drain does not undo a written 7A.
     # Never announce a new reservation for a dead target or member.
     if actor_current():
      self._attack_target_identity=identity
      bind_combat_actor(getattr(self,'_combat_entries',{}),key,target_generation,actor)
      self.world['combat']['target']=key;self.emit('attack_requested',target=key,actor=actor,target_entry_generation=target_generation)
     return {'sent':True}
    if path=='/api/stop':
     if self.pending:raise ValueError('请等待移动确认后停止攻击')
     if not self.motion_proof:self.motion_refresh=None
     # A normal move request clears all reserved attacks, even at the current targets.
     plan=self.owner_move_plan() if self.owner_pets is not None else None
     collision_token=self.collision_move_token()
     await self.send_motion_action(plan.payload if plan else movement([u['target']for _,u in sorted(self.latest.items())]),lambda:self.collision_move_current(collision_token) and (plan is None or self.owner_plan_current(plan)),motion_ticket=ticket)
     self.world['combat']['target']=None;self.emit('attack_stopped');return {'sent':True}
  if path=='/api/teleporter':
   if not self.ready or not self.world or self.world['map']!='057':raise ValueError('请先进入 057 马吉利塔')
   npc=next((e for e in self.world['entities'].values()if e['kind']==5 and e['resource']==283),None)
   if not npc:raise ValueError('请先走到瞬移能手附近 (159,101)')
   choice=obj.get('choice',1)
   if type(choice)is not int or choice not in (1,2):raise ValueError('当前已验证此NPC的打开和布迈雪地传送')
   intent={'epoch':obj.get('epoch'),'request_id':obj.get('request_id') or f'legacy-{self.serial+1}',
           'npc_key':npc['key'],'expected_resource':npc['resource']}
   if choice==2:intent.update(choice=2,revision=self.dialog_session.dialog.get('revision') if self.dialog_session.dialog else None)
   return await self.npc_action('/api/npc/open' if choice==1 else '/api/npc/select',intent)
  if path=='/api/login':
   if type(obj)is not dict or obj and (set(obj)!={'select_character'} or obj['select_character'] is not True):raise ValueError('无效登录请求')
   await self.login(select_character=bool(obj));return {'started':True,'epoch':self.epoch}
  if path=='/api/logout':await self.logout();return {'offline':True}
  if path=='/api/fault':
   if not self.ready or not self.client or not self.client.zone:raise ValueError('请先独立登录')
   ms=obj.get('outage_ms',1500)
   if type(ms)is not int or not 0<=ms<=10000:raise ValueError('Invalid outage duration')
   self.fault_until=now()+ms;self.emit('fault',action='drop_owned_zone_socket',outage_ms=ms)
   self.set_phase('reconnecting',reason='Local disconnect experiment');self.client.zone.writer.transport.abort()
   return {'dropped':True}
  if path=='/api/arm':raise ValueError('独立模式不需要原客户端校准')
  return await super().api_post(path,obj)
def allowed_social_names(value):
 """Allow up to four founders and one independent observer. Reject the whole list on error."""
 import re
 names=value.split(',')
 if (len(names)>5 or len(set(n.casefold() for n in names))!=len(names)
     or not all(re.fullmatch('[A-Za-z0-9]{1,12}',n) for n in names)):
  return frozenset()
 return frozenset(names)

async def main(bridge_class=StandaloneBridge):
 import os
 bridge=bridge_class(capture_packets=True)
 bridge.social_allowed_names=allowed_social_names(os.environ.get('LRMM_SOCIAL_NAMES',''))
 if bridge.social_allowed_names:
  trial_name=os.environ.get('LRMM_TRIAL_GIFT')
  if trial_name and trial_name in bridge.social_allowed_names:bridge.trial.name=trial_name
  bridge.local_chat_enabled=os.environ.get('LRMM_LOCAL_CHAT')=='1'
  if os.environ.get('LRMM_GUILD_ADMISSION'):
   if any(os.environ.get(k) for k in ('LRMM_GUILD_NAME','LRMM_GUILD_DUTY','LRMM_GUILD_TRANSFER')):
    raise ValueError('请分开办理入会和其他会务。')
   bridge.guild_members.admission.config=admission_pin(os.environ['LRMM_GUILD_ADMISSION'],bridge.social_allowed_names)
  if os.environ.get('LRMM_GUILD_DEPARTURE'):
   bridge.guild_members.departure.configure(os.environ['LRMM_GUILD_DEPARTURE'],bridge.guild_members.admission.config,bridge.social_allowed_names)
  if os.environ.get('LRMM_GUILD_STORE')=='1':
   if not bridge.guild_members.departure.plan or os.environ.get('LRMM_GUILD_INVITE'):
    raise ValueError('请核实仓库所属公会和独立授权。')
   bridge.guild_members.vault.enabled=True
   mode=os.environ.get('LRMM_GUILD_STORE_ITEM')
   recipient=os.environ.get('LRMM_GUILD_DELIVERY_MEMBER')
   directory=os.environ.get('LRMM_GUILD_DELIVERY_DIR')
   if recipient or directory:
    g=bridge.guild_members
    excluded={g.departure.plan[2],g.departure.plan[4],g.admission.config[3]}
    if (not directory or recipient not in bridge.social_allowed_names-excluded
        or any(os.environ.get(k) for k in ('LRMM_GUILD_CHANNEL','LRMM_GUILD_TRANSFER','LRMM_GUILD_DUTY','LRMM_GUILD_NAME'))):
     raise ValueError('请核对公会交接对象和独立授权。')
    g.vault.configure_delivery(mode,recipient,directory)
   elif mode:
    if mode not in ('deposit','withdraw') or any(os.environ.get(k) for k in
        ('LRMM_GUILD_CHANNEL','LRMM_GUILD_TRANSFER','LRMM_GUILD_DUTY','LRMM_GUILD_NAME')):
     raise ValueError('请单独核对本次公会仓库存取方向。')
    bridge.guild_members.vault.visit.mode=mode
  if os.environ.get('LRMM_GUILD_INVITE'):
   bridge.guild_members.invitation.configure(bridge.guild_members,os.environ['LRMM_GUILD_INVITE'])
  if os.environ.get('LRMM_GUILD_TRANSFER'):
   pair=tuple(os.environ['LRMM_GUILD_TRANSFER'].split(','))
   if len(pair)!=2 or len(set(pair))!=2 or not set(pair)<=bridge.social_allowed_names:
    raise ValueError('请核对本次授权转让双方。')
   bridge.guild_members.transfer.pair=pair
  bridge.guild_members.duty.enabled=os.environ.get('LRMM_GUILD_DUTY')=='1'
  bridge.guild_members.channel=os.environ.get('LRMM_GUILD_CHANNEL')=='1'
  bridge.guild_members.configure_audience(os.environ,bridge.social_allowed_names)
  if os.environ.get('LRMM_GUILD_NAME'):
   founders=tuple(os.environ.get('LRMM_GUILD_FOUNDERS','').split(','))
   if not set(founders)<=bridge.social_allowed_names:raise ValueError('发起人不在授权名单内')
   bridge.charter.config=Charter(os.environ['LRMM_GUILD_NAME'],founders,os.environ.get('LRMM_GUILD_CONSENT')=='1')
 server=await asyncio.start_server(bridge.http,'127.0.0.1',HTTP_PORT,limit=8192)
 print(f'Independent gateway http://127.0.0.1:{HTTP_PORT}; native client not required',flush=True)
 try:
  async with server:await server.serve_forever()
 finally:await bridge.logout()
if __name__=='__main__':
 from settings import gateway_lease
 try:
  with gateway_lease():asyncio.run(main())
 except KeyboardInterrupt:pass
