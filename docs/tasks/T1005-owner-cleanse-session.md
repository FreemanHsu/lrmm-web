# T1005 · 主人25有限会话适配

基线 `336a062e`，独占分支 `codex/t1005-cleanse-session`。本任务仅新增会话、独占离线测试和本文；不改公共MRO、client、HTTP、provider、UI或共享缓存。配置许可、生产接线与真实验收由root另交付。

## 接口与行为

`OwnerCleanseSession(OwnerSnatcherSession)`，root将`MonsterStunSession`继承本类。`init_skill_session/reset_skill_entry/invalidate_skill/check_skill_idle/finish_skill/observe_skill_stats/observe_skill_alarm`均沿原super链。默认`_owner_cleanse_profile()`返回None；`owner_cleanse_capability_view()`仅接受严格三级profile及fresh完整唯一已学同级25。无配置授权时不开放能力。

`cast_owner_cleanse(obj)`精确接受`{epoch,request_id,expected:{skill:25,level:1..3,mp},target:{kind,id,generation,resource}}`。本人kind3/current owner/0/0；自宠kind0..2/current owner/活动generation/resource。调用root固定sender `send_owner_cleanse_guarded(owner_entity,target_kind,guard)`，不接HTTP私有UID、角色slot或raw包。

共享request_lock、pending、冷却、技能请求cache与各族历史。25通过override既有`_owner_snatcher_reused_id`阻止lower/upper各族复用25 ID；5入口另wrapper。25入口检查全部已存在的各族history和last，不用最近last覆盖较旧family历史。仍沿既有有限每族最近history和每entry 256项cache；不宣称无限历史保留。

前置及真正write锁内完整复用`_evasion_snapshot`角色/技能/SP/背包/金币/宠资产/完整本人effects屏障。本人要求可信静止位置，已知effect10占用拒绝；自宠要求同代存活、stats_current、非variant1、可信静止位置与八格，复用`_pet_heal_positions`而不调用其固定6级条件。write前任一前像变化零写。写后目标死亡/替换、身份/连接/代次变化结束未决，并且恢复只关闭自己的当前zone，不重发。

本人expected_effects只取当前完整表中的8/15；不要求有毒前像，不要求25:10开始45。自宠expected为空、effects_complete固定False，不能借主人66。施放确认只认写后相邻精确主人MP扣费和匹配99(1)，任意顺序；确认立即释放shared pending。0/1/14沿共享CD；2..8在无费用/成功矛盾时rejected，矛盾conflict；0/9/14/unknown与缺证进入未确认恢复，无退款或重发。

## 效果观察及宠vital连续性

root在生产45权威reducer之后调用`observe_owner_cleanse_effect(raw45)`，不能传本人reducer返回值：自宠返回None仍需独立解析原45。`check_owner_cleanse_continuity()`接每包后。写序列、epoch/client/zone/world/entry、owner-pet上下文和完整目标身份均匹配才观察。所有原结束对保留，25:10不算清毒，9不按25推断移除，causality恒False。

confirmed之后仅保留一个当前观察对象。只有当前world.skill_operation仍同request/epoch/目标、没有新pending且完整上下文有效才追加45，并同步同收据/cache/本族history/last。新操作、收据覆盖、离线、换图、目标换代/死亡后永久退休观察；已经confirmed的旧成功不降级。部分观察绝不升级完整，无本地HP/MP/effects修改。

本类override现有`observe_pet_heal_owner(body,before,after)`并先super，root无需新增pet钩子。原生产已在成功OwnerPet reducer后调用此钩子。本类要求before与上次已验完整pets一致，after与当前模型一致且同RX；重放原BC/BD须逐字段一致。仅允许同代活动宠stats10/11与view.hp自然演进，值不超过原max、stats_current/别名有效、非variant1；任何其他stat、max、synergy、origin67、装备、身份或资产变化不放行。目标与非目标宠均可收到有限vital更新，宠MP永不作为主人扣费证据。确认后毒性HP下降仍可接随后45；目标HP0仍立即退休。此项不是宠HP/MP持久化修复。

## 离线验证

- 独占`test_owner_cleanse_session.py`：39项通过。真实Standalone dispatcher和Connection最终write锁，假writer/合成私有身份，测试组合新增本类，不修改公共MRO。
- 覆盖本人8无开始包、无毒消费、宠无开始包、MP/99/45顺序、confirmed后45与全部收据同步、25:10非毒、9保留、部分表不提升、三个等级精确成本/CD、2..8/0/9/14、超时/不重发、私有字段拒绝、各族历史/共享pending、最终锁前资产/身份/生命/宠代次变化零写，以及目标/非目标宠vital与非vital拒绝。
- 独占进程中用CleanseBridge组合替换测试用Standalone，加载既有selfheal/self_evasion/pet_heal/fireball/owner_snatcher/monster_stun/area_stun/area_heal/area_damage九模块：545项通过（包含原模块导入/继承带来的重复测试，非545个去重场景）。
- 结果记录`var/t1005/verification.json`。未执行网络、SQL、Chrome、账号/凭据读取、进程控制或原EXE；无实服施放、完整宠效果恢复、保存或表现验收。

root集成仍需生产固定sender及MRO/HTTP/provider/45/packet-end挂钩的独立验证。测试sender仅复用真实`GameClient._send_self_skill_guarded`及原codec模拟将来的固定25方法，不冒充root新sender已在此分支验证。有限交付提交后停止。
