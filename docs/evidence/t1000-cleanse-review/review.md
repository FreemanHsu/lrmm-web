# T1000 · 主人25解毒术有限独立审查

结论：T999 的核心静态合同可接受，未发现推翻“25≠17、清8/15而不清9、无毒仍可扣费”的原指令反证。它不能直接接到现有 self-effect 三证意图，也不能将自宠45接入本人效果 reducer。以下是实施前必须保留的兼容边界，并非已经实现或实服验收。

审查基线为 `9f48d4ee1294702019ff1ac70130b78ff53c921c`。已读 CONTRACTS 当前索引、CURRENT、T995 集成格式及 T999 report/source/probe/deployment-query；原资料只读。只写本目录，无网络、SQL、配置凭据读取、浏览器、服务进程控制、原EXE执行、实服或子代理。

## 原合同与具体反例

|核对项|有限结论及反证|
|---|---|
|编号与配置来源|原SCT第25行为解毒术，第17行为治愈术；25 wire=0x19，0x17=23。原Property maxLevel3、effect10，三级MP40/50/60、CD3000/4000/5000、duration0核同。历史已学等级不产生fresh授权。|
|清8/15不清9|CallSkill `0807cf19–0807cf74`写主人8/15 expiry；`0807cde9–0807ce58`写宠8/15 expiry。没有写9的expiry，也不是清整个效果表。反例：初态{8:23,9:24,15:31,2:2}，结束8/15后9及2保留。不能把技能名“净化毒素”扩成火毒9或全部减益。|
|本人开始45并非必需|ApplySkillEffectiveTime `0807af5c–0807af99`见8仍active时，将8与10的expiry置now后返回0。CallSkill两次Apply都无法以此产生成功的开始标志；`0807c88a–0807c8ce`另检查标志及目标kind3才发开始。反例：本人真实有8毒的正常25成功，可以没有25:10开始45。|
|自宠45差异|宠使用通用10槽，开始发送门仍为kind3；宠ComSkillEffectTime `080932a0–080934c9`以活动槽kind和主人entity发action1。反例：宠有8/15时可收到原毒结束与25:10结束，却没有25:10开始。不能要求自宠沿本人三证。|
|结束携带原skill|主人Com `080b2ca0–080b2eb1`、宠Com均输出stored skill + 扫描槽index；过期才清active/skill/expiry/level。不是将23:8/31:15改写为25，也不能声称16B整槽归零。任何自然到期可同包。|
|无毒成功消费|原前置与清槽分支没有“必须已中毒”拒绝；8/15均空仍进入通用effect10、MP和99路径。反例：只见25:10结束时，原先可能完全无毒，也可能仅有9；不能把它计作清毒成功。|
|占用10边界|owner8分支还会改10 expiry；无8时通用写入受原expiry长短约束。T999明确将已占10的未知覆盖组合排除于首批，这一限制须保留；“清8/15”不能读成所有组合绝不触及10。|
|异常与因果|清8/15 expiry早于第二道BreakSkillBlock。默认25正常不预期14，但不能把任意非1解释成“绝无状态变化”。45无request_id/caster/原因；写后匹配45也可能是自然到期，只能记录结束已观察，不能据此证明唯一因果。|

## 当前接口兼容缺口

1. **旧三证意图不兼容。** `gateway/self_evasion_intent.py:61`只有MP+99+开始45才confirmed，`108`只以action0置effect_observed；候选集合不含25。独立复验当前构造器拒绝25。仅加白名单会令“本人有8毒”和所有自宠正常分支无法确认。应独立固定25意图，把施放确认（99+主人MP）与目标结束观察分开；无毒分支不能等不存在的毒结束。
2. **自宠原45当前被丢出权威本人路径。** `gateway/skill_effect_session.py:39`遇kind0..2仅发skill_effects_other并return None；`gateway/standalone.py:753`随后把None送给旧evasion；`gateway/pet_target_session.py:356`只观察kind4的宠施放昏迷，不是自宠目标。若新意图只接observe_skill_effect_state的返回值，会漏掉全部自宠结束。需独立读原45并绑定epoch/entry、ownerEntity、active slot、resource/generation；槽替换/失效立即废弃归属，不能伪造kind3。
3. **本人reducer可复用，但不可为收据修改其规则。** `gateway/skill_effects.py:134`按effect删槽，即使携带skill与前像不同；独立输入结束(25,8)也清当前23:8。收据另保存实际raw skill/effect及写前前像，不能改成必须skill25才删，更不能一条结束清8/15全体。开始25:10和结束25:10单独循环，对现存8/9/15均无影响。
4. **部分观察不得升级为完整。** 原45全部毒槽结束、重复结束、count0，都不会使complete=False变True；仅完整当前本人66建立完整表。自宠没有本任务已证完整恢复源，不能利用主人66或“已观察列表为空”宣称自宠无毒/毒已全清。恢复快照不补旧99或MP。
5. **身份与集成仍需新固定族。** 98目标kind3/0..2需要当前私有主人身份，沿`client.py:452` guard骨架可行；kind4尾零的pet_target路径不能借用。T995要求的独立当前配置provider、fresh唯一已学、共享锁/CD/请求ID历史、最终write guard、迟包/换代隔离及不重发仍适用。以上审查没有给任何新发送入口授权。

## 复验与证据边界

- 原T999 probe未带--build复跑，exit0：四原源、四离线表、三级配置、47窗口全匹配，working_reference_drift为空；1024个合成99及24个人工转写模型均通过。完整输出见`t999-probe-recheck.json`。这些模型不是执行原机器码，不能独立证明全部服务器路径。
- 独立`review_probe.py` exit0，21项通过：再次核原四文件/47窗口原字节与既有asm逐行；验证本人槽删除、异skill结束、保留9、25:10不代表清毒、部分表、重复/旧epoch/异entity、自宠忽略及现SelfEffect拒绝25。见`review-probe-result.json`、`review-probe.log`。
- `source-hashes.json`记录原源、离线表及本次实际读取的T999/公共接口/文档SHA。T999 source SHA为`13f1616d4e4b64949fae876302c1146f91030bd05530b20b62feccd7643bd94b`。
- `deployment-query.json`仅审文本，和source内对象一致；三行25列、每级唯一/Property唯一/总数3与LIMIT4哨兵设计可区分缺失/重复/漂移；name查询另LIMIT2。**没有执行查询，没有证明当前部署、runtime重载、fresh等级或任何真实有毒/无毒消费。**
- 没有主库或共享缓存改动。有限审查完成即停；后续仅root按独立配置和真实自然前像决定实施/验收，不扩大到人工种毒或循环凑样本。

收尾附记：首次“全部输入SHA未变”断言退出1，定位为root并发更新`docs/CONTRACTS.md`和`docs/CURRENT.md`；T999 manifest全部匹配，所有已核原源/公共接口未变。原断言失败记录保留为`finish-hash-check.json`，不改记成原命令成功，也不要求机械重跑未变的21项。`source-hashes.json`保存审查时SHA，收尾变化另列。
