# T1171 · T1170 root封装有限审查

结论：首次读草稿发现3项具体阻断，root已修；当前有限范围未发现新增阻断。15项AST/纯本地反例与修后检查、6项正常关闭mock检查通过。此结论不验收尚未就绪T1166 flow，也不代替helper整体回归、部署attest、真实原包与实服；没有执行prepare/execute或导入任何root wrapper／未就绪模块。

最终草稿 `var/t1170_root_runner01.py` SHA256：
`7bfc4f17e9988eeb6950c8d74a672cf942ab6ee72a490d6bd2a20916c0f3e210`。
已执行行为探针源SHA `125ab252d9a038d9c93e23d1cf9eb3ccc21f902186f4b1590d97771e6eab4ea7`；最后仅sources拼接增加 `assets.EXTRA`，逐行diff确认没有行为方法变化。`wrapper-read02.py`为三项修复后的完整可读快照；首次读原草稿未先保存完整SHA，因此不伪称拥有首次整文件冻结件，原三处反例表达式和输出在probe保留。

## 原三项阻断与修复

1. **返回原B0被截断。** 原 `snapshot_rx_prefix(s,packet_rows(...))` 只保留目标s.epoch，删掉旧epoch的真实B0；原 `return_proofs` 要见旧B0才接受新66/68，故正常返回和失败cleanup都无法认领。当前先safe_rows，分别验证旧／新epoch时间合法有序，再取两epoch且不晚于snapshot的原顺序行；不会删除旧B0。`packet_rows(raw,offset,end)`原签名确实三个位置参数，无参数不兼容；它仍要求普通非symlink、8MiB、边界换行。
2. **完整snapshot不能用API strict_equal。** 原比较record.before／after及records历史前缀调用 `pet_summon_session.strict_equal`；它拒绝float，即使真实T1149 steps[10].state深拷贝也比较失败。当前独立 `json_equal` 允许finite float且canonical JSON类型/值精确，bool/int、int/float、NaN/Infinity、epoch改变仍拒绝。包含完整快照的三处均已替换。当前三类纯operation（ReturnScrollUse、OrdinaryPurchase、EquipmentEnchant public）只含协议整数/布尔/字符串/None及其容器，无桥接时钟float，请求体与纯operation继续strict_equal正确。
3. **旧epoch／旧retry teardown漏启动清理等待。** 原watch仅retry增加触发，状态在旧epoch旧retry/reconnecting时直接进入Base.close在线exact而失败，可能错过后续自有重入。当前retry变化或非online建立cleanup-only，唯一例外是acquire当前返回／003过门anchor、同retry、epoch+1且phase=transitioning的正常B0；旧reconnecting进入auth_progress支持的first-1分支。后续只读40s等完整认证再adopt并close，无新增业务／resync。

## 发送、anchor与资产边界

- 双层检查仍在：write预检使用无新UUID的reviewed body，guard dispatch再核完整UUID／当前快照；真实OwnedSession.guard独立核armed精确body、唯一ID、source_hashes，先保留请求再continue_。acquire最多72move、1return、2open/2close、1buy且≤2500GP；prepared零移动/采购/回城、1enchant、1completed resync。角色0/arlen、地图范围与phase来源明确，不放行setup或旧875模式。
- 新 `return_anchor` 不在旧Base.guard回滚字段中。探针实证：继承层abort时它会残留，但无真实requests记录；实际return_transition第一道唯一精确body匹配门拒绝，不能凭残留anchoradopt或消费。普通同entry失败仍可正常close。进入continue_后即使抛transport异常，request和anchor均保留，符合may-have-sent不可回退。当前不需要为了这一字段扩公共Base或增加重试逻辑；不要删掉唯一requests核对。
- ownership_anchor仅在已认可回调后更新，自动watch只能认领已有自有连接并锁cleanup。phase正常B0例外不授予业务或最终归属；真正返回仍要原return receipt/proof、公共epoch+1、retry不变、1B0/8×67及66/68/43/69计数、B1与端口／handoff链、角色和entry代次完整通过才能adopt。非正常落点不延伸路线，flow应按合同保存停止；cleanup可认领已证实际返回再关。
- receipts前缀不可改、完成回调必须新增恰一项，before／after整像精确等同调用参数，operation必须当前公开confirmed、非prior_session，和唯一实际POST request_id相同。然后纯asset helper再次重建并验证完整收据，才归一副本。helper失败不妨碍已独立adopt的own close；cleanup hooks只做ownership，不调用业务asset gate补证。
- T1167现主库签名 `asset_observation(initial,previous,state,receipts)` 与封装一致，收据项精确kind/before/after/receipt；模式／最多两笔、顺序、全快照资产、九timer在该helper内守卫。此次只核接口与边界，未重跑其12tests或宣称完成T1166兼容。
- 完成态resync必须已有唯一enchant记录、唯一C3、当前同收据、未用resync_stage；真实Base.state收集auth_progress，recovered/cleanup必须accepted latest_state完整binding后adopt，新尝试与旧公共epoch不混用。返回保持原attempt，恢复换到新attempt，logout所要求last_close相应不同。

## 关闭mock实际范围

`close_probe.py` AST提取实际RefinedOwned／RootOwned方法与真实auth_progress，未import wrapper；以显式内存替身替代文件读取／raw proof生产者／网络write／save，未替代root exact、return transport/counter门、recovery latest_state binding/adopt和最终normalclose断言。

- 正常return before public90/attempt88 → after91/003，认领后唯一logout → offline92且last_close88。
- prepared完成态恢复前public90/attempt88 → 实际auth_progress接受91/retry1/057 → 唯一logout → offline92且last_close91。
- owned=false不读取state、不写logout；当前map/entity/entry任一不符均在logout前拒绝。

这不是raw66／85／B0解析实测；mock把wire proof当已验证边界，真实原parser应在root实际与flow/helper验收中核。probe.py另保留3个原失败条件（作为预期反例通过），修后clock/json/teardown与anchor abort/continue例外验证；合计21有限检查，本轮未机械运行整套。

## 冻结与权限边界

prepare/execute沿原local核源／cache／manifest／HTTP／PID-start-cwd等，wrapper另核SSH四回环forward；本审只读其代码，未调用上述实服查询。lease要求owner/mode/slot/PID真int、预算精确、UTC时长900/600、issued=attested且新鲜120秒，执行源/部署/runtime/wrapper/envelopeSHA绑定。Sources包含全部browser、flow额外、assets.EXTRA、两旧envelope/auth/filter及配置报告证据。主库后续集成T1166需由root重新冻结来源。

main先记录close结果、root_action_required和结束UTC，raw归档上限32MiB，finally关闭浏览器。raw归档失败可能导致尾部source_hashes_stable字段不落盘：此时不得将报告视为完整验收，但正常close记录已先保存；本次不扩成新清理框架。任何根回调／资产／协议异常均保留failed，不重试经济动作。

产物：`probe.py/probe01.log/probe-result.json`、`close_probe.py/close01.log/close-result.json`、`source02.json`、`wrapper-read02.py`、本REVIEW及最终source/产物SHA。所有输出仅 `/private/tmp/t1171-review`，未写主库、旧树、缓存、服务或.git；未读凭据。完成后停止。
