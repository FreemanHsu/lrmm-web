# 当前任务与运行状态

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。历史细节见tasks/T488-498-current-history.md、T507-510-current-history.md及T511-518-current-history.md。

## 运行、授权与操作权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者。全部测试服虚拟资产已授权，不逐项审批；仍不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。每里程碑清理已停用、验收、集成并归档的任务树/分支，核完整binary patch等价与所有独有成果，保留main/主集成/活跃/待验。

现在无网关或在线角色。最新T517恢复工具session9408退出0，角色完整close133（login/manager/zone）、offline134/retry1/zone_connections0，registry134ready。没有启动HTTP网关；此前自有PID84394已退出。wrapper四条自有forward已释放，五端口18800/34005/33286/33167/33168均空闲。T517 lease released。最新实际terminal为evidence/t517-gold-recovery-01/report.json，下一只读SQL离线输入var/t520-offline-before.json直接序列化此terminal。旧131/129/126均非当前前态。

最新SQL为T520 source6280224：一次freshconsole 11固定SELECT全部完整返回，normal console logout、命令session47459退出0。38源/current/Git与24次registry守卫根核，P9100/S4199999900/state5/空物品库/bag2普通8115×10/serial0所选字段匹配；无新游戏操作，无SQL未决。evidence/t520-gold-save-01及t520-root-verification；非全量/宠物SQL/崩溃原子性。

## 当前角色与资产

- 1707120702 slot2：最新T517 epoch133，057/[75,91]、lv6、HP22/22、MP15、GP9100/free24/SP1、技能1lv1/已分4；12背包，无装备/出战宠，六口袋宠，无任务。bag2普通8115×10，bag3普通5904×1；bag0=8326时效10800、bag1=8593×99、4..11原5905..5910保持。完整原值见T517 before_normal_close，非金币public与T514完全一致。最新共享仓库60/60、items/pets空、stored_gold4199999900。
- arlen1707 slot0最后入图120，111/[144,127]、GP4169224835；20bag/11equip/8pets（3active）、18skills/SP90/任务169，仅已证时效及自然HPMP变化，装备11=9485 duration31880（历史120值）。没有后来主角登录，不能把坐标/时效当新观测；共享仓库以slot2当前结果为准。
- 1707120701 slot1本批未操作，旧8115复活/806购买均已执行不重做。

## 当前里程碑与证据

仓库金币正常玩家入口、取回单证断线恢复及所选存档均已验收限定范围；正在进入宠物仓库完整玩家功能。T511模型ff1331d、T512界面1a8aa3e/8f12125/68a3c95、T513会话87e5fb7及root接线d51b63d均集成。T515两标签快照P2已修复并独立复验。

T514实际source/loaded c0a0529，真实Chrome epoch130完整66/六67/68。deposit1收到F80503、withdraw42亿收到F80504，余额不变；新withdraw100及deposit100各双BE/F80B确认，最终P9000/S4200000000。取消/非法输入零请求、硬reload同连接、完整资产前后相等，normalclose130/offline131。254源/192Git/100loaded/76HTTP及三图root核验，T516独立接受。evidence/t514-gold-01、t514-root-verification、t516-gold-browser-actual-review。四UUID均已执行，不得重发。T517取回单证恢复和T520所选SQL现已补齐，仍无崩溃原子性；原拒绝9尚无实服样本。

既有T499真实数量存取/移动/刷新、T503存入单证恢复、T508取回合堆单证恢复、T507实际11SELECT及修复后离线核对均已验收限定范围，复用证据，不重复执行。T507保存对应bag8/store2，不冒充当前bag10/空库。其余早期事实见历史快照和FEATURES。

## 活跃任务和下一步

- root：唯一实服操作调度、集成和验收；T517已真实完成，金币恢复与所选保存已完成，本里程碑清理已完成，推进T522宠物模型；不会补偿存回或重发旧UUID。
- T517：fe5126c→bd05fd5已审集成，62相关专项通过；实际恢复已成功，见末尾。agent已停工，已验收并清理树/分支/附件。
- T518：纯所选存档model b9043c9→0193053已root审查集成，30专项通过。复用11固定SELECT/metadata/身份/计数/普通serial0规则，计划比较P9100/S4199999900/state5/空库/bag2×10；T520已有新实际所选SQL匹配，纯模型本身仍只负责比较。子agent已停止，树/分支/附件已在恢复保存子里程碑安全清理。
- T519：原宠物仓库契约已交付，root核四原源/12窗5671bytes；两个文档，agent停工/无树。T514宠物历史与T517原raw相同，当前以T517为准。
- T520：/Users/jun/.codex/worktrees/t520/lrmm-web，codex/t520-storage-gold-save-driver，basebd62370；仅三个新只读存档driver/unit/task。4750720→6280224已主审集成，52专项通过；实际一次freshconsole固定11SELECT已完成并匹配，root已验收，树/分支/附件已清理。
- T521：已独立接受T517有限恢复，130源、四原件、原始66/67/68/BE、完整资产和旧收据全部核验，两个极窄生产路径测试通过。两文档交付已停工，无树。
- T522：6b1ebb8→d996ad7已root审查集成；独立record120、5B请求、双证模型，16新专项；随root详情接线86相关Python通过。agent已停工，树保留到宠物功能里程碑验收。
- T523：/Users/jun/.codex/worktrees/t523/lrmm-web，codex/t523-storage-pet-session，baseaf17766；仅新storage_pet_session.py/unit/task。按CONTRACTS冻结会话/资产/旧请求及F8预期失效处理，离线实施。
- T524：/Users/jun/.codex/worktrees/t524/lrmm-web，codex/t524-storage-pet-ui，同base；仅storage-ui.js/新JS-test/task。正常管理员窗口宠物tab/详情/单只预览确认取消/多标签互斥，离线实施。
- T525 root：af17766已接独立pet_details与pet_detail只读会话/HTTP；86相关Python通过。保留standalone/live-connection/gate/生产路由接线和完整实际验证；当前尚无宠物经济入口实服，不开放cap直到完整接线。


## 验证与分支清理

最近默认source d51b63d：4267 Python及全部默认Node/图标/地图轨迹通过、exit0、无资源跳过（evidence/t513-default-regression.json）；后续JS-only68a3c95修复四JS专项及T515复现通过。T514工具12专项、T518模型30专项通过，不冒充上述默认批次或实服。

T511/T512/T513/T514正常金币子里程碑已验收停工并清理树/分支/附件，完整binary patch等价及无独有未存产物已核，verified bundle var/milestone-archives/t511-516/accepted-task-branches.bundle；evidence/t511-516-worktree-cleanup。T507/T508/T509及更早树已同法清理。当前T517/T518/T520已清理树/临时分支/附件，T522待验收保留，T523/T524活跃子树；main与主集成保留。每里程碑执行同样安全整理，宠物合同文档任务无树。

当前实际资产P9100/S4199999900，100GP保留携带，没有补偿存回。金币正常子范围及仓库里程碑均不代表完整客户端交付。

## T517实际恢复追加

source bd05fd5edf7aed3ab0e48108e1144098423a3c94；唯一新UUID4790068c-ef5f-4eda-8a56-5186f0368686已执行，不可重发。132生产BE携带9100单证cut（seq19/barrier18，库金仍42亿）→133自动同角新66/六67/68与明确08，P9100/S4199999900/总4200009000；全public唯一变化为player.gold+100，原六宠raw完全相等。旧receipt保持unconfirmed/prior_session/goldtrue/storedfalse，3.2s无重发，F7仅2open+1withdraw/69×2，normalclose133/offline134。130源/current/Git根核，report/cut/events/offline-before逐字归档于evidence/t517-gold-recovery-01；rootproof t517-root-verification；可重放tools/review_storage_gold_recovery.py。T517工具与T518模型已集成，T521独立实服证据审查已通过，T520实际所选SQL已匹配；T520实际所选SQL现已匹配，见最新SQL段。上文T517计划段保留历史分派含义，实际以本段为准。

## 本里程碑清理结果

T517/T518/T520三个停止任务已核完整binary patch等价与无未存/独有产物，verified bundle var/milestone-archives/t517-521/accepted-task-branches.bundle，证据evidence/t517-521-worktree-cleanup.json；树/临时分支/附件已清。当前保留main、主集成、T522待整体验收模型树及T523/T524活跃实现树。历史路径只作交付位置，不能当当前活跃。无网关、角色offline134，最新SQL已正常退出，P9100/S4199999900不变。


## 宠物生产接线最新覆盖

T523/T524已由root审查顺序集成，含新代际历史收据和显式logout修正，映射及边界见T525。root六项实际Standalone派发集成、全宠物52 Python及四JS通过；默认回归待本次最终生产提交后执行。pet_transfer cap已接普通208/278/327/341无装备范围，状态为已实现未实服验证，不宣称接受全部宠物。T522/T523/T524均停工待功能验收，树保留。
T526 /Users/jun/.codex/worktrees/t526/lrmm-web，codex/t526-storage-pet-browser，base294d591，准备两新文件（离线Chrome runner/task），agent不执行浏览器/网络。root独占实际执行。此前T523/T524“活跃实施”文字已由本段取代。运行及资产仍offline134/P9100/S4199999900。


3152361最终默认回归4399 Python/125.225s及全部默认Node/图标/地图/轨迹通过，exit0、无资源跳过，evidence/t525-default-regression。T528独立只读审查无实服前阻断，未联网，已停止无树。T526 ac29643→651f6e4已审集成，root实际Chrome01六组/10POST（5合成经济）/7截图通过，76HTTP body与源相同、7源/Git根核，浏览器/随机本地server已关闭；部分截图与合成状态归档evidence/t526-storage-pet-browser-01及root-verification。不是实服证据。root目视发现读完目录后仍提示重开，随后仅修正状态文案并通过四JS；原截图/报告保留，不伪称新版本截图。
T527 /Users/jun/.codex/worktrees/t527/lrmm-web，codex/t527-storage-pet-live，base3152361，准备正常Chrome宠5→库0→宠5实服工具（tools/check_storage_pet_live.py/unit/task三文件），agent不实际运行。T526已停工无独有var，待本宠物功能验收后统一清树；T522/523/524同。此时五端口核无监听，仍无网关/角色在线，offline134资产不变。

## T527 实服差异与当前最终状态（取代offline134）

source/loaded f6a269e、gateway96188：135真实Chrome取消零POST、宠5→库0双证confirmed、明确新08和storage2详情成功。取回新UUID5cbc2aef-8682-46ce-8eac-2e8b29c8d332已执行：真实67返回pocket5，除地址外仅record96 0→40，模型conflict/pocket_destination_mismatch触发136自动恢复；未观察F80700源确认，不允许重发此UUID或旧deposit。原报告failed归档evidence/t527-pet-live-01。
root新只读核对136完整六宠raw均恢复135初入原文，GP9100、12bag/无装备/技能任务保持，明确一次08为空60/60库、库金4199999900；旧收据仍conflict/prior_session。正常close136/offline137/zerozone，gateway96188停止、wrapper72707退出143并清自有forward，五端口无监听，lease released。下一入图前态137，旧134已经过时。
root观察工具首轮误用retry0函数，在发read前失败；cleanup明确403（漏本地token），无实际游戏请求。第二轮修工具retry1与本地token后唯一read08+正常logout通过，两原件均归档。非完整正常往返验收，未SQL。
T373既有原函数与此次实际差异足以限定排除目的证据的96..99封包局部时间；其它116B（含92..95）及源身份全raw门禁不变。契约T530已冻结，准备小修复后用新UUID重新正常往返；不会冒充本次已通过。当前T522/523/524/526/527树已停用集成但功能待验收，保留。

T530 /Users/jun/.codex/worktrees/t530/lrmm-web、codex/t530-storage-pet-wire-time；T531 /Users/jun/.codex/worktrees/t531/lrmm-web、codex/t531-storage-pet-live-followup，均base1d019fe。前者只model/test/task，按T530契约修目的记录96..99；后者只现有live runner/test和新task，绑定新的offline137，不重发T527。root继续独占实际操作。T529已完成所选宠物SQL复用与仓库表键/列有限静态核实，root8窗+FRM核验通过，未新SQL。


T530 1f23560→e3cc2cb已root审集成。root修会话旧测试时间字段断言并加入目的四B变化保留真实原文/单证pending测试，实际Standalone往返测试覆盖真实owner归约的96变化；67宠物专项、688完整仓库专项/12.894s通过，默认4399旧批次不重跑。evidence/t530-storage-regression。新destination_record_hex仅保存首次实际目的原文；current source/expected/cache仍严格raw。T531工具准备新offline137正常复测，旧T527 UUID均禁重发。T532 /Users/jun/.codex/worktrees/t532/lrmm-web，codex/t532-storage-pet-save-model，base610b106；仅新纯所选SQL模型/unit/task，不执行SQL或网络，复用T529字段。当前无网关/SQL，offline137，资产未再变动。


## T531 新实服正常往返（最新offline139）

source/loaded16f7af5、gateway99080：138普通Chrome宠5→库0→宠5各新UUID双证confirmed，explicit08三次/03一次/六F7，完整非目标资产保持。取回实际96=40被限定规则识别并原文保留，其它非地址字段及业务字段相同；新08空60/60库。硬reload三GET同连接/资产/目录正常，但UI因当前仓库gen3而丢弃gen2已完成receipt，工具原报告failed于refresh，已归档evidence/t531-pet-live-01，不改status。正常cleanup close138/offline139/retry0，gateway99080停止、wrapper26336退出143、五端口free，lease released；无SQL。最新完整before来自报告最后open.state，terminal在evidence/t531-offline-final-state.json；旧offline137/134非当前事实。

root tools/review_storage_pet_live.py核实际双证/原文/计数/资产及缺失receipt原因，263源/201Git/102loaded/76HTTP核验。42afc89修复只在完整快照且无本地操作时恢复同NPC旧代的明确终态，实际138快照JS回放及四JS通过，旧SSE/单证/未知/当前Bpending仍隔离。无需为纯显示缺陷重复经济操作。离线Chrome02在加载脚本阶段出现静态server默认accept队列不足/ERR_CONNECTION_RESET导致PetReviveUI未载入，未执行新回放；保留var/t526-storage-pet-browser-02失败。现复用既有T468的queue128设置修runner，准备03，不属生产游戏回归。

T531工具f240118→16f7af5已集成停工；T530已停工集成。T532 b36e0d8纯9SELECT模型已交付待root审集成（仅三新文件、61相关offline），树保留。当前所有agent停工，无自有在线连接或进程。
