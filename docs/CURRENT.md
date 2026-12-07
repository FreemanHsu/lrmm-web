# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，不报整体百分比。[功能矩阵](FEATURES.md)、[公共接口/授权](CONTRACTS.md)、[统一进展](PROGRESS.md)。前阶段详情已归档[tasks/T375-393-current-history.md](tasks/T375-393-current-history.md)，更早T369-374等沿该索引；不要将历史运行状态当当前事实。

## 仓库、运行与单一操作权

- 主库/唯一集成位置 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，main保留143063a，无remote/适用AGENTS。当前HEAD/未提交改动以Git为准；最近add92a8归档真实装备穿脱，e593c10修验收完整槽范围，b2a6999驱动，007d1e4运行/清理，2f19f85生产接线。
- 自有网关**PID80279/父80184/session41464**，cwd主库，仅回环http://127.0.0.1:18800；**实际loaded 2f19f8560649cf1941a542b849235f69803d6bbc，76 Python文件逐字核**。证明[evidence/t390-loaded-runtime.json](evidence/t390-loaded-runtime.json)。后续工具/文档提交不改变loaded事实。
- 最近真实状态T392-02：**offline52/retry0/world=null/connected=false/ready=false，last_close51 complete（login/manager/zone），zone_connections0**。下一操作仍须fresh GET。原72437/72427已退出，旧session19552 exit143；五端口无监听后新启动。首轮端口普通bind的TIME_WAIT阻止已解释，未停未知进程。
- root唯一游戏/SQL/console/进程/cache操作权；当前无在线角色。**root保留arlen1707槽0装备保存/重登验证操作权**，T394先只读SQL，之后T395正常重登，不能并行同账号。子agent全部仅离线。
- 正常启动 `LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`；配置与缓存可用，无Windows运行依赖；不公开服务、不重复迁移。

## 当前角色与资产

### arlen1707（T392最新实读）

2026-12-07 10:17:38–43UTC、epoch51，slot0/type0/level200、111/(176,116)、GP4172224835、HP**37609/max39543**、8宠（3出战+5口袋）。正常退出offline52。

- 背包20槽、装备11槽；**9004×1在装备槽6，option8/10、synergy194/24、duration0；背包19空**。实际单次6→19再独立单次19→6，最终整份inventory与此次入图前像完全相同、GP不变。完整记录见T392报告`after_public`，不是旧T175猜测。
- 背包保有6162槽5×1、107槽6×3、170槽10×1、806槽17×1未用、3704槽18×986未用；装备槽11合法9485有时效，完整装备协议0–14，不得按普通操作1–10裁剪。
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

- **T394已交付停写待root实测**（25专属离线测试通过）：base add92a8，仅新增tools/check_equipment_save.py、tests/unit/test_equipment_save_driver.py、docs/tasks/T394-equipment-save.md；为root准备固定只读arlen角色/物品保存核对。不能执行真实SQL/读凭据/接18800，不改已有文件。HP/时效未映射字段须明确限制，不扩大为全数据库完整性证明。
- **T395已交付停写待root实测**（14专属离线测试通过）：base add92a8，仅新增tools/check_equipment_reentry.py、tests/unit/test_equipment_reentry_driver.py、docs/tasks/T395-equipment-reentry.md；正常login/select/logout核当前9004槽6、19空、GP/附加及只读历史收据。无装备/其它资产POST，root在T394之后运行；自然时效/跨entry元数据差异明示，未知功能资产差异停止。
- **T396 / t396_entry_free_points 活跃，离线**：仅新增docs/tasks/T396-entry-free-points.md，核原66是否含BC03 free_points对应字段；不改生产。重登旧parser只在BC后有此字段，T395将仅prior严格0→缺键明确为known_projection_unavailable，不补假值、不称属性点保存已核，此缺口不从总目标排除。
- root主审T394/T395完整实现后组合51个equipment driver测试通过，日志var/t394-t395-driver-unit.log；输入T392原源未变，真实SQL与重登尚未运行。
- T386/T388/T389/T391/T392/T393均已停写；root持公共代码/矩阵/总状态/验收与真实操作权。没有其它活跃worktree。主库新子任务独占文件须保留，不混入无关提交。
- 下一步：主审T394/T395、root顺序实际只读保存及正常重登、归档结果；之后推进满足依赖的玩家功能和异常，不把阶段报告当审批节点。现有可靠地图/移动/恢复证据复用，仅具体阻碍闭环的未知点继续研究。

## 授权与里程碑清理

用户明确允许测试服**任意虚拟资产使用无需逐次审批**；仍不得现实付费、删除/重置角色存档、DB/规则/概率/GM写入、共享中断、无关玩家交互或对外公开。凭据仅既有helper内存/输入流，不进stdout/argv/报告/截图。不修改旧研究目录。

T358清31套、T374清1套、T380清T375/T376两套；**本T390实现里程碑又清T386/T388/T389三套**。所有执行者已停、原提交与cherry-pick完整patch/文件等价、tree无tracked/untracked/ignored改动且无var产物；先保存并verify var/milestone-archives/t390/accepted-equipment-task-branches.bundle，再非force remove和expected-SHA条件删对应任务ref、解除附件。[清理证据](evidence/t390-equipment-worktree-cleanup.json)。保留main/current；活跃T394/T395无独立分支，主库文件保留。后续每里程碑继续同样清理，不等完整项目结束。
