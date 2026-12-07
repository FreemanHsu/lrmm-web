# 当前持续任务

完整复现1707原客户端，交付长期可用的猎人MM网页客户端；整体未完成，不报百分比。PROGRESS为历史入口，FEATURES为范围矩阵，CONTRACTS为公共接口。旧CURRENT本批移至tasks/T280-291-current-history.md；此前历史索引保留于该文件。

## 当前代码与运行
- 主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，无remote/适用AGENTS。最新33efd2a（T307显式地图初始动作投影）、185d7fd（失败重登与关闭桥接归档）、cb128af（T308/T309工具冻结）、00e894e（T306原行为证据）、d0eade0（实际交换归档）、367c3fd（T305独审/实服冻结）、82218f6（T304准备工具）、7788357（T302/T303专项验收）、89a56a0（玩家说明）、c113438（实际SQL归档）、7743a40（固定只读SQL工具与审查冻结）、e9560c0（纯SQL核对模型）、b7a2946（显式ob138投影）、9670776（被动重登证据）；工具5cc6d9f（被动重登）；ea3cd0e（地图缺口）、fe3df52（唯一实际移动证据）；生产冻结f002a6a（T293修复/工具冻结）、2141ecd（地图主验收）和3e25802（T290 UI）；此前76e498a（独审/历史样本）、208f351（T286地图绘制）、aea48d7（T289 API）、362adb6（T287纯确认）、eeb6eaf（T288原绘制研究）。T300实际只读SQL已完成，T302独审/T303浏览器已主验收，T304/T305已主验收，T304-01实际交换已正常关闭，T306原行为已主审，T308重登工具/T309纯SQL模型已主审，T311独审已完成并root复验；未提交情况，实际以git为准，不能覆盖。
- 自有网关PID83716/父83710/session46143，cwd主库，回环127.0.0.1:18800，已加载f002a6ab63fdd096348f9d1b01b50c610f0ff525/64个gateway文件。旧session83547已正常退出130、原五端口已证实释放后新启动；旧session46490更早已退出。不得抢未知端口/停未知进程。
- 最新真实只读GET 2026-12-07T04:50:42.051745UTC：offline25/retry3/connectedfalse/readyfalse/worldnull；transport.close24 complete、roles login+manager（零Zone）。evidence/t312-retry-lobby-close/closure-observed.json。T308-01登录拒绝/重试后，root唯一cancel已实际正常关闭；retry累计保留，不等于仍在线，下一次必须重新GET。
- 入口http://127.0.0.1:18800；启动LRMM_PYTHON=.venv/bin/python sh scripts/start.sh。配置/缓存可用；没有公开服务，不依赖Windows客户端启动。

## 单一操作权与资产
- root持唯一操作权，专用uid1/slot1/type0/name1707120701。T304唯一19↔3普通宠物内部位置交换已实际完成并释放角色连接，使用PID83716/session46143/loaded f002a6a；实际前后六宠/12物品完整核对，正常offline20/close19。禁止重跑T304或反向恢复来重做证据。T292唯一0→空19移动已完成并释放角色连接，当前无活动游戏或console操作；禁止重跑T292同次移动或恢复原槽来重做证据。其余agent无实服、SQL、console、进程、共享缓存权限。
- 新角创建T186/首次入图T193已完成，永久禁止重跑创建/首次入图。serial7716319698333339649。
- T248唯一首领383奖励已到账，原failed仅工具误判关闭；永久禁止重跑领取。request_id b3162d4e-a9ee-4fa7-85f2-18b4a65e124f，耐久墓碑保留。
- 最近T292-01实际入图epoch15，057/(107,108)、零角色移动、正常下线offline16/close15。gold0、level1、HP16/16、称号1；12物品/6宠总数不变。唯一宠物resource208/level16从口袋0→19，其余1..5保持；raw118非地址字节全部一致，target generation7只属该次入图。未交换/复活/召唤/使用/装备/转移所有权。T296后续实际epoch17被动重登全部120B与资产一致，正常offline18/close17；T300移动后SQL选定字段匹配（下述有限范围）。
- 背包0=8326×1(duration10800)，1=8593×99，2=8115×10，3..6=5904..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。六宠当前槽1/2/3/4/5/19，storage1/variant1/equipment_slots0：槽1/2/3为208 level16，槽4=327 level38，槽5=278 level35，槽19=341 level38（T304实际交换后）。variant1不等于HP0，实际本次两宠HP136/136及689/689；不从状态字节泛称零HP。完整原始120B在T248/T251/T266报告；hash非永久身份。
- 新角最新SQL为交换前T300-01（2026-12-07T04:13:36.955757UTC）：hero1/item12/pet6/quest0/skill0；当时原内部pet serial7716366045677772801存槽19（交换后尚无新SQL），其余选定字段与T250-04一致，hero坐标107/108匹配实际重登；仅partial_field_observation，无原子性/崩溃或未知字段证明。旧arlen1707未操作：T175最新完整资产111/(176,116)，gold4172224835，8宠31items；806槽17×1未用未卖、3704槽18×986、6162槽5×1、107槽6×3、170槽10×1；旧SQL最新T128。稳定资产SHA58a9b720c270a991149d60164377603a83f644d4f02b22e27e7c449dac496fe4。
- 806×1/100GP授权已在T099使用、T115独审；延迟答复已核记录，禁止重复购买。

## 本批验收与未验证边界
- T286四固定SHA marked AN已接生产构建和正常world渲染；ob902保持0×0零像素。root原资源3项通过（56.299秒），旧057/111/112/130复建、新039/103仅独立var输出，不覆盖web cache、不扩正式MAPS。root Chrome159 32像素比较/4场景通过，57响应字节/59文件及源码前后SHA已核；evidence/t286-marked-map-browser-root01。无Windows对照/实服入图/全73图构建，未知marked和mirror仍拒绝。
- T288 root复核原EXE十窗口与全228图：1563 marked对象/73图/178组，四INA单方向单帧、实际均无fade/mirror；marked分支不使用普通对象128淡化因子。13 unit及全扫SHA f05edc3197e5d04ba780e269927426dcdee31e1aa4cfc1272204f76c232f03c0。T281/283/284旧报告不改写；扫描器仍需placement验证、72 secondary/tail边界保留。
- T287/T289纯口袋移动/交换与共享会话API已集成：83 01源目标，空槽91→67/交换67→67，全部118非地址字节严格核验；variant0/1、开放装备槽0..3、真实packet完整行；时效无法归因时拒绝或不确认。T291独审9项、root实际历史T266六记录准备1项通过；纯/会话离线完成；真实正常空槽移动见下方T292，交换/断线等仍待。
- T290正常UI已集成3e25802，HTML冲突人工保留T286脚本及新面板。root新JS15/15、T285 7/7及实际Chrome7场景通过，54静态响应字节/源码前后SHA复核；evidence/t290-pet-pocket-move-browser-root01/report.json SHA8d31eaacf84f9ebf0c66388535cb81e1a6783b5dfb1e95811e750a9ad4992a37。六截图、交换预览已人工查看；组件合成验证，不是完整Windows布局或实服证据。
- 集成默认var/t286-291-integrated-default-01.log为失败：2331Python/16失败，全部旧召唤提示匹配失效。root已将共享锁文案按实际kind显示，保留旧门禁测试；首修只显示动作导致19项较新通用文案断言失败，第二修同时保留“宠物操作”和具体动作，77项通过（2.176秒）。随后2356Python/41.841秒+全部配置JS通过、无资源跳过；第三次此前默认2363Python/41.653秒通过；最新T296–301整合默认2425Python/47.925秒+全部配置JS通过，无资源跳过，var/t296-301-integrated-default-01.log。
- 本批更早默认2271Python+全部配置JS通过、无资源跳过（var/t283-285-integrated-default-01.log），不能代替本批完整回归。
- 最近实际T266-03 loaded/tool8b7d068：专用角色正常NPC28只读服务唯一9B/9C税100，五POST零move/9F/消费，12物品6宠/奖励operation不变，正常offline13/close12。277源/62gateway/两图已核，evidence/t266-pet-revive-read-03/report.json SHA38f8b237a83566b4464a680aaae0ab9b12a1e2522dc9460e5e9d68a8397ab1e6。真实拒绝/中断/复活/保存尚待。
- 收回与召唤API/UI已离线实现，实际管理尚待。复活费用FPU/正确舍入待闭合，T274实际两库字节只在var；不能报价或发送9F。此阻塞不妨碍普通口袋位置管理。

- T292-01真实正常UI取消零POST、唯一83、唯一91/67增量及权威confirmed；四POST login/select/move/logout，完整118B与其他资产不变，正常close15。工具/loaded均f002a6a，282源/113 tracked/64gateway/54实际静态body/三图root复验；report SHAbb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96，evidence/t292-pet-pocket-move-live-01。原奖励operation SHA704a1dcb…db43不变。没有raw wire捕获；顺序来自已验证生产确认器，计数不单独证明顺序。已目视确认面板；后续重登见T296，选定SQL字段核对见T300。

## 活跃任务与下一步
- root负责公共文件、集成/回归、所有真实操作。当前无游戏操作租约已发给子agent。
- T286/T287/T288/T290/T291均已交付停写；保留本地分支/worktree，不删。T290独立67f208a已cherry至3e25802。
- T292/T294已完成停写，root复跑25+7 mocks通过；实际唯一执行T292-01已正常关闭并归档，禁止重跑；后续T296重登、T300选定SQL观察已完成。
- T293独立UI审查已完成停写：旧SSE覆盖后续pending与HTTP终态不paint两缺陷均修，17独立JS及相邻53通过。root实际Chrome最终8场景/54静态响应通过，evidence/t290-pet-pocket-move-browser-root05；02–04失败均保留。
- T295已完成并root复验13原窗口/17图/207组2870对象/48个ob138完整启用记录。固定ob138仅缺disabled尾12B，可做显式兼容投影；ob362/越界/缺动作保留拒绝。
- T296实际01已完成并释放连接：工具5cc6d9f/loaded f002a6a，offline16→online17→offline18/close17；三POST恰login/select/logout，零83/任何消费。285源/116 tracked/64gateway/54响应SHA复核、全部六宠120B/其余资产严格匹配T292 after，仅epoch/entity_id/pet generation归一。report SHA72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e，evidence/t296-pet-pocket-reentry-live-01。没有新私有owner/barrier snapshot；仅保留直接公开context。后续T300选定SQL观察匹配；事务/崩溃持久性仍未证明。禁止为同一正常路径无故重复重登。
- T297已交付17f42be并主审cherry为b7a2946；隔离worktree干净停写保留。显式ob138-enabled-tail-v1、默认strict不变；root71unit+5assets通过，四原图8关键文件不变，48帧与原解码像素相符，072仅var离线构建；后续T303有限正常浏览器已过，未注册地图/实服。evidence/t297-root-verification/report.json SHA c6fa23d83ee438eb4f1c075ae88fedbdebc2f0072befedb6716b8b57ce9d3603。
- T298已独立审查完成停写：37归档核对和三图目视通过；root已读结论，未越界宣称保存。
- T299纯SQL字段核对模型已root审271行/14tests通过并提交e9560c0；复用固定五表查询/metadata验证，全部selected列守恒，仅原slot0内部serial的hench_order→19及hero旧坐标→当前107108。T300实际新SQL已交模型匹配，结果只允许partial_field_observation。
- T300已交付停写，root读完整driver/新raw world-null wrapper及实际复用console链；root自身16+T29914+T3018共38定向mocks通过（7.597秒），真实归档门禁在离线校验内通过。只固定九SELECT、不动DB；源码/历史Git blobs/当前offline18/close17/30分钟freshness先于凭据；实际T300-01在7743a40执行成功，九SELECT/20离线采样，无游戏动作/重试，console正常退出；root302文件/133 Git blobs复验通过。报告SHA8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302，evidence/t300-pet-pocket-save-01.json。操作权已释放，无需重跑查询。
- T301已独审完成停写，8额外边界及22组合通过；模型运行逻辑无缺陷，root仅修正文档中ValueError/mismatch分类。最终模型SHAd5b91e0e…76cb2。
- T302独立证据审查已主验收：10项/11.821秒，133历史Git blobs+169生成资源；before诊断年龄170微秒独立采样差保留，无阻断。测试依赖缓存/完整Git，移至tests/assets显式专项，不污染默认unit。
- T303 root01已独立通过：235像素/51正常场景，398不同ob138实际对象，15遮挡witness，54响应/58文件/9源稳定；四图目视。归档evidence/t303-ob138-browser-root01/report.json SHA f2608bd1d7f7a237635f5c8c6c58e677d894aa6c780b47773f714f3fd01a05c3。072仅frame0..46（47未引用），未验证全部522对象、Windows/实服/未解释tail，正式MAPS不变。
- T304独占新交换driver/mocks/var/t304，准备19↔3普通宠物内部交换，仅正常closed启动，不执行真实模式；root已读全driver及清理链，自身22 mocks/0.378秒通过；T305独立9项/0.080秒主审通过；本批默认2456Python/48.550秒+全部配置JS通过，无资源跳过（var/t302-305-integrated-default-01.log），不包含随后才落盘的T306专项。后续实际T304-01已通过，详见本节归档。T306独占新缺动作研究工具/fixture/test/任务/var，研究7组70对象的native初始与动画生命周期，不先宽泛skip。共同生产基线7743a40，仅新增文件；root以外均无实服/SQL/进程/共享缓存权。
- T304-01已主验收：唯一19↔3交换/取消零POST、两67和双方118B及其余资产全等，正常offline20/close19，292源/123 blobs/64gateway/54body/三图已核；evidence/t304-pet-pocket-swap-live-01/report.json SHA6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1。
- 接续：T304正常交换已核，准备其被动重登及选定SQL；拒绝/中断恢复仍待。T306补五图前驱INA正count证据后，另行主审再实现动作clamp，禁止宽泛skip缺动作。不得再次执行旧0→19工具或恢复原槽凑重复样本。全地图资源/技能/经济/任务/多人等矩阵范围继续保留。

## 授权与保护
本地开发/离线验证及普通移动、切图、战斗、拾取、关闭自有连接已授权。禁止删重置角色/存档、消费重要或不明价值旧资产、DB写入/改规则概率/GM、共享服务中断、无关玩家交互、付费和对外发布。凭据只在既有helper内存使用，不进stdout/argv/报告/截图；禁止重读T102旧system.dat。子任务交付只待主验收，工具/进程代码与历史证据分别记录。

## 下一批具体分工
- T308新passive swap reentry driver已root全审/30 mocks通过，root准备独占一次仅三POST，固定T304 after120B与资产，当前预计offline20/close19→21→offline22/close21；只准备离线，不持实服权。独占新browser driver/unit/task及var/t308。
- T309纯交换后SQL模型已root读136行/20tests通过，T311独审已完成并root复验；固定T300和T304报告，只容许内部serial7716366045677772801槽19→3与7716366045677772804槽3→19；其余selected字段全等，current必须新epoch且等T304 after（仅三个会话字段归一）。仅新model/unit/task，禁止执行器/实服。
- T306已主验收：68引用必须按原loader clamp绘制；仅056 ob016对象533/534为固定静态bounds无像素。38源/25窗口/3263前驱28正count排除高字污染，17tests通过；证据evidence/t306-root-original.json。T307已启动：隔离worktree /Users/jun/.codex/worktrees/t307-map-initial-reference/lrmm-web，branch codex/t307-map-initial-reference，共同基线00e894e、已附本chat；实现显式投影，raw诊断保留，默认strict/正式MAPS不变；不得通用skip。

## 当前失败与接续约束（优先于上方预期步骤）
- T308-01失败且未入图：唯一login，首manager auth0/LoginRejected；自动retry进入22/23/24选角，后两次因等待90秒超时。原report SHA2fcbacb9…8776已归档，不算重登通过。
- T312 root唯一cancel(epoch24/selection7)实际成功offline25/close24/零Zone，原工具因retry3未归零报failed，原报告SHA8faf63db…fd7保留；独立零POST关闭观察SHA1d5e0113…685确认真实离线及原reward operation不变。禁止重跑取消或旧交换。
- 最新游戏资产仍T304after（3=208、19=341），本次没有选择角色/入图/消费；最新SQL仍交换前T300。PID83716/session46143继续运行但离线。
- T310只读SQL driver非依赖部分18mocks已交付，未有成功T308 pin，默认拒绝。T311独立纯SQL模型8+原20通过，待root收尾审查。
- T307 worktree交付ef75df6干净停写，已主审并集成为33efd2a；root94unit/5assets（50.139秒）及Node真实70对象420调用通过。37原资源稳定、68原像素一致、2固定no-write，原四图8产物不变；evidence/t307-root-verification。T315正常Chrome专项已主审，root独立53场景/70目标通过，未原Windows/实服验收。
- 接续重登需明确处理fresh自有进程或有证据的retry基线；不能给旧报告改epoch/抹retry/造Zone1。先归档关闭桥接，再准备新入口；无需重复已完成19↔3或0→19。

## 当前验收更新（T307/T311）
- T307主库独立assets与Node报告SHA分别7764858f…aebb7、c81f96e9…ad046；与worktree结果字节一致，但本次是主库实际复跑。五图只在var/t307/preview构建，不新增正式MAPS、不覆盖web缓存。
- 最新默认日志var/t307-312-integrated-default-01.log：2555 Python/62.544秒OK，全部配置JS输出至末项，无资源跳过。T307真实world专项单独运行，不冒称已加入默认脚本。
- T311独立8项root复跑0.727秒，原T30920项root复跑8.338秒；仅合成SQL/公开会话比较，不是交换后数据库观察。T310尚无成功重登pin，保持拒绝执行。
- T314在隔离worktree实现明确fresh-after-retry-close入口和窄范围失败清理；T315独占新离线Chrome harness与自己的任务记录。root未重启网关或再次登录。
