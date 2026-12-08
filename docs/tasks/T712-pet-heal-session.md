# T712 固定6lv5角色→自有出战宠治愈会话

2026-12-08；基线 `447725d`；独立工作树 `/Users/jun/.codex/worktrees/t712/lrmm-web`、分支 `codex/t712-pet-heal-session`。仅新增本报告、`gateway/pet_heal_session.py`、`tests/unit/test_pet_heal_session.py`。实现及离线交付待root主审；没有公共接口、client、配置、资源、浏览器、网络、SQL或实服操作，没有新live driver。

只读依据：CURRENT/CONTRACTS前段，T711及其PetHeal，主库T709目标契约，现有SelfEvasionSession/SkillSession、OwnerPetSession、pet_control、PetRecallSession和SkillAllocationSession。root另告知T713当前固定SELECT匹配；本模块仍默认禁用，由root的可信provider启用，不读取配置或凭历史SELECT自行授权。

## 接口与共享状态

`PetHealSession(SelfEvasionSession)`替代主机原SelfEvasionSession继承位置。原`init_skill_session/reset_skill_entry/check_skill_idle/finish_skill/invalidate_skill/observe_skill_stats/observe_skill_alarm`均兼容分派；无当前pet_heal时走super。原self_heal/self_effect/self_evasion三个入口增补pet_heal ID冲突保护，没有改变原技能的许可或证据规则。

- `cast_pet_heal(obj)`仅接受严格 `{epoch,request_id,expected:{skill:6,level:5,mp,hp,max_hp},target:{slot,generation,resource}}`。slot0..2、generation正安全整数、resource正u16；所有数字拒绝bool/float；HP必须存活，MP至少70；HTTP不得提供owner/entity/identity/raw或profile。
- 继续使用唯一`skill_intent`、`skill_context`、`skill_requests`及`skill_cooldown_until`，无独立可发送通道。独立私有metadata只保存同一意图的完整前像、上下文和已观察状态。全技能共有256请求ID上限。
- 同ID必须kind、完整请求和当前角色相同才返回现有缓存；改target/generation/resource、MP/HP/maxHP等拒绝且零再发送。历史pet_heal ID不可变成新epoch发送，也不可跨用自疗/自用路径。
- 公开回执严格T711 `public()` + `epoch/started_ms`，保存在`world.skill_operation`并发既有`skill_operation`事件。没有私有owner或身份数据。新入图保留同角色`prior_session`历史，换角色隐藏；历史不补ACK、不重发。
- `_pet_heal_profile()`默认None。唯一可通过参数为 `{skill:6,level:5,target:'own_active_pet',mp_cost:70,max_distance:8,cooldown_ms:4000}`，类型/键/值全等；`pet_heal_capability_view()`返回隔离副本或None。

## 权威前件与写入

复用`_evasion_snapshot()`的完整角色/技能/SP/背包/金币/宠物/持续效果屏障、角色身份和业务idle；不绕开已有召唤、收回、物品、装备、成长、商店、NPC及技能互斥。宠物来自当前`owner_pets.snapshot()`，并由共享屏障核`_rows(records)==world.pets`，不是HTTP提交的宠物完整对象、raw_hash或私有身份。

选中generation/resource必须一致、stats_current true、完整14项u16、HP/maxHP/MP一致且未死亡。角色须学6lv5、存活且精确MP前像。主人与目标latest运动对象须同generation、position_valid true、cell==target、可靠motion_proof且无attack_taint；无pending/战斗，Chebyshev≤8，含对角8。没有自动接近或射线推算；原地图射线/目标资源位仍由服务器决定，未审核99保守恢复。

唯一sender为 `client.send_pet_heal_guarded(owner_entity, slot, guard)`，身份仅由root接入的GameClient保管。guard在真实发送锁内重验client/world/zone/epoch/entry_generation/owner_pet_context、角色、完整技能与资产、目标代际/HP/MP前像、位置、许可与业务idle。只绕过本意图已经占有的skill_intent，不把自身当并发冲突。实际写前重新建立PetHeal RX屏障与started_ms，排队期间收到的99不能转为结果。

send/reply各3秒。确认前发送异常、取消、超时或部分回复只finish unconfirmed并恢复自己绑定的zone，不重发98、不退款、不本地扣MP或算HP。结果不明/conflict锁存阻塞其它技能直到新入图；已审核2/4/6的rejected可释放。确认已齐后晚到drain错误不降级。相同basic上下文的owner_context撤销仍关闭旧zone；新client/world/epoch/entry_generation的旧await/timer不发布或中断新会话。

## root所需接线与顺序

1. 主机继承PetHealSession；保留既有init/reset/invalidate技能生命周期调用，可信profile由root当前配置来源提供。新增HTTP route只委托`cast_pet_heal`，不添加raw发送接口。
2. GameClient实现上述private sender，复用现有当前zone/5B私有身份绑定和Connection锁；guard必须在任何实际字节前执行，不记录98身份尾部。
3. 在`standalone.observe_owner_pet`已经成功应用、after is not before、context仍当前且`after.snapshot()['last_sequence']==skill_rx_seq`的既有分支，调用 `observe_pet_heal_owner(body,before,after)`。每个成功owner包均调用，不能只挑BC/BD；这样移除/替换/死亡首先关闭窗口。OwnerPetSession继续拥有权威投影，不由本模块改世界宠物数据。
4. 角色BD03/BC03仍走已有`observe_skill_stats(values)`，99仍走已有`observe_skill_alarm(body)`。本pet_heal只把主人index11交纯模块的owner统计通道；主人HP只允许更新连续性前像，不能替代目标HP。
5. 每包末调用`check_pet_heal_continuity()`，与已有continuity检查并列。每个观察器也先核当前context及目标生命/代际，避免先吸收旧BD/99再发现目标无效。

`observe_pet_heal_owner`只把严格BC31/BD5、当前活跃generation、实际成功应用的包传给pure。核before==已观察容器、after==当前容器和当前sequence，并以before浅拷贝重放同一原包核after。正常HP/MP自然变化可更新连续性前像，不以raw_hash恒定或HP恒定作永久身份；目标maxHP、其它stats、synergy、技能、资产或位置变化保守conflict。其它生命周期包即使不直接改目标也保守关闭此独占窗口；67/快照不提供HP ACK。所有当前owner包的连续性检查不假称其它机制已支持。

三证仍是目标HP、主人精确beforeMP−70、匹配成功99，六种接收次序均可；错目标/owner/skill/caster不确认。同seq不能跨通道凑证，旧序号忽略。自然MP夹在消费期间可能让真实成功仍无法匹配绝对差，保留pending直到恢复，不放宽T711确认谓词。成功1和可能触及冷却的0/14更新共享4000ms；其它目标特有未知结果仍unconfirmed。

## 离线验证

使用主库venv，`PYTHONDONTWRITEBYTECODE=1`，隔离RUNTIME和fake writer，真实Connection写锁及现有历史入图fixture。测试适配器仅补尚未接入的owner/packet-end钩子；生产公共文件未改。

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest discover -s tests/unit -p test_pet_heal_session.py
```

最终130/130通过：43个新增T712 session测试，87个既有自疗、回避、自用族测试通过PetHealBridge运行，包含已支持24级自用族。覆盖3槽×满HP/非满HP、六种三证次序、BC/BD、错目标/主体/序列、完整请求去重及跨kind、共享256限额/锁/冷却、完整屏障、位置/距离8/9、写前换宠/MP/profile变化零帧、排队新RX屏障、目标移除/换代/死亡/maxHP漂移、资产漂移、未知拒绝/partial、send/reply timeout、取消、新epoch/换角色/旧HTTP/旧timer隔离、确认后迟到drain异常与零重发。

首轮102项有1个fixture错误：新测试用`object()`代替既有`pet_summon_pending['receipt']['result']['kind']`结构，导致TypeError。已改为真实最小pending形状，生产守卫没有放宽；追加重要回归后的130项全部通过。该失败不记为产品缺陷或实服结果。

未跑全默认套件；root已经独立安排该里程碑默认回归。未运行配置、原资源、SQL、Chrome、网关或实际游戏进程。无独有var产物；任务文件即完整可复现材料。

## 状态与待验收

实现及离线测试完成，提交后停止待root主审。公共接线、可信配置启用、正常浏览器入口、真实已有6lv5/MP≥70/存活出战宠样本、真实拒绝/中断/恢复、资产核对及Windows表现仍待，不把session离线通过标作实服或完整功能验收。

root在里程碑验收并精确集成后按既有规则清理任务树/临时分支；本任务无未提交外置材料、运行服务或需额外归档的var。保留本报告与两个新增文件即可复现。
