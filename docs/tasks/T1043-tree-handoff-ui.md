# T1043 · 神树完成后询问 UI

2026-12-10；隔离工作树 `/Users/jun/.codex/worktrees/t1043/lrmm-web`，
分支 `codex/t1043-tree-handoff-ui`，共同基线 `ea0dd9de`。仅新增本记录、
`web/quest-handoff-ui.js`、`tests/js/test_quest_handoff_ui.js`；日志独占 `var/t1043`。
交付待 root 审查及公共接线，不是正常页面或实服验收。

已核工作树及其父路径、web/tests/docs 路径，无现存适用 AGENTS.md；已读 HANDOFF
授权历史、README、ARCHITECTURE、CURRENT、CONTRACTS 有效索引和任务2条款、
FEATURES F04-2/F04-3/F05，以及 T1041 root 权威合同、T1035 原事实、T1040 纯模型。
遵守 root 的有限派工：未操作主库、共享缓存、服务、网络、HTTP、SSH、数据库或角色；
未修改 index/world-player/live-connection/旧 QuestActionUI，未另派 agent。

## 接线接口（root 已消息确认）

UMD `QuestHandoffUI`，同时支持 CommonJS 导出：

```js
new QuestHandoffUI({root, live, getState, gate, render})
```

- `root` 为独立 DOM 容器。只在该容器查询固定 data-role；不使用全局 document。
- `live` 沿现有连接对象，使用 `epoch`、`generation`、`ready` 和 `post(path, body)`。
  只有 `confirm()` 首次确认能调用一次 `/api/quests/tree-handoff`，没有普通 open、
  choice0、refresh、定时器、自动 POST 或新事件系统。
- `getState()` 返回当前完整 state，须保留当前 `world` 对象引用，并在调用
  `sync/event/paint` 前更新 epoch、entry_generation 和 world 投影。
  在线 `character_selection` 实际为 null，因此按 root 确认，UI 冻结原66角色
  `world.player.{name,type,entity_id}`，连同 epoch、entry_generation、live.generation、
  world/map、当前 NPC 对象与 cell，以及完整候选五字段；不从角色列表猜 slot。
  可信 slot/name/type 的服务端绑定及按角色筛选历史由 host 负责。
- `gate()` 返回空字符串才放行；其它值拒绝。此 gate 应检查其它业务，排除本组件
  自身 busy，避免草稿使确认自锁。缺 gate 拒绝本功能。
- `render()` 为可选的原页面重绘通知；状态变化后调用。`paint()` 不调用 render，
  getter `busy` 不调用 gate/render，root 可安全组合双向业务互斥。
- public 方法 `sync(state, generation?)`、`event(event, generation?)`、`clear()`、
  `paint()`、`preview(npcKey?)`、`confirm()`、`cancel()`；getter `busy`。
  连接代次的可选参数沿现 UI 惯例；root 需在新快照/phase/相关 SSE 转发调用。
  `clear()` 解绑旧源和预览，但不清页面内已提交 ID 的角色防重复保护。
- HTTP 200 直接返回单条公共 operation，SSE `quest_handoff` 的 `state` 是完整 summary。
  通用 200、错误字符串或未知 response 不能证明发送/回复。HTTP 未决且 may_have_sent
  保持本地 flight，直到权威 summary 或新 entry 处理当前源隔离。

DOM 所需节点：

|data-role|用途|
|---|---|
|`quest-handoff-candidate`|候选选择容器（无候选时隐藏）|
|`quest-handoff-select`|原生 select；只填服务器给出的候选，多个候选时要求显式选中|
|`quest-handoff-preview`|“向神树询问后续”按钮；进入本地预览|
|`quest-handoff-confirm`|“确认询问一次”按钮|
|`quest-handoff-cancel`|“取消预览”按钮；仅有未发草稿时启用|
|`quest-handoff-status`|状态和历史原文纯文本区，建议 CSS `white-space: pre-wrap`|
|`quest-handoff-details`|本地预览说明区；没有草稿时隐藏|

候选必须精确五字段，epoch/revision 为非负安全整数、资源251、实际 key 5:0..63、
64位小写 SHA256；候选 revision 与 summary revision 相同。`available` 精确等于有候选，
不得同时处于 storage_fault/blocks_actions/prevents_repeat。组件只选择已有候选，
额外检查当前017、完整任务2 state2、可见251对象，不自行构造候选或推断隐藏前件。
确认生成规范 UUID，HTTP 精确增加 request_id 为六字段。

## 状态与保护

public operation 精确按 T1041 字段验证；只接受 pending/unconfirmed/reply_observed/
unexpected_reply，不接受服务器 cancelled/confirmed。严格核固定 quest/resource/choice、
NPC key、所有数值和布尔、delivery、原/写/观察水位、epoch/entry、revision、未知隐藏三字段。
reason 按 root 确认接受 null 或 1..160 字符，journal_revision >= operation_revision。
通常 may_have_sent 必须有写水位；root 明确的持久标记失败例外接受
`storage_fault=true/status=unconfirmed/may_have_sent=true/write_sequence=null/observed=null`。
该例外仍未确认，不能降回未发送。root 另确认持久 mark/finish 失败不能虚构耐久版本：
仅同ID/冻结前像/entry的旧 pending → unconfirmed + may_have_sent + storage_fault
可在同 operation_revision 接纳；已知写水位不抹除，故障终态不能再变成 pending、
not_sent 或成功，也不能覆盖已验证的 reply/unexpected 终态。

只有精确单原文文本的 reply_observed 才显示“已收到神树的后续指引；保存结果尚未核验”。
unexpected_reply 的所有文本仍以 textContent 呈现，不生成任何菜单、选项ID或按钮。
所有结果 hidden_count=null、hidden_write_verified=false、persistence_verified=false。
UI不解析原A7代替服务端验证；host负责完整原字节、真实写水位、唯一通道及持久记录归属。

预览时不产生 UUID 或请求；取消零 POST。确认冻结请求且双击只发一次；发送后取消
不能声称撤销。网络失败和带 serverRejected 的 HTTP 异常都不能单独证明未发送，
只保留未知且防止重发；只有有效 not_sent 收据可以解除该ID的本地防重复保护。
SSE 同ID也逐字段匹配冻结请求，不能借异目标/前像收据释放 flight。
已接纳终态和 may_have_sent 单调；晚 HTTP 成功、pending 或异常不能覆盖先到 SSE 终态。
旧 epoch/stream/event ID、未来 entry、畸形或倒退收据拒绝。

busy 只包含当前草稿、本地 flight、当前绑定源 summary.blocks_actions；prior_session
历史和 prevents_repeat 只禁止本功能再次询问，不把未知保存结果变为全客户端永久锁。
页面内记录按角色 name/type 隔离，entry/流变化释放旧源；硬刷新只读 host 持久历史，
不自动 POST。不写 sessionStorage/localStorage，跨重启防重复由 host journal 提供。

## 有限离线验证

全部 synthetic DOM/transport，无浏览器或网络，无素材或缓存依赖。

|命令|结果|日志|
|---|---|---|
|`node --check web/quest-handoff-ui.js`|通过|工具调用输出|
|`node tests/js/test_quest_handoff_ui.js`|25组通过，含严格字段/边界的子用例|`var/t1043/ui-fault-final.log`|
|`node tests/js/test_quest_action_ui.js`|19组通过|`var/t1043/quest-action-regression.log`|
|`node tests/js/test_starter_reward_ui.js`|20组通过|`var/t1043/starter-reward-regression.log`|
|`node tests/js/test_hard_reload_resume.js`|19组通过|`var/t1043/reload-regression.log`|

首轮22组、补强后的23组及24组日志分别保留为 ui-first.log、ui-envelope.log、
ui-final.log；同版本故障边界另加第25组。没有删除或
覆盖原失败，以上运行均通过。本次未运行默认全套、缓存构建或实服检查；隔离树缺本地
生成缓存不作为产品回归。根审正常页面/接线、跨 Python→UI 真实投影及实服后续均未完成。

写入已授权隔离树时使用工具级沙箱提升；无自动审批拒绝。新 web 文件被仓库通用
`web/*` 规则忽略，因此交付时仅对该独占源文件 force-add，不修改公共 .gitignore。
提交内容限定三个新文件；不合并、推送、删除树或恢复旧树。
