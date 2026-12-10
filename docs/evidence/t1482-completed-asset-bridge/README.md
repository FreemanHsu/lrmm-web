# T1482 · 已完成主人强击后的零业务重登/一次完成态恢复资产桥

本候选仅纯离线资产复核，无新登录/transport/CLI/鉴权/退出栈。只写var/t1482，未改公共代码或原证，没有新实服/保存/宠物效果结论。基线af15487f。先读取T1477合同与实际报告/root-audit/原包/released；主人实际915→855消费后，原BD自然上升至末快照877，原尾为空。

## 接口和调用顺序

文件 `completed_assets.py`：

- `load_completed_reference()`：只读固定SHA原report/raw/audit/released；复用T1475与已集成T1473，同一真实proof及完整在线快照逐次重放，核末尾与root实际审计一致。返回下述构造参数，无现场调用。
- `CompletedOwnerPetAssets(previous, previous_rows, *, tail_end_ms, previous_interval, receipt)`：previous是实际末完整快照，rows为对应完整entry原包；tail单独派生，不能伪造后续完整快照。**receipt为原public receipt**，即report.owner_pet_positive_receipt['receipt']，不是完整proof。
- `bridge(fresh, rows, *, current_start, current_fresh)`：仅一次新零业务fresh。时钟pair精确`{utc:带零偏移UTC字符串,monotonic_ms:同host实际bridge clock}`。new entry必须完整新66/八67/68/43/44/4A/46，返回完整资产映射与逐宠HPMP债务。
- `observe(state, rows, requests=...)`：只核同entry零业务自然上升。bridge后须先observe同一个fresh；保留真实login/select两行，不清空或补写请求。每个后续快照保全资产和原计数。
- `recover(fresh, rows, *, old_rows, old_end, current_start, current_fresh, requests)`：唯一实际完成态resync；old_rows包含上一个已observe完整快照之后的全部真实旧代尾；requests恰login/select/resync，resync body仅旧epoch。成功后内部先observe新fresh，随后可继续observe。
- `tail_proof(last_verified_state, rows, *, end_ms)`：复用T1475尾审；返回天然BC/BD派生值，不称完整新快照，不改原数据。

典型组合：

```python
assets = CompletedOwnerPetAssets(**load_completed_reference())
proof = assets.bridge(fresh, raw, current_start=start_pair, current_fresh=fresh_pair)
assets.observe(fresh, raw, requests=report['requests'])
# 正常只读快照/刷新时继续observe；无任何cast或其它业务。
# root发一次已授权完成态resync，并由既有认证恢复链核归属。
proof = assets.recover(recovered, new_raw, old_rows=old_raw,
    old_end=observed_close_pair, current_start=observed_close_pair,
    current_fresh=recovered_pair, requests=report['requests'])
# 正常close由root；最终尾审另存，不作为新快照。
```

## 时间与认证前件

root负责同账号唯一执行者、fresh归属、原source/lease以及normalclose。旧880 online interval固定为原报告实际clock_start/end；current_start/fresh必须实际同host UTC/mono一致，current≤180秒。一次resync及最后尾仍在**同一新phase180秒**内，不因新entry重启预算。

恢复时，Standalone并无单独closed SSE。root将保存首次看见exact origin_close完整、且尚未新66的完整HTTP状态快照，使用其真实bridge_ms和本次实际clock_start UTC/mono映射形成old_end/current_start。它是保守观察边界，**不是精确socket关闭时刻**。全部旧尾必须≤该界，新66必须≥该界；两实际online窗口相接且不重叠。若未采到前66关闭观察、归属不明、旧尾晚于边界或新66先到，停止恢复验收，只交root正常cleanup。不能拿pre-resync时刻假充旧尾结束。

跨entry的entry_generation只要求真实正局部代次，不要求全局增加：历史866为24，而实际880为4。epoch必须前进、新66和完整entry绑定，root独立认证新上下文。报告保留两代次；同entry仍严格不变。

复用T1417 `_partial_time`（两实测online区间与当前180秒）、`interval_budget/compare_inventory`及T1413 `_duration`。不调用/改写其三活动900秒native入口，也不移除任何旧门。长离线墙钟只进入已知type2原68 timer比较；type1装备及active543三3709仅两已证online窗口上界。九timer必须全部存在，expiry/增加/其它字段变化拒绝；不会以长墙钟扩大type1。每段同entry timer依T1475精确不变。

## 资产与已知生命债的有限区别

完整player与GP/SP/XP/skills/quests/44/synthesis/库存装备保护。新66主人十四stats、cell、budget、free_points、经济、效果等必须与旧末完整+真实天然尾保持，只有entity按已认证新66换代。map_entry没有host派生hp/max_hp键，仅在验证旧镜像等于原14stats后作字段形状映射，不删除stat值。880末MP877不能直接变满915；只有新66保持877以后真实BC/BD自然上升才可解释。出现不同new66即失败关闭，不能称已保存/修复。

八宠逐个比较，地址、资源/性别/XP/name/variant/synergy/十四stats所有非HPMP字段、装备/数量/身份字段保持。三个active的原budget现已0，严格0→0；**没有旧3→0继承桥豁免**。五口袋宠全部decoded保持，只允许既有96..99封包局部字段变化。

三个active跨entryHP/MP由旧尾值、真实新67原值、当前entry真实重放值分别报告。允许已知债的差异不叫自然增长、不归因技能、不称保存；新67与当前宠都必须存活且数值有界，maxHP/maxMP和其它stats不放宽。原120B比较仅允许当前HP/MP字节82..85、既有96..99及三duration字段；非生命/身份/61budget/92字段绝不通配。new66之后每只宠的实际BC/BD再经真实生命周期逐包验证，只允许自然上升，避免把一次下降再升回隐藏于末值。

原一次强击历史可为None（没有进程内历史）或**原完整public receipt加prior_session=True**；不修改epoch/request_id/target/generation/MP/result，不以恢复补新ACK。进入每个新entry后该历史按原样保持。候选不对宠内部effect状态、收益、结束、Windows或长期保存作判断。

## 复用与有限检查

复用T1475 `OwnerPetPositiveAssets`的完整same-entry重放，只将其HTTP预算函数绑定到本类明确zero-business模式；cast始终None。所有原资产/自然BCBD/120B/计数/heartbeat门不变。没有复制新认证，没有使用slot2六口袋CompletedSevenAssets。

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1482/check.py`：check04六组通过。原880实际完整重放单独通过；新900/901与未来时间/原包全部**明确synthetic**，真实PetLifecycle/原模型/helper组合。覆盖长墙钟不借900native门、零业务新entry及一次恢复、逐宠MP债报告、主人new66无凭证满MP拒绝、非vital/budget/未知原字节/GP/技能/timer反例、同entry天然BD、额外send/重复resync/坏时钟/篡改历史拒绝。

原失败完整保留：check01初建PetLifecycle.last_sequence=None，初始本地重放序号现用0起（非真实skill_rx_seq）；check02 raw66无host hp/max_hp镜像字段造成形状误比，改为先核镜像==原stats再比较原66完整字段。修前源码/测试已分别保留。generation review发现的原假设及修前源码保留；合成未来代次现固定4，避免用假递增测试掩盖真实作用域。

`source-pins.json`列实际导入纯源码及本任务所读原report/raw/audit/released/合同，`sha256.json`列产物。root仍须最终冻结执行闭包、当前所有权和实际时间；纯检查不代表任何未来fresh成功，不改变原actual。
