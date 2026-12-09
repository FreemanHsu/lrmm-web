# T1115 全体复活确认零POST诊断

根因确认，当前最小修复纯离线复验通过；不涉及实服结果。

## 调用链与实质缺口

`PetReviveAllUI.confirm` 在建立 flight/request 后重绘，然后调用 `gate(true)`。该参数只跳过自身 busy，externalBusy 仍调用 `PetReviveUI.externalBusy`。原后者调用 `InventoryTransferUI.locked`，其聚合 `PetReviveUI.busy`；root接线后旧busy包含all.busy，故返回自身刚建立的锁。最终门清除本地请求并零POST。不是无限递归，也不是服务器拒绝。

浏览器02原报告预览/取消已通过、posts空、确认等待超时、源码稳定、browser/server关闭，与这个确定性回路一致。单组件用例仅替换旧externalBusy为false，虽然禁止了直接读取旧busy，却没有覆盖经真实库存locked的间接返回；这是本批测试盲点。

## 最小修复与边界

当前root公共旧UI将 `inventoryTransferUI.locked()` 改为 `inventoryTransferUI.localBusy()`，并显式加入 `petStatItemUI.busy`。逐项比较原库存locked的聚合owner：除petStat外原old.externalBusy已直接覆盖，其自身one/query/close由调用方旧busy或all.externalBusy独立检查，因此不需要临时隐藏all.busy或新增发包例外。不移除全体最终重核，不改变库存自己的locked或跨操作封锁。

真实 PetReviveAllUI、PetReviveUI、InventoryTransferUI 在相同合成DOM/当前state下构造并sync；只POST为内存计数，无浏览器/网络：

|场景|POST|结果|
|---|---:|---|
|内存恢复旧externalBusy单行|0|allBusy和oldBusy=true，transferLocal=false，transferLocked=true，external=true，自锁复现|
|当前root最小修复|1|同一自身锁下external=false，唯一/all意图发送，HTTP返回后仍保留未决锁|
|独立petStat busy|0|仍拒绝|
|库存自身flight|0|仍拒绝|
|库存自身unknown|0|仍拒绝|
|旧单只payment flight|0|仍拒绝|

检查其它被调用方法：shop.purchaseLocked是自身购买锁，不是shop.locked；其它直接busy owner不回读all外部门。本次只审明确确认自锁，不扩其它业务资格。

## 复现与原失败

`node /private/tmp/t1115-bulk-ui-review/probe.js`。结果probe-02.json/log；源码快照.original是探针开始时已含root修复的磁盘版本，不把它误称原失败源码。探针仅在内存反向替换该单行重建旧回路，再运行当前修复。

probe-01.log保留：首次读文件时root已写修复，旧“预期0POST”的断言实际收到1而失败；这不是修复回归。probe-02明确区分before/after，6例符合预期。没有修改主库、浏览器、HTTP或服务。正常页Chrome重新验证仍由root负责。

核验源码SHA256：
- `web/pet-revive-all-ui.js`: `83267589312a7cd4b549daf3f0fe6e0f993adb9d88d1a914caf9cf3e850b2e93`
- `web/pet-revive-ui.js`: `021391231dcc26c0b918973393884f39bedf5e1876829a01b5371b132410ada5`
- `web/inventory-transfer-ui.js`: `0cc6f041f3ee5719235d45c96cd997f20660fb638a6736f197bc601cdbc038d6`
