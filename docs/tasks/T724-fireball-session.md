# T724 · 共享会话固定火球到怪物

状态：实现与有限离线验证完成，停止交付等待root验收。T723已正式集成47aae4b；root新sender与配置已在本任务共同基线，禁止依赖未提交文件。

目标：将已证8lv5→kind4一次请求纳入现有单skill_intent/共享锁/冷却/请求去重、当前代际、结果与恢复。不做HTTP/浏览器/实服，root接线。必读README、CURRENT、CONTRACTS末节、T722全文、T723任务/API、gateway/pet_heal_session.py/self_evasion_session.py/skill_session.py/standalone.py实体段、tests/unit/test_pet_heal_session.py与已有生产fixture。原非致死只有MP+99；致死6E及成长/掉落可在MP/99前。当前配置T726已实际核20数字并退出（原候选65MP/8格/3500ms），实际技能成功未验。

范围仅新gateway/fireball_session.py、新tests/unit/test_fireball_session.py与本记录。FireballSession(PetHealSession)，不改原session/client/standalone/gameplay/公共文件。复用已提交T723 Fireball/codec；root独占新sender、API/capture/状态入口和可信profile。继承最外层后须保持原技能全部派发/初始化/reset/finish/history正常。输出cast_fireball(obj)、fireball_capability_view()/默认禁用_fireball_profile()、check_fireball_continuity()、fireball_capture_level(packet)无副作用提示、继承observe_skill_stats/observe_skill_alarm正确分派。可选专用实体hook若确需，先告知root接口。

请求/收据见CONTRACTS，严格exact字段/类型。当前同world/client/zone/epoch/entry_generation/owner_context/character；目标key/resource/entry_generation绑定，裸id≤1023。preflight完整已学8lv5、当前配置、当前生存HP/MP、已验证owner静止/position_valid、无attacktainted/pending普通攻击及业务，目标当前alive且cell==target/距离≤8；锁内再核冻结选择且fresh RX水位。实际sender await client.send_fireball_guarded(monster_id,guard)由root实现，不能发任意raw或HTTPidentity。共享请求重复相同返回原receipt，不同payload/跨kind/history拒绝，所有旧入口对fireball ID也需一致防串；可最小override已有方法，不改公共源。

发出后不以全资产/角色stats不变作为continuity：自然回复、反击、死亡成长、任务和掉落均允许原reducer正常处理。只绑定关键归属/技能与目标存在同代；目标死亡允许，不取消pending；移除/换代/owner换代/新入图则封闭未决并只恢复不重发。纯意图相邻主人MP观察；fresh当前99成功解析damage，先一次性投影当前同代怪物hp=max(0,hp-damage)且保持既有死亡status（不自行造status1）；若6E已令HP0仍0。emit('entity',entity=deepcopy(e))供原客户端状态替换，不伪造combat/7B/预约/死亡/掉落。另emit skill_damage只叙述{key,resource,entry_generation,damage,skill:8,level:5,request_id}，具体根接线可用；重复99/SSE/receipt不重复扣血。99先到也允许权威damage先投影，MP证据未到仍pending；不可等confirmed再重扣。无当前pending/错目标/旧seq不投影。不同success damage冲突应保守恢复。

fireball_capture_level(packet)只当前已写pending/归属与目标同代/水位合法、精确99caster3/target4/id/skill8/result1返回5，其他None；无副作用/不消费序列。root会在on_packet接收序列++后、分派前调用来决定安全尾保留。默认capture不变。收据额外epoch/started_ms/history/prior_session沿原规则；timeout与unknown主动恢复只abort自有原zone，绝不打断新context。raw0/1/14设共享CD，2..8仅未见MP/成功时已证早退；已有MP或成功再拒绝为conflict；9/0/14/未知保守未决。角色普通攻击位置污染不由一次98凭空设置。

有意义测试使用生产dispatcher fixture+真实Connection锁模型：MP/99两顺序与自然回复；6E致死在前/成长掉落不破坏；新generation/移除不扣新对象；重复99与旧seq，失败尾不读取；发送锁期间世界变化零frame；timeout/取消/部分结果换代恢复零重发；同UUID跨原技能拒绝；其它原技能仍通过。预集成适配器只能补root尚未接的hook，列出具体接线，不能stub被测逻辑。无配置/cache并非回归，网络/SQL/浏览器/共享缓存/旧目录/其它树禁止。

交付本地提交、测试结果、具体生产hook、独有var及未实服边界；提交后停止待root验收，不删除树/分支、不推送、不额外spawn。


## T724交付（2026-12-08）

共同基线9aaa6f2；仅新增gateway/fireball_session.py、tests/unit/test_fireball_session.py并更新本记录。无其它源/公共记录改动。FireballSession继承PetHealSession，init/reset/finish及旧技能dispatch沿同一继承链；复用skill_intent、request_lock、skill_requests、skill_cooldown_until、skill_rx_seq和既有完整入图/业务屏障。请求精确schema、全payload去重、跨kind/历史ID拒绝、同角色history和prior_session保持旧规则。

发送前复用_evasion_snapshot完整屏障，核8lv5、可信精确profile、当前MP/HP、owner位置证明、无攻击污染/业务未决、目标resource/generation/存活与切比雪夫距离；写锁内重核完整冻结选择并重新建立RX下限。发送使用基线已有GameClient.send_fireball_guarded，未增加raw/身份/API入口。root明确确认生产6A/6B静止entry只有cell而无target/deadline：仅两字段都缺失时在位置判断中将cell视作静止目标，不改world；有target必须合法且等于cell，无target但有deadline拒绝。

写后只绑定epoch/client/world/zone/entry generation/owner context/角色entity与character、完整技能表/可信profile和同代同资源目标；不冻结主人stats、宠物或资产。自然MP、反击、成长、GP和掉落按原reducer应用。死亡6E仍pending并记录death_observed；同id新entry或移除封闭未决，不将99扣到新对象。相邻MP减65和当前99成功双证确认；99先到立即一次性投影HP并emit entity深拷贝/skill_damage，confirmed receipt和重复99不重复扣血。不创建死亡status或combat/7B，不把98本身标普通攻击位置污染。死亡已为0时保持0。失败尾不解码；0/1/14共享CD，2..8只有尚无MP/成功时rejected，冲突和未知只恢复原自有zone且不重发。

### root生产接线

1. StandaloneBridge最外层技能mixin换为FireballSession，既有init_skill_session/reset_skill_entry/invalidate_skill/finish_skill保持调用链。
2. 可信_fireball_profile()返回严格PROFILE六字段，默认None；snapshot按fireball_capability_view()导出，API精确POST交cast_fireball(obj)。本任务不写这些root文件。
3. on_packet每包原skill_rx_seq++之后、capture之前调用fireball_capture_level(body)，把返回5作为受控99尾保留上下文；None沿原默认清零。该hook没有副作用或消费RX，不会提前恢复/投影。
4. 原owner stats与99继续调用observe_skill_stats/observe_skill_alarm；最外层自动分派。on_packet末尾world存在时增加check_fireball_continuity()。无需额外entity hook。只首次同代death在fresh水位记录；不在每包重复消费status1，不抢同包先分派MP/99的序列。
5. entity事件直接承载更新后的同代怪物；skill_damage事件只含key/resource/entry_generation/damage/skill8/level5/request_id业务字段。根网页据此表现，不从receipt或重复SSE再次扣血。

### 离线验证与边界

首轮`PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_session -q`：154项通过。新增静止entry/距离/迟到drain/错误HP与未知码后，最终`PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_session test_fireball_codec test_fireball_intent -q`：195项通过，无失败/跳过（33个新火球场景、130个原技能生产会话回归、32个T723纯专项）。专项使用真实生产dispatcher、GameClient固定sender及Connection.lock，仅fake writer/历史非认证入图+合成包；预集成adapter仅补尚未接入的packet-end continuity，不stub被测模型/守卫/投影。原self_heal/self_evasion/self_effect/pet_heal全部在新继承层运行。

涵盖MP/99两顺序、自然回复/反击/成长/掉落、先6E致死、HP夹零不造死亡、同id换代/移除、重复和错目标/旧seq、成功值冲突、失败尾隐私、capture纯提示、写锁等待前后水位与零frame拒绝、timeout/取消/部分结果后换代、迟到drain异常不打断新context、原history/共享CD/跨kind请求与原技能回归。真实施法/随机样本/拒绝/未决恢复/SQL/浏览器/资源表现未验，不以本专项冒充实服；完整默认未重跑，缺配置/cache不是回归。

实现首次写文件因隔离树不在默认写根被sandbox拒绝，随后按已授权任务使用工具范围升级写入成功；无自动审批拒绝，无测试失败。根审会复核实际生产接线和有限实服。git diff --check与暂存差异检查通过。

独有var产物为空（无var目录）；测试临时夹具由TemporaryDirectory清理，使用-B没有生成pycache。无网络/SQL/浏览器/游戏/共享缓存/其它进程/其它树操作；未推送、未清树/分支、未额外spawn。提交后停止等待root验收与里程碑安全清理。

root集成9b6eda7→988c5b8后阅读完整session，已接生产MRO/API/provider/capability/capture/continuity。生产dispatcher专项204项通过，API+实际capture3专项通过：当前pending成功尾保留、结束后相同包尾清零且HP不再扣，伤害归零不伪造status1。原始输出var/t724-root-production-01.log。完整默认与实服仍待。
