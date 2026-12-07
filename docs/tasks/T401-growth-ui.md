# T401 正常角色成长面板

基线 `3256d99`；只新增 `web/growth-ui.js`、`tests/js/test_growth_ui.js` 和本文。静态协议依据复用 T399 与 CONTRACTS 的 T400–402 约定，没有新增原版规则研究。未操作浏览器、网络、SQL、凭据、配置、缓存或真实角色。

`GrowthUI(view)` 提供 `sync(state[, generation])`、`event(event[, generation])`、`clear()`、`paint()`、只读 `busy`，浏览器导出 `window.GrowthUI`，CommonJS 导出类。四按钮力量/敏捷/准确/幸运分别读服务器 `stats[1..4]`；角色姓名、等级、自由点和 HP/MP 也只显示服务器数据。未知自由点显示“待同步”，零点显示 0 并禁用。数值格式不完整、死亡、未就绪或共享动作未决时不能加点。

选择一项即进入预览并持有自身 busy，说明消耗 1 自由属性点；取消零请求。确认固定单个 POST `/api/player/allocate`，正文严格 `{epoch,request_id,attribute,expected:{level,free_points,stats}}`，复制完整 14 项 stats，不携带 index/source/count。提交前再次核完整 expected 与连接/角色/地图上下文。不会预扣自由点、显示预计实际属性 +1、推断装备效果或回滚服务器数据。预览/确认是网页防误操作交互，与原客户端直接按钮发送不同。

收据严格验证契约字段、四枚举、范围及 observed 结构，权威 SSE/snapshot 终态优先于迟 HTTP。HTTP 的成功正文不会单独确认消费；结果不明只读同步一次，无自动 POST 重试。当前 epoch 的 pending/unconfirmed/conflict 保持 busy，旧请求结果不能接管新请求。同 epoch 快照先恢复本请求 history，避免其它标签的 latest 覆盖；prior_session 是只读历史，不确认本次操作也不占新会话锁。预览、请求及收据内部数组均复制；world 保持共享引用，以读取主 GameplayUI 已投影的权威变化。旧 epoch/generation/事件 ID、旧异步响应、较新快照后的旧读取失败都不能覆盖当前界面。

## root 接入条件

- 创建角色面板 DOM 后加载 growth-ui.js，再构造 GrowthUI(view)。必需 ID：`role-name`、`role-level`、`role-vitals`、`role-free-points`、`role-power/quick/accuracy/luck`、`growth-power/quick/accuracy/luck`、`growth-preview`、`growth-confirm`、`growth-cancel`、`growth-status`。面板容器 `role-panel`、toolbar、Y/输入焦点以及显示隐藏均由 root shell 管理；收起面板不能撤销已发请求。
- `view.live` 沿现有 LiveConnection，提供 epoch/generation/ready/lastId/post/refresh。`view.growthGate()` **必须存在**，每次检查返回空串才允许；返回中文字符串说明其它动作的阻止原因。该 hook 仅查其它 UI/世界的移动、战斗、技能、NPC、资产与恢复状态，**不可读取 growthUI.busy 或调用其 gate**，避免预览互锁和递归。缺失或非字符串返回会关闭提交入口。
- `busy` 仅检查本 UI 的预览、请求、发送、unknown 和未决收据。root 将其纳入其它操作/移动门禁与公共 repaint 组；确认在自身预览存在时重新检查共享 hook，忽略的仅是自身预览锁。
- `sync` 接收 `{epoch,world,last_event_id,growth_operation,growth_operations}`；world.player 包含 entity_id/name/level/free_points/完整 stats，inventory pocket/equipment 及 pets_snapshot_complete、skills_snapshot_complete 沿当前完整入图门禁。HP 用 stats[10]/[12]，MP 用 stats[11]/[13]。调用来自已经过 LiveConnection generation/快照过滤的 onState；可显式传递 generation 再核。
- 先由 GameplayUI 投影 stats/vitals/level 等权威事件，再调用 GrowthUI.event/paint。root 为 LiveConnection 的 epoch 限制及正常 ready 分派两个列表新增 `growth_operation`。操作事件必须含当前 epoch、递增整数 id、operation；UI 自身再核上下文与事件水位。phase/ready 沿已有本地事件形式；phase 非 online 清理预览/世界，但保留未决请求供同 epoch 恢复。
- 本任务不修改 HTML/CSS、shell/快捷键、dispatcher、公共门禁或默认测试脚本。新 JS 被现有 `web/*` 忽略，已单文件 `git add -f` 纳入提交，不改 `.gitignore`。

## 验证与限制

`node tests/js/test_growth_ui.js`：**19 组合成 DOM/权威传输测试通过**。覆盖四项语义 ID/字段/原名、严格数据与零点门禁、预览取消、精确四属性请求、双击单发、共享门禁、完整 expected/上下文变化、HTTP-first/权威-first、终态锁存、明确发送前拒绝、unknown 只同步一次、同 epoch 本请求 history、只读 prior_session、旧 epoch/stream/id/异步响应、数组复制及真实 LiveConnection.refresh 的只读重建过程。

测试曾因新补充旧读取失败场景未等待异步读取启动而失败；已用事件循环等待修正测试时序，最终 19 组通过。真实 LiveConnection 的 growth_operation 路由待 root 接入；本分支测试不声称路由或真实浏览器已验。未做实服分配、自然有点验证、SQL/正常重登持久性、断线真实故障或像素/移动端验收。正常实服和公共入口接线仍由 root 统一验收。
