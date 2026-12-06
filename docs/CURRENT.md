# 当前持续任务
完整复现1707原客户端在现有测试服上的功能，交付可长期使用的猎人MM网页新客户端。整体未完成，不报百分比。PROGRESS/FEATURES/CONTRACTS为统一入口；历史证据保留原哈希，不用离线检查替代实服。

## 当前代码与验收
- 仓库 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`，无remote/适用AGENTS；旧Documents/lrmm仅研究。配置/生成缓存可用且不入Git。
- HEAD0c108ca：固定split32/merged31只读保存工具。1566c5d：T118中断探针准备、T119纯宠物视图。dc614a8：T113真实拆合证据/T116转换字段研究。5577962为T113脚本，e77a08d为T099单件购买证据及文案修正，fd1e304为当前加载backend。
- 最新默认635Python+全部JS通过，地图无跳过；证据t118-t120-offline.json。T109旧写出/69屏障/技能zone归属、T112取消恢复/终态优先已独立复核，当前backend真实登录及正常购买/拆合回归通过。
- T099真实唯一9D/806×1/100GP、重登和T098after SQL通过；T115独立复核通过。T113真实两83拆1/合1、每次双85、取消/同ID/旧epoch/刷新、三正常会话重登及新SQL通过；T117独立17快照/事件/全部身份复核通过。正常子范围已验，未宣称partial或完整经济。
- T116原始四源SHA/26锚/BC分派root复验PASS；equipment duration offsets104/110/116，synergy100。T119纯PetView保留真实67 origin，不造转换后raw_hash；17新unit及12历史67向量root通过，未接容器/dispatcher/UI。
- T118准备source85-only唯一拆分探针，8unit root通过；主审发现旧epoch/world误abort已修复。T120固定存档工具21纯测试root通过。两者尚未实际运行。网关重登清空inventory receipt的恢复反馈缺口保留；probe prior_session只是独立归档，不冒充UI。

## 活跃任务与文件归属
- root负责公共源/协议/状态/根接线/集成/证据/矩阵/提交与全部真实操作调度。
- T118/T119/T120已交付、根审并提交，文件归root；其他已完成agent不再编辑。
- T121短期agent仅tests/browser/test_inventory_transfer_merge_live.py、对应plan unit、任务单：独立显式单次合回脚本，必须已有T118真实partial及T120新splitSQL并由root审查后另行启动。严禁由T118自动调用或凭未知操作补偿。
- 全部agent无18800/游戏/SQL操作权，不读凭据/system.dat、不写公共生成缓存。共享目录按文件独占；root顺序集成。

## 运行与操作权
- root现持有arlen1707唯一游戏/只读SQL操作权：T118一次普通3704拆1源85后中断→T120 split核保存→独立T121合回→T120 merged核保存，任何失败停止经济操作并保留真实状态。操作前HTTP实查offline epoch15/PID2490/cwd正确；T122 gateway文件已冻结，其他agent禁联网。释放条件为最终offline、资产记录与SQL核对。自有HTTP2490、parent2479 scripts/start.sh（工具27736仅线索），127.0.0.1:18800；backend加载fd1e304，所有已加载gateway源仍匹配（后来新增未接线PetView）；静态网页从当前文件读取。最近最终正常offline epoch15、readyfalse/connectedfalse。操作前重新核PID/cwd/state；不能用历史值直接操作。
- 角色最后arlen1707，111/(176,116)，金币4172224835，8宠（原6+自然419口袋1:3/1:4），31物品=20袋+11装备。普通3704slot18×986，79空；806slot17×1/serial7716259040861298689未使用或出售；6162slot5×1、107slot6×3、170slot10×1，重要原宠装备未动。
- 最后T113新SQL所有31item serial/稳定字段、8pet serial/位置与购买后T098一致，只有自然duration允许变化；console退出。证据 `t113-inventory-transfer-live/report.json` 与 `t113-inventory-transfer-save.json`。普通3704 serial0允许复制，不套806唯一serial规则。

## 授权与保留事项
- 用户明确允许一次普通806/100游戏GP购买，已执行完毕。先前自动审批在启动前拒绝，收到本次具体答复后才执行，无现实付款。不得据此再买第二件。
- T101第二件购买partial仅离线探针，第二笔无具体许可；准备/必要性明确后才提出最小授权。阻塞不停止其它开发。
- 普通3704拆合不消耗，按持续任务授权调度；未知结果只同步，不重发或自动合回。T118若成功会保留18×985/79×1的新split状态，先只读核保存；T121是之后独立新意图，不把旧unconfirmed倒填成功。
- T102误读旧system.dat曾让账号标识/密码出现在子任务工具输出，未写成果/报告；已向用户披露。禁止重读/复述，原版研究限已知EXE/ASM/SCT。

## 下一步
1. 主审T121单次合回工具及离线测试，然后记录root唯一操作权，执行T118单次source85-only拆分断线，核自动恢复/正常重登/旧intent未确认锁存与不重发。
2. 用T120 --state split取得新的只读SQL；审查实际partial+保存后，才独立启动T121一次合回，再正常重登/--state merged核最终存档。中间失败保持真实状态，不自动补偿。
3. T119基础上实施宠物生命周期容器、53预像/8F与8E迁移/BC属性及选择清理，再接管理UI。原8宠保护约束不是环境功能不可用证据。
4. 保留partial UI历史receipt信息、原版真实拒绝、其它物品/装备/宠物机制及多人验证等未完项，逐依赖推进。
全功能入口、全地图/特殊机制、成长/其它技能/装备经济/任务活动/多自有账号社交、Windows关键表现对照、长时/多浏览器仍未完成。整体goal active，子任务完成不等于完整客户端完成。
