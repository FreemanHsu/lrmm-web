# T1613 — 固定877到slot2下一fresh完整资产桥候选

交付 `reentry_assets.py`。公共代码未改，无现场/网络/SQL。`load_reference()` 重读固定 SHA 原件并重放实际877；`compare_fresh(fresh, rows, *, current_start, current_fresh)` 只验证一份新鲜057完整entry，不授予登录或业务权限。root仍负责认证/角色归属、源部署/租约/当前offline连续性和877之后无未声明slot2操作。

## 实际前像已核

固定 `var/t1444-completed01/report.json:completed_before_close`、完整 `packets.ndjson`、root-audit、released lease，并绑定 `var/t1449-selected-save01.json`/released lease。actual877的完整原66/6×67/68/43/44/4A/46由当前 `single7_assets._replay`→`counter_learning_assets.entry/current` 解码；26捕获行中46按原严格双捕获规则合为一事件，不泛化去重。最后bridge_ms之后该epoch尾 **0条**。

旧877原66主人MP8/15、随后原BD升9，末态HP73/73、MP9/15；Lv20/XP65639/base65136/next81751、free74/budget4、GP7978624、SP3、057/(88,111)。完整六技能1/2/8、2/1/3、3/0/0、4/0/0、7/1/5、8/0/0。实际T1449七行仅证明GP/SP/六技能所选字段已读保存，不宣称宠、库存、位置或生命全部SQL保存。

六口袋当前 variant 均0、budget均3，无active：

|口袋|resource|Lv|HP/max|MP/max|
|---|---:|---:|---:|---:|
|0|269|16|6/116|26/33|
|1|208|20|182/182|58/58|
|2|208|16|121/121|35/35|
|3|341|38|606/606|74/74|
|4|327|38|699/699|68/68|
|5|278|35|610/610|65/65|

特别是口袋1已经20级，口袋5已经variant0/满生命，不能沿用T1019旧死宠/等级前件。当前完整库存18行、主人装备空；8326在袋0×1/duration10800，8593袋1×97，8115袋2×7；六宠三装备槽全部完整保留，原字段及120B在 `actual877.json`。该文件是原始公开状态投影，不是新现场。

## 比较语义

1. `load_reference()` 的 PINS 六原件必须精确匹配。root接受绑定report/raw，原lease released/offline878；T1449原proof_pins链接相同四个关键原件、console退出/匹配/源稳定/离线不变，并且其真实七行等于此877前像。没有执行任何所选查询工具。
2. 新epoch必须前向；新完整entry须满足现slot2/type0/057/六口袋、完整技能/任务/44、无战斗/业务pending、唯一当前owner位置、effects完整空。原map66/68/六67/4A/46/43/44及原包计数全部核同；无移动/施法/经济，仅初始100/105与既有有界空heartbeat。
3. 新66主人整行只排除entity_id后，必须等于**877完整重放末态**。HP/MP、cell、budget、全14stats/free/XP/level/外观/GP等均严格；例如新66 MP8后来BD补9，仍拒。新66必须MP9，之后只接受真实同entry自然BD单调且不超max；未知BC、扣费或缺包拒。新entity允许改变，但当前effects/latest必须实际绑定该新entity/entry。
4. 复用 `_protect(..., cross=True)` 核全库存、技能/SP、任务/44/技巧、主人非vital和完整六宠；每份新PetView先由自己真实67独立校验。六raw120B仅 `matches_transfer_record` 既有96..99例外，地址/身份/其余116B含HPMP/XP/装备/时长全部严格。例外列表在结果逐宠输出，不把新版raw改造成旧raw。
5. **本角色没有可自动扣减的已证timer集合。** 8326未使用、在袋duration10800，不属于既有T489计时白名单；其余库存duration0、主人装备空、六宠装备duration0。所以当前最小规则是全部duration精确相等，无需以长离线墙钟补偿。候选没有借用slot0九timer特例，不允许8326减少、归零、删除或新增timer；如未来真实不同，立即停止保留候选，另核明确来源后再决定，不能把“经过很久”当依据。
6. 当前真实时钟 `{utc,monotonic_ms}`：两个UTC必须+00:00，当前0..180秒且UTC/mono误差≤1秒，完整raw前缀和snapshot在当前时窗内；旧报告结束≤新开始。**旧离线间隔不塞进180秒、不假造原snapshot时刻**。旧唯一68采样时刻单独留证，仅为来源，不用作宽容timer的伪时钟。该180秒是本次新鲜读取预算，不是自然回复/到达/保存协议。

函数不消费或修改原快照/rows；返回 `persistence_verified=False`、`global_vital_rollback_resolved=False`、`authorization_granted=False`。本候选仅新fresh，不含重复observe/recover或新登录driver。后续普通成长要在root接受的新完整前像上单独启用对应守卫，不能用此零业务守卫忽略战斗变化。

## 有限检查

`.venv/bin/python -B var/t1613/check.py`：实际877完整重放/零尾通过；16个明确synthetic未来entry例通过。正例新entity+真实合成BD自然升、仅raw96变化；负例原66低MP被后BD掩盖、无证高MP、原包与公开值一致的GP/budget变化、非源宠完整raw非局部/生命变化、缺67、额外袋项、8326duration变、旧技能/SP/44变化、额外业务写、时钟漂移。输入逐例保持不变。无新actual或未来通过声明，日志首轮通过，没有需要删去的失败。

`source-sha256.json` 固定本轮实际依赖字节；candidate.EXTRA只是直接复用点清单，**不是root执行的完整传递闭包**。root若安装，应把这些纯模块实际import闭包及本candidate/固定证据纳入其正常sources/pins，不能把本16检查代替认证/源完整性审计。原T1444实际来源仍依原tar/当时source map，当前模块只作为本次独立重放工具，不追认历史执行hash。
