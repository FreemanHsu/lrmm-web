# T1138 · 装备资产比较离线独审

结论：已审版本对单一 bag23/3709 → pocket5/resource1318 的比较副本归一范围未发现错误放宽；24 个有限检查通过。目标 BC 生命变化的报告缺口已报 root，root 明确实际 BC 的完整统计属于结果证据，不预设禁止下降，将补充完整变化记录。该补充尚不属于本目录冻结版本的验证结果。

范围：只读主库 `var/t1137_root_assets.py`。夹具为历史 `var/t1068-route02/report.json` 的 `entered_111`（epoch758），仅用于离线合成，不是本次执行 baseline。真实 PetLifecycle 从八份原120B重建，完整公开行核同；真实 PetEquipmentIntent 接收合成85→4E→口袋BC并生成 confirmed 收据；随后用 PetView 解析合成新67。没有网络、浏览器、登录、游戏操作、主库改动或共享缓存写入。

## 核验结果

- 正常同entry目标派生与跨entry新67通过；完整输入初始/前一/当前快照及 receipt 在所有检查后保持逐对象相同。
- 当前 GP 减少、非目标宠统计变化、源袋重现、额外库存、错误 bag/pocket/equipment slot 或 generation 均拒绝。
- 目标恢复原包 offsets 0/1/30/61/90/91/92/95/101/108/119 的单点变更由原 parser 或独立比较拒绝；99 的跨entry局部变化通过。已观测 stats62..89/synergy100/目标6B装备区仍必须完整 decoded 与确认结果相等，allowed-offset 集合不是任意字段变化许可。
- 一个已登记的九项库存 timer 合法减1通过；timer 地址还由 TIMERS 二次限制，bag23源不在该豁免内。
- 正常恢复先核新67完整公开投影，再核 decoded 全等和120B变化范围。源初始整行也重新由原67解析严格核同。归一只作用于 deepcopy，实际快照及原包未被重写或冒充新收到的原67。

## 已报发现及 root 处置

当目标真实 BC 的 HP 下降、receipt 与当前派生行完全匹配时，当前版本允许通过；返回 `vitals=[]`，target 字段也没有 stats 差异。这符合“用实际 BC 证明结果”的准入选择，但事实在专用资产证据中被隐去。probe 的最后一项明确复现此情形。

root 已确认不预设禁止此装备结果中的统计下降，拟在 target 证明添加 before/after 全14stats与synergy、逐字段变化、HP/MP下降布尔，并明确仅证明“实际 BC → 新67一致”，不证明长期保存或修复既有生命保存债务。建议保留这段报告限制，而不放宽任何非目标统计、原包或库存比较。

## 使用前置与边界

该模块不是独立认证或 receipt 真实性验证器：真实原包→receipt/SSE序号绑定、同请求/entry/profile/当前epoch真实性由 flow/root 已有守卫承担。`receipt=None` 分支是旧全资产检查，不单独判定候选是否合法。前一快照应来自已验证连续边界；root 仍须保存每份完整快照，不能仅依赖最后状态相等推断期间没有变化。

当前目标的主动3D时长变化、其它同entry目标被动变化不会被普通九库存timer规则豁免；其结果与冻结 receipt 不同会明确停止。未增加新例外。owner被动回复/库存时间范围沿既有比较器，未重研其全部历史语义。

原失败保留：`probe01.py`/`probe01.log`/`report01.json` 的最后诊断错误地把原正常结果作为修改后 HP 诊断的 previous，严格前像检查因此拒绝。改为相应初始前像后 `probe.py`/`probe02.log`/`report.json` 24项通过。这是探针前像错误，不是产品故障或被放宽的守卫。

执行源码冻结为 `root_assets_reviewed.py`；SHA见 `sha256.json`。root后续补充报告字段应按新源码另行记指纹，不把本冻结源码称为补充后的已测版本。

## root 统计证据增量复验

root 随后仅在 `verify_target` 添加 `observed_target_delta`，没有改变任何准入或归一条件。新源码独立冻结为 `root_assets_revision02.py`，初版原件不变。`probe_revision02.py` / `revision02.log` 对新版本复跑24项，并额外断言：同entry与恢复均携带相同完整 before/after14stats；changed_stats 精确；HP/MP下降分别真实标记；source、vital_rollback_resolved=False、benefit_verified=False 保持；修改返回的统计数组不影响原快照。全部通过。

因此前述报告缺口已在这次有限修订内闭合，无新阻塞。`report02.json` 为新版本结果，`report.json` 为初版结果，原探针失败01继续保留。不扩大到实际执行、长期保存或全部任意包序列证明。
