# T466 仓库开通与扩容纯确认模型

2026-12-07，分支 `codex/t466-storage-purchase`，基线 `8ec5198`。仅新增 `gateway/storage_purchase.py`、`tests/unit/test_storage_purchase.py` 和本记录。复用 T459/T460/T465 已有证据，不追加原版研究；没有联网、API、SQL、账号、服务进程、缓存或公共接线操作。正常地图入口、真实移动反馈、会话/API/UI、跨域经济门禁及恢复验证由 root 组织为完整可玩交付。

## root 接口

`StoragePurchase(request_id, quote, gold, catalog, barrier)`：

- `request_id` 为 1–80 位 ASCII 字母、数字、下划线或横线。
- `quote` 严格为 `{current_state, price}`，是完整报价内容投影；不接受附加 `request_id/action/kind`。root 从当前已验证报价提取。
- `catalog` 严格为 `{unowned, pet_capacity, item_capacity}`，由 root 从同一有效会话的完整目录提取；本模型不接收或验证仓库内容、目录 revision/epoch 或完整性标记。
- `gold` 为已确认的当前携带金币 u32，必须不少于报价；不是仓库金币。`barrier` 为实际写入保护回调冻结的非负整数接收屏障。所有整数拒绝 bool、浮点和字符串。

首批仅接受下列已知关联，不根据未知报价或容量猜测新规则；state5 已满级，不构造购买。服务器返回 mode3 仍可作为明确拒绝。

|current_state|price|unowned|旧 pet/item capacity|
|---|---|---|---|
|0|1000|1|0 / 0|
|1|20000|0|20 / 20|
|2|100000|0|30 / 30|
|3|500000|0|40 / 40|
|4|2500000|0|50 / 50|

root 必须先取得正常界面的明确确认，再冻结输入并发送一次 F7 npc 01 01。模型自身不发包、不改变 world、目录或余额，不重试，不退款。

`observe_reply(event, sequence)` 接收严格解码后的 F8/03：`{action:3,kind:'purchase',mode,raw_result}`，mode1 必须另外带 `pet_capacity/item_capacity`，不能缺字段或附带其他字段。mode 与 raw_result 必须相等；mode1 两个容量必须与旧目录逐个相等。原版成功包携带升级前容量，新容量在这里反而冲突。

`observe_gold(value, sequence)` 只接收本连接实际应用的绝对 BE，精确匹配 `gold_before-price` 才是扣费证据。未变余额不是拒绝；重复相同扣费后余额幂等。少扣、多扣、增额、第二次下降或扣费后回到原余额均冲突。

两方法共用同一单调递增 RX 计数器，不使用两个域各自的计数器。`sequence<=barrier` 或 `sequence<=最近已接受序号` 忽略，包括旧畸形载荷；同一序号不能同时充当两份证据。新事件严格校验成功后才推进序号，失败抛 ValueError 且不改证据，root 应按未知恢复。可先收到 BE 或先收到 F8，两种顺序都只在双证完整后确认。

返回值：pending 返回 None；其余返回终态字符串。终态锁存，后续即使畸形事件也只返回原终态。root 仍负责终态后的全局资产异常监测，不能将新连接快照或新目录倒填旧请求。

## 状态与 public

- `pending`：证据不全。
- `confirmed`：旧容量成功回包与精确扣费同时成立，仅为隔离经济窗口内观察到的结果，不宣称原生事务ID、持久化或新容量已确认。
- `rejected`：mode2余额不足或mode3满级，且此前未出现成功或余额变化证据。
- `conflict`：容量不符、异常余额，或成功/扣费证据后收到拒绝或未知模式。
- `unconfirmed`：没有部分成功证据的未知mode字节，或 root 终结超时/断线未知结果。未知mode保留 raw_result；目前严格 wire codec 会更早拒绝未知模式，root 不能因此判成功。

`finish(status)` 仅允许 root 将 pending 终结为 `unconfirmed` 或 `conflict`，不能外部强制成功或拒绝。拒绝前出现任何余额变化均冲突；错误余额立即锁存 conflict，后续拒绝不覆盖。

`public()` 每次返回深拷贝，字段固定为：`kind='storage_purchase'`、`request_id`、`quote`、`catalog_before`、`gold_before`、`expected_gold_after`、`status`、`reply_observed`、`gold_observed`、`gold_received`、`raw_result`（初始 null）、`capacity_refresh_required`。输入及输出引用与内部证据隔离。

`capacity_refresh_required` 仅在 confirmed 为 true；这是“购买双证完成后必须重新08”的标记，不表示 false 时无需恢复。模型不生成新容量或目录。root 在确认后继续阻止旧目录经济操作，重新发送08并验证新完整目录；未知/冲突则按跨域恢复流程重新核对实际资产，绝不重发旧购买。root 负责目录资产不变、全局共享锁、NPC与距离、epoch/client/地图绑定、关闭和强制关闭、最小等级提示、断线及迟包归属。

## 验证及未验证边界

`python3 -B -m unittest discover -s tests/unit -p 'test_storage_purchase.py' -v`：14 tests PASS。测试为合成离线事件，成功与拒绝使用生产 codec 解码。覆盖五档合法报价、双证两种顺序、扣至0、单证和重复、明确拒绝、拒绝前扣款/成功、升级前容量与错误新容量、余额异常/二次扣款/恢复原余额、未知模式、屏障及旧序号、严格完整输入、畸形输入原子性、终态锁存、无法伪造成功、输入/输出副本隔离。

未验证真实 NPC、等级、真实报价/购买、08 新容量、其他资产不变、断线恢复或持久化；这些仍由 root 的完整功能实服闭环验收。本任务不扩大研究或重复既有会话验证。

## 里程碑清理

实现、证据依据与可复跑测试全部随提交归档，没有仅留在本工作树 var 中的必要产物。交付 commit 后停止写入。root 在里程碑验收并确认集成（cherry-pick 检查补丁等价或实际记录）、无活跃使用及无未保存独有成果后，统一清理此任务工作树和临时分支；不自行删除，不影响 main/当前集成/用户分支，不推送。
