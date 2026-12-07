# 当前任务与运行状态

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。历史细节见tasks/T488-498-current-history.md、T507-510-current-history.md及T511-518-current-history.md。

## 运行、授权与操作权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者。全部测试服虚拟资产已授权，不逐项审批；仍不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。每里程碑清理已停用、验收、集成并归档的任务树/分支，核完整binary patch等价与所有独有成果，保留main/主集成/活跃/待验。

现在无网关或在线角色。最新T514正常Chrome工具session23573退出0，角色完整close130（login/manager/zone）、offline131/retry0/zone_connections0，registry131ready。自有网关PID84394/cwd主库/loadedc0a0529，现场再次GET确认offline131后停止，session96112退出143，四条自有forward释放；五端口18800/34005/33286/33167/33168均空闲。T514 lease released。最新报告terminal为evidence/t514-gold-01/report.json，最新实际关闭前GET完整副本var/t517-offline-before.json。旧T508的129以及T507的126均不可作下一操作前态。启动前仍核实际状态，不复用旧session或坐标。

最新SQL为T507 source dcddec52的11固定SELECT，一次fresh console全部返回并正常logout；无SQL未决。原正serial假设导致本地failed，原报告保留，修复后纯离线核对已匹配，没重复查询。SQL对应取回前bag8/store2，不能写成取回后新保存证明。

## 当前角色与资产

- 1707120702 slot2：最新T514 epoch130，057/[75,91]、lv6、HP22/22、MP15、GP9000/free24/SP1、技能1lv1/已分4；12背包，无装备/出战宠，六口袋宠，无任务。bag2普通8115×10，bag3普通5904×1；bag0=8326时效10800、bag1=8593×99、4..11原5905..5910保持。完整原值见T514 storage_closed/last_public，前后完整public一致。最新共享仓库60/60、items/pets空、stored_gold4200000000。
- arlen1707 slot0最后入图120，111/[144,127]、GP4169224835；20bag/11equip/8pets（3active）、18skills/SP90/任务169，仅已证时效及自然HPMP变化，装备11=9485 duration31880（历史120值）。没有后来主角登录，不能把坐标/时效当新观测；共享仓库以slot2当前结果为准。
- 1707120701 slot1本批未操作，旧8115复活/806购买均已执行不重做。

## 当前里程碑与证据

仓库金币正常玩家入口已验收，正在补单证断线恢复和所选存档。T511模型ff1331d、T512界面1a8aa3e/8f12125/68a3c95、T513会话87e5fb7及root接线d51b63d均集成。T515两标签快照P2已修复并独立复验。

T514实际source/loaded c0a0529，真实Chrome epoch130完整66/六67/68。deposit1收到F80503、withdraw42亿收到F80504，余额不变；新withdraw100及deposit100各双BE/F80B确认，最终P9000/S4200000000。取消/非法输入零请求、硬reload同连接、完整资产前后相等，normalclose130/offline131。254源/192Git/100loaded/76HTTP及三图root核验，T516独立接受。evidence/t514-gold-01、t514-root-verification、t516-gold-browser-actual-review。四UUID均已执行，不得重发。未证明金币单证恢复、所选SQL或崩溃原子性；原拒绝9尚无实服样本。

既有T499真实数量存取/移动/刷新、T503存入单证恢复、T508取回合堆单证恢复、T507实际11SELECT及修复后离线核对均已验收限定范围，复用证据，不重复执行。T507保存对应bag8/store2，不冒充当前bag10/空库。其余早期事实见历史快照和FEATURES。

## 活跃任务和下一步

- root：唯一实服操作调度、集成和验收；先审查T517再执行唯一新withdraw100的BE单证cut，自动一次同角色重入后新08核两余额。只在实际正常close并冻结证据后安排所选11SELECT。不自动存回、不重发旧请求。
- T517：/Users/jun/.codex/worktrees/t517/lrmm-web，codex/t517-storage-gold-recovery，base4651d5b；四新Probe/wrapper/unit/task文件。计划P9000/S4200000000→P9100/S4199999900，旧receipt必须unconfirmed/prior_session且goldtrue/storedfalse。尚未实服。源冻结前仍核registry131、网关停止及端口。var/t517-offline-before.json为实际GET副本，SHA9c458ceb4878a8ceb44a6102e79d2f2f8d21677f3a60904d0836607b1b89d6da，不能要求与报告terminal时间字节相同。
- T518：纯所选存档model b9043c9→0193053已root审查集成，30专项通过。复用11固定SELECT/metadata/身份/计数/普通serial0规则，计划比较P9100/S4199999900/state5/空库/bag2×10；尚无新SQL或计划已发生声明。子agent已停止，树/分支保留到恢复保存子里程碑验收清理。
- T519：仅主库docs/tasks/T519-pet-storage-contract.md与evidence/t519-pet-storage-contract.json归属，短期离线收束宠物存取原契约。优先复用T459/T460，仅具体实现阻断才查原字节。没有实服权，不改公共代码，不等待全量调查才开发。

## 验证与分支清理

最近默认source d51b63d：4267 Python及全部默认Node/图标/地图轨迹通过、exit0、无资源跳过（evidence/t513-default-regression.json）；后续JS-only68a3c95修复四JS专项及T515复现通过。T514工具12专项、T518模型30专项通过，不冒充上述默认批次或实服。

T511/T512/T513/T514正常金币子里程碑已验收停工并清理树/分支/附件，完整binary patch等价及无独有未存产物已核，verified bundle var/milestone-archives/t511-516/accepted-task-branches.bundle；evidence/t511-516-worktree-cleanup。T507/T508/T509及更早树已同法清理。当前仅T517/T518子树；main与主集成保留。每里程碑执行同样安全整理，宠物合同文档任务无树。

当前资产仍P9000/S4200000000；计划9100并非事实。金币正常子范围及仓库里程碑均不代表完整客户端交付。
