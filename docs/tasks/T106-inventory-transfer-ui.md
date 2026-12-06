# T106 普通3704数量转移独立前端

状态：独立模块离线交付，待 root 接线与验收。基线 HEAD 9502dc4，契约为 docs/CONTRACTS.md 的 T105/T106 节；共享工作树中其他任务改动不归本任务。2026-12-07。

## 范围与文件归属

仅新增 `web/inventory-transfer-ui.js`、`tests/js/test_inventory_transfer_ui.js` 和本任务单。没有改动 index、CSS、GameplayUI、LiveConnection、后端、资源或缓存，没有真实 API/游戏/SQL 操作，没有提交 git。普通整叠移动保持原入口；本模块不调用其 API。

仅普通3704，完整记录必须是 slot/item/count/option/option_level/duration/synergy/synergy_level 八字段，后五项全0，count整数1..999。源/目标槽整数0..79且不同。空槽拆分 `1 <= q < S`；兼容3704合并 `1 <= q <= S` 且 `T + q <= 999`。满目标、其他物品、特殊属性、时效、交换均禁用。满包仍可兼容合并；源1个时只允许合并。输入初始为空，严格十进制正整数，不接受空白、小数、科学计数、符号、前导零、布尔或程序传入数字作为输入框值。

## root 接线契约

加载脚本后全局 `InventoryTransferUI`。构造：`new InventoryTransferUI({live, $})`；`$` 可选，默认 `document.getElementById`，仍使用 `document.createElement('option')`。创建实例前准备下列 DOM，标签由根页面提供，原有背包移动/使用入口无需改名：

| ID | 元素 | 建议可见标签 |
| --- | --- | --- |
| inventory-transfer-source | select | 源槽 |
| inventory-transfer-target | select | 目标槽 |
| inventory-transfer-count | input，建议 type=text/inputmode=numeric | 转移数量 |
| inventory-transfer-preview | p/div | 数量预览 |
| inventory-transfer-confirm | button type=button | 确认拆分／合并 |
| inventory-transfer-cancel | button type=button | 取消选择 |
| inventory-transfer-status | p/div，建议 role=status | 操作状态 |

`sync(snapshot)` 接完整 `{epoch,ready,world,last_event_id}`；兼容 `sync(world)`，但完整快照能明确事件水位与就绪屏障。`world.inventory.pocket` 为服务器稀疏槽映射，`world.pets_snapshot_complete` 与 `world.skills_snapshot_complete` 均需 true，且 `live.ready`、epoch、stream generation 必须匹配。snapshot 不发请求。

转发当前 LiveConnection 的 `event(e)`，包括 ready、phase、inventory、inventory_delta、inventory_operation、pet_snapshot、skills_state、skill_operation、shop_operation、pickup_requested/pickup/pickup_unconfirmed/drop_removed。wire 事件必须有与模块及 live 完全相同的 epoch；若有 id，重复/旧 id 被拒绝。父级 LiveConnection 仍负责当前流与来源过滤。`ready` 是 LiveConnection 同步完成后的无 epoch 控制事件；非 online phase/`clear()` 清选择、暂停投影，保留已发请求归属。

模块维护自己的 pocket 投影；不写共享 world、背包、金币、HP 或物品属性。顺序不依赖 GameplayUI 是否已经投影同一事件。`choice` 和 `operation` 公开供验证；`ready()` / `locked()` 可供 root 共享门禁。**root 必须把本模块 `locked()` 纳入其他资产入口的门禁，并在本地提交开始时更新这些入口**，因为从 confirm 到首个 SSE 之间共享 world 还没有操作记录。模块自身检测 world 与事件投影中的 inventory/skill/shop pending/conflict/unconfirmed、pickup_pending，并独立锁住自身未决请求。

可直接调用 `selectSource(slot)`、`selectTarget(slot)`、`setQuantity(string)`、`confirm()`、`cancel()`。这些只是相同 DOM 行为接口。source/target 变化清数量；quantity 变化替换 choice；权威两槽记录变化使未发送选择失效。UI 明示两个槽、转移数量、源剩余、目标结果、两槽总数守恒。所有文字用 textContent。

## 请求与回执

只有显式 confirm 发一次 `live.post('/api/inventory/transfer', body)`：

```
{epoch, request_id, source_slot, target_slot, count,
 expected_source: <完整源记录>, expected_target: <完整目标记录或null>}
```

每次新用户提交生成 UUID；没有自动重发。发送前 cancel 零 POST；发送后 choice 已清空，调用 cancel 只更改本地提示，不能撤销 request。`operation` 与选择独立，结构为 kind=transfer/request_id/epoch/source_slot/target_slot/count/item/target_item/mode/status；item/target_item 是完整记录。

HTTP pending 仅说明请求提交；HTTP 声称 confirmed 等终态不会充当资产确认，只读取权威状态。明确 serverRejected 显示安全字面原因、解除本地 pending；未知异常调用 live.refresh 一次，不重发。服务器 inventory_operation 终态锁存并优先于迟到 HTTP，单个 inventory_delta、地面掉落事件或关闭选择不能把 pending 改成成功/取消。

同 epoch 刷新若仍是同 request pending，保留并重绑定 flight；若断开期间 HTTP 已返回，仅缓存回执，待同 epoch snapshot 后再处理。不同 request、权威终态或新 epoch 不接纳旧 flight；新 epoch 不重放。相同请求权威终态不会被快照 pending 降级。此处是有界的同会话读取恢复，并不允许旧世界回调修改任何资产。

## 离线证据

`node tests/js/test_inventory_transfer_ui.js`：28 组通过。覆盖数量及记录边界、拆1/拆S-1、合并容量相等/源耗尽/满包、精确 API body、零乐观资产变更、取消零 POST、源/目标变化、partial85、关闭后 HTTP 拒绝/未知、SSE 四类终态优先迟到 HTTP、旧 ID/epoch/stream/世界替换/事件水位、共享锁、快照屏障、同 epoch 刷新及断开期间回执暂存。

root 指出的回归已先复现失败再修复：confirm 在飞 → 同 epoch 新快照没有 inventory_operation → 原 HTTP 明确拒绝，旧实现卡 pending。现测试同时验证明确拒绝解锁、unknown 只刷新、断开期间暂存、新 epoch/权威终态覆盖。

`node --check web/inventory-transfer-ui.js`：通过。

未验证：根页面浏览器布局/可访问标签、与其他入口的全局门禁、真实拆分/合并、双85实际顺序、异常恢复及落盘 serial/保存一致性。Node fake DOM 不是原服或真实浏览器验收。root 后续接线和真实操作另行调度。
