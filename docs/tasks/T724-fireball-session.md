# T724 · 共享会话固定火球到怪物

状态：待执行。T723已正式集成47aae4b；root新sender与配置已在本任务共同基线，禁止依赖未提交文件。

目标：将已证8lv5→kind4一次请求纳入现有单skill_intent/共享锁/冷却/请求去重、当前代际、结果与恢复。不做HTTP/浏览器/实服，root接线。必读README、CURRENT、CONTRACTS末节、T722全文、T723任务/API、gateway/pet_heal_session.py/self_evasion_session.py/skill_session.py/standalone.py实体段、tests/unit/test_pet_heal_session.py与已有生产fixture。原非致死只有MP+99；致死6E及成长/掉落可在MP/99前。当前配置T726已实际核20数字并退出（原候选65MP/8格/3500ms），实际技能成功未验。

范围仅新gateway/fireball_session.py、新tests/unit/test_fireball_session.py与本记录。FireballSession(PetHealSession)，不改原session/client/standalone/gameplay/公共文件。复用已提交T723 Fireball/codec；root独占新sender、API/capture/状态入口和可信profile。继承最外层后须保持原技能全部派发/初始化/reset/finish/history正常。输出cast_fireball(obj)、fireball_capability_view()/默认禁用_fireball_profile()、check_fireball_continuity()、fireball_capture_level(packet)无副作用提示、继承observe_skill_stats/observe_skill_alarm正确分派。可选专用实体hook若确需，先告知root接口。

请求/收据见CONTRACTS，严格exact字段/类型。当前同world/client/zone/epoch/entry_generation/owner_context/character；目标key/resource/entry_generation绑定，裸id≤1023。preflight完整已学8lv5、当前配置、当前生存HP/MP、已验证owner静止/position_valid、无attacktainted/pending普通攻击及业务，目标当前alive且cell==target/距离≤8；锁内再核冻结选择且fresh RX水位。实际sender await client.send_fireball_guarded(monster_id,guard)由root实现，不能发任意raw或HTTPidentity。共享请求重复相同返回原receipt，不同payload/跨kind/history拒绝，所有旧入口对fireball ID也需一致防串；可最小override已有方法，不改公共源。

发出后不以全资产/角色stats不变作为continuity：自然回复、反击、死亡成长、任务和掉落均允许原reducer正常处理。只绑定关键归属/技能与目标存在同代；目标死亡允许，不取消pending；移除/换代/owner换代/新入图则封闭未决并只恢复不重发。纯意图相邻主人MP观察；fresh当前99成功解析damage，先一次性投影当前同代怪物hp=max(0,hp-damage)且保持既有死亡status（不自行造status1）；若6E已令HP0仍0。emit('entity',entity=deepcopy(e))供原客户端状态替换，不伪造combat/7B/预约/死亡/掉落。另emit skill_damage只叙述{key,resource,entry_generation,damage,skill:8,level:5,request_id}，具体根接线可用；重复99/SSE/receipt不重复扣血。99先到也允许权威damage先投影，MP证据未到仍pending；不可等confirmed再重扣。无当前pending/错目标/旧seq不投影。不同success damage冲突应保守恢复。

fireball_capture_level(packet)只当前已写pending/归属与目标同代/水位合法、精确99caster3/target4/id/skill8/result1返回5，其他None；无副作用/不消费序列。root会在on_packet接收序列++后、分派前调用来决定安全尾保留。默认capture不变。收据额外epoch/started_ms/history/prior_session沿原规则；timeout与unknown主动恢复只abort自有原zone，绝不打断新context。raw0/1/14设共享CD，2..8仅未见MP/成功时已证早退；已有MP或成功再拒绝为conflict；9/0/14/未知保守未决。角色普通攻击位置污染不由一次98凭空设置。

有意义测试使用生产dispatcher fixture+真实Connection锁模型：MP/99两顺序与自然回复；6E致死在前/成长掉落不破坏；新generation/移除不扣新对象；重复99与旧seq，失败尾不读取；发送锁期间世界变化零frame；timeout/取消/部分结果换代恢复零重发；同UUID跨原技能拒绝；其它原技能仍通过。预集成适配器只能补root尚未接的hook，列出具体接线，不能stub被测逻辑。无配置/cache并非回归，网络/SQL/浏览器/共享缓存/旧目录/其它树禁止。

交付本地提交、测试结果、具体生产hook、独有var及未实服边界；提交后停止待root验收，不删除树/分支、不推送、不额外spawn。
