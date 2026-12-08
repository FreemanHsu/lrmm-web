# T827 · 319 模型与 UI 有限独审

2026-12-09；root 分派基线 `40b516e07fea06f963576756da61e7da61f3749b`。已完成并停止。只写本记录及 `var/t827-review`，无生产改动、无提交；未操作 Chrome、网络/API/SQL、游戏、凭据、进程、配置或共享缓存。root 的 session/shop/公共反馈后续接线不在本次验收内。

## 结论与发现

T823/T824 所实现的 319→201、当前附加 1/1 升至 1/2 子范围，未发现阻断性错误确认、三证缺失补确认或目标门禁放宽。四分支严格对应 T822：成功 1/2、失败保持 1/1、销毁空槽、降级清除为 0/0；不扩至 5910、其他等级/附加或材料。此结论是纯模型与 VM UI 的有限验收，不是部署或实服验收。

**非阻断诊断缺口：875 的异常 result4 不保留到 observed.result。** `gateway/equipment_enchant.py:178` 对固定 profile 收到非 0/1 结果直接设置 conflict，未先保存传入结果；初次收到 `C4 04 00` 后 observed.result 仍 null，已有 result1 时仍保留旧 result1。311/319 的随机路径则保存本次冲突结果。资产结果仍正确锁 conflict，UI 接受该历史，不会误确认、重发或解锁；影响是历史无法直接说明本次异常 result4。此结构原已用于固定 875 的 result2/3，本批扩展到 result4 后仍在。已告知 root，未修改生产；可随公共反馈整合保留此次结果，不能为此阻塞新增覆盖。

最小复现（纯模型、零外部操作）：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B - <<'PY'
import _paths
from equipment_enchant import EquipmentEnchant
from test_equipment_enchant import record
m,t=record(875,4,2),record(201,5)
i=EquipmentEnchant('review',4,m,5,t)
print(i.observe_result({'4':m,'5':t},{'result':4,'target_slot':None}))
print(i.public()['observed']['result'])
PY
```

实际输出 `conflict`、`None`。319 正常升级的四分支不受此项影响。

## 原证与门禁核对

阅读 CURRENT/CONTRACTS 顶部 T823–T824、T822/T823/T824 记录及归档 `docs/evidence/t822-option-upgrade-source.json`。逐项对照源分派、目标条件、消费/结果、降级窗口和客户端消息；归档 13 个窗口的 raw_hex→sha256 全部匹配。这只是归档内部完整性核对，未重读原 exe/表、未重跑原配置研究，也不替代 root 当前配置核验。

- 原 `080a8c86..080a8c9c` 等级减一，结果为零时清 option，随后 result4；模型/UI 的完整 0/0 后像符合本次 level1 范围。C4 4 为三字节 kind0，无目标槽；不接受 result5 或额外目标槽。
- 原正常 1/2/4 顺序为材料85→C4→目标85；销毁含目标清空85→材料85→C4→重复目标清空85。模型兼容六种证据排列并保持重复幂等。
- 875/311 的普通 0/0 目标规则与旧 profile 形状保持；319 只接受完整普通材料与单件201的1/1，禁止5910、1/2、0/0、时效/协同、缺字段/额外字段/布尔数值。旧875单能力和旧两profile快照不开放319；能力顺序/完整内容变化使选择失效。
- 原样目标85只可给已知失败保留分支作证，不能补成功、销毁或属性清除；材料/目标各须自己的实际85。full68/超时结束为unconfirmed并锁存，后续三证不倒填。
- UI 保留精确意图、epoch/stream/owner/源记录门禁、迟到HTTP隔离、已发送取消不撤销及无自动重发。矛盾合法候选可以进入conflict及只读恢复历史，不把它们当确认。

## 执行证据

复用现有专项，无新增展示性测试：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_equipment_enchant test_random_enchant.RandomEnchantTests test_option_upgrade
node tests/js/test_equipment_enchant_ui.js
```

结果 **40 Python tests / 0.040s / OK，34 JS groups / exit0**。前者含原875/311专项及319四分支×六排列×1/2/999材料数、缺证/重复/full68/冲突；后者含旧快照、门禁、缺证、终态、矛盾历史及乱序/跨代/取消。均为纯离线证据。

额外只针对模型与UI接缝，直接导出实际 `EquipmentEnchant.public()`，不自行构造操作回执，再复用现有 VM harness 回放：**44条轨迹、148个快照、20条新epoch只读历史、0 POST，全通过**。包含四结果×六排列、12对矛盾C4、4个full68终止及875/311×201/5910的result4冲突。保存：

- `var/t827-review/model-traces.json`：实际 Python 模型公开回执序列。
- `var/t827-review/check-model-ui.js`：使用现有测试 harness 回放上述序列；`node var/t827-review/check-model-ui.js` 可复跑。
- `var/t827-review/model-ui-result.json`：上述接缝结果。
- `var/t827-review/review-input-hashes.json`：本次模型/UI/专项与T822归档输入hash，避免共享主库后续变化混淆本结论。

## 未验证边界

本次基线 session 仍以 `ordinary_record(t,target)` 验证旧目标，正常319请求尚未接入；T823/T824已明确由root接 `enchant_target`，不把已知待集成项另报回归。root后续的共享写前重核/RX floor/唯一意图、319普通购买与真实9C/BE、公共玩家反馈，应随整合范围核验。

未新增配置查询、真实消费/随机分支、真实拒绝/切点、恢复/重登/保存、浏览器或Windows实测；既有证据不重标为新实测。随机未遇分支、5910升级边界和其他等级仍留原验收欠项。必要接缝材料位于var，清理里程碑时由root按现行规则归档，不能只留下本记录后删除材料。

## root审查与归档

root读完整结论并复跑44轨迹/148快照/20历史接缝，零POST通过。证据迁至docs/evidence/t827-option-review；脚本仅调整repo相对路径适配归档目录。875异常4未留observed.result为既存诊断欠项，仍conflict；本批不据其声称875该异常实服已验。
