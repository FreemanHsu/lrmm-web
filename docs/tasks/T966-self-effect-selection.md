# T966 · 本人持续效果选择与收据展示

基线 `4cd67b76`，分支 `codex/t966-self-effect-selection`，独立树 `/Users/jun/.codex/worktrees/t966/lrmm-web`。只修改 `web/self-evasion-ui.js`、窄 JS/离线浏览器测试与本任务文档；不改公共 world-player 或 quickbar，不进行实服、SQL、配置、缓存或浏览器操作。

## 复现和证据边界

只读 T964 actual01 的选定字段和 `owner-speed-confirmed.png`：epoch595，实际技能28lv3，915→845 MP，99(1)与45开始28/13，终态快照全部技能仍完整；截图却选中回避术7级并显示其5秒冷却/4.5秒配置时长及未生效。原包从 bd MP、99、45到bc stats，没有技能快照变动。原证未记录页面 HTTP/SSE 的交付顺序，所以不能声称已直接证明当次重连时序。

窄测试用真实 `QuickbarIntegration.activate()`、`SelfEvasionUI.cast()`、`LiveConnection.refresh()/sync()`，模拟 HTTP 早于 SSE 返回的正常分支：HTTP pending → refreshOnce → close增加stream → phase reconnecting → clear清掉selectedKey → 同epoch/map/actor完整confirmed快照 → paint默认选第一项1:7。修复前 `var/t966/before.log` 精确失败 `1:7 !== 28:3`；SSE-first也独立验证保持28且不刷新。此路径与actual截图一致，不靠重放施法。

旧 owner-speed 单元/浏览器用例通常仅有28一个可选项，无法发现退回第一项。本次夹具同时列出旧族1/2/3/7和28，以归档配置核28，并使用真实7级回避术55MP/5秒/4.5秒。

## 产品修复

只在无state的 `reconnecting` 暂存选中偏好和原epoch/map/actor；clear仍清掉world、capability、effects和preview。当前完整快照恢复同身份时取回偏好，再由原available/gate校验当前已学等级/能力/effects；换epoch/map/actor或显式clear丢弃偏好。连续transport中断也不丢偏好。保持原请求锁、一次refresh、旧stream/迟HTTP隔离，不存储到localStorage，不从receipt创建preview或选择许可。

收据显示 `施放收据：速攻术 · 3 级 · 70 MP。服务器已确认…`；选项配置显示 `当前选择：速攻术 · 3 级。共享冷却25秒…配置持续时间8分钟…`，效果仍独立以服务器当前状态显示。用户确认后手动换为回避术或其它旧族，后续重复收据/快照不会拉回28；其配置明确属于当前选择。新页面缺少本页选择偏好时仍正常默认第一项，收据有独立署名，绝不根据历史收据强行改选。

## 有限验收

以下均离线通过，日志独占该工作树 `var/t966/`：

- `node tests/js/test_self_effect_selection.js`：9组，覆盖5族HTTP-first恢复、SSE-first三证/迟HTTP、主动切换/重复收据/连续重连、跨epoch/map/actor及显式clear、部分/缺失技能快照零授权。
- 既有 `test_self_evasion_ui.js` 32组、`test_owner_speed_ui.js` 15组、`test_skill_effect_transport.js`、`test_quickbar_ui.js`、`test_quickbar_integration.js` 全部通过。
- `git diff --check`、新增浏览器测试的 Python AST 语法检查通过。

正常Chrome用例已写但本agent未运行：`python3 -B tests/browser/test_self_effect_selection_offline.py --output var/t966`（须在root指定的全新输出目录运行；若该目录已存在，可选新的 `var/t966-…`）。沿已有offline_page静态白名单和API禁用，正常I/F1绑定/取消/唯一合成POST，恢复真实LiveConnection.refresh生命周期，仅替换openEvents以禁止网络。检查28配置/效果、用户改选后清晰的收据和配置、旧epoch历史零重发，并留桌面/移动截图。root需审查并运行；此交付不宣称正常Chrome或实服验收完成。
