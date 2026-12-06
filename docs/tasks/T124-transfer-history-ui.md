# T124 自动恢复后的只读数量转移历史 UI

以 `78c1e40` 为分派基线，按 `docs/CONTRACTS.md` 最后 T124 实施契约完成独立前端投影。仅修改 `web/inventory-transfer-ui.js`、`tests/js/test_inventory_transfer_ui.js` 及本任务单；公共后端、根文档与集成由 root 负责。本任务未提交 commit，未联网、未操作游戏或 SQL、未读取凭据或生成缓存。

## 实现

UI 增加独立 `previous`，只在 `sync` 读取并深拷贝 `world.inventory_previous`。它不写入 `operation`、`flight`、`shared`、选择或锁，亦不修改背包。只接受包含 `original_epoch`、`prior_session`、`operation` 三字段的对象：`prior_session === true`，原 epoch 为非负安全整数且严格小于当前安全整数 epoch；内部 operation 必须符合既有普通3704拆分/合并完整记录与数量约束，状态只允许 `unconfirmed` / `conflict`，request ID 满足网关现有 1–80 位字母/数字/下划线/短横线约束。若 operation 自带 epoch，必须等于原 epoch。

`ready()` 完整屏障通过且没有当前转移操作时，状态区显示此前拆分/合并的槽位、数量及“此前操作未完整确认；当前背包已重新同步，请核对后重新选择”；冲突历史明确说明结果冲突。提示同时说明不会自动重发、也不表示成功。当前真实转移操作及其终态优先展示，历史副本仍独立保留。历史不会解除当前技能/商店/库存/拾取等已有锁，也不会自己增加锁。

`clear()` 清除历史及其提示，等待后续完整快照重新恢复；新快照的 null、缺少字段或坏形状覆盖为 null。浏览器新建 UI 实例也能仅从快照恢复，不依赖 localStorage 或旧页面内存。历史不接受事件更新；旧 epoch/stream 仍按原守卫拒绝，已归档 request ID 的库存事件在没有当前同 ID 意图时亦拒绝，防止旧事件被包装成当前 epoch 后制造新操作。历史不会请求登录、刷新或重发经济意图，也不倒填 ACK。

## 离线验证

`node tests/js/test_inventory_transfer_ui.js`：**36 groups PASS**，原有28组保留，新增8组覆盖：

- 自动恢复后的独立历史、真实快照数量、零额外请求，以及旧 HTTP 的四类结果。
- 新页面从快照恢复 split/merge 与 unconfirmed/conflict 历史，快照输入与本地副本相互隔离。
- 新选择不受历史阻塞，新当前请求和确认终态优先展示。
- 恢复后建立新请求，旧 HTTP 拒绝/网络错误及旧 SSE 不替换新 operation/flight，不触发额外刷新。
- 旧/当前/未来 epoch、旧 stream 与伪历史事件不能修改历史或伪造成功。
- bool/string/小数/负数/当前/未来/不安全 epoch，坏 envelope、非法状态、恶意 ID、错误槽位/物品/数量/模式等均拒绝显示。
- 不完整快照不显示“已重新同步”，历史不绕过既有共享锁。
- clear/ready、重新取得完整快照、错 epoch 快照、null/缺字段清空历史，均无新请求。

`git diff --check -- web/inventory-transfer-ui.js tests/js/test_inventory_transfer_ui.js docs/tasks/T124-transfer-history-ui.md` 无空白问题。

本验证使用 Node VM 与 DOM stub，仅为离线 UI 行为证据；未执行浏览器或实服验证。真实同角色自动恢复链的历史来源、退出/重新登录清除和未知归属过滤由后端契约保证，前端不推断角色或操作成功，也不能将本测试等同于 T118 实服恢复历史显示验收。
