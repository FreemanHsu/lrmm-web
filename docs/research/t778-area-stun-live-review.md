# T778 · 群体昏迷单次实服驱动有限审查

日期：2026-12-09。审查基线 HEAD `9826d3b1b90b1e67ccdb176adf5fab879a4ac1ed`；被审未提交脚本 `tests/browser/test_area_stun_live.py` SHA256 `3383be588450d3d327a310d602a3d02215d97589009cc0dba861df21610b0d67`。结论只适用于该内容，不自动覆盖后续修订。

仅只读该驱动、其共享 OwnedSession / prepare_monster_target / complete / writes / stable_assets、T773原证与 CONTRACTS 的 T774–T777 契约，以及纯95/45解码器。没有运行 main/live，没有网络、实服、API、SQL、Chrome或进程控制操作；未改产品、被审驱动或公共 helper。

## 结论与需要补齐的门禁

当前脚本可表达单次有限观察，但以下三项应在 root 执行或验收前补齐。它们是驱动验证缺口，不是产品缺陷结论。

1. **P1：缺少原施法 epoch 的实际98计数核对。** `test_area_stun_live.py:60,64,88–92` 只核取消前后 POST 数、唯一 area-stun POST 和恢复后新 epoch 的100/105。一次 POST 若错误地发送两次98，现有检查仍可能通过；`proofs` 也不计98。建议在 before_cast 保存 `writes`，在恢复之前核原 epoch 所有发送计数仅 `zone:send:152` 增1，其他计数不变；取消同时核发送计数未变。若意外提前换 epoch，标“原epoch唯一98未验证”，不得用新epoch空计数替代。共享 one-shot guard 确实阻止额外/未授权 HTTP 写入，但不证明服务内部只发一次包。

2. **P2：当前 asset_differences 不是全资产核对。** `test_area_stun_live.py:94` 仅比较 `stable_assets`；`live_owned_session.py:30–46` 明确剔除主人MP，也未覆盖 `initial_sections['0x44']` / `synthesis_techniques`。因此不能据此确认恢复后的MP消费/自然回升边界和完整合成技艺字段。前后完整快照已保存，可由 root 直接核对并归档，不必重跑已取得样本；最好在报告补主人MP前值/扣费证据/恢复值/上限，以及0x44与techniques差异。现有状态名 `observed_*_requires_asset_review` 是正确的有限声明，应保留到人工资产验收完成。

3. **P2：共享准备函数把非距离类 selector 断言失败转为移动与恢复。** `test_fireball_live.py:185–205` 捕获所有 `AssertionError`。新 `select` 的配置不符、MP不足、其他玩家可见等断言因此会进入普通靠近+resync，再在轮询中变成泛化超时；不能说这些门禁会立刻终止准备操作。最终施法前再次 select 可阻止在仍不满足时施法，且不存在自动补cast，但错误分类与任务范围仍不准确。建议只对明确“无当前范围内中心”的类型进行有限靠近；配置、角色/资源、其他玩家门禁直接传播。已知效果导致无合适中心也应保持明确原因，不能借重连清除观察标记把它当成没有旧效果。

另一个验收加强点：`terminal` 仅核 kind/request_id/status，确认后 raw proof 仅要求有本人中心95总1和相邻MP下降。建议同时断言 receipt 的 epoch/target/expected、mp_observed/area_observed、raw_result 与名单和已匹配95一致；否则审查者必须从完整快照人工完成这一交叉核对。`server_ends` 收集本 epoch 全部怪物11结束，仅为原包候选清单，不能把清单长度当本次归属结束数。

## 已有可靠行为

- root 显式 `--execute`、正 gateway PID attestation、独立且不可覆盖的输出目录；准备要求空闲gateway和精确自有角色 `arlen1707` slot0。PID仅声明归属，不是驱动内的进程身份校验，仍由root的实服资源管理承担。
- 共享 guard 精确校验 endpoint/body、一次性清除 armed、fresh canonical request_id和源hash；HTTP非200/超时不会重发施法。脚本中仅一处 area-stun confirm，无随机重试或自动攻击/拾取。
- 新selector核完整快照、固定profile、已学11/lv1、MP≥110、主人静止与权威位置；中心活着、id≤1023、静止且Chebyshev距离≤4。其他可见玩家及其宠物被阻止（kind0..3的非自有owner id）；半开 `c-4≤v<c+4` 只用于候选选择和已观察效果避让，不制造95成功名单。不能保证采样后没有其他玩家进入范围，也没有PK实证声明。
- 95纯解析固定11/lv1，原包候选只认当前epoch、source3/本人id、中心4/id；MP只读取本人slot3的BC/BD并寻找相邻扣110。结果名单保留1/14/空和未归属；没有把1解释成效果写入或续时。
- 归属45等待核目标generation与observation target；12秒超时明确记 `end_observation_incomplete`，不重新施法。零个已归属成功对象只记录结束数0，不能提升为已验证45。45不全不阻止既有MP+95施法确认。
- 恢复只发resync，不重放业务；新epoch仅100/105、观察清空、唯一POST检查、正常logout和连接数归零均有门禁。失败也尝试logout并保存原包及SHA；普通异常使status失败，不会被转换成成功或触发经济重试。结束等待仅吞精确既有超时消息，非该消息的AssertionError传播。main对非AssertionError只记异常类型，诊断较弱但不冒充成功。
- 每次输出完整快照、截图、源hash与脱敏原包归档。源码在非logout写入前和最终退出后比较；没有承诺SQL持久化、Windows视觉、随机失败、多人PK或原槽覆盖完整验收。

## 离线验证与依赖指纹

先检查被导入四个文件的顶层仅为定义、标准库/常量与 `__main__` 门禁；随后 `python3 -B` 导入驱动，只调用 `select` 和 `proofs`。合成fixture通过：距4中心、非自有玩家阻止、已观察11阻止、别人95排除、本人相邻MP扣110、混合1/14、空名单、畸形95错误传播。未以这些合成样本替代实服证据。

- `test_fireball_live.py`: `9cae9dcffef10cba2c5720b5dea7e014ab3494e02d339c5ffe7f232a42d2cb1e`
- `live_owned_session.py`: `3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd`
- `test_pet_heal_live.py`: `551af8afab18a0c14da6e73db4b1b5872174ed7e46dced8687e602cc61887787`

本轮有限审查结束；修复、实服执行、资产验收与是否接受有限缺口由root接续。本代理不继续扩大研究或重复既有产品验证。

## 修订有限复核（2026-12-09）

按root指令只复核上述三项及receipt名单交叉核对。最终读取driver SHA256为 `39294e34f2cb035ed602504e37a9d1caf4711dd121f3bf27721d0ca5e9dbd1f0`，共享 `test_fireball_live.py` SHA256为 `bdcd3db518d3046d830c3cd13dea00d1c98ea73aef9eb39382ad3dc6135646cf`。本节是对初审发现的闭合状态补充；初审行号与指纹保留作历史记录。

- **实际98计数缺口已闭合。** `check_cast_counts` 要求同原epoch且整个发送计数字典精确等于施法前仅152加1；取得收据后及恢复前均调用。取消同时核POST数和发送计数。提前换epoch会明确失败，不把新epoch计数当施法证据。
- **资产报告遗漏已补齐；实际资产验收仍由root完成。** 新 `assets` 用直接索引保存完整0x44与synthesis_techniques的深拷贝，缺字段会显式失败；owner_mp单独保存施法前、原包相邻扣费、恢复值和上限。最终读取的max索引为13，本轮未扩大原始stats布局研究，沿root独立核对。脚本仍标 `observed_*_requires_asset_review`，没有把记录数值等同资产核对通过；root须据本次实际结果检查消费/自然回升边界和全部差异。
- **新area路径selector错误分类已闭合。** driver明确传 `recoverable_selection`，只有精确NO_CENTER可进入有限靠近；配置、MP、其他玩家、主人位置等失败直接传播。已观察4/11另设不可靠近恢复的明确断言，避免已知效果被当作无中心再重连清除观察。共享helper初次选择与准备后轮询两处均应用回调；未传回调的旧调用保持旧行为，本次不扩大到旧驱动全量整改。
- **收据交叉核对已补齐。** request_id/kind的终态筛选之外，新增epoch/target/expected核对；confirmed要求mp_observed、area_observed、总result1，并以有序kind/id/raw_result投影精确匹配本人/中心/技能过滤后的原95名单，同时要求相邻MP扣110。空名单、14、未归属对象仍保持原语义。

本轮仅重跑已确认inert导入后的新增纯函数合成fixtures：同epoch唯一98通过，换epoch、双98和无关发送均拒绝；仅NO_CENTER可恢复，玩家/配置/MP/已观察效果均不可恢复；0x44和techniques保留深拷贝。复核期间root把assets从可选get改为必需直接索引，并将MP max从9改为13，最终对应代码已再次只读确认。无live/main/网络/API/SQL/Chrome/进程控制操作，没有修改公共文件。

本次未发现这四项范围内的新阻塞；真实样本、完整资产读数、45欠项、PK/覆盖/随机边界仍按原有限声明验收，不因驱动复核通过而标完整复现。复核到此结束。
