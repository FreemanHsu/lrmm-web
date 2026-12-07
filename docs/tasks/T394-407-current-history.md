# T394–407 承接历史快照

以下为2026-12-07 T407结束后保存的此前CURRENT内容；其中运行/进行中陈述仅是历史，当前事实以../CURRENT.md为准。

# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，不报整体百分比。[功能矩阵](FEATURES.md)、[公共接口/授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。前阶段详情已归档[tasks/T375-393-current-history.md](tasks/T375-393-current-history.md)，更早T369-374等沿该索引；不要将历史运行状态当当前事实。

## 仓库、运行与单一操作权

- 主库/唯一集成位置 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，main保留143063a，无remote/适用AGENTS。当前HEAD/未提交改动以Git为准；最近add92a8归档真实装备穿脱，e593c10修验收完整槽范围，b2a6999驱动，007d1e4运行/清理，2f19f85生产接线。
- 自有网关**PID85268/父85261/session55913**，cwd主库，仅回环http://127.0.0.1:18800；**实际loaded ec29cd8d1c8261a08d0a11f441401d4375c3c0fa，76 Python文件逐字核**。证明[evidence/t396-loaded-runtime.json](evidence/t396-loaded-runtime.json)。后续工具/文档提交不改变loaded事实。
- 最近运行状态T398：**offline56/retry0/world=null/connected=false/ready=false，last_close55 complete（login/manager/zone），zone_connections0**。新PID85268实际完成一次正常入图及单瓶使用；下次操作先fresh核对。
- root唯一游戏/SQL/console/进程/cache操作权；当前无在线角色。**root保留唯一实服调度权，无活跃游戏操作**；T394/T395/T398均已结束，不能并行同账号。子agent全部仅离线。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`；配置与缓存可用，无Windows运行依赖；不公开服务、不重复迁移。

## 当前角色与资产

### arlen1707（T392最新实读）

最新T398在2026-12-07 10:45:28–31UTC、epoch55，slot0/type0/level200、111/(176,116)、GP4172224835、HP**39543/max39543**、free_points0、8宠（3出战+5口袋）。受伤fresh37741→39543，唯一普通3704从986→985，正常退出offline56/close55。

- 背包20槽、装备11槽；**9004×1在装备槽6，option8/10、synergy194/24、duration0；背包19空**。实际单次6→19再独立单次19→6，最终整份inventory与此次入图前像完全相同、GP不变。完整记录见T392报告`after_public`，不是旧T175猜测。
- 背包保有6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用、3704槽18×985（T398新增唯一消耗1瓶）；装备槽11合法9485有时效，完整装备协议0–14，不得按普通操作1–10裁剪。
- 卸装时HP/maxHP39543/39543→37609/37609，穿回37609/39543，服务器没有自动治疗；不要在客户端补满HP。出战3宠合法BC同步，原始source/generation/位置/归属不变，精确新数值见报告，不沿用旧HP。
- 01→02两次入图仅6个背包时效值各减少93（slot0/3/4/7/8/12），对应约93秒；这是自然计时观察，尚不代表完整duration机制已验。重登工具要记录字段差异，不盲目全字节相等或任意忽略。

### 专用1707120701（本批未操作）

最后T384 epoch47，uid1/slot1/type0、hero serial7716319698333339649，057/(107,108)、level1/HP16/16/GP275，无出战宠/装备。11背包：0=8326×1(duration10800)，1=8593×99，2=8115×9，3空（T379唯一售5904），4..6=5905..5907，7/8=5908，9/10=5909，11=5910各1。

六口袋：0=208lv16variant0 HP121/121 MP35/35；2/3=208lv16variant1 HP126/136；4=327lv38variant1 HP717；5=278lv35variant1 HP514；19=341lv38variant1 HP689，装备槽数均0。T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f不重领；旧806购买已执行不重做；T354卷轴已消费10→9不为补证重用。

## 已集成与验收

- **普通装备生产接线2f19f85**：T386资产纯模型、T387当前配置三profile5910/6162/9004、T388正常bag入口、T389实际写锁/归属/结果与恢复会话、T390主接线。等级/type/占用/满包限制、完整附加、取消零POST、服务器首空、单次确认、旧结果隔离、unknown只同步不重发。只表示普通候选子范围，不代表所有装备、特殊槽/时效/全宠物效果完整支持。
- **T392-02真实正常+刷新主验**：工具e593c10/loaded2f19f85，唯一login/select/unequip/equip/logout；两收据confirmed，reload同两收据零动作。root核115源/62实际HTTP静态/6截图和12原包顺序：85→BC03→宠BC0/1/2→8B，再85→BC03→8A→宠BC0/1/2。完整物品、角色BC与当前快照相同。[报告](evidence/t392-equipment-live-02/report.json) SHA e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c；[主验说明](evidence/t392-equipment-live-02/README.md)。SQL/重登、未决网络故障及其它装备机制尚待，**不要重复穿脱只为补图**。
- **T392-01仍failed**：工具b2a6999误把完整装备上限设10，合法slot11导致预验失败；零88/89，仅login/select/cleanup logout，offline50/close49。root修14+专属回归12通过。[原报告](evidence/t392-equipment-live-01/report.json) SHA e504f4fed290ad78c5fae2a8f5cea15671f5e34ebe10b6ebfc9c1092394a161b，提前关闭的静态TargetClosedError保留，不改称通过。
- **当前生产默认回归**：3178 Python/101.815秒、全部默认Node/地图/轨迹通过，无资源跳过；var/t390-default-regression.log。在T392新增unit之前运行；T392独立12项另通过。T391真实Chrome159离线合成7组/390px无溢出/零console错误，root核61源/5图并归档[evidence/t391-equipment-browser-04](evidence/t391-equipment-browser-04/README.md)。T393独审无新增阻断，额外2项单次observer/真实新66旧timer隔离通过。不能把合成浏览器当实服。
- **出售已有独立实证**：T379唯一5904→275GP、刷新，T383固定九SELECT所选字段相符，T384正常重登功能资产及720B宠物原包一致。证据与限制见前阶段历史，真实拒绝/未决断网及其它售价机制仍缺。
- **宠物已有独立实证**：T354卷轴消费、T359正常召唤/首空收回/105秒静默与心跳、T370所选SQL通过。T369原重登仍failed，仅wire96差异有T373原版依据，不能改原报告passed。不重做旧操作凑证据。

## 当前任务与文件归属

- **T394 root已完成真实只读保存核对**：工具baff88f/loaded2f19f85，8固定SELECT、18次offline52/close51核验、console退出。31物品全部槽/数量/附加/归属与角色GP/HP/MP/位置等所选字段匹配，9004 duration0匹配；其它duration原值留证不解释，不证明宠物SQL/derived maxHP/崩溃耐久。[原报告](evidence/t394-equipment-save-02.json)，SHA e9f9c0b9b5649900c5a3050fef2e9bbebf8bf68c1b6e903cd70c99dc33e08d88；01预检失败零SQL保留。root核313开始/结束源码SHA。
- **T395-01自动报告仍failed**：仅login/select/logout，入图后HP+66导致严格相等检查停止，正常offline54。root核119源码、已有capture中66 HP37609→BD030a2b93 HP37675，因而**有限装备正常重登相符**：9004完整附加/槽6、19空、GP与非计时物品字段/八宠原始record均一致；不把HP变化归因于未研究的特定算法。9项时效减少保留未解释；正常bag/reload未到达，不声称新增这两步验收，复用T392成功证据。[原失败与独立主审](evidence/t395-equipment-reentry-01/README.md)。不为截图重复装备或重登。
- **T396已停写，root实施入图free_points**：原服66 record97:u16LE与BC03同XHERO+0xb6，原Windows同client+0x312。root重验4源SHA/9机器窗；entry.py已加真实读取，非零/端序/邻字段回归8通过。T395实际66离线回放为0；默认3231Python/102.246s、全部默认Node/地图/轨迹通过，无资源跳过，日志var/t396-default-regression.log；已loaded新PID85268，T398已实际入图free_points0与原66字段一致。
- **T397 已交付停写**：仅docs/tasks/T397-injured-potion.md，复用旧HP药水真实成功/断线/SQL证据，准备自然受伤时单瓶3704净回血缺口；不访问实服/凭据，不改生产。root独占生产/总状态/验收与真实操作。
- **T398 root真实验收通过**：单瓶3704受伤净回血37741→39543，986→985，唯一84/BD→85双确认、正常bag显示与下线；119源/62静态/两图核验，原包补证。报告[evidence/t398-injured-potion-01](evidence/t398-injured-potion-01/README.md) SHA 71c962e515de5907afb468d96ae64d1035b37c3635d5e655a8772460aec0310e。仅新增此样本，未重复旧T013恢复，新数量下次必要重登顺带核。
- **T399 已交付停写，root核6源SHA/19窗/BB及事件分派**：独占新增docs/tasks/T399-growth-allocation.md，必要时新tools/research_growth_allocation.py；BB03/index1..4单点规则与BC stats[1..4]已确认，公共契约已写CONTRACTS；T398已结束，接下来分派T400–402纯模型/正常角色UI/会话实现，root负责公共接线和验收。
- **T400已主审集成b00ad6b（原3e5e947）**：14纯模型测试通过；t400工作树/分支保留至本实现里程碑完成，执行者已停。
- **T401已主审集成97c9264（原ab02f9c）**：19UI组通过；工作树/分支t401，base3256d99，执行者已停。root追加level0门禁与生产共享门禁。
- **T402已主审集成cce27c6（原a4da3c6，T400依赖cc337c0）**：工作树/分支t402，执行者已停；root已切换原Standalone MRO、去掉旧测试显式observer，47成长/4通知Python通过。
- **T403 root集成中**：主库公共HTML/Standalone/dispatcher/gates/play-shell及接线测试由root独占。正常role面板/Y、3秒单次BB/BC观察、history/旧上下文恢复接线完成，12个相关UI文件回归通过；默认回归3294Python/101.754s及全部默认Node/地图/轨迹通过，无资源跳过（var/t403-default-regression.log），实际Chrome正常页面待。T404 root核4源/15窗/3分派，B6/B8角色成长通知及pending冲突已实现，不误将自然升级当加点确认；真实升级/分配成功均待。
- 三任务树位于/Users/jun/.codex/worktrees/t400、t401、t402下lrmm-web；当前均已停写、成果已集成，但保留至本里程碑回归/页面验收结束，先归档再清理。主库成长集成已提交ce4f4db；T406切图历史修复与T407只读实服驱动待提交，运行仍PID85268 loaded ec29cd8（76Python），offline56/close55；无活跃实服操作。
- 下一步完整角色页面离线Chrome、真实零点门禁与正常入图核本瓶985保存；真实有点前件不得造假。复用既有地图/移动/恢复证据，不把阶段报告当审批。

## 授权与里程碑清理

用户明确允许测试服**任意虚拟资产使用无需逐次审批**；仍不得现实付费、删除/重置角色存档、DB/规则/概率/GM写入、共享中断、无关玩家交互或对外公开。凭据仅既有helper内存/输入流，不进stdout/argv/报告/截图。不修改旧研究目录。

T358清31套、T374清1套、T380清T375/T376两套；**本T390实现里程碑又清T386/T388/T389三套**。所有执行者已停、原提交与cherry-pick完整patch/文件等价、tree无tracked/untracked/ignored改动且无var产物；先保存并verify var/milestone-archives/t390/accepted-equipment-task-branches.bundle，再非force remove和expected-SHA条件删对应任务ref、解除附件。[清理证据](evidence/t390-equipment-worktree-cleanup.json)。保留main/current；T400–402三套新树待本实现里程碑验收后整理。后续每里程碑继续同样清理，不等完整项目结束。

T405实际Chrome离线9组合成正常角色页面已通过，root待核源码/报告/截图；T406独审发现并复核修复切图未决收据丢失，保留最新unconfirmed不退回旧confirmed，53成长及驱动测试通过。T407准备正常角色零点/本瓶985保存核对，仅login/select/logout，不发BB或资产操作。

T405已主验集成0d400e9（原89913b8）：root核62源/61HTTP响应/5图；9组合成Chrome通过，归档evidence/t405-growth-browser-01。T406已提交9fae5b9并独审通过，完整默认复跑正在var/t406-default-regression.log；t405子树已停且var证据已归档，待本里程碑统一清理。

T403里程碑清理已执行：t400/t401/t402/t405四树及本地任务分支移除，逐个原提交/cherry完整patch相等，T405六份var材料先已归档，bundle已verify（var/milestone-archives/t403）；保留main/current，无活跃工作树。T406后完整默认回归3300Python/102.072秒及全部Node/地图/轨迹通过，无跳过，evidence/t406-regression.json。实服仍待加载本修复，不改旧loaded记录。
