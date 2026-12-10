# T1505 · 首次主人7lv5→自有活动0/543候选

仅候选，尚未安装为执行入口、未创建 pins/lease/runtime，未 import/调用 root wrapper、attest、prepare、execute。15项有限离线检查通过；不表示未来 fresh、部署或游戏操作通过。仅写本目录。

## 交付与安装边界

- `owner7_cast.py`：从原 `var/t1477_cast.py` 有限派生；未来安装名 **var/t1509_cast.py**。runtime/lease/out/purpose均T1509。`wrapper.diff`保留完整差分；`make_candidate.py`只是文本生成，不导入外壳。
- `predecessor.py`：固定885证据 loader、严格部署前后数据链、原compare组合。直接使用未改的 `var/t1482/completed_assets.py` 模块级 `compare`；不调用它的旧880 loader/constructor，不调用866历史桥。
- `suggested-pins.json`：已有证据/源码精确SHA和未来必需路径；**不是可执行pins**。root审定并安装后再冻结`var/t1509-pins.json`。pins文件自身由`sources()`纳入source_hashes，不能把其自SHA写进自身。
- `read-source-sha256.json`：本次读过的有限源码指纹。`check.py`、两份日志和`checks.json`保留实际验证。未运行全回归。

DEPLOY固定`var/t1507-deployment01.json`，purpose固定`T1507 reviewed owner7 level5 to own active pet; own loopback only`。这些实际文件目前是否存在不在本次检查范围，不生成替代品。当前候选在缺文件/缺required pins时不能进入现场入口。

## 新前像接口与事实

```python
reference = predecessor.load_reference(ROOT, completed_assets)
proof = predecessor.bridge_fresh(
    reference, actual_fresh, current_actual_rows,
    current_start=actual_clock_start, current_fresh=actual_fresh_clock,
    bridge=completed_assets,
)
assets = OwnerPetPositiveAssets(actual_fresh, current_actual_rows, skill=7, level=5)
run_owner_pet_positive(owned, raw_path, assets=assets, skill=7, level=5)
```

`reference.previous`是原report唯一`completed_before_close`完整885，`previous_rows`保持全部138条原RX，包括884；`actual_tail`是三条BD派生证明，绝不是完整公开快照。原完整宠1/2 MP679，实际尾后696；owner完整与尾均MP915。原67/68、全部八宠/完整120B、九timer、owner与全部资产由既有真实reducer核验。新fresh的owner新66必须等于已证旧尾，且显式要求MP915；不能用880→882的+22当作新容差。

旧在线窗口仅：

- start：T1489 `recovery_close_boundary.clock` = `2026-12-10T16:16:09.108479+00:00` / `2345063471.070875`。
- end：T1489 `clock_end` = `2026-12-10T16:16:13.523608+00:00` / `2345067886.175125`。

该start是首次观察到完整旧close且尚无新66的真实时界，**不是精确socket关闭时刻**。loader核旧884行都在start前，新885行都在其后，尾不越end；不复算884在线时间。新180秒区间与这一个旧区间交给原timer比较：type1有限在线、type2真实长墙钟；没有旧native900秒门、没有扩大timer容差。

原T1494/根审/释放/完整源码tar均固定SHA。loader重放最后完整entry与原三BD尾，对根tail精确核同；完整历史607-member归档复核复用已pin的T1494，不在本项重跑/冒称又独审全部607成员。old880 public receipt来自固定原报告，仅`prior_session=True`原样历史或None可出现在新fresh；不能变成新7成功/新ACK。scope只在比较副本隐去这一已核历史供旧scope复用，真实原report与snapshot不改。

## 网关重启与当前离线

不能硬要求新网关仍offline886。候选核以下实际SHA链：

`T1507 deployment.predecessor_stop_sha256` → `stop-after.before_sha256` → `stop-before.offline_state`。

stop-before的完整稳定上下文（mode/phase/epoch/entry_generation/retry/world/pending/transport/ready/connected/latest）必须等于原T1489 terminal886、完整close885。stop-before/after的自有进程身份集合相同、五端口关闭记录与零gamePOST受核。新deployment必须是自身startup offline、last_close=None；运行前用既有`loading.local`再次核加载源/HTTP/自有进程/离线，并逐项等于deployment startup上下文，避免中间新entry。runtime保留deployment predecessor SHA。root负责实际stop/deploy行为及这些材料真伪，不由本候选伪造。

最初候选直接核当前886的问题已按root指出修正。原稿`owner7-before-startup-boundary.py`、原13检查输出保留；不能把13检查理解为覆盖了当时缺失的重启边界。第二轮15检查含明确**合成**startup887数据正例/链错误反例，不是真实部署。

## 业务与公共复用

180秒；max_owner_mp50；一login/select、预览取消零POST、唯一skill7/level5、同entry硬刷新零POST、自有正常close。zero move/resync/economics/learn/summon；原base.build的start_slot3/business0及cast白名单共同闭合。四个公共入口target/assets/run/proof全部显式7/5。新public资产helper与driver、T1499、原885/独审在source闭包；全部browser `.py`与原认证/metadata/关闭依赖沿原sources方式冻结。执行归档包含原接受证据tar，体积会增大但没有改变原包capture上限。

共享auth/guard、实际dispatch前重核/一次UUID预约、未continue回滚、自动恢复只能cleanup以及close首次观察恢复的race修复均沿T1411 build；未复制新认证/恢复堆栈。错误/过期不再业务，仍允许原正常close尝试；若close超出180秒，报告预算仍失败，不能称成功。

真实当前终态必须有本次独立proof且非prior；硬刷新等待同一request_id，防历史result_observed误满足UI wait。不会等待宠45/BC或造宠效果表；结果仍仅50MP+匹配99双证`result_observed`、`effect_observed=False`。请求是HTTP/发送计数与RX证据联合核验，不能把RX日志说成捕获outbound98。

## root后续审核与尾包

root需完成实际T1507部署/停止链、固定新public源和installed wrapper、生成pins、核当前操作权，再自行prepare/execute。本次不签发任何操作权限。实际before_normal_close后的新尾包仍由root原审计流程单独导出：重放新fresh之后各实际snapshot（实际施放proof出现后才赋`assets.cast`），随后用公开`assets.tail_proof(last_verified, actual_rows, end_ms=actual_clock_end['monotonic_ms'])`；保留原尾行/派生owner/pets，不能制造尾后snapshot。若原包缺失/未知变化即保持失败，不重发。

跨entry主动宠HP/MP按**未改**T1482 compare逐项记录差异，只证明当前真实映射，不证明生命保存修复；全非vital/预算/原120B允许offset与timers仍严格。旧880 tail877→882 new66899未闭合债在新mapping及report明确保留。首次7不做完成态恢复或保存，不证明效果、收益、到期或Windows行为。
