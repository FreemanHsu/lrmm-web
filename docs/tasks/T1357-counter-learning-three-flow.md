# T1357 · 单次反击术3正常学习流程

共同基线714c859f，独立codex/t1357-counter-learning-three。仅离线实现T1356：`run_target_learning(owned, raw_path, (3,))` / 显式`--learn-targets 3`，复用既有OwnedSession、正常NPC267前向菜单1→53→72→84→121、正常预览取消及唯一学习确认；4000GP/0SP，只产生3lv0/allocated0。不升级、施放、学习7、购买或改服务。原2路径和4/8各自/双学习模式保持，新3不与其它目标组合。实际认证/操作权/外壳/源封存/正常退出由root负责；本交付没有执行CLI、浏览器、网络、SQL、服务或实服。

## 正常流程与窄接口

现flow仍从本人登录/slot2选角开始，fresh必须1707120702/type0/057、3未学、GP至少4000、完整当前六口袋/noactive、完整库存/技能/任务/44/技法、无未决业务/战斗。沿原有最多12次主人普通移动靠近当前NPC267，目标只来自已有导航。预览取消零POST；唯一/api/skills/learn及原A6/201，完整46→BE→49→A7齐证，当前请求/NPC/revision绑定才允许关闭对话。新3增加正常硬刷新及当前confirmed收据显示等待、零POST；完成后唯一resync、新完整entry和历史收据核对，再交既有root-owned close。不因拒绝/部分/冲突/换代重发或恢复补旧ACK。所有本文件使用的worldPreview/skillLearningUI/npcUI显式window.；共享OwnedSession不在本提交归属，root已另修其四处裸全局，最终组合由root核。

`counter_learning_assets.py`为这一有限流程的纯守卫，无传输、登录或计时推算：

- `CounterLearningAssets(fresh_state, rows)`冻结实际fresh、已证raw前缀与previous；不是拿历史785当本次前像。
- `guard.observe(state, rows, requests=())`重放完整当前epoch至snapshot.bridge_ms的原RX。requests是宿主已派发请求记录，逐个/api/move的唯一slot0、generation、target与原75对应。最多600秒/12移动，尚无完成receipt时不能跨entry。
- `learning_proof(before, after, body, rows)`用真实SkillLearningIntent及原包核当前单3完整收据；返回`{body,before,after,receipt,raw}`。确认后可赋`guard.receipt`，后续observe仍逐次复核该proof，伪receipt不能开门。原始接收ordinal不冒充SSE绝对序号；HTTP/UUID、真实公开receipt、实际RX计数与原始四证共同绑定，本批不新造网关事件序号。
- `entry(state, rows, learned=False, moves=())`可单独复验全entry；`prefix`保持原顺序、重复行、精确时间截止，截断NDJSON/非zone receive/坏时序均停止。当前46被skill_capture及通用捕获各写一次，`logical_rows`仅接受相邻、同epoch/同received_ms/同body、第一redactions=[]且第二无该键的精确双行；原报告/raw不去重，并核真实zone:receive计数。49/4A继续既有脱敏，不还原未初始化尾。

## 完整资产与有限边界

六宠使用fresh实际key；每个当前记录用真实PetView重解120B及完整public/origin/hash/generation。同entry全记录精确；恢复仅复用T373/T530 matches_transfer_record排除96..99封包局部字节，其余116B、地址、92..95、功能字段全部保留。无活动宠样本、不宣称vital回退债修复。

每次原66、六67、68、43、44、4A、46及公开当前状态一致；仅已证单3可增加49、一次4000GP BE和零费用46。owner完整66字段、14stats、HP/MP、free_points、budget、effects重放；自然BD仅owner03/index10或11单调有界，任何未知/减少/无原证变化停止。原75只证明reported cell/target/deadline，不伪装到达ACK；sameentry owner/generation稳定。恢复先按原66严格保持最后已证旧stats/budget/GP/free/effects，再应用新BD，不能用更高新BD掩盖入图回退；旧entry最后快照之后的自然BD尾也必须先核。新66位置须最后已授权原75目标（无移动则原66位置），真实中途恢复不满足则保留失败交root，不另发停止包。

所有非目标inventory/equipment/quests/技能/SP、宠物功能字段和44都比较副本；仅学习技能/GP及原证自然HP/MP允许变化。**没有新timer豁免**。T1114历史785仅pocket0/8326 duration10800非零；其原asset_observation也只允许EXISTING_TIMERS而不含8326，故这里保持10800等实际fresh值精确，不套slot0九timer或臆造衰减。历史SP8（而非早期SP3），本流程只用未来fresh实际SP，不做升级资格推断。未知当前变化停交root。

## 验证与原失败

- `python3 -B -m unittest discover -s tests/unit -p test_counter_learning_assets.py -v`：7项通过（assets-04.log）。真实785原entry、精确46双捕获、真实模型合成单3/刷新/新entity恢复、同entry全raw与跨entry96..99边界、完整库存duration、原BD/恢复回退掩盖反例、原75目标/不能改报到达、缺/错/重复四证、非法fresh/未知BD。
- `python3 -B -m unittest discover -s tests/unit -p test_learning_playable_live_driver.py -v`：16项通过（原14+新2，flow-03.log）。新增纯内存正常单3全流程使用真实资产门/SkillLearningIntent/原包proof，页面与OwnedSession外壳为明确测试替身；取消和硬刷新零POST、唯一学习/一次完成恢复，错误目标组合零执行。原2/4/8专项全部保持。
- `var/t1357/historical-probe.py`只读已脱敏T1114 actual03的785完整entry，最终historical-04.log通过；不把历史原复活当新学习。合成学习/新entry fixture明确synthetic，不伪造本次实服后像。
- compatibility-02.json：10个旧函数AST（含run/assert_target_assets/send_budget）除window.字符串保持；检查器首稿只规范化新侧导致run误报，原脚本/log保存，修为两侧同规则后通过，不改业务。
- historical-01原失败：草稿将46双捕获误当两条wire，按确切源码/785原证修正。historical-02原失败：业务strict_equal不接受float，误用于原bridge时钟JSON比较；仅raw对象改为严格JSON编码相等，业务仍原严格类型比较。原草稿、三轮原失败和全部检查日志在独占var，不覆盖。

归属仅现learning flow/对应unit、窄helper/helper unit、本文。EXTRA显式包含新helper/test/task与T700原证/T703当前报告/T373/T530及所用脱敏历史fixture；现source_hashes本就纳入全部gateway产品模块及共享OwnedSession/navigation。未改共享文件、产品、缓存、主库；没跑默认全套。独占var/t1357清单/完整SHA必须随里程碑归档，不丢原失败。单提交后停止待root核审，不自行集成。
