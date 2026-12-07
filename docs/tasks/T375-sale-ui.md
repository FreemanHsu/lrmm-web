# T375 · 普通 NPC 单件出售正常界面

独立工作树 `/Users/jun/.codex/worktrees/t375-sale-ui/lrmm-web`，分支 `codex/t375-sale-ui`，基线 `6c3f6b7387dfdca47a355fd6d874d9637a8296d1`。仅三个新增文件：`web/shop-sale-ui.js`、`tests/js/test_shop_sale_ui.js`、本文件。未修改 HTML、dispatcher、共享门禁、默认测试脚本或后端；root 负责集成。没有使用18800、实服、SQL、凭据、共享缓存或进程控制。

## 正常操作及边界

`ShopSaleUI(view)` 提供 `sync(state)`、`event(e)`、`clear()`、`select(entity)`、`paint()` 和仅自身状态的 `busy` getter。沿用 `view.live` 的 `post/refresh/ready/epoch/generation`。地图057中resource90 NPC可查询出售服务，服务实际9C生成的 `offer.quotes` 提供报价；UI没有价格表、倍率计算或收入推算。只接受背包普通5904–5910/count1/附加五字段全0的完整八字段记录；未知或未报价物品显示禁用的“暂不支持出售”选项。

选择一件 → 预览实际物品、数量1及服务器报价 → 取消零POST，或一次确认。请求精确回显 `CONTRACTS.md` 的十个字段，绑定NPC对象、资源、map、owner entity、epoch/stream、service request/revision、完整源记录及金币。后端仍是完整资产、位置与价格授权门禁；前端不会自行更新背包或金币。

确认立即清选择，权威操作收据覆盖旧提示。85/BE或HTTP成功本身不在UI推断成交；仅 `shop_sale_operation` 的完整同请求收据表明结果。终态不被迟HTTP或矛盾同ID事件覆盖；400且尚无权威收据才释放未提交本地等待。网络错误或HTTP unconfirmed仅只读refresh一次，即使先收到pending SSE也一样，不自动重发。

同epoch快照先用合法、唯一ID、最多256条 `shop_sale_operations` 找回自己的原请求，再接收最新另一个请求。缺失、pending、错误元数据或坏历史不允许另一个请求解锁原请求。不同epoch清当前意图；旧流和旧HTTP隔离。`prior_session`仅快照只读历史，不确认或锁住当前操作。收起外层面板只隐藏DOM；服务close仅一次本地隐藏及close API，不撤回出售，不解除出售结果未知锁。迟到offer不会重新显示已隐藏服务。

## root 最小 HTML 挂载

将下列片段放在现有 `section#shop-panel` 内，沿用现有商店选择框。无需另建外层调试入口；页面原“商店”按钮负责显隐整个面板。`ShopSaleUI`本身不抢焦点、不重新展开外层面板。

```html
<section id="shop-sale-panel" aria-label="出售物品">
  <h3>出售物品</h3>
  <div class="controls">
    <button type="button" id="shop-sale-open" disabled>出售物品</button>
    <button type="button" id="shop-sale-close" disabled>关闭出售服务</button>
    <label>背包物品 <select id="shop-sale-source" disabled></select></label>
  </div>
  <p id="shop-sale-preview">选择一件物品后显示服务器提供的收入。</p>
  <div class="controls">
    <button type="button" id="shop-sale-confirm" disabled>确认出售一件</button>
    <button type="button" id="shop-sale-cancel" disabled>取消选择</button>
  </div>
  <p id="shop-sale-status" role="status" aria-live="polite"></p>
</section>
```

在 `world-player.js` 之前加载 `shop-sale-ui.js`。然后构造 `window.shopSaleUI=new window.ShopSaleUI(window.worldPreview)`。已有普通商店入口的“尚不能出售”文案需按实际功能更新，不能继续向玩家宣称出售未开放。

## root 接线要求

1. `hydrateLive(state)` 执行 `shopSaleUI.sync(state)`；所有实际 `phase/ready` 及资产、NPC、操作事件传入 `shopSaleUI.event(e)`。正常退出的已有clear链加入 `shopSaleUI.clear()`。现 `shop_operation` 分支提前return，须在其return前也通知出售UI，使互斥变化立即paint。
2. `LiveConnection.event` 的当前epoch要求及ready事件白名单同时加入 `shop_sale_session`、`shop_sale_operation`。不得放宽已有旧epoch/旧generation/重复event ID守卫。两类新事件不需要写入world；module消费顶层session/operation快照与事件。
3. 地图NPC选择处和现 `shop-list` onchange都调用 `shopSaleUI.select(currentEntity)`；现有ShopUI自身处理仍执行。地图点击支持商人时使用现壳打开商店面板，保证正常“出售物品”按钮可达。无选中NPC时可展示恢复的有效offer；重新选择其它NPC会清预览并隐藏旧service。
4. 把 `shopSaleUI.busy` 纳入现共享门禁。getter严格只看自身，不调用其它UI；`externalBusy()`仅用于本模块操作时查询兄弟锁。不要用返回全局锁的getter替换此getter。
5. 保持单向paint通知：兄弟UI的HTTP finally/异步状态变化需触发出售UI的原始bound paint，出售UI异步变化需刷新现共享按钮。沿用现 `scrollPaint` 原始bound调用模式，禁止互相调用包装后的paint产生循环。UI的paint只读既有状态，不发请求。
6. 默认JS测试登记 `node tests/js/test_shop_sale_ui.js`。root最终接线后仍需覆盖实际新事件dispatcher、正常HTML入口、外层显隐、共享按钮释放及窄屏。此任务没有修改或伪装这些已集成。

## 已执行验证

- `node tests/js/test_shop_sale_ui.js`：24组全部通过。执行真实生产ShopSaleUI、真实LiveConnection的现有普通inventory/gold/phase分发，以及现有Shop/NPC/Pet/Scroll/Inventory/GamePlay生产UI；DOM/传输/authority均为明确合成。覆盖七项普通物品和槽79、完整记录/报价门禁、无报价/重复报价、取消、服务打开/关闭、仅HTTP不能成交、待确认后网络未知、刷新失败、400、终态优先、同epoch历史A→B、旧流/owner/map/NPC/source、prior_session、多个请求及共享busy无递归。
- `node tests/js/test_shop_ui.js`：36组通过，普通购买回归。
- `node tests/js/test_pet_revive_scroll_ui.js`：19组通过，既有卷轴及单向paint回归。
- 初轮专项出现一次合成共享锁缺request_id引起既有InventoryTransferUI的空operation访问；已修复测试夹具，生产出售门禁也先检查完整world锁，不修改兄弟模块。此不是实服失败。首次22组通过后补“pending SSE→HTTP未知”竞态，再补旧请求的迟到刷新失败隔离（初次断言早于跨VM Promise推进，改以setImmediate等待真实异步流程），最终24组通过。
- 本树没有local config/cache，不影响以上纯JS测试；未运行需要生成资源的测试，也不将缺少资源报成产品回归。

本记录不是实际出售、保存、重登或中断恢复验收。root保留当前可信provider/实际9C、单次正常出售85→BE、资产前后像、退出重登保存及相关异常恢复验证。服务result与pending字段及revision>=1已向T376确认。里程碑由root验收集成后统一检查并清理此树/临时分支；本任务不自行删除。
