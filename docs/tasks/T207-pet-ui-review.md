# T207 · 宠物召唤 UI 独立离线复核

2026-12-07。任务给定基线 `98181f2` 加 root 未提交的 PetUI 及公共接线；未运行 Git，以下以文件 SHA256 固定最终审读版本。本任务只新增本报告和 `tests/js/test_pet_ui_review.js`，没有修改生产代码。已阅读 CURRENT、CONTRACTS 与 T202。

## 结论

本次有限 UI 子范围可交 root 集成审核：新增 **15/15 离线用例通过**，原 `test_pet_ui.js` 也通过。本轮定位的同 epoch 刷新锁、反向共享 busy 读取、双刷新及 SSE 后按钮重绘问题已由 root 修改；最后两项有本轮明确 FAIL→PASS 记录。当前测试没有留下失败项。

这不是完整浏览器或召唤协议验收。没有启动 Chrome、联网、SQL、读配置、启动/停止进程、构建、Git 操作或真实游戏操作；不涉及 T205 gateway 生产更改，不声称发出过真实 8D 或得到实服双证。

## 发现及复现

|问题|精确离线步骤与原风险|最终复核|
|---|---|---|
|同 epoch 刷新提前撤 flight|选择 pocket0→active2，保持 POST 未返回；执行实际 `LiveConnection.refresh()`（`close()` 使 generation++），新 GET 同 epoch 且无 pet_operation；原 `sync` 的 keep 同时比较旧 stream，会撤 flight，使第二次显式提交可通过。原测试 refresh mock 不改变流代际，漏掉此分支|root 改为同 epoch 保留 flight 锁，旧 HTTP 仍按原 world/stream 隔离。新用例刷新后检查 busy，并尝试第二次提交，最终仅一个 POST。此项静态发现后 root 在首次运行本测试前已修复，未把它记作本轮旧版 FAIL 证据|
|共享 busy 反向读取不全|实际 ShopUI.open 发起 HTTP 且 SSE 未到，或收到 shop_session.pending；原 gate 读不存在的 shopUI.pending，忽略 openFlight/intent/flow.pending。同时 NPC.run、Gameplay.run、InventoryTransfer.confirm 各有本地 pending 窗口|root 使用实际 shop/transfer locked 及 npc/gameplay busy。5 个生产组件路径检查均通过；宠物先提交时，各 sibling 控件和 locked 也受阻|
|网络错误连续刷新两次|真实 fetch reject→catch 调 refresh→generation++→finally 看到 !current，再调 refresh。第一个新 EventSource 被立即关闭，第二个又建立|本轮首先得到 2 sources、期望1，测试失败。root 增加本次 submit 的 refreshStarted，最终一次 refresh、一个召唤 POST，通过|
|shop_session 后召唤按钮仍启用|先完成宠物选择，再通过真实 LiveConnection.event 分发 shop_session.pending；旧 world-player 先 PetUI.event/paint，再更新 ShopUI.flow，导致 gate 已阻止实际提交但按钮仍启用直到另一事件|本轮先得到 disabled=false、期望true，测试失败。root 将 PetUI.event 放到 sibling 状态归约后，且覆盖 shop_operation early return；实际生产分发函数复测通过|

相关最终生产位置：`web/pet-ui.js` 的 gate/sync/submit，`web/world-player.js` 的 liveEvent 分发顺序。所有生产修复由 root 完成。

## 测试方法与覆盖

执行命令仅为离线 Node：

```text
node tests/js/test_pet_ui.js
node tests/js/test_pet_ui_review.js
```

测试加载未修改的 `LiveConnection`、`PetUI`、`GameplayUI`、`NpcUI`、`ShopUI`、`InventoryTransferUI`。从当前 `world-player.js` 提取并执行生产 `liveEvent` 函数；不是另写召唤状态机或 gateway observer。transport 的 fetch/EventSource、DOM 和视觉 actor/effect hooks 是离线 doubles。组件 snapshot sync 顺序依 hydrateLive 的当前顺序调用。

覆盖：

- 未提交取消零请求；expected_source 全量深拷贝、expected_target=null；HTTP 不修改宠物资产。
- 实际 owner_pets→GameplayUI 归约后，同槽新 generation 或 source projection 变化清选择；不相关宠物变化保留选择。
- SSE confirmed 先于 HTTP pending/error，终态不降级、不触发多余刷新。
- 旧 epoch HTTP、旧 stream SSE 不写新 world；同 epoch 无收据刷新仍保留未决锁。
- 网络错误只刷新、不自动重发；恢复 phase 禁用选择，已有 unconfirmed 不被迟到 pending 改回。
- 宠物先提交时阻塞 sibling 控件；shop/NPC/gameplay/transfer 先提交时召唤 gate 阻塞；shop pending SSE 后按钮立即禁用。

`6E recovery projection` 用例只验证网关若发布 `pet_operation.unconfirmed` 后进入 reconnecting，UI 能保留该结果并禁用选择。它不解析原始 6E，不证明后端 6E 归属判断、实际包序或恢复策略；这些属于 T205/网关验收。

## 最终工作树指纹

最后一次 15/15 PASS 对应以下版本：

|文件|SHA256|
|---|---|
|web/pet-ui.js|7462568b6474a33374931fb320da78f7b7a6d3b921387b114bad0305a40ca4fe|
|web/world-player.js|b4e293fcd3097fe72a8d39a01edb029df312f58a0497ba35813d2daec24c17b5|
|web/live-connection.js|4229fb6183da2c45a0a1ddf60d7faeaa10dae2d741c38f91bc374b4c96eb2488|
|web/gameplay-ui.js|36b8fe0d411536a21b8962d660bb421a603f01d08d9fd41ae93b822724dc3009|
|web/npc-ui.js|3c8bdac940510be2ad1b5a555572e939c5c1fa20732220daf263ad024dca5a70|
|web/shop-ui.js|8b47c6c5a4ae863a0fb03373d64c6969e52387b06ddbc6e67d3e3b632342fcbd|
|web/inventory-transfer-ui.js|dabd42f2d03c70c208fbeaecac95eb928a55e45fa415af5734337eac4cb03bb0|
|web/index.html|75f42d73d6871e6ff9372667131e6baf60f7318d67011beaff5a60f2747fa806|
|tests/js/test_pet_ui_review.js|0f6be90bd54ad52d799c70729aab9546291cd92ed18a8093e7bef1805333c447|

## 未覆盖范围

简单 DOM double 不能证明 Chrome 的 select/option 行为、真实焦点/键盘操作、布局、绘制、资源加载、BFCache 时序或 EventSource 浏览器实现。视觉 actor hook 不在本轮动态验证范围。真实 8D/8F/BC/90/6E、字节内容、后端双向门禁、未发送取消、旧 context 恢复，以及 SQL 保存仍须按各自合同单独验收。不得用本报告或 15 条离线 UI 结果代替真实宠物操作授权。

本任务达到可审结论后停止，不扩大系统范围。
