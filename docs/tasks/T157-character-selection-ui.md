# T157 玩家角色选择独立 UI

状态：独立模块离线交付，待 root 接线与验收。共享基线 `0c491d3`；2026-12-07。

## 范围与归属

仅新增 `web/character-selection-ui.js`、`tests/js/test_character_selection_ui.js` 和本任务单。root 负责 index、样式、LiveConnection、world-player、后端及整合测试。本任务没有联网、浏览器、游戏、SQL、资源、配置操作或 git 提交；不含创建、删除角色。

## 根页面接线

脚本提供 `window.CharacterSelectionUI`，Node 提供 `module.exports = CharacterSelectionUI`。

```js
const selectionUI = new CharacterSelectionUI({
  container: document.getElementById('character-selection'),
  onSelect: body => live.post('/api/characters/select', body),
  onCancel: () => normalLogout()
});
selectionUI.setState({phase, epoch, character_selection});
```

container 必须为专用容器。所有 DOM 通过其 `ownerDocument.createElement` 创建，不依赖全局 document，不解析 HTML。模块同时控制 container 与内层 panel 的 hidden，初始隐藏；仅 selecting phase 且 selection 为对象时显示。没有 selection 或离开 selecting 后清空本地选择、错误和请求归属并隐藏容器，避免空面板占位。根页面无需另设 hidden。

公开方法：`setState(fullState)`、`selectSlot(slot)`、`confirm()`、`cancel()`、`locked()`。DOM 为 `panel`、`fieldset`、`status`、`confirmButton`、`cancelButton`；`slots[0..2]` 各含 `{row,label,input,text}`，样式类为 `character-selection-panel`、`character-selection-slot`。根侧将当前流的 character_selection 事件组装成完整 state 后调用，不将事件对象本身当 state。LiveConnection 仍负责 stream/event id 排序；UI 额外拒绝较低 epoch 及当前显示会话内较低 selection_id。

`character_selection` 为 null 或 `{epoch,selection_id,status,characters}`。只有 epoch 与 full state 相同、安全整数 epoch/selection_id、waiting/submitted、最多三个无重复的 slot 0..2、非空字符串姓名才能选择。异常列表禁用确认并提示刷新，保留取消。UI 不替代后端原字节姓名和记录合法性校验。

三个原槽位各有原生 radio 与 label，空槽没有可选角色或创建按钮。无默认选择；原 type 0/1/2/3 显示迪特/简/芬莉/波伊，未知数字原样显示为“类型 N”。显示实际姓名、类型和等级，stats/status/status_time/pets 不推断额外可操作功能。所有动态文字使用 textContent。fieldset/legend、关联 label、原生 button、role=status/aria-live 提供基础键盘与读屏语义；未进行真实浏览器辅助技术验收。

## 提交、取消与异步隔离

仅显式“进入游戏”调用一次 `onSelect({epoch,selection_id,slot,name})`。立即锁住 radio 和确认，重复调用 confirm 不重发。成功返回仅表示已提交，不隐藏面板、不宣称已入图、不写 full state。预期 root 回包 `{selected:true,epoch,selection_id,slot}`；UI 不把返回内容当世界状态。权威 submitted 状态锁存，不能被同 ID waiting 降级，也不会被迟到 HTTP 拒绝覆盖。

`error.serverRejected === true` 表示明确拒绝：安全显示字面原因，清除本地选择，要求用户重新手选；无自动重发。普通异常表示结果不明，提示刷新且保留锁。root 的 `live.refresh()` 应先给非 selecting phase，再从权威 state 恢复 waiting 或 submitted；该过程本身不提交。普通相同 waiting 重绘不能解开不明结果，防止旧投影重复提交。新页面直接 waiting hydrate 可恢复选择，不触发 login 或自动选角。

取消始终绑定 root 既有正常 logout（包括空列表与 submitted），没有选角专用关闭协议。onCancel 必须返回 logout Promise，失败应 reject，不能在适配层吞掉错误。取消锁住按钮并隔离旧 onSelect；回调返回本身不代表已下线，仍等待权威 phase 清理。异常只提示下线未确认与刷新，不自动重发。新 epoch、selection_id 或 phase 使旧 select/cancel await 无权修改新面板。

## 离线验证

`node tests/js/test_character_selection_ui.js`：20 组通过。涵盖 CommonJS/window 导出、独立 ownerDocument、三个槽位、恶意姓名安全文字、四种原类型及未知类型、原生可访问结构、严格提交 body、立即防双击、输入 state 不变、空列表取消、submitted hydrate/锁存、明确拒绝手动重选、网络不明刷新恢复、同步异常、换代清错误、旧 epoch/id/phase/null await 隔离、权威 submitted 优先、取消竞态、取消失败、所有非 selecting phase 清理、同 waiting 保持请求归属、无效列表、过期状态、姓名变化废弃未发送选择。

`node --check web/character-selection-ui.js`：通过。验证仅 Node fake DOM，未声称真实服选角、浏览器布局、正常角色入图或完整客户端已验收。
