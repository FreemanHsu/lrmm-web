# T511–518 接续前历史快照

此文件保存0193053时CURRENT内容；当前事实以docs/CURRENT.md及后续证据为准。

# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报整体百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。此前阶段事实/过程见tasks/T488-498-current-history.md及tasks/T507-510-current-history.md；以本文件与新证据为当前状态。

## 运行、授权与操作权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者。全部测试服虚拟资产已授权，不逐项审批；仍不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。每里程碑清理已停用、验收、集成并归档的任务树/分支，核完整binary patch等价与所有独有成果，保留main/主集成/活跃/待验。

现在无网关或在线角色。最新T514正常Chrome工具session23573退出0，角色完整close130（login/manager/zone）、offline131/retry0/zone_connections0，registry131ready。自有网关PID84394/cwd主库/loadedc0a0529，现场再次GET确认offline131后停止，session96112退出143，四条自有forward释放；五端口18800/34005/33286/33167/33168均空闲。T514 lease released。最新报告terminal为evidence/t514-gold-01/report.json，最新实际关闭前GET完整副本var/t517-offline-before.json。旧T508的129以及T507的126均不可作下一操作前态。启动前仍核实际状态，不复用旧session或坐标。

最新SQL为T507 source dcddec52的11固定SELECT，一次fresh console全部返回并正常logout；无SQL未决。原正serial假设导致本地failed，原报告保留，修复后纯离线核对已匹配，没重复查询。SQL对应取回前bag8/store2，不能写成取回后新保存证明。

## 当前角色与资产

- 1707120702 slot2：最新T514 epoch130，057/[75,91]、lv6、HP22/22、MP15、GP9000/free24/SP1、技能1lv1/已分4；12背包，无装备/出战宠，六口袋宠，无任务。bag2普通8115×10，bag3普通5904×1；bag0=8326时效10800、bag1=8593×99、4..11原5905..5910保持。完整原值见T514 storage_closed/last_public，前后完整public一致。最新共享仓库60/60、items/pets空、stored_gold4200000000。
- arlen1707 slot0最后入图120，111/[144,127]、GP4169224835；20bag/11equip/8pets（3active）、18skills/SP90/任务169，仅已证时效及自然HPMP变化，装备11=9485 duration31880（历史120值）。没有后来主角登录，不能把坐标/时效当新观测；共享仓库以slot2当前结果为准。
- 1707120701 slot1本批未操作，旧8115复活/806购买均已执行不重做。

## 本里程碑实际结果与验收

T499 sourcef35fd8b真实Chrome正常数量2存/3追加/1取/4全取、canvas真实75移动、非法输入/取消零请求、硬reload同连接零POST；246源/184Git/98loaded/76HTTP及五图根核，T502独审通过，close122/offline123。正常玩家入口证据继续复用，不重跑。

T503 source085ebb1唯一新deposit2，124生产F805 store0×2单证cut→125新66/六67/68+08/detail核bag2×8/store0×2；完整其他资产一致、旧unconfirmed/prior_session不补ACK、3.2秒无重发、close125/offline126；126源根核，T506独审通过。证据t503-stack-deposit-01/t503-root-verification/t506-stack-cut-actual-review。

T507实际SQL source dcddec52：11完整结果、正常console logout，bag2×8/store0×2、两serial均0、state5/GP9000/库金42亿。原报告failed保留t507-stack-save-01；ae5d5e48→2600b05依据T113/T120/T250已证普通物品serial0/重复规则修复，42专项root通过。root独立纯离线重读35历史源/Git、11帧/查询SHA及23次guard匹配，t507-stack-save-offline-review与t507-root-offline-review除时间外相同，没新SQL。原失败后缺第24次logout后guard明确保留，root另核registry126未变/端口。只证明所选字段，不是全量/原子性。

T508源码a9b1cd2，新唯一6077280d-25f5-46e3-a43f-c1be31dc9601：127生产85合入bag2×10、库0×2尚未清除时cut→128完整66/六67/68+新08空库。旧receipt精确unconfirmed/prior_session/sourcefalse/desttrue不倒填，3.2秒晚timer无重发；F7=2open+1detail+1withdraw，69×2；close128/offline129。130源/current/Git与完整非目标public根核，t508-stack-withdraw-01/t508-root-verification。T510独立实际验收通过，完整public唯一变化为bag2.count8→10，raw67完全相同，无需宽限。仅新取回恢复，不声明旧ACK、取回后SQL、浏览器或崩溃原子性。

T489扩容中断/T483正常扩容/T488所选保存/T471-T482普通5904正常、硬刷新、存取恢复证据继续复用。T504角色遮挡疑点已解释为原fade=false ob151按Y排序遮挡约92%，蓝发可见；不改原渲染，非Windows全视觉验收。

## 下一完整玩家功能与活跃任务

仓库金币存取。T509原契约56796d5→d768249、c7b09f6→64bd8fa已集成；29窗/3296bytes根核原文件一致。请求F7 0A action1/2；成功BE新携带+F8 0B01新库金；F805拒绝2/3/4/9复用物品子号，必须按唯一经济意图归属；双余额各4.2b。原MAX填源，确认只挡非正；网页金额1..4.2b，不以本地余额门禁替代原服务器拒绝。详见CONTRACTS末尾和T509。

- T511：de5dfd1→ff1331d模型/codec/state已根审，45相关专项通过，未实服；/Users/jun/.codex/worktrees/t511/lrmm-web，codex/t511-storage-gold-model，basea9b1cd2；仅codec/state/纯双证模型及专项，已停工待金币接线验收。
- T512：/Users/jun/.codex/worktrees/t512/lrmm-web，codex/t512-storage-gold-ui，同base；40c7998→1a8aa3e、9ec1a4f→8f12125已根审集成，空金额/MAX/取消/确认/拒绝及多标签未决保护，金币/原仓库/连接/面板JS通过；已停工待整体验收。
- T513：/Users/jun/.codex/worktrees/t513/lrmm-web，codex/t513-storage-gold-session，baseff1331d；ca57704→87e5fb7金币mixin已根审集成，修复拦截旧purchase恢复token问题，已停工待实服。root公共接线与7个实际生产dispatch合成专项已实现，合计107相关测试通过。
- root：负责金币公共路由/锁/状态接线、集成与完整实服正常/拒绝/恢复/保存验收。新增cap gold:true/max_gold4200000000；gold receipt含epoch/session_id/generation/npc_key/npc_resource/revision及CONTRACTS模型字段。T514正常金币实服已执行，见末尾；单证中断恢复与保存仍待。T514在独立树/Users/jun/.codex/worktrees/t514/lrmm-web（codex/t514-storage-gold-browser，base8f12125）离线准备唯一正常Chrome四新意图：deposit1拒绝3、withdraw42亿拒绝4、withdraw100、deposit100；缺结果停止不重发。T514无实服权。
- T510独立实际验收完成且已停工，无树。T507/T508/T509已验收、停止并清理树/分支/附件；T507仅var独有review已完整归档。

## 验证与清理

最近默认source41ccbbd：4095 Python及全部默认Node/图标/地图轨迹通过，退出0，无资源跳过；首次14项失败为旧扩容工具的无关5904-only cap假设，原失败日志保留并修复，63专项通过。其后仅新增工具/文档：T499另17、T503另36、T505原15、T507修复后42、T50835专项通过；不把新增专项冒充该默认批次。新生产金币接线后须相关回归及默认检查。

已安全清理T489/T493/T494/T495、T499/T501、T503/T505，均有对应cleanup evidence和verified bundle。本轮T507/T508/T509三树/分支/附件已清理：完整binary patch等价、无未保存成果，T507独有review逐字归档，verified bundle var/milestone-archives/t507-510/accepted-task-branches.bundle；证据t507-510-worktree-cleanup.json。T511模型待整体验收、T512/T513活跃保留。整个客户端仍有大量FEATURES未完成，金币或仓库里程碑不代表整体交付。

## 金币接线追加检查

生产接线d51b63d已提交，107相关Python通过；默认全套4267 Python/121.022s及全部默认Node/图标/地图轨迹通过，退出0、无资源跳过，evidence/t513-default-regression.json。新增goldJS已纳入scripts/test.sh。此结果不替代实服。

T515独立审查发现P2：本窗口A终态历史与另一标签B当前pending同一快照时，UI漏恢复B。0d6ab4a→68a3c95已修复，根四JS专项通过，T515原复现极窄复核通过，B pending正确锁定并随后终态解锁；原finding/复现保留。生产双证、F805唯一归属、旧purchase恢复及资产连续性无其它新增阻断。T514 c1b48c54→81f094e固定四意图真实Chrome工具已根审/集成，12专项root通过，已执行见下；当前offline131，无gateway。

## T514 正常金币真实网页结果（T516独立接受）

source/loaded c0a05294484ceb5f7929c6134de3062b4f0595fd，Chrome真实DOM、实际130全66/六67/68和新NPC84目录。唯一新deposit1→F80503拒绝、withdraw4200000000→F80504拒绝，两余额不变；withdraw100→P9100/S4199999900双BE/F80B，deposit100→P9000/S4200000000双证。四UUID/四金钱F7、总F7=5（含open1），无移动/额外经济。两方向空初值/MAX/非法/取消零POST，硬reload自动GET/SSE同连接零业务，close130/offline131。254源/current、192Git、100loaded、76HTTP及三截图根核；完整所有非目标public和raw宠物相等，前后完整public相等。evidence/t514-gold-01、t514-root-verification。源不足9无实服样本，当前P+S>C导致目的超限先发生，不为覆盖制造消费。没有金币断线/重登保存/SQL或崩溃原子性声明，四个UUID已用不得重发。


## 活跃接续（金币正常范围之后）

- T516已独立接受T514正常金币子范围，254源/192Git/100loaded/76HTTP、三图/全资产/原SSE计数/close逐项通过；证据t516-gold-browser-actual-review。root已完成本子里程碑清理T511/T512/T513/T514四树/临时分支/附件，完整binary patch等价、无独有未存产物，verified bundle var/milestone-archives/t511-516/accepted-task-branches.bundle，证据t511-516-worktree-cleanup。保留T517/T518活跃任务，main/主集成不变；这不代表金币全范围或整体客户端完成。
- T517：/Users/jun/.codex/worktrees/t517/lrmm-web，codex/t517-storage-gold-recovery，base4651d5b；仅四新Probe/wrapper/unit/task文件，离线准备唯一新withdraw100在生产BE携带9100已归约、库金仍42亿时cut，自动一次重入+明确08核9100/4199999900及原全物宠；旧gold receipt unconfirmed/prior_session保留goldtrue/storedfalse，不补ACK、不自动存回。当前尚未执行。root最新完整离线文件var/t517-offline-before.json SHA9c458ceb4878a8ceb44a6102e79d2f2f8d21677f3a60904d0836607b1b89d6da（实时GET，非报告terminal逐字相同要求），当前offline131/retry0/close130，旧网关84394已停止。
- T518：/Users/jun/.codex/worktrees/t518/lrmm-web，codex/t518-storage-gold-save-model，同base；仅纯所选存档model/unit/task，复用已验11固定SELECT及serial0规则，比较计划P9100/S4199999900/bag2×10/空库/state5。T517未执行前不宣称此状态发生或保存，无网络。root将在实际恢复结束并归档后再安排固定SQL执行器。

T514四UUID（727e6d5f…/f6dfe978…/3fbccd49…/51f894bc…）均已执行，任何后续不重发。此阶段最后真实资产仍P9000/S4200000000，计划9100绝非当前事实。

上述T511/T512/T513/T514路径现在仅为已清理的历史交付位置，不再活跃。当前唯一活跃子树为T517/T518。无在线角色/网关，当前资产仍为T514末态，恢复Probe尚未执行。
