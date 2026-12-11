> 历史交接原文，已由2026-12-11阶段暂停交接覆盖。以下旧HEAD、PID、待办、授权与暂停/恢复措辞均不能作为当前操作依据。

# 新主聊天交接入口 · 2026-12-09

用户最新明确要求：本聊天先收束、整理交接并停止，由新的主聊天继续。**完整复现目标未完成；本聊天目标暂停，不能把交接视作完成。** 接管者先读当前事实，不继承旧聊天的完整上下文或旧工具session。交接未执行新的游戏操作、功能集成或无关验证。

## 必读顺序与统一入口

1. 本文件 → README.md → ARCHITECTURE.md（既有启动/架构，不重新迁移）。
2. [CURRENT](CURRENT.md)：单一最新快照、代码/运行/操作权、最后角色证据、两队列及工作树。
3. [CONTRACTS当前有效索引](CONTRACTS.md#current-contract-index)；[FEATURES](FEATURES.md)首部双队列及当前涉及的系统行。历史“待实施”标题不是当前状态。
4. 主库T937、T942任务及下列有限证据；T943/T944交付详情须去各保留worktree读取，同名主库task只是派工范围。
5. PROGRESS为历史成果入口，MIGRATION、repository-validation.json、VALIDATION为迁移/验收背景；按具体问题读evidence/research，不一次装入全部历史、抓包或反汇编。
6. 重新核查实际适用AGENTS.md；交接主库未找到适用新增AGENTS。若有新约定以实际为准。旧CURRENT原文移至[tasks/T937-942-current-history.md](tasks/T937-942-current-history.md)，仅历史，不用于操作。

## 持续目标、授权及推进方式

目标仍是完整复现本项目1707原客户端在现有测试服实际支持的全部功能，交付长期可用网页新客户端；需真实服务器结果、必要拒绝/取消/异常/恢复/保存，以及关键原版表现。当前仅部分系统/机制可用，不给整体百分比，不缩减矩阵，不用模拟或解析器冒充实测。

用户授权主agent统筹、集成、公共接口和最终验收，短期隔离sub-agent做明确有限任务；账号/角色同一时刻仅一个执行者。每次分派写基线、必读、事实/问题、文件归属、接口、禁止事项、检查/完成标准和交付位置。子任务提交仅待验收。所有实服/SQL/网关/共享缓存操作由主agent排他调度，未分配的agent不可操作。

**用户已明确授权后续所有测试服虚拟资产使用无需逐次审批，包括现有稀有/重要/价值不明虚拟资产。** 仍要核前后数量/归属/槽位、避免未决盲重发、保留真实随机结果。此授权不允许现实付费、删除/重置角色存档、改数据库/规则/概率/GM制造结果、中断共享服务、联系或影响无关玩家、对外发布/公共暴露。原始目录只读研究，不维护第二份实现；秘密不入提交/报告/截图。

用户最新推进优先级：按完整玩家操作流程增加覆盖；多人基础、技能/物品机制与地图/正式交互并行。分开维护“新增覆盖”和“验收欠项”，不要让少数可用功能反复核验占据唯一主线。已有可靠证据复用，只有具体未知点阻碍闭环才继续深挖；脚本假设错误与产品缺陷分开，复用登录/快照/原包/退出/恢复工具。经济/随机/断线的必要核对不降级。阶段不是审批节点；但本次明确暂停，须由新主聊天接管后继续。

## 代码与可玩入口

主库`/Users/jun/Repos/lrmm-web`，集成分支`codex/1707-complete-client`。交接前代码/记录基线`710f27e7`，本次交接提交只改docs；最终HEAD用git读取。main`143063a`保留，无remote、无推送。不要重置到初始基线。

正常入口：<http://127.0.0.1:18800/>。自有gateway69422/SSH69421交接时仍运行；实际offline554/world空/zone_connections0，四份T937租约released。加载a395a457、产品dbad0732，175份gateway字节及根目录assets-manifest与加载记录一致。只监听loopback；详[脱敏实核](evidence/handoff-20261209-runtime.json)。新聊天重新核实际状态和使用者，再决定复用/协调重启，不争端口、不杀未知进程。

config.local.json、.venv和生成缓存均在本机，凭据不输出；assets-manifest.json在仓库根目录，不在web内。235生成文件/12地图含014，T942已核。新worktree没有这些不算代码回归；构建只能独占输出目录。旧资料根`/Users/jun/Documents/lrmm`仍只读。

## 已取得事实与不可重复操作

- T937 actual01已经用一次8593，arlen槽1 **96→95**，实际回到057；不因driver失败再次回城。
- actual02已经唯一高级NPC256选择之镜学习9：**70000GP，4169224835→4169154835**；后普通分配**5SP，90→85，9lv1/allocated5**。独立零经济重登/完成后恢复及50行所选只读存档核同。**不可重新学习、重新分配或把这些当待办。**
- actual03/04均零98、零经济意图；04实际进入003，正常offline554。下一9验证只允许fresh已学1级的prepared-cast路径，现driver尚无8格外当前怪物有界接近。历史最近怪9格不是新目标；无真实9施放证据。
- 旧806购买、8115复活、既有合成和新宠召唤/收回都已发生；先读对应任务与fresh资产，不根据旧授权问题重放。T928换宠1318收回/543出战与一次宠19成功已有限验收，无需重做以重建前提。
- T942已接014正常页及原缓存/导航/碰撞，离线和配置已核，未实服；006→023同样未实服，不能借003↔006历史证据。
- 角色和重要资产最后证据详CURRENT。arlen最新553003/[24,180]/offline554、GP4169154835/SP85/8593×95；slot2最新529003/[76,35]/offline530。这些只是历史，任何新操作必须fresh核验。

## 待验交付与第一批有限下一步

两个agent均已停止，工作树均干净，未root审查/集成；为停止交接没有补做集成。

|交付|位置与提交|接管后有限工作|
|---|---|---|
|T943 两普通NPC原图|`/Users/jun/.codex/worktrees/t943/lrmm-web`，codex/t943-choice-mirror-assets，083d324d，base dbad0732|审两映射256→np057、260→np048及旧34输出保持证据，顺序集成/正常页面缓存接线和适当显示检查；不扩大260服务。agent20项是子交付结果，不是root验收。|
|T944 014路线模式|`/Users/jun/.codex/worktrees/t944/lrmm-web`，codex/t944-map014-live-mode，4725126f，base a395a457|审既有test_map113_live.py的--map014模式/9项窄测，再单权slot2实际003→006→023→014内侧移动/刷新/恢复→023；限制140段/1800秒、无活动宠、完整资产守卫，不新写登录框架。|

T943独有`var/t943-assets`79文件（baseline/output/验证脚本/日志/delivery-manifest），全部保留原树；manifest列其它78文件。不能只保存Git提交就删树。T944无独有var/进程。主库同名task仅派工文本，交付状态请读树内task。

之后角色9复用当前monster approach能力与prepared模式做首次真实施放/必要恢复；不要重新做学习经济闭环。第二自有账号已有询问仍待回复，现项目/工具未取得可用第二账号；只阻塞真实多人，可用即优先双会话可见/移动/离开和自有定向聊天。角色23是PK关系，不能向怪物试发；不要用同账号两次登录冒充多人。

## 已知问题与证据复用

- 活动宠HP/MP跨entry/恢复/重登回退仍未解；本次2035/2034 MP731→712为同类观察，自然回复不是修复。不得声称全部宠保存已验。
- 9施放/伤害/45结束/拒绝/真实0或14/未决切点与原视听；19随机/伤害/原特效、20成功、15结束、21死亡/伤害/各等级随机、12/13多目标等仍在FEATURES。
- 014另一门/025、全地图动画/实体、原版音画/Windows对照、合成强化更多配方和失败、任务经济多人系统、长时/多浏览器/多标签仍未完成。
- 实际驱动失败与修复分别保留：actual01 completed transition历史误判；actual02 ownerRevision是投影变化不能当宠身份；actual03有限碰撞预算4→16；actual04等待期间已换图却验旧终点，已补fresh handoff识别。后两次没有施放，不因脚本failed否认已发生的权威移动。

复用证据入口：

- [T937 actual02根审](evidence/t937-weaken-actual02/root-review.json)：学习/分配、relogin01、t937-learning-save-01.json、原失败报告。
- [actual01](evidence/t937-weaken-actual01/root-review.json)、[actual03](evidence/t937-weaken-actual03/root-review.json)、[actual04](evidence/t937-weaken-actual04/root-review.json)：03/04大报告为lossless report.json.gz，原包未丢。
- [T942根验](evidence/t942-root/root-review.json)：原地图、缓存、配置、正常Chrome；非实服。
- [默认回归](evidence/t937-cast-offline/default-regression.json)：ad22cbf9的7072 Python、3明确skip及后续JS/地图/543画布。其后改动只做相应专项，不能说该全默认覆盖最终HEAD。原失败日志保留。
- T937相关离线199后台/89UI/Chrome106，T94262源/注册+18会话/JS+Chrome4，均只支撑明确范围，不当作总体完成度。

## 可复现命令与操作安排

先只读核当前库与运行：

```sh
cd /Users/jun/Repos/lrmm-web
git status --short
git branch --show-current
git log -5 --oneline
git worktree list --porcelain
lsof -nP -iTCP:18800 -sTCP:LISTEN
```

正常默认无联网检查（接管后按README/依赖选用；交接没有为文档修改重跑）：

```sh
sh scripts/test.sh
```

仅确认旧网关已正常停止、端口释放且需要启动时：

```sh
LRMM_PYTHON=.venv/bin/python sh scripts/start.sh
```

T944先审查集成，再在有缓存的主树读取该task命令；先`--map014 --digest`冻结源，再以实际已核gateway PID/source digest单权`--execute`，不能从本文件复制旧PID直接运行。正常拥有者工具为tests/browser/live_owned_session.py；零业务核对可复用observe_owned_session.py；经济结果不明只核对，不自动重发。固定只读保存工具为tools/check_owned_learning_save.py。具体参数以各工具/help/task为准，禁止绕过其前像、保护资产和代际守卫。

## 清理与停止状态

每个里程碑由root核已停用、已验收集成、精确补丁或实际集成记录、无未保存成果，先归档必要var和verified bundle再清理；保留main/集成/用户分支/活跃或待验成果。本批T938/T939、T940/T941、T942均已按规则清理，证据分别为t938/t941/t942-milestone-cleanup.json；T94215独有产物已归档。当前仅保留两个未集成任务树T943/T944，无额外旧树待清。

本聊天完成文档提交后将目标设为paused并停止；新主聊天接管不表示目标已完成。没有新的实服操作和待处理经济结果。**已停止推进，等待新主聊天接管。**

交接保全核对：T943清单78文件的大小与SHA全部相符（含清单共79文件），两树HEAD/干净状态已实核；仅保全，不代表产品验收。见[交付保全记录](evidence/handoff-20261209-deliveries.json)。
