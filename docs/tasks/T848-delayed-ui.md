# T848 · 正常背包延迟药品提示

状态：**隔离实现与离线回归完成，待 root 集成及正常 Chrome/实际流程验收**。共同基线 `b265ffee`，分支 `codex/t848-delayed-consumable-ui`。仅改 `web/gameplay-ui.js`，新增本记录与 `tests/js/test_delayed_consumable_ui.js`。没有联网、API、SQL、Chrome、游戏、凭据或资源缓存访问，没有修改公共文档、index、world-player、LiveConnection、gateway 或既有测试断言。

## 玩家操作与实现

- 点击正常背包药品仍显示角色 HP/MP、加值、上限与满值仍消耗预览；原“使用1件”按钮确认单次请求。等待时按钮文字显示当前约需等待的毫秒数，title 显示原同 ID 使用间隔与跨槽共享提示。没有新调试入口或额外 DOM。
- 新族只认 `ordinary-character-stat-delayed-v1`、合法 `client_delay_ms` 105..966、原普通八字段记录与当前源槽完全相同。能力列表形状、重复同 ID、属性及目标错误均关闭；旧十项零延迟族无新状态字段仍保持原入口。固定候选/原表全量校验与实际配置批准由 T847/root 承担，浏览器不自造候选或按名称推断效果。
- 接收 `world.consumable_delay_state` 快照或 `{type:'consumable_delay_state',epoch,state}` 事件。内外 epoch 必须当前；状态 profile、非负整数等待上限967、最多20个规范十进制 ID 键严格检查。合法 SSE 深拷贝到 world 同名字段；坏/缺当前状态撤提示锚点并关闭新族，但不覆盖最近合法权威字段。旧外层 epoch 事件忽略。
- 提示锚点绑定当前 world/epoch/stream，接收时 `performance.now()` 只递减本地提示。有效剩余为该 ID、容量等待与启动阻塞的最大值；不同 ID 不共享逐项等待，同 ID 换槽不绕过等待。权威 world 字段从不被倒计时改写。
- 同时至多一个选中物品到期 timer；重复绘制不推迟同一期限。到期只调用正常 paint，不轮询、不请求、不更新数量/属性/回执。取消清 timer 但保留本会话接收锚点，重新选择仍计算实际剩余；sync/null、非 online、pagehide 清计时与锚点。旧清除回调以 token 隔离，不破坏新 timer。
- 当前 inventory `pending/unknown/conflict/unconfirmed` 阻止按钮及 useStat；到期不解除这些状态或其他已有共享操作锁。HTTP 仍只产生待确认文字，不更改资产或补 ACK；epoch/stream/world/选择代际变化隔离迟到 HTTP。已有 85/BD 与网关恢复仍拥有资产结果。

## 接线约定

root 已确认 SSE 使用 `state` 字段并负责 LiveConnection 精确 epoch 类型白名单。GameplayUI 自有 pagehide listener；不需要额外脚本、index hook 或新 DOM。正常既有 sync/event/paint 路由即可。服务端状态必须发送“接收时的当前剩余”，不得发送起始时间或原 delay 冒充剩余；精确原 `elapsed > delay` 由 T847/root 门禁实现，UI 消费相应整数剩余（例如105ms原间隔起点剩余106ms）。

## 离线验证

全部命令在隔离树执行并 exit 0。新测试使用合成能力/状态，299=HP5/105ms、301=HP10/210ms取自T846；不是新实服、当前配置或Windows执行证据。

- `node tests/js/test_delayed_consumable_ui.js`：坏能力/缺状态/非法键值/20项上限、同 ID 跨槽/不同 ID、容量与启动阻塞、105等值仍等待及106到期、单timer重复绘制/迟回调、取消不请求或清间隔、刷新/旧epoch/stream/phase/pagehide、权威快照深拷贝、未知资产锁、迟到HTTP不改资产、旧十项兼容；使用实际 GameplayUI.paint 验正常按钮接线及装备共享锁。
- `node tests/js/test_stat_item_ui.js`：旧断言原样通过。
- `node tests/js/test_inventory_ui.js`：旧 HTTP/世界替换回归通过。
- `node tests/js/test_inventory_drag_ui.js`：19组通过。
- `node tests/js/test_inventory_transfer_ui.js`：49组通过。
- `node tests/js/test_quickbar_ui.js` 与 `node tests/js/test_quickbar_integration.js`：原快捷栏/零请求选择回归通过。
- `node tests/js/test_pet_stat_item_ui.js`：24组通过。

最后针对 SSE world 投影及 HTTP stream 隔离补充后，新延迟测试、旧 stat item 与 inventory UI 三项重跑通过；没有重复扩大经济验证。

## 有限边界与交接

待 root：共享 transport/adapter 集成、正常 Chrome 操作观察、当前配置与取得路径、实际使用/服务器双证及恢复。当前没有实际药品用后截图/原包/资产核对，不能把上述离线通过写成实服验收。原Windows多项同时清理/压缩与帧边界仍沿T846欠项；本地到时只提示可尝试，网关可因当前门禁/资产状态拒绝，UI不自动重试。

本任务所有可复现材料是已版本化代码/测试/本记录，没有仅保留在本树 var 中的必要产物。交付后停止写入，等待 root 验收、集成和里程碑安全清理。
