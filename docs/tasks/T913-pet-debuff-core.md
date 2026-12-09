# T913 · 宠15/21目标族纯模型与权威会话

共同基线为含本task及顶部公共契约的root提交；派发提供精确SHA。必读T912、research/t908-next-pet-mechanism、evidence/t912-pet-debuff-config-01、CONTRACTS顶部、现pet_target_skill/session、client guarded发送和相关测试。15/21原源与当前DB两行27列已root核同；只有20真实失败，不冒称15/21已测。

直接参数化现目标族，不另起复制的21会话。范围：gateway/pet_target_skill.py、pet_target_session.py、client.py中仅send_pet_target_guarded、新gateway/pet_stun_observations.py（如需要）、现pet相关unit测试及新tests/unit/test_pet_debuff_family.py、本task。禁止standalone、网页、公共文档、生成缓存/配置，root负责公共路由和前端；不得联网/API/SQL/Chrome/游戏/进程或改原资料。

精确契约：保留20旧profile/269或208Lv16及variant0；新增327Lv38/variant1→15lv3、341Lv38/variant1→21lv3，profile_id分别own-pet15-level3-v1/own-pet21-level3-v1；原profile字段不增删，mp_cost16/max_distance8/cooldown_ms5000/target monster。API expected冻结真实profile skill/level/mp_cost；同caster唯一profile，无浏览器任意skill能力。codec/guarded sender显式参数化skill，旧3参数guarded接口可兼容；从当前冻结profile推，不接受新任意raw/owner尾。纯模型双证及CD/自然回复/writeguard/恢复隔离复用，10不应残留新消费分支。

15观察用独立entity.pet_skill_observations={epoch,target:{key,resource,entry_generation},complete:false,active_skills:[15]或[],ended_skills:[15]或[],sequence}；不污染主人skill_observations。唯一匹配当前非自动pending的99原result1可记录服务器报告，不把观察当MP/请求ACK；若45先于MP，不能在后续确认时重开观察。只skill15/effect4结束，主人4/群11不得清15。无怪45开始第三证，无3秒本地终止、怪停止或HP写入。公开observe_pet_target_effect(body)供root在45路由；phase/entry/连续性钩子清旧观察，entity换代/删除清，原同代受击/移动不得任意重启。未知action清为未知，不补ACK。

21伤害/死亡只服从既有绝对HP等权威包，不解99未初始化尾。保持普通攻击归属排除、每宠CD和256上限。测试参数错配/variant/profile/16MP相邻变化/自然回复/两证顺序/无重发/旧context/15独立结束。受影响原测试可改仅接口适配，不能改期望掩盖失败；root相关回归后真实一次观察。交commit、真实运行测试/欠项/独有var后停止。

## 2026-12-09 有限实现交付（待root集成/实服）

基线 `ce30b6450a9ff1fcebd34ff4629905491ad675b9`；独立树 `codex/t913-pet-debuff-core`。纯模型按当前caster派生唯一冻结profile，16MP相邻扣减、技能编号/等级、写锁前自然回复基线与expected均参数化。保留20/269或208/Lv16/variant0；仅新增327或341/Lv38/variant1。codec及guarded sender支持有限 `skill=20|15|21`（默认20兼容旧调用），session只传已冻结profile.skill，不开放HTTP任意技能或身份尾。

新增 `PetStunObservations` 与独立 `entity.pet_skill_observations`：首次当前非自动pending的匹配成功99开始不完整15观察，MP仍单独供双证确认；仅15/effect4结束，主人4/群11不串扰，未知action清未知。重复99/迟MP不能重开结束状态。phase/entry/context/实体换代/删除清观察，同代正常HP/移动不重建观察；不添加本地3秒计时、停止怪物或伤害值。session公开 `observe_pet_target_effect(body)`，通过标准entity事件发布；root负责45路由和前端同代实体引用。

实际离线验证（合成包，全部通过，共60项）：
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_target_skill.py'`：18项。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_target_session.py'`：20项，仅既有fake-client可选skill接口适配，原断言未放宽。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_target_integration.py'`：7项原20生产dispatcher回归。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_debuff_family.py'`：15项，覆盖profile/variant/错expected、16MP与自然回复、两证顺序、实际Connection guard/唯一写、写前MP/variant/context变更、自动归属排除、CD/256上限、恢复不补ACK、独立结束/迟MP与重复99、45不供ACK、旧context清理。
- `git diff --check`通过。

未执行网络/API/SQL/Chrome/游戏/网关进程或配置/缓存/原资料写入；无实服施放证据。15/21正式网页/45路由、真实一次结果、必要收回/恢复资产核对、拒绝/随机及罕见断线切点仍归root验收队列；21伤害/死亡只沿既有服务器投影，原视觉、共享效果槽/多人来源仍未覆盖。无独有var，全部交付为Git文件，验收集成后可安全按里程碑整理本任务树。
