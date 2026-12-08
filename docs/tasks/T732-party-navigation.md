# T732 · 正常整队短段导航修复

root分派短期实现，输入T730真实111绕障与T729原出口宠物距离门禁。共同基线以worktree创建提交为准，独立codex/t732-party-navigation；不依赖root未提交火球改动。必读CONTRACTS移动/区域、T730、T729与web/navigation.js/world-player.js及相关JS测试。

交付一个共享纯短段整队规划器，普通正常command及travel复用；基于每actor当前参考/真实稀疏槽，验证角色channel0与活宠channel1的native完整可达，沿原路线远到近缩短候选，保持原native规则与服务端权威。对不可整队安全走完的直接长点选可仅执行安全下一段并明确反馈剩余路程，不增加隐式无限循环或自动收回/重登。若牵涉大幅改变原入口语义，先告知root。测试preview应复用产品计划器，root后续改实服driver；禁止子agent修改tests/browser/test_fireball_live.py。回包停止≠达到请求终点，不假造角色宠物位置。

仅可改web/navigation.js、web/world-player.js、必要tests/js有限测试和本任务记录；公共gateway/CONTRACTS/FEATURES/CURRENT/资源/配置禁止改。新增web文件须由root协调白名单。离线默认可无缓存，必要fixture只引用现有docs/evidence实际图数据，不新增完整巨大快照。测试固定第5段、稀疏槽/variant1、取消/换图丢弃、计划与实际command body一致，跑相关旧寻路与follow回归。无网络/API/SQL/Chrome/进程/共享cache权限，不spawn。交付本地提交/测试/未验证边界后停止，root审查集成并有限实服验收；不得自行清树。

## 实现交付 · 2026-12-08

基线4666bcf，独立树`/Users/jun/.codex/worktrees/t732/lrmm-web`。只修改上述两个web文件、本记录及新增`tests/js/test_party_navigation.js`。root已消息接受直接点击单段语义及预览接口。

- `WorldNavigation.planPartyMove(nav,player,pets,goal,options)`为纯计划器。actor带真实serverSlot/generation，pet另带已确认variant。沿主人原native路线从远到近选择候选；travel仅以A*路线给候选，最终主人路径及宠物路径仍分别完整核native channel0/1，队形取最终主人native路径前三前驱并以history补短路。稀疏槽按serverSlot−1取前驱，variant1保留传输占位但不参与72或可达门禁，不按HP猜参与者。
- 普通在线command调用同一个`worldPreview.planMove(cell,options={})`。直接长点选允许缩短到安全下一段，仅发一次正常move；正常状态明确写本段坐标及原点击目标，要求再次点击继续。零安全候选不发请求、不改位置。原离线Simulation.command保留旧行为供校准/复现，不把旧失败改成成功。
- `planMove`成功返回`status:'ok'`、`requested`、实际`target`、`shortened`、主人`path`、实际传输顺序`actors:[{slot,generation,target:[x,y]}]`及`targets`（含variant1占位）；正常command返回同一结构。失败返回非ok，无可发计划。`remaining`仅当前候选路线剩余格数；`routeStatus:'stalled'`时原点击目标后续路线仍未知。
- travel直接`command(goal,{route:'astar',maxSteps:8,maxNativeSteps:9})`，保留最多150段、每段15秒与点地图取消；无额外后台循环。`worldPreview.moveProgress()`返回`pending/moving/reached/stalled/invalidated/rejected`。`reached`仅指已收到本段所需回复且本地四actor参考在各自原计划目标、全部静止，不是新服务器精确到达证明，更不是出口成功；出口仍等待真实新epoch/完整快照。`WorldNavigation.partyMoveProgress(plan,actors)`为对应纯本地参考判定，不能替代连接/碰撞身份检查。
- 每段绑定epoch/stream/world/sim/nav、碰撞对象与本地碰撞revision、取消代、实际actor对象/槽/代/variant。取消、碰撞变化、新图或队伍变更废弃旧计划。新75/76明确`cell==target`却不同于原计划目标时标stalled；pending清空及最新target回写不能抹掉原意图。自动travel遇stalled/invalidated/rejected停止，不重发旧目标。
- `Navigation.walkable/findNative`新增可选channel；Simulation.plan/collisionChanged按主人0、宠物1传递。原native选邻、等分排序、严格降分、像素预算、history、server correction及权威回包流程不变。

## 离线验证

`node tests/js/test_party_navigation.js`通过：直接读取已归档actual01，旧第5段两宠仍准确停175,126且idle≠reached；新计划选择181,126、宠180,127/179,127/178,128，再普通下一段到184,124四actor都到各自计划目标。覆盖纯只读规划、8种稀疏子集、variant1/未知variant、mask1-only与mask2-only、宠物碰撞重规划、运动中从当前边终点规划、preview与实际command→LiveConnection body一致、零安全段零请求、取消/epoch/stream/world/碰撞/换代/移除及真实travel遇停步零续发。

完整执行通过：`test_owner_move_transport.js`、`test_owner_pet_presentation.js`、`test_pet_actor_slots.js`、`test_map_collision.js`、`test_live_connection.js`。两个web文件`node --check`与`git diff --check`通过。

无缓存回归直接以Node Function执行旧`test_native_behavior.js`从文件开始到`const d=JSON.parse`前段、旧`test_runtime_calibration.js`从`// Native permits`到`const report=`前段，另核65536格projection roundtrip；原像素/carry、16方向预算组合follow/history、tick batching、native斜角、延迟权威/速度和纠偏均通过。没有构建缺失world/runtime缓存，完整缓存图路径/历史采样比较与Chrome/真实绕障→出口未执行，交root集成后有限验收。

开发期专项首次异步断言过早，以及旧测试摘段VM跨realm严格比较、mask2断言未清前一mask1起点，均为测试harness错误；分别等待实际promise微任务、同realm执行及隔离前置后通过，未放宽产品断言或改写历史证据。

未改gateway、CONTRACTS、CURRENT、FEATURES、driver、任何资源/配置/缓存；未操作网络/API/SQL/Chrome/服务或运行中进程，未spawn。无独有var或生成产物。提交后停止，root顺序集成验收并按里程碑安全清理该树/任务分支。
