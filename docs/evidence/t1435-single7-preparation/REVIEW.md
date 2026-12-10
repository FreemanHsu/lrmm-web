# T1435 · 已学7首次分配与本人施放有限候选

交付仅 `var/t1435` 候选/补丁/窄测试；本agent没有公共编辑或提交、没有网络/游戏/SQL/浏览器/服务/凭据动作。root在组合后独立集成。真实首次7lv1分配/施放尚未由本任务执行，synthetic结果不冒充实际。

## 接口与流程

新增显式 `run_single7(x, raw)`；不复制CLI、登录或transport。原默认run/main、slot0双lv5、speed/cleanse及全部41原函数/类与原入口dispatch逐字保持。新增 `SINGLE7_PROFILE`、`SINGLE7_POSTS`、`SINGLE7_EXTRA` 和四个小的预算/原包/分配前件函数。

slot2/1707120702，当前完整057/已学7lv0累计0/真实可信profile，根fresh资产核同后才继续。180秒、0移动/学习/NPC/采购/用药/装备/宠操作；正常6POST严格前缀为login/select/allocate/self-effect/resync/logout。普通I预览5SP并取消零POST，再唯一7分配；必须真实46/47及完整收据。随后正常self-evasion选择7:1预览/取消零POST，当前MP足够且与预览一致后唯一本人施放；复用existing_proofs/effect核相邻MP−10/99/45开始。真实当前主人45结束后才硬刷新零POST和一次完成态resync，最后根OwnedSession正常退出。拒已有lv1/未知/partial与缺结束，不重分/重发；异常仅root外壳正常清理。

原始完整rows在登录前固定offset，32MiB有界且必须完整换行；原顺序/重复行保留。辅助raw proof使用现counter prefix按实际snapshot received_ms截断，不能将后续原包补早先ACK。没有使用旧slot0 asset的自然恢复下限例外或写死arlen1707的entry函数。完整六原67/68/库存8326/owner/GP/SP/44/预算/恢复尾BD由冻结T1434 helper重证。

T1434 API：SingleSevenAssets(fresh,rows)，allocation/cast初始None；对应proof(before,after,实际body,rows)成功后显式赋属性，observe(state,rows,requests=原requests)重证。driver没有mock这些资产/收据模型。SINGLE7_EXTRA含新helper/unit、counter helper和T1433/T412/T697；root还合入helper EXTRA及其依赖。

## 标签与report

认证hook保留fresh_entry和recovered。其它快照为single7_allocation_cancelled、single7_before_allocation、single7_allocation_result、single7_cast_cancelled、single7_before_cast、single7_cast_result、single7_effect_ended、single7_reloaded、single7_before_recovery、single7_before_close。driver业务result先snapshot再proof；root额外先保存对应 `_candidate_unvalidated`，证明成功才给原label。

report使用single7_profile/assets/fresh_proof/allocation_receipt/cast_receipt/raw_proofs、两项cancel_zero_POST、server_effect_end_verified、reload_zero_POST、recovery_verified。终态passed仅正常close/source/errors都核同后设置；persistence_verified与single7_selected_save_verified固定false，后续SQL由root另做。

## 有限离线验证

旧17项首轮通过：legacy-01.log。冻结T1434 helper `f8c486843708678910ef3e16eb6f8dd8e66c7bd33aa886f1d0fc3607bab5987d`、fixture `dbd0e45313c357be977a358e31d844dda19efdf452826acc854ef3a29202b0c5` 逐SHA复制到dependency后，`PYTHONDONTWRITEBYTECODE=1 python3 var/t1435/run_checks.py` 首轮20项通过（旧17+新3，失败分支8个）。正常链使用真实历史872完整前像和生产allocation/SelfEffect模型生成的明确synthetic事务/原包；UI/OwnedSession仅内存替身，资产/proof/恢复未mock。

失败分支：预先已分点、缺47、unconfirmed、缺99、无真实结束、无原包解释的MP变化、取消额外POST、刷新额外POST。全部停止且没有resync；分配阶段失败零cast，缺证结果快照仍保留。另核固定HTTP顺序/次数和截断raw拒绝。没有首轮测试失败可补造；所有实际日志保留。

scope-01.log/检查记录在root集成前证明公共源未被本agent改写、原函数逐字保持。root随后复制四文件并仅将T1434 fixture历史读取从var实际report改为已提交docs/evidence/t1422-single7-actual01/report.json.gz及原raw，解决fresh clone输入依赖；本目录保留原冻结副本，不伪装该后续差分已用于本次20项。root另报集成新16项通过。integration-byte-check.json只证明root当前driver/new driver unit与本候选逐字同，并再次核原41定义保持。

## 根外壳短审

见root-review.md：发现业务候选先proof后保存缺口，root已修先留unvalidated；4纯方法例首轮通过。最终root源码SHA与边界在该报告和root-checks.json。未执行根入口/attest/服务。

T1435-single7.patch用于从原文件增量加入driver和新unit；root已集成时不重复应用。没有默认全回归/正常浏览器/实际施放或保存结论。完成停止。
