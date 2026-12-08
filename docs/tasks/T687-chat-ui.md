# T687 · 正常定向私聊面板

状态：独立模块与离线 DOM 专项已完成，等待 root 公共接线/集成验收；不代表实服或完整聊天验收。共同基线 `a149648`，分支 `codex/t687-chat-ui`，工作树 `/Users/jun/.codex/worktrees/t687/lrmm-web`。遵循 CURRENT/CONTRACTS 与 T682 的协议和授权边界。

## 本批交付

- `web/chat-ui.js`：收件角色、正文、显式发送、清空未发送草稿；每次新动作生成独立 UUID。发送后清空正文防止误按重发，仍可编写新草稿；收起面板仅隐藏，保留未发草稿。
- `web/chat-ui.css`：有界滚动列表、长文本安全换行和正文输入布局。
- `tests/js/test_chat_ui.js`：15 组纯 Node/虚拟 DOM 专项，不使用浏览器或真实网络。
- 本文件：接线约定、验证及未验收范围。

目标严格可打印 ASCII 1–12 字节、无空格，正文 1–127 字节、非纯空格；不裁剪输入、不解释斜杠或频道命令。UI 说明这是首批支持范围，不是原版字符限制。所有名字、正文、状态用 textContent；7F 仅单独显示目标级失败，不归因到任何请求；收到对方消息及 HTTP 成功均不推定送达。

状态中文分别为“正在发送”“已提交发送，未确认送达”“发送结果不明，不会自动重发”“收到私聊”“服务器拒绝向此角色发送（未关联具体消息）”。无重试、定时器、自动重登或恢复发送。网关拒绝只显示通用友好原因，不把底层异常直接输出。

## root 精确接线

在 HTML 引入 `chat-ui.css` 和 `chat-ui.js`（脚本须早于 world-player 初始化）。使用现有 play-shell 按钮管理显隐，**不新增快捷键**：

```html
<button type="button" data-panel-target="chat-panel" aria-controls="chat-panel" aria-expanded="false">私聊</button>
<section id="chat-panel" class="play-panel" data-shell-panel hidden tabindex="-1" aria-label="私聊">
  <button type="button" class="panel-fold" data-panel-close="chat-panel" aria-controls="chat-panel">收起私聊面板</button>
  <h2>私聊</h2>
  <p>收起只隐藏面板；未发送的草稿会保留，已发送消息不会撤销。</p>
  <small id="chat-policy"></small>
  <label>收件角色 <input id="chat-recipient" type="text" maxlength="12" autocomplete="off" spellcheck="false" aria-describedby="chat-policy" disabled></label>
  <label>正文 <textarea id="chat-text" maxlength="127" autocomplete="off" spellcheck="false" aria-describedby="chat-policy" disabled></textarea></label>
  <div class="controls"><button id="chat-send" type="button" disabled>发送私聊</button><button id="chat-clear" type="button" disabled>清空未发送草稿</button></div>
  <p id="chat-status" role="status" aria-live="polite"></p>
  <ol id="chat-messages" aria-label="本会话最近 128 条私聊消息"></ol>
</section>
```

```js
window.chatUI = new window.ChatUI({
  document,
  // root maps these fields to its actual live/viewer references:
  getContext: () => ({ epoch, generation, world, ready, phase }),
  onSend: body => live.post('/api/chat/whisper', body),
});
chatUI.sync(state, generation); // complete HTTP/SSE snapshot, state.chat at top level
chatUI.event(event);            // chat_state {epoch,chat}, phase and local ready
chatUI.clear();                 // mode/world/session disposal, pagehide and connection loss
```

`getContext.world` 与 `sync(state,generation)` 的 `state.world` 必须为同一对象。epoch/generation 必须是非负安全整数；state.ready=true、phase=online 才建立绑定；live 在 hydrate 期间 ready=false 可保留完整快照，随后现有 local ready 事件只开启展示与输入。普通 phase 非 online 清掉消息、草稿、busy 与绑定（包括 LiveConnection 先递增 generation 再报告 phase 的顺序）。新 epoch/generation/world 强制清旧上下文；旧 HTTP 回调不能修改新会话。root 仍须按既有 SSE 代次过滤，不能把旧来源事件改标新代次。

`onSend(body)` 接收唯一 `{epoch,request_id,recipient,text}`，返回网关 `{message,chat}`。模块没有 fetch 或任何自主传输。HTTP 快照仅在发送后完全没有新聊天快照/事件、且包含本次相同 request_id/目标/正文时投影；否则保留新 SSE/快照。所有 chat_state 快照覆盖而不追加；同快照重复投影不会增加消息。最多显示末尾 128 条；256 次发送上限禁用新发送但仍展示收件。SSE 终态可先于 HTTP 释放本次发送 busy，旧 HTTP 不会释放后一次显式发送的 busy。UI busy 仅代表本地 HTTP 进行中，**不要加入资产全局互斥锁**；实际传输与服务端锁由 root adapter 控制。

输入框捕获自身 keydown/keyup/keypress 并 stopPropagation，不 preventDefault，不处理 Enter，保留正常输入与 IME；全局快捷键也应继续遵循既有输入元素/isComposing 防护。`clearDraft()` 零 POST，仅清草稿，不删除服务器历史或撤销发送。

## 实际验证与欠项

通过 `node tests/js/test_chat_ui.js`：15 组专项，含合法发送/唯一 ID、重入锁、ASCII 边界与原样斜杠、网关拒绝/未知零自动重试、无送达推断、7F 目标级独立行、SSE 先到/晚 HTTP 成功及失败、早 SSE 后再发送的旧 HTTP 隔离、快照覆盖/128 有界、同上下文刷新、epoch/generation/world 更换、先递增 generation 再 offline、hydrate/ready、旧事件、256 限额、畸形快照、隐藏/清草稿、IME/Enter 和 HTML 字面安全。另执行 `node --check web/chat-ui.js` 与 `git diff --check`。

未运行实服、API、SQL、Chrome、第二账户、消息实发或原 Windows 对照；无连接/进程/配置/共享缓存操作。本工作树不负责 index/world-player/live-connection/scripts/.gitignore 公共接线。中文发送、普通/队伍/公会频道、真实目标拒绝及双会话恢复仍是验收欠项，不能从离线专项宣称完成。

## 产物与里程碑清理

仅上述四个跟踪文件；无 `var` 产物、私有截图或仅在子树存在的证据。交付提交后停止写入；root 验收/集成核补丁等价并确认无独有未保存成果后，可按每里程碑规则清理此任务树/分支/附件。保留活跃任务及主集成分支/main。
