# T913 · 宠15/21目标族纯模型与权威会话

共同基线为含本task及顶部公共契约的root提交；派发提供精确SHA。必读T912、research/t908-next-pet-mechanism、evidence/t912-pet-debuff-config-01、CONTRACTS顶部、现pet_target_skill/session、client guarded发送和相关测试。15/21原源与当前DB两行27列已root核同；只有20真实失败，不冒称15/21已测。

直接参数化现目标族，不另起复制的21会话。范围：gateway/pet_target_skill.py、pet_target_session.py、client.py中仅send_pet_target_guarded、新gateway/pet_stun_observations.py（如需要）、现pet相关unit测试及新tests/unit/test_pet_debuff_family.py、本task。禁止standalone、网页、公共文档、生成缓存/配置，root负责公共路由和前端；不得联网/API/SQL/Chrome/游戏/进程或改原资料。

精确契约：保留20旧profile/269或208Lv16及variant0；新增327Lv38/variant1→15lv3、341Lv38/variant1→21lv3，profile_id分别own-pet15-level3-v1/own-pet21-level3-v1；原profile字段不增删，mp_cost16/max_distance8/cooldown_ms5000/target monster。API expected冻结真实profile skill/level/mp_cost；同caster唯一profile，无浏览器任意skill能力。codec/guarded sender显式参数化skill，旧3参数guarded接口可兼容；从当前冻结profile推，不接受新任意raw/owner尾。纯模型双证及CD/自然回复/writeguard/恢复隔离复用，10不应残留新消费分支。

15观察用独立entity.pet_skill_observations={epoch,target:{key,resource,entry_generation},complete:false,active_skills:[15]或[],ended_skills:[15]或[],sequence}；不污染主人skill_observations。唯一匹配当前非自动pending的99原result1可记录服务器报告，不把观察当MP/请求ACK；若45先于MP，不能在后续确认时重开观察。只skill15/effect4结束，主人4/群11不得清15。无怪45开始第三证，无3秒本地终止、怪停止或HP写入。公开observe_pet_target_effect(body)供root在45路由；phase/entry/连续性钩子清旧观察，entity换代/删除清，原同代受击/移动不得任意重启。未知action清为未知，不补ACK。

21伤害/死亡只服从既有绝对HP等权威包，不解99未初始化尾。保持普通攻击归属排除、每宠CD和256上限。测试参数错配/variant/profile/16MP相邻变化/自然回复/两证顺序/无重发/旧context/15独立结束。受影响原测试可改仅接口适配，不能改期望掩盖失败；root相关回归后真实一次观察。交commit、真实运行测试/欠项/独有var后停止。
