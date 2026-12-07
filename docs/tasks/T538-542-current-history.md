# 当前任务与运行状态

完整复现1707原客户端，交付长期可用猎人MM网页客户端。整体未完成，不报百分比。[功能矩阵](FEATURES.md)、[公共契约](CONTRACTS.md)、[进展](PROGRESS.md)。上批历史：tasks/T522-531-current-history.md、T532-537-current-history.md。

## 授权与操作权

主库 /Users/jun/Repos/lrmm-web，codex/1707-complete-client；main143063a保留，无远程，HEAD以Git为准。root唯一实服/API/SQL/进程/缓存执行者；子agent离线实施。用户已授权所有测试服虚拟资产使用，不逐项确认；仍不现实付费、不删/重置存档、不写DB/服务端规则/GM、不影响无关玩家、不公开服务。按完整可玩功能推进，复用可靠证据，只有阻碍闭环的具体未知继续研究。

## 当前运行与实际资产

无HTTP网关/在线角色/SQL连接。最新T535 source5dbab574181f07916b2d84d46945868c1c54f69d，正常close141/login+manager+zone，offline142/retry1/zerozone，registry142ready；wrapper session16129退出0，四自有SSH转发释放、五端口18800/34005/33286/33167/33168结束时核free。var/t535-root-lease.json released。下一前态evidence/t535-offline-final-state.json；旧139/138/137/134不是当前前态。此前自有gateway99080已退出。

slot2 1707120702最新141，057/[75,91]、lv6、HP22/22、MP15、GP9100、storedGP4199999900、总4200009000。free24/SP1、技能1lv1/已分4、12背包、无装备/出战宠/任务；bag2普通8115×10、bag3普通5904×1及其余背包保持。当前五口袋0..4；原口袋5的resource278/lv35/variant1在仓库0，真实storage2详情与140源仅地址0/1两字节不同，96..99均0。仓库容量60/60、items空。完整当前public/store见t535-pet-deposit-recovery-01/report.json的before_normal_close.state。余五宠fullraw与非目标public资产（实际MP也相同）保持。

T534实际SQL是存入前139样本：六口袋0..5/空库，目标5 serial7716543578150952972；其它五serial在evidence/t534-pet-save-01.json。T538/b3b4574现已实际九SELECT核存入后：五原口袋行完整保持，库0 serial7716543578150952972与原口袋5相同，角色serial与全部六serial集合不变。59源/current/Git、20registry守卫根核，normalconsolelogout/session85119 exit0，lease released；evidence/t538-pet-recovery-save-01.json及t538-root-verification。仅所选存档连续性，不补旧ACK，不等于全部成长/时效或原子性。
arlen1707 slot0最后120，111/[144,127]、GP4169224835，仅历史无新登录；slot1旧复活/806购买已执行，不重做。T527/T531全部UUID及T535新229c2845-c4ff-4129-833d-1eda82d91a66均已用，不重发；不补偿存入100GP或自动取回宠物。

## 已验子范围与边界

普通208/278/327/341无装备宠物的正常仓库UI已接。T531/16f7af5真实138宠5→库0→宠5各双证confirmed、最终空库资产保持。原报告failed于reload终态显示；42afc89修复完整snapshot旧代明确终态恢复，T526 Chrome03真实138快照离线回放零额外POST，非新的实服经济。T527首次96差异conflict失败保留；T373原版证据支持T530仅排目的96..99封包局部时间，源身份/fullraw与92..95仍严格，原始目的记录保存。

T532 b36e0d8→756729e纯所选模型，10新+27旧save root专项通过；T533独审无阻断。T534 c6de543→6171bf9真实一次九SELECT、三表15列metadata、唯一角色/shard1前置门禁，六口袋布局/资源与空库匹配，六serial首次当前基线。49源/current/Git及20registry守卫根核、正常consolelogout/session47637退出0；evidence/t534-root-verification，非历史serial连续性/全成长保存/原子性。金币物品SQL仍T520历史样本。

T535 6652c64→5dbab57真实140生产F80701单证seq19/barrier18 cut，source=false/destination=true pending，未分派91。141唯一自动新66/五67/68、新08+storage2详情，目标非地址118B一致；旧receipt始终unconfirmed/prior_session，实际等待3229.759ms无重发，F7仅2open+1deposit+1detail/69×2。正常close141/offline142。136源及原包根核 tools/review_storage_pet_deposit_recovery.py / t535-root-verification；T537独立原包重解析/完整资产/旧收据/源Git复核接受，无阻断。所有原件已归档t535-pet-deposit-recovery-01。后态SQL/跨容器serial已由T538补齐；取回单证恢复和实际拒绝仍待；非完整仓库或完整客户端验收。

T536/894a90b已接U背包/T宠物快捷入口，依据原help/h004，复用现有面板；输入/IME/修饰/重复键不抢，未决操作不撤销，Node焦点与状态保留通过；未做新Chrome/Windows按键验收。

## 活跃任务与顺序

- root：串行调度、集成、实际查询/游戏和验收。T538存入后SQL已验收，接着T539取回单证实验，不并发同账号。
- T535已停工集成并实服/独审通过，树 /Users/jun/.codex/worktrees/t535/lrmm-web 已在存入恢复+存档子里程碑清理树/临时分支/附件；无独有var。
- T537独立复核已交两文件停工，无树；只读离线，不声称独立进程检查或实际SQL。
- T538 /Users/jun/.codex/worktrees/t538/lrmm-web，codex/t538-storage-pet-recovery-save，basefd05a0d；三新文件后恢复只读九SELECTdriver/unit/task。绑定已存在142/close141及T535/前样本T534原件；核五口袋+库0布局，目标serial从口袋5→库0、余五及全serial集合一致。仅离线实施，root执行。
- T539 /Users/jun/.codex/worktrees/t539/lrmm-web，codex/t539-storage-pet-withdraw-recovery，同base；四新文件probe/unit/wrapper/task。新143五宠+08/03→唯一withdraw库0→口袋5，生产67-only cut后144六宠+新08空库，旧收据单证未决，预计正常offline145；这是计划不是已发生。等待T538验收后root执行，不pin未来SQL，不自动再存。仅离线实施。

## 回归和里程碑清理

3152361默认4399 Python及全部Node/资源/地图轨迹通过，无跳过；T530后688仓库专项通过，UI修复四JS+实际离线Chrome03通过，T53415driver、T53532probe root专项和各实际预检通过。每证据保留自己的source，不能冒充全套当前实测。

每里程碑核停用、完整binary patch等价（含继承独有提交）、无未保存/独有产物，先归档var必要证据与verified bundle再清树/临时分支/附件，保留main/主集成/活跃/待验，不只按祖先关系删cherry-pick树。T522/523/524/526/527/530/531七树已清，t522-531-worktree-cleanup；T532/T534两树已清，t532-534-worktree-cleanup。当前保留T535待存档子里程碑、T538/T539活跃树；main/主集成保留。新里程碑结束按同规则继续清理。

T538 3c330c0→b3b4574已主审集成，13专项+实际预检/九SELECT+serial连续性通过，已停工待本存入恢复/保存里程碑清理。T535/T538树/临时分支/附件已核等价、归档verified bundle后清理，evidence/t535-538-worktree-cleanup.json；T539仍离线实施保留。当前offline142未改变。

最近清理：T535/T538两树/两临时分支/附件已清，原报告/cut/events/SQL与独审均先归档，完整补丁等价和无独有产物、bundle验证通过。当前仅主库与活跃T539工作树，main与主集成保留。

## 最新T539真实取回恢复：offline145（取代142）

source f157f6275ac801614994bb879012f9e4992050b8；143唯一新withdraw UUID baad66be-c3e4-4e75-b9e8-7831e691ba6e已执行不可重发。新08/03原文2:0来源，生产67(1:5)后seq19/barrier18 cut、source=false/destination=true pending，目的除地址与96=40外其余严格；没有分派F80700。144唯一自动重入新66/六67/68、新08空库；新目标raw96回0且与源非地址118B全同，余五完整pet行及所有非目标public完全相同。旧receipt保持unconfirmed/prior_session，3232.828ms无重发；F7仅2open+1detail+1withdraw/69×2。raw诊断已限定66/67/68/F8/91，其它消息仅opcode/size/seq/阶段，修复在实服前完成。

正常close144/offline145/retry1、zerozone、registry145ready，wrapper3207退出0清自有forward，五portsfree，无HTTP/在线/SQL，lease released。当前slot2六口袋0..5，目标宠5 resource278/lv35/variant1回口袋，仓库pets/items均空60/60；P9100/S4199999900及其余资产保持。完整before_normal_close在evidence/t539-pet-withdraw-recovery-01/report.json，最新terminal evidence/t539-offline-final-state.json。旧142/139不是下一前态。

root140源/current/Git、实际03/67/入口分流/全部资产/旧收据与正常close核验通过，tools/review_storage_pet_withdraw_recovery.py及t539-root-verification；T540独立复核已接受有限取回恢复，无阻断；140源、当前03/实际67、入口分流、资产、旧收据、37条诊断白名单均独立核实，task/evidence T540已交付停工。取回后SQL/永久serial连续性仍待，T538只证明取回前store0。T53954fc452→f157f62已集成，root25专项/预检通过、实际通过；停工树保留至取回恢复与存档里程碑。下一有限任务绑定145和已存在T539/T538证据，用九SELECT核最终六宠/空库及serial回迁，不重发经济操作。

T541 /Users/jun/.codex/worktrees/t541/lrmm-web、codex/t541-storage-pet-withdraw-save，base d2f2f3b：仅三新文件取回后九SELECTdriver/unit/task，绑定已归档145/close144与T539及取回前T538实际SQL，核角色serial、五原行和目标store0→pocket5/全六serial集合；只离线实施，root唯一执行。当前无在线/SQL，仍offline145，T539树停工待最后取回保存子里程碑，T541活跃树保留。
