# T030 核心拾取网页入口交付

2026-12-06；基线任务契约为 `docs/tasks/T030-core-ui.md`（e7c7f67）。共享工作树仅修改 `web/gameplay-ui.js`、`web/index.html`，新增 `tests/js/test_core_ui.js` 与本交付单。未修改网关、连接事件路由、默认测试入口或既有测试；这些由主agent集成。

## 实现

- kind1以resource显示核心种类，列表不显示count/堆叠；variant0合法。列表和只读口袋明确说明图标占位，未伪装成原资源。
- 同一“靠近并拾取”按钮支持核心；选择时保存 `{id,kind,resource,variant,cell,generation}`，接近每轮及发送前重验原快照。ID复用、字段变化、epoch变化、取消、消失均停止；保留三次无进展限制。请求 `/api/core/pickup` 使用UUID和初选expected，epoch由共用post加入，不额外传drop_id。
- 完整宠物快照、storage1空槽、存活状态及经济/NPC无pending条件控制入口；未知口袋、满20槽与未决结果禁止核心拾取。普通kind0拾取路径、背包、HP和既有资源引用保留。
- 共享inventory_operation显示核心pending/confirmed/rejected/conflict/unconfirmed；仅confirmed宣称取得。HTTP仅更新当前请求状态，不能覆盖SSE终态或新world。明确网关拒绝（error.serverRejected）清除本地pending、恢复此前权威operation/null并显示原错误，允许重新选择；网络结果不明确显示unconfirmed，调用live.refresh()重开SSE并获取权威快照，不重发拾取、不触发登录。刷新失败说明尚未完成，不能冒称完成同步。取消选择/接近不发请求，已发请求仍继续接收权威结果。
- fresh pet事件整条替换storage:slot记录；pet_snapshot事件更新完成标记。新增20槽只读宠物口袋，显示占用数、名字、种类与槽号；storage0出战宠物继续在战斗面板显示。仅67即时展示已收到记录，87不新增宠物、不宣称核心成功，不根据67+87在UI自行合成confirmed。所有名称用textContent/Option文本。

## 离线验证

- `node tests/js/test_core_ui.js`：通过。覆盖generation/resource/variant/cell变化与选择后ID复用、三次无进展、epoch/取消、精确expected/UUID、快照/容量/死亡/经济与NPC pending、67与87两种顺序、重复67整条替换、87不假成功、SSE终态压过HTTP pending/error、旧world/epoch隔离、已发请求取消选择后仍接收结果、发送失败与拒绝状态、HTML样式名字纯文本、kind0保持原API/count。
- `node tests/js/test_inventory_ui.js`：通过。既有药水/整堆移动迟到HTTP、旧epoch错误隔离与系统提示路由保持。
- `git diff --check -- web/gameplay-ui.js web/index.html tests/js/test_core_ui.js`：通过。
- 追加修复后重跑以上核心UI/既有背包UI测试和diff检查通过。新增明确拒绝恢复此前operation/null、拒绝后用户再次提交、网络失败一次refresh且一次POST、SSE终态压过迟到拒绝、刷新失败不覆盖SSE确认/新world测试。

全部测试使用Node离线DOM/网络桩。没有联网、登录、游戏操作、控制台访问、服务进程管理、资源缓存修改或git提交。

## 待主agent集成与限制

主agent需提供约定核心API、generation及kind1资源字段、pet/pet_snapshot SSE路由，LiveConnection.post明确拒绝标记和仅刷SSE/GET快照的refresh方法，并注册新默认测试。本子任务未启动浏览器、没有实际浏览器布局验收；没有自然随机核心样本、实服拾取或持久化验收。没有召唤、合成、转移、删除或自动重试；本入口与占位图标不能称为完整宠物UI。
