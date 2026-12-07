# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成、不报整体百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。本阶段历史见[tasks/T488-498-current-history.md](tasks/T488-498-current-history.md)。

## 运行与授权

主库/Users/jun/Repos/lrmm-web，codex/1707-complete-client，main143063a保留，无远程；实际HEAD以Git为准。root唯一实服/API/SQL/进程/缓存操作者。全部测试服虚拟资产已授权，不逐项审批；不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关用户、不公开服务。

当前无网关或在线角色。最新T508正常close128/offline129/retry1/zone0，registry129ready；五端口均空闲。最新完整terminal_state见evidence/t508-stack-withdraw-01/report.json，旧offline126文件不可用于下一次实服。T508 lease released。旧自有68705已在核offline123/close122、cwd/98源码后停止，session3867退出143。T503随后唯一新deposit2恢复已执行成功，实际normalclose125/offline126/retry1/zone0；18800/34005/33286/33167/33168全空闲，registry126ready。最新完整terminal_state在docs/evidence/t503-stack-deposit-01/report.json；旧var/t503-offline-before.json仅123执行前状态，不用于下一轮。T503及T499 lease均released。T507最新console固定11SELECT已完整返回并正常logout，无SQL未决；原验证器拒绝物品serial0，纯离线修正复核中。下次Probe前仍复核实际端口/代数和完整source；不要沿旧工具session或历史位置直接操作。

## 本批验收

- T48902 source19ef683：唯一新2500000GP扩容2887fc3a-a133-4823-87f2-820c6ee08e24，119 production F803old50单证切断→120完整66/8×67/68及新08为60/60，GP4171724835→4169224835，空库/存金42亿不变。旧receipt精确conflict/prior_session不补证，3.2秒晚timer无重发，F7 2open+1quote+1purchase/69×2。134源/current/Git主核，T498独立完整资产核对接受。证据evidence/t489-expansion-recovery-02及t489-root-verification-02、t498-expansion-actual-review。不是原请求confirmed、新SQL保存或崩溃原子性证明。
- T493时效修正1c3cc476→65834a7，root39专项通过，T497独审接受；只允许已证ID/类型按实际时间上界递减，其他字段严格。01失败（零购买）保留。
- T494 a54c8e2→46fdca6，当前固定8115八字段[8115,4,999,0,0,262,0,0]；三SELECT正常logout、32源/Git逐字一致、16新专项root通过，evidence/t494-storage-stack-profile-01及t494-root-verification。仅当前配置，不证明已加载进程或实际存取。
- T495 9bc0c8c→6045fcf，数量编辑/无效反馈/取消零请求/确认一次、可信堆叠上限/目的槽及旧状态保护，root storage UI与play shell测试通过。T490纯模型、T496发送锁可信profile接线及Standalone实际dispatch集成测试已接通普通8115；T499正常实服数量存取已验，经济中断恢复及保存待验。
- T483正常500000扩容/真实移动/硬刷新及T488所选保存state4已验收；此前T471/T474正常仓库/T477存入恢复/T482取回恢复继续复用，不重发旧经济操作。

## 最新资产

arlen1707 slot0：最新120，111/[144,127]、lv200、GP4169224835；20bag/11equip/8pets（3active5pocket）/18skills/SP90/任务169保持，仅已证时效按壁钟/在线递减及active自然HPMP。完整原值见T48902 late_timers_inert；装备11=9485 duration31880。当前账号共享仓库60/60，items空、宠物空，stored_gold4200000000（slot2 T508已取回合并）；T507实际所选SQL已观察state5/GP9000/库金42亿及bag8/store2，原解析器serial0拒绝，离线复核待验。

1707120702 slot2：最近T508 epoch128，057新66确认cell[75,91]、lv6、HP22/22、MP15、GP9000/free24/SP1；12背包，2=8115×10、3=5904×1，0=8326时效10800、1=8593×99、4..11各原5905..5910；无装备或出战宠、六口袋宠、无任务。T508新withdraw2后共享库空、bag2×10，总10，所有非目标资产保持。T507 SQL对应此前bag8/store2，不能写成取回后新SQL。1707120701 slot1本批未操作；旧806购买/8115复活已执行不重做。

## 下一完整功能与活跃任务

T499 sourcef35fd8b真实正常Chrome headless：122完整入图，canvas一次新75至75,91，NPC84新08读60空库；四个新id deposit2/deposit3/withdraw1/withdraw4均F7+85+F8双证，bag2 10→8→5→6→10、store0 0→2→5→4→空。非法数量/取消零POST，硬刷新GET/SSE同连接无业务，normalclose122/offline123。246源/184Git/98loaded/76HTTP及五图根核，T502独立接受。evidence/t499-quantity-01、t499-root-verification、t502-quantity-actual-review。无SQL/经济中断/其他物品或NPC89实服声明。

T503 source085ebb1唯一新request586a5d3b-a478-467c-8a91-4ef4c0908103：124 production F805 store0×2目的单证cut，bag2仍10；125新66/六67/68+明确08/detail为bag2×8/store0×2，总10。其他完整public逐字段保持，旧receipt精确unconfirmed/prior_session不补ACK，3.2秒晚timer不重发，F7=2open+1detail+1deposit，normalclose125/offline126。126源/current/Git、cut/events主核及T506独审接受，evidence/t503-stack-deposit-01、t503-root-verification、t506-stack-cut-actual-review。尚无所选SQL或取回恢复证明。

T505 a5ab392→12fc504纯保存模型已集成，15专项root通过；固定11SELECT精确bag2×8/store0×2/state5/GP9000/库金42亿。跨域相同serial保留实值并requires_serial_review，不凭旧空库去重假设认定损坏。纯模型不是实际保存证据。

活跃T507：树/Users/jun/.codex/worktrees/t507/lrmm-web，branchcodex/t507-stack-save-driver，base12fc504，仅三新执行器/test/task文件，复用单fresh console固定11SELECT，pin T503/report/rootproof、真实offline126/close125/retry1完整文件及只读registry126ready逐步SHA。root实际SQL前核端口/来源，文件/registry不是HTTP实时采样或自动锁；正常logout前provisional。已在dcddec52执行唯一11SELECT，正常logout。原报告failed保留evidence/t507-stack-save-01.json，root已核35源/current/Git、端口及registry126未变；T507补充离线修正不重跑查询。

待实服T508：树/Users/jun/.codex/worktrees/t508/lrmm-web，branchcodex/t508-stack-withdraw-recovery，同base，仅四新Probe/wrapper/test/task文件；准备唯一新withdraw2把store0×2合入bag2 8→10，85目的单证后cut，一次重入新空库/完整bag10、旧unconfirmed不补ACK并正常退出。**root必须在T507所选保存观察结束后才安排实际取回**，两项不并发。85dec87→b621e1d已审核集成，root35专项通过。尚无新取回。

T504只读疑点已解：角色正常渲染，约92%被原fade=false的ob151小塔按Y排序遮挡，露出蓝色头发；不修改渲染或重建缓存。evidence/t504-avatar-occlusion-review.json。不是Windows同位置或全视觉验收。

## 验证与清理

默认source41ccbbd完整4095 Python/117.006s及全部默认Node/图标/地图轨迹通过，退出0、无生成资源跳过。首轮4094中14失败为旧扩容driver不必要的5904-only cap依赖，修正后63专项通过，原失败日志及SHA保留evidence/t496-default-regression.json。T499另17专项、T503另36专项、T505另15专项root通过，无重复全量回归。T500生产整合独审无阻断。T501玩家指南2743800→6710b5b已集成，root核链接与措辞。

本阶段已清理：T489/T493/T494/T495四树/分支/附件（evidence/t489-498-worktree-cleanup.json），T499/T501两树/分支/附件（evidence/t499-502-worktree-cleanup.json），均先核完整binary patch等价/无未保存独有成果并归档verified bundle。追加T503/T505两树/分支/附件亦清理（evidence/t503-506-worktree-cleanup.json）。现在保留main、主集成及活跃/待验T507/T508/T509；T504/T506只读无树且已停工。每里程碑持续同样规则，不删用户或待验收成果。历史过程见tasks/T488-498-current-history.md、各任务与PROGRESS，整体其它系统未完成不移出矩阵。

T509仅离线金币契约，树/Users/jun/.codex/worktrees/t509/lrmm-web；已确认F7 0A action1存/2取、BE+F8 0B成功、4.2b双余额上限与F8 05拒绝复用。待有限报告交付后立即按完整存取入口实施，无实服权限。

## 本轮追加实际验收（2026-12-08）

T507 ae5d5e48→2600b05修复离线物品serial约束，42专项root通过。原dcddec52实际11SELECT/正常logout报告failed保持不变；原serial0与重复允许有T113/T120/T250实际依据，root独立纯离线重读全部35历史源/Git、11帧/查询哈希及原23次guard，selected_fields_match=true，保留序列号0。evidence/t507-stack-save-offline-review及t507-root-offline-review逐字段一致（仅复核时间不同）。没有新SQL；原失败后缺第24次logout后guard的边界保留，root另核registry126未变及端口。仅所选bag8/store2/state5/两金币，不是全量/原子性证明。

T508 sourcea9b1cd2唯一新6077280d-25f5-46e3-a43f-c1be31dc9601，127真实production85合入bag2×10、库0×2尚未清除时cut；128自动完整66/六67/68和新08空库。旧receipt精确unconfirmed/prior_session/sourcefalse/desttrue不倒填，3.2s晚timer无重发；F7 2open+1detail+1withdraw/69×2；close128/offline129。130源/current/Git及完整非目标public主核，evidence/t508-stack-withdraw-01、t508-root-verification；T510独立实际复核中。无本次取回后SQL或浏览器声明。

T509 56796d5→d768249、c7b09f6→64bd8fa原金币契约已接受，29窗口/3296bytes根核原文件一致。T511/T512基线a9b1cd2分别在独立树实现金币codec/state/纯模型与网页入口，均无实服权；公共接口见CONTRACTS末尾。root负责随后会话接线和完整实服验收。T507/T508/T509待本轮独立验收和归档后清理；T511/T512活跃保留。
