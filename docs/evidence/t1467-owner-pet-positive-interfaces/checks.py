"""Static interface checks only; imports no gateway/UI/runner code."""
from pathlib import Path
import ast, hashlib, json
ROOT=Path(__file__).resolve().parents[2]
def read(n):return (ROOT/n).read_text()
def node(file,name):
 return next(n for n in ast.walk(ast.parse(read(file))) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef)) and n.name==name)
def segment(file,name):return ast.get_source_segment(read(file),node(file,name))
checks={}
checks['old_self_codec_target_stays_three']="0x98, 3, skill, 3, entity" in segment('gateway/skill_cast.py','self_effect_request')
checks['alarm_target_is_ten_bit_not_owner_generic13']="packed & 1023" in segment('gateway/skill_cast.py','skill_alarm')
checks['pet_heal_request_lock_and_owner_skill_reservation']=all(t in segment('gateway/pet_heal_session.py','cast_pet_heal') for t in ('async with self.request_lock','self.skill_intent','self.skill_requests'))
checks['actual_send_guard_holds_zone_and_private_identity']=all(t in segment('gateway/client.py','_send_self_skill_guarded') for t in ('self.zone is zone','self._self_heal_identity is identity','on_write_started()','zone.send'))
checks['pet_positive_uses_per_pet_cd_not_owner_cd']='self._pet_target_cooldowns[' in segment('gateway/pet_positive_session.py','cast_pet_positive')
checks['old_self_intent_needs_effect']=all(t in segment('gateway/self_evasion_intent.py','_result') for t in ('self.mp_observed','self.success_observed','self.effect_observed',"'confirmed'"))
checks['owner_pet_callback_after_successful_projection']=all(t in segment('gateway/standalone.py','observe_owner_pet') for t in ('after is not before','context is self.owner_pet_context','self.skill_rx_seq','self.observe_pet_heal_owner(body,before,after)'))
checks['shared_skill_gate_includes_pet_positive']=all(t in segment('gateway/standalone.py','check_skill_idle') for t in ('self.check_pet_target_idle()','self.check_pet_positive_idle()','super().check_skill_idle()'))
checks['quickbar_skill2_retains_default_self_path']="const ui=root.selfEvasionUI,p=ui.available().find(p=>p.skill===binding.id)" in read('web/quickbar-integration.js')
manifest=json.loads(read('var/t1467/source-sha256.json'))
checks['read_sources_stable']=all(hashlib.sha256((ROOT/n).read_bytes()).hexdigest()==h for n,h in manifest['sources'].items())
result={'scope':'static_interface_checks_not_runtime_or_original_protocol_validation','checks':checks,'passed':all(checks.values())}
print(json.dumps(result,indent=2))
if not result['passed']:raise SystemExit(1)
