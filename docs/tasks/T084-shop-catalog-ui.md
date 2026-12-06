# T084 · 只读商店目录界面
基线4bdf922+已落盘待主验T080；root拥有公共文件，子agent独占web/shop-ui.js、tests/js/test_shop_ui.js、本任务单。必读CURRENT/CONTRACTS、T075报告、gateway/shop_catalog_session.py、shop_session.py、web/npc-ui.js/live-connection.js/gameplay-ui.js及JS测试约定。不得联网/SQL/操作角色/修改原目录或公共文件/提交。
目标global ShopUI(view)，参考NpcUI但为独立目录；接口constructor(view),sync(state),clear(),event(e),paint()。root负责index DOM、world-player构造/同步/当前流事件接线，提供你约定的元素ID。view.live.ready/epoch/post/refresh/motion，view.world由sync持有。state.shop_session={catalog,pending,uncertain}；catalog有npc,resource,mode0,tax_ratio,items(slot,kind,resource,base_price),revision,request_id；pending有npc/resource/request_id/status/closed。仅当前可见kind5/resource90/map057支持打开，服务器仍严格校验范围。
HTTP只/api/shop/open {epoch,request_id,npc_key,expected_resource}、/api/shop/close {epoch,request_id}；UUID每个新意图。可在战斗污染position_requires_resync先/api/resync并让恢复后重新选择，不重发目录。任何购买/卖出按钮和请求均禁止。不猜税后价格公式，展示服务器base_price和tax_ratio原字段，原item名称可从GAME_CATALOG按现有接口使用（明确未知fallback），未知kind保留明确类型不当普通物品。动态DOM全部textContent。
同epoch/stream过滤root负责；本模块generation+epoch+flow revision/stateVersion防旧HTTP返回/异常污染新界面。同ID已SSE received/closed不能被迟到HTTPerror覆写。未知HTTP网络结果可调用live.refresh只重取SSE/state，不自动重发open；跟现live.post错误形式确认。关闭pending隐藏但仍锁住直到旧reply结束，晚回复不重开；非online清理；sync以当前snapshot替换、无自动请求。NPC移除/替换即时让已选/目录无效，仅服务端事件为最终状态，不发送关闭包。每个entity event只重绘/验证，不创建业务ACK。提供最小可操作DOM ID清单和root hooks。
Node mock DOM离线测试覆盖正常只读目录（空/未知kind/大u32）、明确拒绝/网络不明、取消无游戏购买、旧HTTP成功或异常、pending关闭晚回复、epoch变化、同epoch快照替换、失效NPC、源文本安全；禁止只测试实现镜像。交付文件+测试+未验边界，不宣称真实9C通过。

## 交付 · 待主验（2026-12-07）

只写 `web/shop-ui.js`、`tests/js/test_shop_ui.js` 和本任务单；未提交、未联网、未SQL、未操作游戏或修改公共文件。主流程已为 `web/shop-ui.js` 添加忽略规则例外，当前无需强制纳入。

实现 `window.ShopUI(view)`，提供 `sync(state)`、`clear()`、`event(e)`、`paint()`。选择与只读目录独立于 A6/A7；当前地图严格 `057`、可见 kind5/resource90、索引0..63 才可打开；网关仍负责完整范围/共享锁校验。新打开生成 UUID；关闭沿用当前 request_id（匹配已打开目录，不创建游戏取消包）。位置污染只发 `/api/resync`，结束后清选择、不打开目录。

目录只来自权威 snapshot / shop_session：保存完整协议字段，正常展示商品名称、基础价格、税率服务器原值；不展示 mode/revision/slot 等技术字段。仅 kind2 按 `GAME_CATALOG.items[resource].name` 查原名；缺名显示未知物品，其他 kind 明示未知类型，不归为普通物品。无价格推算、数量/购物车/购买/卖出控件与接口，所有动态 DOM 都用 textContent。

异步隔离采用 generation、epoch、stateVersion、HTTP token 身份：同 epoch 快照替换也废弃旧请求；received/closed 权威事件优先，旧成功/异常/ finally 不污染新目录或释放新请求锁。HTTP 明确拒绝可重选，网络未知只 refresh 权威状态、不重发；refresh 失败保留本地锁。关闭立即隐藏，pending 仍锁定，晚回复不重开。NPC 移除/换资源/换类型即时清选择并使当前 request_id 的显示失效，保留服务端 flow，不发 close、不创建业务 ACK；重现同 NPC 不恢复已失效目录。非 online 清理。

### 主集成 DOM 与 hooks

必须有 `shop-list`（select）、`shop-open`/`shop-close`（button）、`shop-status`、`shop-coverage`、`shop-catalog`（可隐藏容器）、`shop-meta`、`shop-items`。

- `shop-meta`、`shop-items` 放在 `shop-catalog` 内；`shop-status`、`shop-close` 放容器外，pending 时仍可关闭和阅读等待提示。
- 在 DOM 和 game-catalog.js 准备后构造 `new ShopUI(view)`；完整状态回调调用 `sync(state)`，不自动请求目录。
- live/world 对 entity 的更新完成后转交 `event(e)`；phase、ready、shop_session 及影响门禁的技能等当前事件也转交。root 负责过滤旧 epoch/stream，模块不负责从 entity 事件复制 world。
- root 可读取 `shopUI.flow.pending/uncertain` 接入其他交互门禁；真正的共享锁由网关校验。

### 离线验证

- `node tests/js/test_shop_ui.js`：16组 PASS，覆盖正常/空/未知kind/u32目录、明确拒绝/网络未知/刷新失败、唯一UUID、pending关闭及迟到回复、目录关闭拒绝/未知、同ID终态与其他请求新权威状态优先、旧HTTP成功和异常、旧finally不得解新锁、epoch/非online/同epoch快照替换、旧resync结果隔离、NPC移除/替换与重现、地图/资源/类别/索引门禁、战斗污染只resync、恶意名称与错误文字安全。Node mock DOM，post/refresh 全为离线桩。
- `node tests/js/test_npc_ui.js`：既有NPC回归 PASS。
- `node --check web/shop-ui.js`：PASS。
- 指定文件 `git diff --check` 无报错；新文件另由Node解析/执行验证。

未验：主公共DOM/事件接线后的浏览器视觉与集成、真实9C目录、原Windows并排、真实税率/营业、任何购买/卖出。不得将本交付标为真实9C或完整商店通过。


## T087 P2 修正与展示清理 · 待主验（2026-12-07）

新增交错回归先在原实现复现失败：已有目录 A → 打开新请求 B → B 的 pending SSE 尚未到达时关闭，实际 close.request_id 错取 A 而非 B。修正 `active()` 优先本地新意图，其次服务端 pending/catalog；目录展示须与当前 active.request_id 一致，因此 B 开始时即隐藏旧 A。close 绑定 B 并保留隐藏标记，之后 pending、排队的 received/closed 以及迟到 HTTP 均不能重开 A/B，pending 仍保留等待锁。

正常目录文案改为商品名、基础价格和“税率（服务器原值）”；保留全部服务器数据且不推税后价格。未知物品保留编号，未知 kind 保留“未知类型 N · 资源 N”，不显示 mode/revision/base_price 等英文技术字段，不新增购买/卖出入口。

验证：`node tests/js/test_shop_ui.js` 17组 PASS（新增交错回归覆盖收到目录与已关闭两种晚回复）；`node tests/js/test_npc_ui.js` PASS；`node --check web/shop-ui.js` PASS；指定三文件 `git diff --check` PASS。本次仅修改这三个独占文件；未联网、SQL、角色操作或提交。浏览器/实服由主流程验收，此补丁不宣称真实9C通过。
