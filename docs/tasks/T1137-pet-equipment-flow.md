# T1137 · 单次正常口袋穿装流程模块

基线 `51e2f0e6`，独立树 `t1137/lrmm-web`、分支 `codex/t1137-pet-equipment-flow`。仅新增 `tests/browser/pet_equipment_flow.py`、`tests/unit/test_pet_equipment_flow.py`、本 task；日志与修前源码保留独占 `var/t1137`。无 CLI、认证、浏览器创建、transport、凭据、租约、服务、实服、SQL、主库或公共源码修改。root拥有外壳与所有实际执行/清理权限。

已读 T1129 完整合同、CURRENT/FEATURES 对应队列、T1120 完整报告/13窗口 source-evidence、现有 OwnedSession/C7/quickbar/tree-handoff 流程及实际模型/会话/UI；模型/会话/UI SHA 与 T1134 已读最终实现相同。已读 T1135 `/private/tmp/t1135-pet-equipment-flow-reuse/README.md`；实际适用 `/Users/jun/.codex/AGENTS.md` 为空。

## 固定接口与职责

`run(owned, raw_path, raw_offset)` 返回恢复完成后的 `before_close` 快照。`owned`复用 root 的 OwnedSession 子类，不改变其 guard/write/auth/close。`current(state)`只校当前完整 slot0/arlen1707/type0/Lv200/map111、八口袋无活动宠、全统计/原origin哈希及权威静止位置；slot0同时核当前 roster，最终选角/所有权由root callback核。当前派生装备/统计不要求等于旧67；同代/全量当前投影另由真实 PetLifecycle 从完整原包前缀重放。

`receipt_proof(before, after, request, raw_rows, events)` 返回精确三证与实际公有收据/SSE绑定。`entry_proof(rows,state)`核真实66/8×67/68/43/44/4A/46、当前完整生命周期；46只接受既有精确脱敏双捕获形状，保存全部原行。`lifecycle(state,rows)`扩展有限事件选择以包含新4E/4C/3D/4B/口袋BC，再使用生产PetLifecycle重放；没有复制投影状态机。`selection(state)`冻结请求七个非ID字段，UUID由正常页面生成并经 OwnedSession fresh guard核验。`budget(state,equipped=False)`只允许本次64/69认证与最多唯一4F，None heartbeat独立有界24，不当业务包。

`owned.pet_equipment_boundary(stage,before,after)`必须严格返回True，调用点与快照名对应：fresh、cancelled、before_confirm、confirmed、reloaded、before_resync、recovered、before_close，统一 `pet_equipment_<stage>`。另保存 `pet_equipment_result` 原终态快照。root负责每点 fresh身份/租约、全部非目标资产与逐段保护、九个精确地址timer、目标收到统计/装备差异和恢复新67的已解释字段；本模块不归一真实资产、不重置duration、不新增timer豁免。

公开 `EXTRA` 列本模块/task/test/合同及九个具体既有 browser 依赖，包含实际递归 import闭包的 owner_weaken_assets；产品 gateway/web 由原 `source_hashes`全量冻结。没有目录glob或新增认证栈。复用 `packet_rows`完整换行/8MiB上界和 `snapshot_rx_prefix`严格同epoch/有序有限时钟/截至当前快照；保留重复原行。

## 唯一正常动作预算

600秒；零移动/NPC/购买/召唤/召回/技能。仅当前袋23普通3709×1、aux四字段0、正u32实际duration；当前口袋5/resource1318/Lv200存活完整源首个开放双零空槽；当前capabilities严格等于可信provider。缺前提即停，不买物、不换槽、不套历史源。

正常背包面板选源/目标→预览/截图→取消零POST→重新选择→唯一正常 `/api/pets/equipment/equip` →真实三证→硬刷新零POST→一次完成后 `/api/resync` →新完整入图/历史收据→返回root正常退出。run内成功路径新增POST精确为这两个，未实现任何logout。未知、部分、拒绝、HTTP超时、跨entry或proof失败均停止；不重发4F，也不通过恢复补旧ACK。自动业务恢复的所有权/异常关闭继续由root外壳决定。

三证要求目标85(mode0清袋23)→4E(口袋5/实际首槽/3709/源实际duration)→BC(actor15/实际14统计及synergy)，各唯一有序、全部字段与完整receipt一致，原generation/origin不变、唯一4F计数。raw本身无绝对skill_rx_seq：三个序号取实际公有收据，4E/BC再绑定 `owner_pets.sequence`、时间、完整pets；85绑定真实inventory_delta完整before、紧接的进度收据与后续owner事件顺序。不会把本地重放ordinal伪称RX序号；不宣称捕获原始4F出站字节或wire事务号。

临时只读包装既有 `worldPreview.live.onEvent`：只保存 inventory_delta/owner_pets/pet_equipment_operation，绑定epoch/stream，最多4096条，不采集认证/token，不新建EventSource。始终调用原callback；finally只在宿主仍挂本wrapper时恢复，不能覆盖宿主后来替换的callback。硬刷新前卸载。

报告字段固定：`pet_equipment_started`、`pet_equipment_fresh_raw`、`pet_equipment_cancel_zero_POST`、`pet_equipment_body`、`pet_equipment_events`、`pet_equipment_proof`、`pet_equipment_hard_reload_zero_POST`、`pet_equipment_recovery_raw`、`pet_equipment_observed`，以及 `normal_logout_owned_by_root=True`、`selected_sql_verified=False`。proof含receipt/raw_packets/sse_bindings/final_sse和序号/发送证据范围。只称三证观察与完成后新入图，不称效果收益、SQL保存或Windows等价。

## 有限验证与保留失败

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_pet_equipment_flow.py -v`

最终 `var/t1137/unit-05.log`：12项全部通过。离线使用历史T1068 route02原八宠/原包作fixture；fresh认证计数、4F成功三包、SSE、恢复包及页面对象均明确synthetic，历史记录不参与任何实际执行准入。测试用真实PetLifecycle/三证模型，页面仅有限假对象验证取消/刷新/未知不重发；另以Node执行实际JS callback包装，验证调用原函数、epoch/stream隔离、4096界和foreign callback不被覆盖。没有启动浏览器/网络或真实流程，未跑完整回归。unit-04同12项通过；最后补核原66并逐包重放实际主人BC03/BD03的14统计，防止fresh基线隐藏未解释统计变化，unit-05同12项通过。

原 `unit-01.log` 10项通过；新增合法非目标口袋BC穿插85/4E后，`unit-02.log` 11项中1失败：driver只按目标三包构造全量owner SSE前像，误漏兄弟projection_revision。修为完整真实生命周期逐段重放后 `unit-03.log` 11项通过。修前flow与test源码分别保留 `flow-before-passive-fix.py`、`test-before-synergy-fix.py`，没有覆盖原失败。

root同时发现测试恢复编码错误地写 packet[92]；修为实际 record[100]/packet[101]，成功BC使用非零synergy23并验证恢复原67正确字节。旧0值夹具未暴露此错误，此项是测试夹具修正，产品flow没有编码或伪造67。`stages`初始化确认仅一处，无重复。

其余覆盖：真实三证与完整形状/序号、错序/源/时长/重复/新entry不能补ACK、缺/伪SSE、完整入图丢包/重复不合并、目标派生current与旧origin分离、非目标被动统计、全路径取消/刷新预算、未知/拒绝/冲突不resync不重发、一次调用锁。仅交付有限commit、原日志及SHA后停止，待root审查集成；T1130旧树保持未动。

## root顺序集成与执行前核验

07f22700已根审并顺序集成b1d51abc；根12窄测通过。root外壳复用当前可配置slot0的T1060认证/双dispatch门/完成后恢复/正常关闭，只新增一次3709→1318业务与完整资产差异。T1138对资产比较24项及完整统计差异增量有限通过；T1139发现自动业务恢复后的退出归属缺口，沿既有T1084精确已派发body+认证/close证明仅清理路径修复，14个实际函数内存案例通过。原失败与标签更正保留，均不冒称实服。root实际导入和338项显式执行源闭包核通过，预执行源码归档evidence/t1137-flow-integration。

只读fresh核验已确认加载51e2f0e6，211后端/274缓存/34HTTP核同、自有网关81017/SSH81016、四回环转发与offline787、零HTTP使用者；无登录或4F。后续执行仍重新核验，再签独占600秒lease；fresh选slot0/111/八宠、袋23普通3709、口袋5/1318及全资产，不使用历史758直接发包。资产比较只归一副本，目标完整BC统计与synergy差异显式报告，生命回退债务不因此关闭。

## 首次真实执行与有限验收

执行源5ff670c1、加载51e2f0e6。788正常取消零POST、唯一4F，实际85袋23清空→4E口袋5/装备0/3709/36000→BC actor15，收据seq16/17/18三证，GP4169084835/目标14统计/协同保持。硬刷新零POST，789完整原八宠/库存/技能任务入图，仅目标原120B装备offset102..105变化，其余七宠原包全同；九库存timer分别减4/5秒，5.073秒累计窗内。五POST均200，790完整正常close789，338执行源SHA稳定，操作权released；真实截图已root查看。无移动/购买/召唤/额外业务，不重放4F。

root02与T1141有限原包/真实模型/7条SSE原journal/实际auth_progress/完整资产及尾包独审通过，322tracked逐字绑定执行commit、16本地/生成源另冻结，211后端绑定加载commit。原件与338执行源码在evidence/t1137-equipment-actual01，独审在evidence/t1141-equipment-actual-review。root审计01用整数API strict_equal比较浮点接收时钟导致误拒，原script/log保持，02精确canonical全proof核同；独审首版误期待4F业务也有认证protocol元数据，原失败保留，仍只使用既有唯一POST+send79计数，不冒称raw出站或wire事务号。实际流程原report是完整observed，不是被改写的失败。

只证明本次普通3709正常穿装/完成后新67/退出；没有经验收益、SQL、Windows或完整长期持久化结论，既有活动宠HPMP回退欠项不变。下一批按T1142正常脱下，不自动重穿。
