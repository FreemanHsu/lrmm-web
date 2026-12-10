# T1663 003→006→023 单程迁移候选

基线 `c48a1b07080fc5f08780862e7c8685f8010bf0a6`。只写本独占目录；未登录/访问游戏、HTTP、SQL、浏览器或服务，未改公共文件。保留公共前像 `test_map113_live-before.py`。

## 最小接口与正常路径

在原 `test_map113_live.py` 新增封闭 `MODES['023']` / `--map023`，沿既有 Flow/OwnedSession/PLAN/walk/原75及切图验证。唯一新参数为 `Flow(session, raw, '023', *, asset_check=callback)`。callback 每次check收到完整真实state的深拷贝，必须返回 dict，`full_assets_verified is True`、`epoch` 真int且等当前epoch；不得恒true或由旧投影自证。root的完整守卫可闭包取得其真实当前raw、SSE、原前像、请求和在线时钟。此模块不建立新认证/lease/完整资产实现。

run 在任何 goto/选角前检查 callback。`--map023 --digest` 仍纯离线；CLI没有完整root callback，因此 `--map023 --execute` 在任何创建输出/浏览器/认证之前明确拒绝。root用现有有权OwnedSession调用带callback的Flow；身份/认证/普通cleanup与单执行者仍由root闭合。

角色固定 slot2/1707120702/type0，fresh仅003/006/023，精确六口袋1:0..5、无active。源003用原attr102/x69..78,y27..30→006/x50..62,y215..219；源006用原attr101/x230..234,y182..193→023/x28..35,y168..177。两条值直接复用GATES014，原T924资源及T942已核普通gate配置可对照；不声明当前部署现场验证。023无许可出边，禁止调用walk继续走。实际路径/目标由当次碰撞、当前owner和原规划器产生，未使用历史角色坐标。

预算仍≤140段/1800秒，003/006各48/40有限循环，上限不会扩张。到023只view/最终完整snapshot/正常close；不进入014、不额外室内移动、不返回、不刷新、不resync。already023零移动仍检查fresh和最终完整资产。请求终核为login1/select1/move实际次数/logout1，resync0；其它POST拒绝。成功状态为 `observed_map023_one_way_requires_root_review`，不是保存证明。

## 完整资产缺口与root前件

原 `assets/protected` 没有完整pet120B origin/generation/主人budget；原时效只比较非增，生命只比较非减，没有原包逐步因果与真实timer下界；原 `raw_proof` 也仅保存75/66/B0选集。因此保留这些旧门不能宣称完成完整资产验收。本候选对023强制root `asset_check`，同时保留原partial门；不会隐式跳过旧守卫。

root仍需单独绑定925完整前像，完整66/六67/68/skills/44/quests/库存及8326时间、owner14stats/budget/HPMP、每段实际75和B0/B1原包/累计计数、当前entity/generation、原客户端切图归属以及最终真实尾/正常关闭。现 `slot2_exit_assets.entry(counter_base=...)` 的重基线硬限003、其gate_proof硬限057→003，**不能原样声称覆盖006/023**；需root明确适配完整entry/在线timer和两条已知原gate，不能把此回调当已实现。这不改变原006/014等模式守卫和恢复实验。

## 有限检查

`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1663/check.py`：check01 17项通过（7新控制测试+7旧014+3旧006；未运行旧014无关Node导航例）。新测试比对原出口/落点、三个允许起点各自单程结束、无callback认证前拒绝、错误proof/不完整六口袋拒绝、未知起点、终点继续walk及resync预算拒绝、CLI互斥/离线digest。测试使用已归档state作明确synthetic控制输入，walk/session/callback为控制桩，**不冒充新完整资产或实际切图通过**。旧PLAN、current、保护函数、原raw与gate验证未改。

公共测试候选 `test_map023_transfer_mode.py` 正常import公共driver及既有fixture模块，无var依赖。`check.py`只在独占测试进程以候选覆盖同名模块，不改公共源。首轮全部通过，无隐藏失败；17项日志保留。root集成后应对真正完整callback及固定前像另验，不以本控制测试替代。

## 根要求的两条实际边界复核

`gate_evidence.py` 只读已归档 `docs/evidence/t944-map014-actual01/` 的 report/raw/root-review/lease；`gate-evidence.json` 保留精确安全字段、累计计数差与SHA，`gate-check01.log`两边通过。原运行状态仍 failed（023后路规划停止），root-review是 `partial_route_observed_driver_planner_stopped`；这不否定其已观察003→006→023两边，也不改成014成功。

- **003→006：555→556，retry0保持，跨zone连接。** 真实窗口 raw 为75/B0/新66/六67/68。B1公开payload没有被捕获；不能从计数合成。真实snapshot的B1接收计数+1，64发送/65接收各+1，69发送+1；`zone_connections`1→2，端口20167→20168；新增一条handoff(from_port/to_port/received_ms/authenticated_ms)，transition.new_zone_connection=True。原arrival是[53,219]，仅为历史事实，不用作新运行坐标。
- **006→023：556→557，retry0保持，同zone。** B0接收+1、新66+1/六67/68，69发送+1；B1/64/65无增量。transport完全保持，zone_connections仍2、port20168、handoffs相同。历史arrival[34,168]。这边不能套新zone额外64，前一边不能套057→003的samezone假设。
- **两边计数都累计**，没有因public epoch或GameClient内部更换zone socket而重置。第一边全区间计数由fresh_assets555到entered_006556；第二边由move_23/556到entered_023557。每边原66/67/68 body计数与其对应累计delta一致。新guard仍需按真正原prefix/旧尾核每个计数基线，不能只因epoch变化全部重置。

现源码支持链：`gateway/client.py:341–384` enter_zone增加zone_connections；B1经on_packet后校13B/status1，正常停止旧I/O/close并enter_zone，追加handoff，沿同GameClient trace；此处**只是代码，不宣称旧实际捕获了13B B1**。`gateway/standalone.py:443–446`所有trace累计计数、B1有安全protocol元数据；`:481`仅run_session新尝试清packet_counts；`:576–581` B0/B1开启transition并标new_zone_connection，未清计数。root后续可沿现metadata/transport核handoff，不能读取或保存B1私有认证尾。

结论：root完整guard需明确两种正常交接，第一边新socket而同认证client、第二边samezone；均保留完整entry/cumulative计数与原资产/time核。候选导航本身沿旧run已容两种，**此补充没有新增公共资产放行代码**。必要当前配置/认证/唯一租约仍由root现场核。
