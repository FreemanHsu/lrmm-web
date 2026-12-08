# T786 · 正常染色使用预览与结果

任务基线由root给出。必读T783研究、CONTRACTS最新T784–T787、web/pet-stat-item-ui.js及其DOM测试和gateway/dye_profiles.py。修改范围web/dye-item-ui.js、tests/js/test_dye_item_ui.js及本task；root负责HTML/Gameplay/LiveConnection/shared locks接线，不能改它们。

实现window.DyeItemUI(view)（document或现有全局模式沿pet-stat），公开sync(snapshot,generation)/event(event,generation)/selectSource(slot,record)/cancel()/clear()、busy/getProfile属性按契约。ID dye-item-select(由root外部背包按钮调用可不绑定)、dye-item-confirm/cancel/preview/status；使用选中源、权威profile、当前原色、完整普通记录，预览明确固定颜色和消耗一件，同色也耗；正常文字不显示协议/epoch/资源实现细节。唯一endpoint/body、未明refresh一次不重发、迟到HTTP/旧epoch/代际隔离、历史不补ACK、仅FC实时颜色不等于消费成功。

合成DOM检查正常/取消/同色/色值变化失效/源替换/共享锁/回执重复与恢复等有意义边界，不冒充实服。独立树无私密配置，不联网/游戏/API/SQL/Chrome/进程控制或共享缓存，不改公共文件。交付提交与测试、task记录后停止。

## 独立实现交付（2026-12-09）

基线 `d8009d8`；工作树 `/Users/jun/.codex/worktrees/t786/lrmm-web`，分支 `codex/t786-dye-ui`。仅修改本 task、`web/dye-item-ui.js`、`tests/js/test_dye_item_ui.js`。

- 新增 `window.DyeItemUI(view)`，公开 `sync(snapshot,generation)`、`event(event,generation)`、`selectSource(slot,record)`、`cancel()`、`clear()`、`busy` getter 及 `getProfile(item)` 方法。`view.$` 可选，默认 document；只绑定 confirm/cancel，外部背包入口调用 selectSource 即生成预览，无第二层选择确认。
- 能力严格读 snapshot **顶层** `dye_item_capabilities.profiles`（root 补充接口），唯一明确 profile 才开放完整八字段普通源；getProfile 返回副本。正常文案提供三固定颜色名、药品名称、消耗一件和同色仍耗提示，文本仅 textContent，确认前不改发色或数量。
- 唯一 POST `/api/inventory/use-dye` 精确五字段；选择/取消零请求，重复确认与重复 ID 不重发。门禁 `view.dyeItemGate()` 空串允许，需由 root 排除本组件自身 preview busy，其他操作继续共享串行。
- 仅同上下文双证 confirmed 回执确认；FC 实时颜色和完整恢复状态均不补旧 ACK。旧 ID/epoch/stream/owner/map、迟到 HTTP、终态及证据回退均隔离；冲突保留服务器实际色值。同会话刷新保留未决锁，未知只 refresh 一次，历史只读且不自动重发。
- root 负责 HTML/Gameplay/LiveConnection/共享锁/构建清单接线，并须先投影当前 world.player.color 再转发 character_color。组件自身不投影发色或修改共享状态；没有改公共文件。

离线检查：`node --check web/dye-item-ui.js`、`node tests/js/test_dye_item_ui.js` **21 组通过**、`node tests/js/test_pet_stat_item_ui.js` **24 组邻接回归通过**、`git diff --check` 通过。测试为 Node VM 合成 DOM，覆盖三颜色、同色、源/颜色/身份变化、完整能力/记录、共享锁、单次精确 POST、双证两序、HTTP/SSE 先后、冲突/未明、旧代/历史、恢复与刷新失败；不冒称浏览器或实服。

边界：未做真实页面接线、原 FC/85 实服、消费保存/重登、真实拒绝/单证中断、多人或 Windows 验收；这些由 root 按既有队列处理。没有联网/API/SQL/Chrome/实服/凭据读取/共享缓存/进程控制；无独有 var 产物。交付提交后停止，等待 root 审查集成。
