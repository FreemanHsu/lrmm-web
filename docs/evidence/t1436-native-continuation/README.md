# T1436 固定866历史桥与新真实A/B边界候选

只提供可导入纯helper，未执行W1/native/回收，无新实服结论。代码冻结为continuation.py，旧T1411/T1413/T1414/T1417源及900秒门完全不改。root仍独占认证、现场/源/租约/用户界面和所有业务操作。

## 文件与来源

- continuation.py SHA `dabb7e84436619a338c12db7ead6ac331cb949afbf105b14b3801c673c329344`。
- pins.json SHA `9198c94f2ce650b079aaf2f032ba1c9644d4dff47e2d8df05cada0a87b74eff8`，代码内固定该SHA。对T1413资产、T1417局部桥、T1414 analyze-budget与duration-source逐个pin，历史866归档和旧native零连接原件亦pin。
- check.py为10组有限检查；check01/02保留合成夹具直接向生命周期送首66前BC而失败，第三轮修正按真实首66边界重放后8组通过，第四轮追加三3709在线和初始67高值不等于自然BD两例，10组通过。没有放宽实现来吞原失败。
- root-review.md/root-review-checks.json是另外请求的T1438 W1草稿只读接口复核，未import/run外壳。

## 确定接口

`historical_reference() -> {report, rows, last, tail, report_sha256, raw_sha256, interval}`

只加载固定866归档：原报告/原raw/根审/released/SHA表/582个tar成员逐SHA，真实两召收据与资产重放，原两条BD尾逐条PetLifecycle派生。last仍原before_normal_close完整快照，tail.pets是另列派生结果、complete_public_snapshot_after_tail=false。原543 HP13136→13146、MP261→271，不伪造晚快照。旧capture严格两行零连接，不能作为A/B。

`historical_fresh(fresh, rows, *, current_start, current_fresh) -> proof`

fresh/rows是新真实slot0/arlen1707/057三活动八宠完整新entry。clock参数都精确`{utc, monotonic_ms}`，UTC必须明确+00:00/Z，有限真数/非bool，新段≤180秒、UTC/mono差≤1秒，snapshot必须落于两锚。根在调用前必须独立证明无未审中间slot0会话；此函数不读取现场/账号/lease。

历史比较只从固定866原68到新fresh建立两个在线包络：原完整866实际start/end和新actual start/fresh。type2用真实长墙钟，type1用两个实际slot0在线段；不将离线或slot2在线算入，三3709同样只用真实在线上限。所有九timer原规则不变。

内部只对固定pin的T1417 compare_entries函数作一次AST时间分支替换：原`expected_active_slots==(0,)`才使用_partial_time的分支，在本独占函数改为调用同一个_partial_time；外部调用固定三活动。函数其余AST原文不变，旧模块全局/函数不变，原三活动900秒比较仍会拒绝长墙钟。此替换不是公开可选的relaxed参数，不能调用它比较任意历史。

完整生命周期、八宠全部身份/nonvital/max/synergy/装备/XP/原120B、owner/全部库存/技能SP/任务/44/预算均沿旧守卫。只有旧866的1/2真实pocket-origin3→新active67 budget0两个已证桥，结果必须恰[1,2]；543须0→0，不能任意budget豁免。活动HP/MP跨entry仅未解决观察，单列tail_to_fresh_vitals，原last快照比较结果和真实tail派生结果分开保留。五口袋仅既有96..99 raw例外。

`seal_w1(report_bytes, raw_bytes) -> sealed`

root实际W1必须符合以下report字段，不修改其原文：

- status=`observed_reanchor_requires_root_review`，errors空，无failure，normal_close_verified/ended_offline/source_hashes_stable均true；raw_sha256对应原完整NDJSON。
- steps各一个fresh_complete和before_normal_close；requests严格login、characters/select、logout三个200，login select_character:true，select严格epoch/selection_id/slot0/name arlen1707，logout空body。没有召唤/召回/其它业务；root仍负责实际auth证明。
- clock_start/fresh_clock/clock_end均真实UTC+mono；observed_start_utc/end_utc分别与start/end.utc完全一致。整个W1≤180秒，所有raw属于该entry并在实际时窗内。
- terminal_state确切offline、epoch=fresh+1、同retry、完整origin close=fresh.epoch/roles login manager zone、无world/latest/pending/zone连接/handoff。

seal会重新调用历史桥与完整idle资产核，尾部仅容许已归属活动宠自然HP/MP BD（范围内、单调），独立保存派生行；有未表示的owner实际尾变化或其它尾包则停，不能伪造后来完整state。输出native_w1_pets来自实际last+真实tail的单独派生行；它不是完整快照。正常close本身不等于保存ACK。

`recall_boundary(w1_report_bytes, w1_raw_bytes, journal_bytes, plan, closure, *, now) -> boundary`

输入都是实际原件。重新seal W1，不接受旧866直接作为新W1。journal≤16MiB完整换行，监听唯一/四固定端口/所有新事件在W1正常关闭后，真实A/B不同Zone、全部连接唯一分组并关闭，原T1414真实observer分析逐帧/原67/BC/BD/双EOF/双writer/计数/无丢失守卫全部复用。

plan保持旧六键：`a,b,a_exit_at_ms,w1_pets,timer_clocks,online_intervals`。w1_pets精确等seal输出，timer_clocks.start精确新W1 clock_start，end精确closure.finished_clock。online_intervals必须是新W1完整实际区间，再A、B各自实际全部connection_opening最早至relay_closed最晚；UTC由新W1 UTC/同host monotonic锚转换，每项source固定`new_w1_zero_business_web`、`actual_native_A`、`actual_native_B`，不夹入离线时间。

closure精确字段：

```
owner: "root"
character: "arlen1707"
slot: 0
game_process_absent: true
capture_stopped: true
normal_exit_control: 342
root_auth_evidence_sha256: 根独立认证证据SHA
ui_evidence_sha256: 根实际正常342安全UI证据SHA
finished_clock: {utc, monotonic_ms}
sessions: [
  {label:"A", zone_connection_id:实际ID, connection_ids:[全部实际A连接ID], exit_clicked_ms:实际时标},
  {label:"B", zone_connection_id:实际不同ID, connection_ids:[全部实际B连接ID], exit_clicked_ms:实际时标}
]
```

这两个根证据SHA只做固定形状/绑定，纯helper不能证明图像/现场/auth内容，root必须独立核实并纳入pins。假布尔声明不是现场授权。每组须含且仅含一个实际Zone，组覆盖全部连接，无额外会话；A等≤120秒、B观察≤30秒（从实际Zone开启计），点击退出至该组全部关闭≤30秒；A所有连接先关闭才能B。now是root当次真实时钟，W1start→now与结束均≤900秒，不能回填过去now。

新增更窄的动作门：在同次A退出前、已识别2035/2034，真实BD index11使MP**较前实际增加**且严格高于此前同A BC的实际最低maxMP，仍≤当时maxMP。输出natural_MP_gates包含原低maxBC、原MP BD及前后14stats。旧analyzer可以仅因首67已高于早BC而gate；本候选不会因此允许回收。旧数字、网页W1值或测试数字不作实际门。

零连接、仅A、无自然门、异常关闭、过期一律不给此recall边界。root正常结束并报告未完成，若之后要纯回收，另立明确有限任务；不复制A作B，不捏造zero-sample边界。输出`closed_real_AB_requires_web_assets`仍不是立即业务授权。

## root后续W2职责

边界通过后，root再核真实原客户端消失/关闭、capture停止、单执行者、源和lease。W2新fresh完整entry通过后，沿旧三活动compare_entries（保留900秒门）比较新W1最后完整快照→W2，原W1 tail另列。intervals为本边界实际W1/A/B三段，再当前网页start→fresh；原68/九timer/type1/2及全owner/nonvital保持。若W1有实际尾HP/MP，不能拿旧完整快照数值冒称退出值，使用seal的tail证据分类。

逐笔沿旧validate_step/positive_lifecycle/原UI和写前门，active0/1/2各最多一次、实际首空0/6/7逐笔重算，源generation/epoch/原件完整，confirmed再下一笔。新W2≤180秒且总窗未过期，0summon/resync/move/economic/cast/item。非源synergy或其它未知变化仍停；不为收尾放宽。沿T1415 close竞态修复及自动恢复仅cleanup，不改认证栈。

## 验证与限制

真实部分仅已归档866/零连接记录的离线复核。未来W1和A/B都是明确合成测试：真实PetLifecycle、原资产helper、NativeVitalsObserver/frame/parser逐包生成，不mock资产门，不冒称有未来实际结果。10组覆盖原尾、长墙钟与短在线、完整68缺证/错stats/GP/budget/额外send、三3709过度扣时、零业务W1及错close、真实observer AB、有67高值无BD、零/一连接、自然门缺失/异常close/到期。原失败夹具/日志留存。

无SQL、网络、游戏、凭据、进程控制、浏览器、服务；不读取研究敏感文件。不修改公共源、旧原件或git。完整source/产物指纹见sources.json/SHA256.json。当前候选只待root验收，不等于native实验或HPMP保存修复完成。
