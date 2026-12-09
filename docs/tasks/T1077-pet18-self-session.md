# T1077 · 宠18对施法宠自身的纯模型与会话

基线 `78c5b95b60a6930970d9769146d42a2434a609ea`，独占 `codex/t1077-pet18-self-session`。按冻结合同新增278/Lv35施法宠自身目标，仅关系0；未改变主人目标的三证确认。无实服、HTTP、SQL、登录、进程或共享缓存操作。

`self_profile(caster)` 只替换既有profile的 `profile_id=own-pet18-level3-self-pet-v1` 和 `target=self_pet`；资源、等级、16MP、8格配置、5000ms共享宠CD、effect5均沿原常量。会话先验证既有当前配置provider返回的原owner profile完全匹配，再为self派生能力，静态self_profile本身不提供授权。能力输出明确 `{casters: [...], self_casters: [...]}`；无配置两者皆空。self不借主人效果快照或effect5占用推断宠物效果。

固定 `pet_positive_self_request(slot,owner_id,identity)` 复用原严格slot/entity/五字节identity校验，正文固定 `98 slot 18 slot owner:u16LE identity5`，无任意kind入口，不在public保留身份。root需实现冻结接口 `GameClient.send_pet_positive_self(entity_id,slot,*,guard,on_write_started)`；self只调用该sender，owner仍调用原send_pet_positive。本任务未改公共client或root新增self_client单测。

`PetPositiveSelfCast` 复用原相邻MP、99、45严格输入与统一递增水位，以独立目标边界限制 `kind==caster.slot`、`generation==caster.generation`，其余目标id/entry由会话当前身份约束。成功99(1)+当前caster相邻扣16MP仅得 `result_observed`，public kind=`pet_positive_self`、effect_observed永远false；不是当前效果开始、持续、收益或保存。合法45只推进水位，主人45不能补证或改变self归属。0/2/4/6/9/14/未知、矛盾和不明二次扣费沿合同分类；所有终态冻结，未决超时只恢复不重发。原 `PetPositiveCast` target仍严格kind3、public形状不变，仍必须MP+99+主人45三证方能confirmed。

会话冻结完整caster、self target（含generation）、角色/entity、双方真实位置、skills/profile和source maxMP；预约、Connection实际写前和pending每包连续性均核。新self目标距离是施法宠到自己0，不套主人到宠的8格；仍要求主人与caster权威静止、存活、当前归属，并拒绝self路径双方已知position_requires_resync。owner原8格与既有位置门不变。召回、同槽换代、断线/旧连接、战斗污染、源/配置漂移均停止。owner/self共享请求ID、同宠CD、互斥锁与历史；不能跨目标复用ID、不能用owner恢复66补self旧收据。

本任务改动范围为两gateway模块、既有session测试夹具及新增self pure/session单测、本文。原owner单测唯一行为断言调整是能力顶层新增空self_casters；测试sender新增合成self接口以验证会话调用，真实GameClient sender由root独立覆盖。未扩UI、HTTP、HTML、配置provider、原表现或验证driver。

## 有限验证

- 62项 `test_pet_positive_skill / test_pet_positive_session / test_pet_positive_self_skill / test_pet_positive_self_session` 通过：43项原owner与19项新self。初次通过日志保留；补self显式resync位置反例后最终62项再次通过。
- 20项既有 `test_pet_positive_client / test_pet_positive_live_driver` 通过；最后self专属位置门不影响这些owner调用方。
- `git diff --check` 通过。

覆盖self三活动槽/两证两序、只有MP/99不完成、目标错槽/代际/bool、相邻自然回复/重复值/二次扣费、45水位及原子畸形拒绝、owner45不补证、0/14/未知、owner三证六序、终态冻结、配置关闭、占用owner效果与self分离、共享ID/CD/业务锁、Connection队列写前召回/换代/身份漂移、写时MP/CD基线、pending断线/超时及新entry历史不重发。全部身份为合成值，没有实服结果。日志、synthetic收据示例和源码/产物SHA清单在 `var/t1077-pet18-self/`。

待root集成审查：固定self sender、standalone公共接线、T1078正常目标选择与self结果文字、owner原动画隔离。历史704/705只作前件依据；后续fresh由root独占，不重复复活/成长或主人目标施法。活动HPMP保存债务、self效果状态/收益/自然结束/原视听/Windows继续未知。本交付止于提交待审。
