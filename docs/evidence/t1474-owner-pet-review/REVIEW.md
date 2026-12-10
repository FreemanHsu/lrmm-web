# T1474 公共集成有限独审

结论：发现的新kind集成遗漏已由root窄修；本轮复核未见剩余确定阻断。仅审请求编号历史门与MRO/provider/RX公共接线，没有重审整份作者session，也没有运行浏览器、网络、SQL、游戏、服务或全回归。公共文件均只读，所有新增材料在本目录。

## 历史编号遗漏与最小修复

初读时，已有skill_session/self_evasion/pet-target/positive门确在实际request_lock内；仍有8处旧owner入口的历史列表漏新`_owner_pet_positive_history`。同会话cache还在时cached kind能拒绝；但reset清空cache且last_skill_operation随后被另一kind覆盖，新kind独立历史仍在，旧入口就可能把相同ID当新请求。锁外reused_id或api_post检查不能替代这道锁内门。

root已在以下现有列表仅追加新history（cleanse为name tuple），没有重构公共锁：

|文件|实际锁内方法|覆盖入口|
|---|---|---|
|gateway/pet_heal_session.py|cast_pet_heal|主人治愈宠|
|gateway/fireball_session.py|cast_fireball|火球|
|gateway/monster_stun_session.py|_cast_monster_target|cast_monster_stun / cast_owner_weaken / cast_owner_bind|
|gateway/area_stun_session.py|cast_area_stun|范围晕迷|
|gateway/area_heal_session.py|cast_area_heal|范围治愈|
|gateway/area_damage_session.py|cast_area_damage|范围伤害|
|gateway/owner_snatcher_session.py|cast_owner_snatcher|抢夺|
|gateway/owner_cleanse_session.py|cast_owner_cleanse|解毒|

修后精确方法/锁/新增引用行号在`history-checks.json`。该8处连同原已补4处共12个实际lock scope均检出保护。新入口自身三缓存/历史处理已在T1470验收，本轮没有扩大到与技能ID无关的经济/聊天/角色创建请求。

真实排队对照 `OldHistoryRace.test_new_history_after_queue_with_cache_cleared_and_last_overwritten`：使用生产PetHealSession、真实request_lock与Connection fake writer；先占lock并让旧入口排队，之后才安装明确synthetic新kind历史、清cache、覆盖last，释放锁。修后在锁内ValueError、0写。为保留可复核原反例，只从共同基线92b39c05的`cast_pet_heal`提取AST，在测试进程内替换此一个方法；公共文件未回写。旧方法未拒绝，synthetic writer实际1帧，预期拒绝断言失败。`baseline-probe01/02.log`保留，**这是新增kind集成缺口的离线对照，不是旧项目实服故障，也未发送游戏数据**。

## MRO、provider与RX单次路径

- 真Standalone MRO含OwnerPetPositiveSession恰一次，次序Fireball→OwnerPetPositive→PetHeal；旧active为None时沿super。测试不是一个缺公共链的简化替身。
- 根provider仅当原已信任self_effect_profile(2,7)精确键/类型/全部值相符才返回独立PROFILE；缺provider或把新增PROFILE直接当self返回均关闭。state投影精确独立owner_pet_positive_capability。目标关系来源由T1468/T1466固定，不扩旧self能力。
- 固定sender由root新增，内部固定codec经原`_send_self_skill_guarded`，无HTTP identity/profile参数；实际write回调位置沿已审私有Connection锁。
- standalone99分派仍一次observe_skill_alarm；上层owner链在自身inactive时向下，抵达新层一次。宠target/positive观察器因无自身pending不消费为新主人证据。
- BD03成功投影后一次observe_skill_stats；BC03完整33B成功投影后一次observe_skill_stats。新session不借主人45补证。
- 成功owner PetLifecycle before/after仅一次新ownerhook，static整文件无第二接点；packet末新continuity恰一个接点。

`PublicRX.test_each_authoritative_channel_once_in_new_mro`在真新公共MRO提交，然后给一个其它宠BD自然上升、主人BD95、主人完整BC35、匹配99(1)。对真实pure方法和真实公共hook包一层计数：owner observe_stats=2、observe_alarm=1、owner-pet hook=1、packet-end continuity=4；最终result_observed/effect_observed=false。continuity对已处理序号的observe_other是模型水位no-op，不会重复MP或99证据。未直接调用模型造收据。

API新path到cast_owner_pet_positive为单一分派，仍使用现skill_operation SSE，没有额外MP/99入口。UI/正常Chrome及全部未涉及公共业务由root自己的验收覆盖，本审查不计入其结果。

## 检查、来源与界限

- `probe02.log`：3项修后真实公共链/锁测试通过；`probe01.log`亦为root修后版本，未把先行静态发现伪称运行失败。
- `baseline-probe02.log`：1项预期失败，明确打印synthetic writes=1；baseline-probe01同原反例，仅未打印计数，均保留。
- `static-check01.log`：12个真实lock scope及两个唯一静态hook调用通过。
- 当前公共源码SHA在source-pins.json，全部产物SHA在sha256.json。来源是root同期未提交集成，非全仓基线逐字等同。
- 本轮无实服、持续效果、收益、保存或活动宠HP/MP欠项关闭结论。交付后停止。
