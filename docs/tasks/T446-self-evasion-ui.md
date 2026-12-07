# T446 回避术 self 独立 UI

基线 bfa2ffd。仅新增 `web/self-evasion-ui.js`、`tests/js/test_self_evasion_ui.js` 和本说明；公共 HTML、GameplayUI、LiveConnection、world-player 与共享门禁由 root 集成。

`SelfEvasionUI(view)` 提供 `sync(state, generation?)`、`event(e, generation?)`、`clear()`、`paint()` 和只读 `busy`。四个 DOM ID 为 `self-evasion-select/cast/cancel/status`；点击事件分别调用 `select()`、`cast()`、`cancel()`。root 将它们放入正常 I 面板的 `#self-evasion-panel`，在关闭面板时调用 `cancel()`。`view.selfEvasionGate()` 返回空字符串表示其他操作允许，缺失或非字符串失败关闭；它不能递归读取本模块 busy。busy 只读取 preview / flight，其中 flight 也表示 HTTP 已结束但服务器结果尚未明确的请求。

选择自己明确预览 1 级回避术、7 MP 和预计 MP 前后值，取消不发 POST。确认严格发送 `/api/skill/self-evasion` 的 `{epoch,request_id,expected:{skill:1,level:1,mp}}`；当前 MP 来自服务器 stats[11]，不乐观写入 world 或扣 MP。只消费 kind=self_evasion、匹配当前请求的权威 SSE/snapshot 收据；三项 observed 全 true 且 raw_result=1 才接受 confirmed。允许会话添加的 started_ms，必须为有限非负 number，兼容原 monotonic 毫秒小数，不用它推算效果结束。HTTP 单独不能确认，迟到 HTTP 不覆盖 SSE 终态。网关明确未提交可重新选择；原纯模型对未识别施放回复给 unconfirmed/conflict，UI 不擅自把治愈术拒绝码解释成回避术拒绝或退款。

未知结果每请求最多只读 refresh 一次，不重发；同 epoch 重连及暂缺 world 不释放未决 flight。新 epoch/map/actor 退休旧 ID，HTTP 回调另受 generation、serial、world identity 隔离。旧请求不能完成新施放；prior_session 仅显示历史，不能完成当前请求或触发重发。clear 后隐藏旧收据文案及效果状态，等待当前世界重新绑定。

效果从 `world.skill_effects` 和独立 SSE `skill_effects.state` 的当前 epoch/kind3/entity 状态显示。效果槽 1 / skill1 表示生效；完整快照缺席、明确 known_absent 或槽被其他技能替换表示当前未生效/已结束；不完整且未知显示待同步。无本地计时器，不伪造三秒到期，不绘制治愈特效。效果状态不能当施放 ACK，已确认收据也不能假造效果仍然存在。

验证：`node tests/js/test_self_evasion_ui.js`，22 组通过。包括真实 LiveConnection 类的只读 refresh 换流路径，其余为 synthetic DOM/authority fixtures；覆盖正常入口、取消、严格请求、门禁、配置和技能/MP 边界、网关拒绝、未知回复、三证、started_ms、HTTP/SSE 竞态、快照及旧 ID、换角色/epoch/map/generation、历史、效果状态、refresh 失败。未验证真实正常 I 面板接线、浏览器布局、真实98/99/45/MP、真实冷却、实际效果时长或断线重登保存；这些仍属 root 集成与后续有界实服验收。无实服访问、进程操作、原 cache 或账号操作。
