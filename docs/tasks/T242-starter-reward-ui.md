# T242 — 首次复合奖励预览与收据 UI

2026-12-07；root 分派基线 d5b87fa。仅拥有并新增 `web/starter-reward-ui.js`、`tests/js/test_starter_reward_ui.js` 与本文。已读 README、CURRENT、CONTRACTS、T221/T236/T239、pet-revive-ui/npc-ui/live-connection 及对应 JS 测试。未运行 Git、网络、浏览器、真实游戏操作；未读写配置、凭据、现网 journal 或缓存。当前交付仅有限 fake DOM/mock transport 验证，不代表首次奖励已领取或实际浏览器已验收。

## 接线合同

公开 `window.StarterRewardUI(view)`，`view.live` 提供 `ready/epoch/generation/pending/post/refresh`。公开方法 `sync(state)`、`event(e)`、`clear()`、`paint()`、`canPreview(dialog)`、`preview(dialog)`、`cancel()`、异步 `confirm()`、异步 `refresh()` 与只读 `busy`。

root 后续放行 .gitignore、加载脚本并实例化 `starterRewardUI`，增加以下必需 DOM（所有文字均用 textContent，禁止 innerHTML）：

```html
<section aria-label="新手首次奖励">
  <p id="starter-reward-status" role="status"></p>
  <div id="starter-reward-preview" hidden>
    <p id="starter-reward-details" style="white-space:pre-wrap"></p>
    <button id="starter-reward-confirm" type="button">确认领取一次</button>
    <button id="starter-reward-cancel" type="button">取消预览</button>
  </div>
  <button id="starter-reward-refresh" type="button">同步奖励状态</button>
  <div id="starter-reward-history" aria-live="polite"></div>
</section>
```

`sync` 读取顶层 `starter_reward`、`npc_session.dialog`、`world`。`event` 接受当前 epoch 的 `starter_reward {state}`、`npc_session {state}`、非 online `phase`；普通世界事件触发再次验证和重绘，世界仍由原 reducer 更新。若事件另带 `stream`，要求等于 live.generation；正常 wire SSE 的 stream 归属由 LiveConnection 先过滤。所有 UI 同步后及 live.ready 变更后应再次 paint，避免 onState 尚未 ready 时禁用状态滞留。

含完整 `state` 的 phase 事件直接调用 sync，因此 ready=false 的离线/切图快照也能展示 journal 历史，不依赖只在 ready 时调用的 hydrateLive。无 state 的重新连接/切图通知才 clear；clear 保留既有不明锁，后续真实 summary 才能解除。重复 phase/hydrate 同步不发送请求。

NpcUI 菜单 383 唯一 choice2 应以 `canPreview(dialog)` 决定是否开放，点击只调用 `preview(dialog)`，不要送普通 `/api/npc/select`。正常关闭预览调用 `cancel()` 零 POST。组件特意不把 npcUI.busy 当 externalBusy，避免 NpcUI.run 包裹本地 preview 时自锁。root 应在其他 NPC 动作入口和其余移动、经济、战斗、技能、宠物等入口检查 `starterRewardUI.busy`；正常退出、恢复登录与只读同步不能被动作锁挡住。

与 root 商定：本组件检查 `inventoryTransferUI.localBusy()`，不调用 `locked()`；root 将现有本地请求/世界等待判据抽为 localBusy，locked 可再叠加 starter gate，避免草稿 busy 递归阻断自身确认。本组件未修改 inventory-transfer-ui.js。其他 externalBusy 使用现有宠物/复活/商店/技能/背包/移动/战斗/拾取本地状态。

## 状态、发送和文案边界

严格接收已冻结 summary：`{profile,available,reason,candidate,operations,storage_fault,revision}`，profile 固定 `starter383-first-grant-v1`。candidate 严格六字段，检查安全整数 epoch/revision、NPC key、resource383、64 位小写摘要；summary 和 candidate 额外字段拒绝。公开 receipt 核验用于门禁/呈现的字段以及两阶段后态形状；不是重复实现完整后端 journal 验证器。畸形状态保守禁用新提交。

兼容旧网关/历史离线回放：若 snapshot 完全没有 starter_reward 字段，只禁用新奖励入口，不把缺少新能力视为 invalid，不锁住既有玩法。若此前已经存在 flight/unknown/畸形状态/历史未决或存储故障，缺字段不能清除这些锁；跨 epoch 无法确认身份时隐藏旧历史正文但保留结果待核锁。显式 null/undefined/畸形 summary 仍 fail closed。

candidate 必须与当前菜单的 npc/resource/revision、唯一 choice2 及当前实体一致，available 为 true、当前 ready，并且没有 profile 墓碑/动作冲突，才允许预览。预览深拷贝 candidate，并捕获页面 stream/serial；候选、菜单、实体或 stream 改变则取消草稿。相同 journal revision 仍接受新 summary，因为菜单和可用性变化未必写 journal；较低 revision 不覆盖当前证据。

预览明确当前只有专用角色 1707120701 首次领取，属于网页首版限制，不冒称原 once flag；说明复合物品、六只口袋宠物、称号、传送和复活点变化。静态说明只是原脚本目标，没有假资源、价格、随机宠物样本或实际到账图。口袋宠物需另行复活并重新评价召唤条件，不自动复活或召唤。

确认发送且仅发送 `/api/npc/starter-reward`，body 为候选全部字段加一个 UUID request_id，不含 choice、不走 `/api/npc/select`。同步设置 flight 后才 await，防双击；取消草稿零请求。HTTP 的成功/错误/错误文本均不作为结果证据，没有对应当前收据时只调用 live.refresh；不会自动再次 POST。即使明确 HTTP 拒绝也通过状态同步判定，防止泛化错误被误当未发送。同步失败或没有实际 snapshot 更新时继续 unknown 锁。

same-epoch clear/sync 保留未完成 HTTP flight，旧流回复不能提前开放第二次提交。新 epoch sync 可撤旧 flight；旧 HTTP completion 不改新状态。当前 SSE 收据优先于任何 HTTP 成败，已收到对应收据后迟到 HTTP 错误不触发结果降级。刷新不会从历史记录恢复可发送草稿；state.operations 由服务器按当前 selected 身份过滤，组件只替换显示，不自行拼接其他身份历史。

历史记录可跨 original_epoch 展示，绝不写 world 或补物品/宠物。delivery 的 prepared/may_have_sent/not_sent 与后态独立；may_have_sent 明示“不代表奖励成功”。后态只显示可见目标匹配、存在差异（字段路径）或结果待核，并区分目的入图/重登阶段；每条继续显示存档未核、复活点未知、口袋宠物需另行复活。没有“已保存”“已召唤”“领取成功”结果文案。busy 汇总草稿、flight、unknown、畸形状态、storage_fault、收据 blocks_actions。

## 离线验证

执行 `node --check web/starter-reward-ui.js` 和 `node tests/js/test_starter_reward_ui.js`，最终 **19 组通过**，有限 fake DOM 与 mock transport，无真实 browser/fetch。覆盖：

- 本地预览/取消零请求；准确唯一专用 POST、双击保护。
- 同 journal revision 的候选变化、菜单变化、实体删除和 stream 改变取消草稿。
- 候选严格类型/字段、唯一 choice2、畸形选项和错误 NPC 防御。
- HTTP 未知/明确拒绝只同步，失败保持锁；same-epoch clear/sync 保留 flight。
- SSE 优先旧 HTTP、较低 revision、旧 epoch 和显式旧 stream 事件不覆盖当前记录。
- 历史三种后态文案、世界零变更、输入副本隔离、身份切换清历史。
- 存储故障、畸形 receipt、外部动作互斥；inventory localBusy 不递归。
- 同步恢复只读，不重发。
- 旧网关缺少奖励能力不锁既有玩法；请求后/未决历史存在时缺字段继续保守锁定，显式畸形值不冒充能力缺席。
- ready=false 的离线/切图 phase snapshot 保留历史收据；重复同步零请求。

root 后续负责 HTML/CSS/事件转发/全入口共享门禁、默认测试脚本接线、真实离线浏览器和后端契约集成验证。本任务不声明真实奖励、随机产物、复活点或存档结果。
