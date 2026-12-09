# T1044 有限实服执行复用审查（只读建议）

审查基线：主库 HEAD `12618796984885743713418e7916ba38dec6c8c4`；2026-12-10。只读源码及合同，未运行驱动、未访问 HTTP/SSH/实服、未读取当前运行凭据/角色/包日志、未新建工作树或修改代码。下述是 root 后续执行方案，不是当前在线事实、部署许可或实际包证明。源文件 SHA 在文末。

## 最小复用结论

保留 `var/t1039_root_runner.py` 的 root 独占、fresh runtime/source/lease 及认证壳，窄改角色/路由阶段/POST 预算；组合 `test_map113_live.Flow.walk` 的普通导航与旧 T615 已有的后半程门数据；使用现正常 `QuestHandoffUI`。不要直接调用任何旧脚本的 main/run：旧脚本附带技能、提交树叶、历史坐标、往返、额外恢复或 slot0 限制。

只需有限编排适配，不需第二套导航、网络客户端或协议驱动。必须先解决三处真实差异：

1. RootOwned 现仅 slot0 且固定 epoch/单 zone/无 handoff、同一路径最多一次；需要精确接纳 slot2 的本次认证及逐门有证据的上下文变化，允许有限多次普通 move。
2. 正常导航 UI reached/无 route 并不保证最后权威 C=T；当前 host `_handoff_snapshot` 明确要求 C=T、motion_proof、未攻击污染、有效位置。不得用本地动画完成伪造服务器静止。
3. `owner_weaken_assets.check` 固定 arlen/八宠/技能9及旧地图，不能直接用于 slot2。现有资产投影可供比较，最终必须保留并审查 slot2 本次完整前像与所有差异。

## 可直接复用的函数及必要限制

| 来源 | 可复用部分 | 最小适配/不可照抄处 |
| --- | --- | --- |
| live_owned_session | OwnedSession.guard/write/click/panel/state/snapshot/wait；source_hashes；navigation；npc；approach | 增加 root 实际 dispatch 前认证/lease/阶段预算；source_hashes 显式加地图子目录、路由证据、认证壳；禁止 npc_menu（它发 open choice1）。 |
| test_map113_live | PLAN、party_motion、Flow.idle/walk/raw_proof/view；assets/protected 比较结构 | 新有限 mode 只到017；更新当前地图集合/角色/门；不能直接 run 的 interior/往返/resync；protected 去掉的时钟/vitals 仍需单独完整核验。 |
| test_quest2_return_submit_live | GATES 的023/059门；transport/transition 的 B0/B1、连接交接和当前入图证据逻辑；saved_path | transition 写死6宠67计数，不可照抄；按本次 complete roster 推导。saved_path 必须取立即恢复前当前 C/T，不用旧参考报告。 |
| test_quest2_completed_recovery_live | Run.recover 的本次前像→单次正常 resync→fresh complete entry→原关闭证明及0业务重放结构 | 不用 completion_reference/preflight、旧017位置/包/背包/六宠；旧 quest_action 收据缺席断言不适用于新的历史交接收据。 |
| test_owner_weaken_live | cancel_preview；Flow.once 的先记 attempted 再点击；finish_moving_target 的先落终态再审资产顺序 | 改为交接按钮/六字段；不调用技能目标、40MP例外、recover_and_relogin 或自动 resync 找静止目标。 |
| observe_owned_session | 普通 slot2选择/零业务观察/完整快照；close 已请求则不重试 | 仍须 root 认证与完整资产审查；不能用该脚本本身替代 auth proof。speed_end 模式只适合旧slot0场景。 |
| t1039_root_runner | root_auth_rows；session_class 的 write/guard 双核、源绑定、lease时限、close 不重试；冻结 T1033 auth_boundary | 不放宽认证例外；改 exact 为逐个已验证的门/恢复上下文；当前 slot0/skill9 PATHS/main 不能原样用。 |
| test_quest_handoff_offline | 正常页面 selector、组合忙锁、终态/历史提示检查 | 仅参考断言。绝不可把 SEED、live.post 替换或构造 A7 带进实服；这份测试明确 synthetic authority。 |

## 当前起点与普通路线

fresh 选择 roster 中 slot2/name `1707120702`/type0，检查选择身份、epoch、selection_id；online roster 清空正常，在线身份用已绑定的选择和当前 world.player，不从空 roster 猜 slot。完整 fresh entry 才决定起点。003 只是可能值，不预设实际坐标、宠物、背包、隐藏值。

若本次 fresh 起点003，既有源数据给出：

| 当前图 | 门 attr / 当前图范围 x,y | 目标图 | 源码 |
| --- | --- | --- | --- |
|003|102 / x69..78,y27..30|006|test_map113_live.GATES006|
|006|101 / x230..234,y182..193|023|test_map113_live.GATES014|
|023|101 / x228..233,y63..70|059|test_quest2_return_submit_live.GATES|
|059|102 / x71..78,y232..233|017|同上|

若 fresh 起点006/023/059/017，只从已审查对应后缀开始；其它起点停止报告，不临时回城/传送/探路。前两段已有目标落点框；T615 后两段没有同格式 arrival box，不能凭旧坐标补一个：复用其实际 B0/new66/新地图/entry_generation/认证交接核验，或 root 在执行前补原配置证据后供 Flow.walk 使用。路线总步数、分段步数与墙钟必须在 root 的有限计划中明确冻结，不能把旧014的140步/1800秒直接当此次许可。

每段只走 normal planMove/live.move，检查完整 flags/metadata、generation、有效 C/T、预算、有限 native path、无其它门穿越；gate_mask 只在局部规划副本中使用。每次 move 对应唯一当前 request_id/wire_update，未知停止，不重发“到达”命令。每门核 B0/可选 B1、fresh66/67/68/43/skills/44/synthesis、epoch+1/retry不变、配置端口合法交接、old/new zone 与 close 链；宠物包数由本次 roster 决定。

到017后 `OwnedSession.approach(251, [125,87], check=...)` 的静态点只作规划提示；只能选当前可见 kind5/resource251/key=5:0..63 的唯一对象及当前代次，不继承旧 id。`npc(near=True)` 的 reported_near 可供范围检查，但不替代本次 host 候选与 C=T。

## C/T、资产时钟和认证前提

- 先等待本次权威位置有效、无 resync需求、pending清空、C=T，且 host summary 提供当前候选。普通75可一直保留起点/目标不同，有限只读等待超时不能伪造停止或反复发 move。
- 若需要写前正常 resync 才形成静止，它是额外操作，不可暗中消耗/复制写后唯一恢复预算。建议最小执行计划预先明确是否允许“写前最多一次 + 写后最多一次”；未获该独立预算时，到达后无 C=T 就停，保留当前事实供 root。这里不请求也不推断新增许可。
- 每个关键阶段先保存完整 snapshot 再断言：fresh入图、逐门、靠近、预览取消、确认前、终态、刷新、恢复前后、正常关闭。完整66角色、各67原始120B及SHA/placement、68背包与装备、43任务、技能/SP、44/effects、合成技巧必须齐全；map/cell/generation 是上下文变动，不是资产授权。
- GP/SP/技能/物品计数及属性、宠物身份/槽位/装备/经验和任务公开值等没有交接扣减例外。原A7无资产/隐藏计数ACK，不能据此允许任何经济差异。公任务2应保持2，但它并非隐藏前件证明。
- 保留完整未归一化 diff，同时审 `initial→previous→current`。bridge_ms 有限、单调且在有限观测窗；已知计时物品必须同profile、严格整数、0<current≤previous≤initial、下降≤elapsed+容差（已有方法+5秒），未知物品/计时规则停止复核。不是全局忽略 duration。
- 跨入图宠物装备秒数必须逐宠/逐槽用本次 fresh67 bytes 与解析值相符，不能移植 slot0 `0:0/resource543/3709` 特例到其它宠物。原67与当前投影分别保留，不能改raw使diff消失。vitals变化逐项记录来源；无技能40MP例外，无未解释HP下降或战斗污染后继续确认。
- T1039 的 root_auth_rows 只容许精确的 first-start inert hero_revival 通知（首login phase后一条、协议前、eligible=false/death_revision0/operation=null），不是忽略任意业务事件。继续使用冻结 T1033 auth helper 的实际 manager/roster/zone/close 证据；不能把网络超时或任意 epoch+1 当认证成功/允许重试。
- root 执行时须重新核 owned PID/cwd/端口、runtime代码与静态资产manifest/HTTP SHA、fresh offline、独占 lease 内容/截止、auth journal offset与完整行；此报告不复用任何旧runtime attestation。无需也不得在本次只读审查中接触实服。

## 正常任务面板与唯一请求

1. 只用 `[data-panel-target="quest-panel"]` 打开正常面板；核 `questActionUI.handoff===questHandoffUI`，模块已绑定当前 world/live generation。summary profile正确、非storage_fault、非blocks_actions/prevents_repeat，候选当前且无既往may_have_sent。
2. 用 `[data-role="quest-handoff-select"]` 选当前key，点击 `quest-handoff-preview`；截图，核确认内容与当前候选。预览后共享busy成立，HTTP POST数与 zone业务发送计数均不变。点击 `quest-handoff-cancel`，draft消失、共享本地忙锁解除，仍0POST；取消不生成choice0。
3. 取消后从 fresh state 重新取候选。再预览，冻结六字段候选/当前identity/epoch/entry与NPC对象、asset digest；确认前再次核静止、完整资产及与UI draft一致。候选变化只撤销本地预览，不旧字段重试。
4. root 窄预算只准一个 `/api/quests/tree-handoff`，body恰为 epoch/request_id/npc_key/expected_resource/revision/baseline_digest，UUID未用且规范、resource251。先落盘 attempted，再 normal confirm click；OwnedSession 在实际请求处二次精确匹配，最多一次 path attempt，包括非200、超时、disconnect。禁止 `/api/npc/open`、`/api/npc/select`、旧quest_action提交或任何后续NPC262操作。
5. 捕获前置 raw offset 必须早于确认前水位快照；保留当前epoch/时间/seq归属。区分 HTTP 200/pending、真正may_have_sent、原A7 terminal；HTTP本身不证明发送。核正常成功阶段 A6 计数增量恰1，A6请求由现 handoff_request 编码固定choice1/实际NPC索引；静态 `a603000100` 只是NPC3构造向量，不是本次待发送包。
6. 实际 A7 只接写后新水位、正确NPC、完整结构且唯一原正文。正确89B向量/正文以 `quest_handoff.py` 原parser/常量为准；不要 substring“阿娜斯”。RX-only capture不能凭空声称录到了TX原包；可由唯一HTTP+server send count+冻结encoder版本建立TX归属。
7. 先保存终态/完整snapshot，再核收据与资产：`reply_observed`仅表示观察到原回复；`unexpected_reply`仅展示文本，无选项。始终 hidden_count=null/hidden_write_verified=false/persistence_verified=false。无新水位、错NPC、旧A7、截断/多item等不可补证。unknown/rejected/storagefault保留attempt和may_have_sent；绝不改新UUID再试。

## 硬刷新、独占恢复、正常退出

- terminal后记录 POST列表长度/packet counts/transport/epoch/entry/原operation，正常 `page.reload`，等 live 与 QuestHandoffUI 全部ready，再开任务面板。刷新必须0POST、业务发送无增量、同epoch/transport/entry、同request_id和终态未降级，无确认可重复入口。截图应包含“保存结果尚未核验”。不要沿用旧脚本“收据必须消失”。
- 写后唯一正常恢复可复用 T630 Run.recover 的结构：先完整前像和立即当前saved_path，再一个 `/api/resync`；用严格auth proof等fresh complete entry、旧close roles/epoch与 zone数完整、新entrygeneration、当前017/实际保存段位置、全量资产。root contexts只在核证成功后推进。恢复期间不得重放tree-handoff或其它业务POST。
- fresh entry 的交接记录应同request_id/original_epoch且prior_session=true、prevents_repeat=true；终态与不确定字段保留；已结束历史不永久阻塞其它正常面板。恢复只能证明实际重新加载的公开资产与持久去重记录，不能证明hidden10已保存。
- 如终态未知或资产未解释，停止业务，保留证据和独占context，由root按现有精确close/恢复责任处理；不能自动借恢复重试交接。
- normal logout一次，核 offline worldNone/latest[]/pendingNone/readyFalse、epoch推进及预期retry、zone0、无handoffs、完整last_close角色与本次拥有的连接数。已发logout/cancel但未能证实结束则保持“已发未核实”，不再次logout、cancel或login。退出前最后完整资产快照保留；退出不构成隐藏保存ACK。

## 文件 SHA256（审查时）

```text
c204f184760db1eba54c1bce97090c2f6e9d06966d294c60b2bcec9b5ccb22d4  docs/tasks/T1041-tree-handoff-integration-contract.md
3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd  tests/browser/live_owned_session.py
77587e36702d2cf8c4bedbb17797aabf7de8653924cdbbb9e6f898f0505b470c  tests/browser/test_map113_live.py
cb8ffe221dfcb5c794ef8213b3cee81eeaa92b5744fc74c75ac6a60b2ebc43c2  tests/browser/test_quest2_completed_recovery_live.py
771267ab972afda03927428e22ceb2d17e8298f1b0622132a879c3112c4de37d  tests/browser/test_owner_weaken_live.py
ab57c1287876e648245d0287668ab8c5e04bc954053b883350debfa897df9d78  tests/browser/observe_owned_session.py
1df1d63020f73d96b9a3fb826205d3c38464fde23caa4091203ad490e9df4909  var/t1039_root_runner.py
eb9fe5fcb71eb1ab9bc4110edc830661e2d531f5616036c5f5c8e395ebf3509b  tests/browser/owner_weaken_assets.py
95325bd35a9b602a3ed21ee551f84232c6cacf890958c73fd4867767a02e7b51  tests/browser/test_quest2_return_submit_live.py
a724282b129cc7f7fceec4bfa6496e0a7443ef5e2342fc6cdd9a154e3d1b33c1  tests/browser/live_navigation.js
b679eddc11368cb43249330d7ece41ebfe430de721e7657cb1781c0d42593030  web/navigation.js
2308a6d4beb4e3229ab90b0686ebad72c27a1d74bef3939085997635c2b76cc1  docs/evidence/t1033-subset-actual03/execution-script.py
4d2b9ea4596e9df98b82dad95540325d9d42f4fc2623669612017ec4ee8c3332  gateway/quest_handoff.py
6710437532658cf908386f865fae0df2c3c20c9c27338634cef6dd98059b2f8f  gateway/quest_handoff_journal.py
ed17b0b5cd194e97ebbf6160684264e1c0e1b5e84e7918dcb25e6503eec7c977  gateway/quest_handoff_session.py
cc5abc7f0d4495b8b7687ef72b39fbf60b2419d8ffa48ed79bb38aa6fe755ebb  web/quest-handoff-ui.js
0b7d5c8f24d0285f6ab748682b6c402918f161e8f59f1ff3c9a33ae3add67fea  tests/browser/test_quest_handoff_offline.py
887cf2dd4443318db6d536f35eda53d4177e6159e99e28728e9b4b21fa01f4be  web/index.html
2c3b29ebcd6281299d7e44592af2da770bd07289e37bb16de92a7d074fdc9da4  web/world-player.js
a9a5786c7bbc78926941d22f52c486c8aecb7ced15d8d6ecbc3ab206d6208ad2  web/live-connection.js
```

以上SHA绑定本次只读观察。root执行前需另冻结完整部署源、地图资产与执行适配源码；若变化，先复审相关差异。
