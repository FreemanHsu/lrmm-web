# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端；整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共接口。旧CURRENT本批移至tasks/T280-291-current-history.md；此前历史索引保留于该文件。

## 当前代码与运行
- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS。最新已集成2141ecd（地图主验收）和3e25802（T290 UI）；此前76e498a（独审/历史样本）、208f351（T286地图绘制）、aea48d7（T289 API）、362adb6（T287纯确认）、eeb6eaf（T288原绘制研究）。当前未提交root修改和T292/T293独占新文件须以git为准，不能覆盖。
- 自有网关PID75043/父75036/session83547，cwd主库，回环127.0.0.1:18800，仍loaded8b7d068f24e21cb4aaee79240089f976c659f5b6/62个gateway文件。新宠物移动后端尚未重新加载，磁盘web变更不是后端部署。旧session46490已正常退出130。不得抢未知端口/停未知进程。
- 最新真实只读GET 2026-12-07T03:47:02.313072UTC：offline13/retry0/connectedfalse/readyfalse/worldnull；close12 complete、roles login+manager+zone。最新原始观察var/t292-before-restart-state.json（transport.last_close）；先前证据evidence/t286-before-live-state.json保留。之后本批未操作实服；下次必须重新GET，不能沿用epoch推测。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。配置/缓存可用；没有公开服务，不依赖Windows客户端启动。

## 单一操作权与资产
- root持唯一操作权，专用uid1/slot1/type0/name1707120701；当前预留root唯一T292操作权：只专用角色0→空19单次普通口袋移动，未发取消、完整资产核对后正常下线；无消费/交换/恢复补偿。当前尚无活动游戏或console操作，更新网关前原始GET已重新证实offline13/close12。T266-03正常UI只读服务已完成并释放角色连接，未允许9F或任何消费；其余agent无实服、SQL、console、进程或共享缓存权限。
- 新角创建T186/首次入图T193已完成，永久禁止重跑创建/首次入图。serial7716319698333339649。
- T248唯一首领383奖励已到账，原failed仅工具误判关闭；永久禁止重跑领取。request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f，耐久墓碑保留。
- 最近T266-03实际入图epoch12，057/(107,108)，本轮零移动；实际正常服务关闭后下线，尚无该移动后SQL。gold0、level1、HP16/16、称号1；12物品/6宠与此次初始及T251一致，未复活/召唤/使用/装备/转移。
- 背包0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。六宠storage1/variant1/equipment_slots0：208×3 level16、341 level38、327 level38、278 level35。完整原始120B在T248/T251/T266报告；hash非永久身份。
- 新角最新SQL为T250-04：hero1/item12/pet6/quest0/skill0及已映射字段匹配T251；仅partial_field_observation，无原子性/崩溃或未知字段证明。旧arlen1707未操作：T175最新完整资产111/(176,116)，gold4172224835，8宠31items；806槽17×1未用未卖、3704槽18×986、6162槽5×1、107槽6×3、170槽10×1；旧SQL最新T128。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 806×1/100GP授权已在T099使用、T115独审；延迟答复已核记录，禁止重复购买。

## 本批验收与未验证边界
- T286四固定SHA marked AN已接生产构建和正常world渲染；ob902保持0×0零像素。root原资源3项通过（56.299秒），旧057/111/112/130复建、新039/103仅独立var输出，不覆盖web cache、不扩正式MAPS。root Chrome159 32像素比较/4场景通过，57响应字节/59文件及源码前后SHA已核；evidence/t286-marked-map-browser-root01。无Windows对照/实服入图/全73图构建，未知marked和mirror仍拒绝。
- T288 root复核原EXE十窗口与全228图：1563 marked对象/73图/178组，四INA单方向单帧、实际均无fade/mirror；marked分支不使用普通对象128淡化因子。13 unit及全扫SHA f05edc3197e5d04ba780e269927426dcdee31e1aa4cfc1272204f76c232f03c0。T281/283/284旧报告不改写；扫描器仍需placement验证、72 secondary/tail边界保留。
- T287/T289纯口袋移动/交换与共享会话API已集成：83 01源目标，空槽91→67/交换67→67，全部118非地址字节严格核验；variant0/1、开放装备槽0..3、真实packet完整行；时效无法归因时拒绝或不确认。T291独审9项、root实际历史T266六记录准备1项通过；仅离线，不曾发送真实83。
- T290正常UI已集成3e25802，HTML冲突人工保留T286脚本及新面板。root新JS15/15、T285 7/7及实际Chrome7场景通过，54静态响应字节/源码前后SHA复核；evidence/t290-pet-pocket-move-browser-root01/report.json SHA8d31eaacf84f9ebf0c66388535cb81e1a6783b5dfb1e95811e750a9ad4992a37。六截图、交换预览已人工查看；组件合成验证，不是完整Windows布局或实服证据。
- 集成默认var/t286-291-integrated-default-01.log为失败：2331Python/16失败，全部旧召唤提示匹配失效。root已将共享锁文案按实际kind显示，保留旧门禁测试；首修只显示动作导致19项较新通用文案断言失败，第二修同时保留“宠物操作”和具体动作，77项通过（2.176秒）。随后2356Python/41.841秒+全部配置JS通过、无资源跳过；第三次最终默认2363Python/41.653秒+全部配置JS通过，无资源跳过，var/t286-294-integrated-default-03.log。
- 本批更早默认2271Python+全部配置JS通过、无资源跳过（var/t283-285-integrated-default-01.log），不能代替本批完整回归。
- 最近实际T266-03 loaded/tool8b7d068：专用角色正常NPC28只读服务唯一9B/9C税100，五POST零move/9F/消费，12物品6宠/奖励operation不变，正常offline13/close12。277源/62gateway/两图已核，evidence/t266-pet-revive-read-03/report.json SHA38f8b237a83566b4464a680aaae0ab9b12a1e2522dc9460e5e9d68a8397ab1e6。真实拒绝/中断/复活/保存尚待。
- 收回与召唤API/UI已离线实现，实际管理尚待。复活费用FPU/正确舍入待闭合，T274实际两库字节只在var；不能报价或发送9F。此阻塞不妨碍普通口袋位置管理。

## 活跃任务与下一步
- root负责公共文件、集成/回归、所有真实操作。当前无游戏操作租约已发给子agent。
- T286/T287/T288/T290/T291均已交付停写；保留本地分支/worktree，不删。T290独立67f208a已cherry至3e25802。
- T292已交付停写，只在主树新tests/browser/test_pet_pocket_move_live.py、tests/unit/test_pet_pocket_move_live_harness.py、docs/tasks/T292-pet-pocket-move-live.md准备限定工具：专用角色口袋0→空19、未发取消、单次83、资产核对、正常退出；不得实际执行。该任务不含重登/SQL/第二次移动/恢复补偿。root复跑25 mocks通过，T294独审7项/root复跑通过；真实运行尚未开始。
- T293独立UI审查已完成停写：旧SSE覆盖后续pending与HTTP终态不paint两缺陷均修，17独立JS及相邻53通过。root实际Chrome最终8场景/54静态响应通过，evidence/t290-pet-pocket-move-browser-root05；02–04失败均保留。
- T295正在只读调查地图剩余INA/缺失引用，仅写独立任务和精选证据，无生产/缓存/实服权。
- 接续：工具独审已完成，最终默认回归通过；再冻结可追踪源，正常更新自有已离线网关，重新核身份/资产/租约后执行一次普通口袋移动。异常不盲重发；随后独立安排重登/只读存档和拒绝恢复。全地图资源/技能/经济/任务/多人等矩阵范围继续保留。

## 授权与保护
本地开发/离线验证及普通移动、切图、战斗、拾取、关闭自有连接已授权。禁止删重置角色/存档、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和对外发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图；禁止重读T102旧system.dat。子任务交付只待主验收，工具/进程代码与历史证据分别记录。
