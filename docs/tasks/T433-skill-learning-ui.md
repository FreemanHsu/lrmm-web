# T433 · 正常 NPC 技能学习 UI

基线 `a4b20922f39cf99cb58258297c34422699aee469`，隔离分支 `codex/t433-skill-learning-ui`。仅新增本任务单、`web/skill-learning-ui.js`、`tests/js/test_skill_learning_ui.js`；不修改公共页面、NPC、连接或世界文件。复用 T418/T420/T421 的原菜单与配置证据，不新增原件研究。

`SkillLearningUI(view)` 提供 `sync(state[, generation])`、`event(e[, generation])`、`clear()`、`canPreview(dialog)`、`preview(dialog)`、独立 `busy` getter，以及确认/取消/绘制方法。`state.skill_learning` 与 `{type:'skill_learning', state:{candidate,operation}, epoch, id}` 使用冻结契约；候选、前像、费用和收据按精确字段验证。`view.skillLearningGate()` 必须返回空字符串允许操作或非空玩家文案阻止操作；缺失和非字符串结果均保守禁止。`busy` 不调用该共享 gate，避免 root 合并各 UI 忙态时递归。

仅当前完整 NPC267 对话中唯一 201 可打开回避术预览。实际可见实体 key/id/resource、菜单 revision、epoch/stream/map/actor、完整技能表与 GP/SP 前态均需匹配。预览深拷贝候选，显示实际费用和 GP/SP 前后计算、学习后 0 级需继续分配技能点；不修改权威世界。菜单、候选费用或同 epoch 前态变化使草稿失效，取消零 POST。确认严格发送候选去掉 cost 后加 request_id 到 `/api/skills/learn`；双击、收起和重复确认不重发。

当前 SSE/快照收据优先于所有迟到 HTTP 结果，终态不回退。确认收据检查完整技能/余额字段及本次已知费用；HTTP 本身不能确认学习。未收到收据的未知结果只触发一次只读 refresh；收到 conflict/unconfirmed 同样只读恢复，保留忙态。明确提交前 HTTP 拒绝使请求退役、候选失效，须重开原菜单。已收到 pending 的迟拒绝不能解除锁。旧 stream/epoch/actor/map/id 不能确认新操作；同 epoch 重新同步保留尚未解决的本请求，其他请求不能替代它。历史记录仅展示，不自动提交、不当作新收据。

`clear()` 清除世界/菜单和未提交草稿，但保留 request、unknown 及 pending/conflict/unconfirmed 收据，`busy` 仍为真。同 epoch 缺少 world 的中间快照也不能消除未决请求。新 epoch 或明确的不同 map/actor 全量上下文才将旧当前请求 ID 退役并清当前操作；服务器提供的 prior_session 仅作历史展示，不成为发送许可。

## root 接线

建议放在正常 NPC 区域，外层可用现有面板切换机制；模块只切换内部 preview 的 hidden，不负责打开工具栏面板：

```html
<section id="skill-learning-panel" aria-label="学习技能">
  <h3>学习技能</h3>
  <div id="skill-learning-preview" hidden>
    <p id="skill-learning-details"></p>
    <button id="skill-learning-confirm" type="button">确认学习</button>
    <button id="skill-learning-cancel" type="button">取消</button>
  </div>
  <p id="skill-learning-status" role="status" aria-live="polite"></p>
</section>
```

- 脚本加载后 `window.skillLearningUI = new SkillLearningUI(view)`；必需 DOM 为 `preview/details/confirm/cancel/status`，统一 `skill-learning-` 前缀，外层 panel 由 root 使用。
- 正常 NPC267/201 按钮只调用 `skillLearningUI.preview(dialog)`，返回 true 后展开面板；不走普通 `/api/npc/select`。root 已确认在此分支绕过 `NpcUI.run`，避免 run 自身的 busy 被共享 gate 当作外部占用。202 仍走原 NPC 选择。
- root 实现 `view.skillLearningGate()`，检查其他 UI 独立忙态、NPC busy/pending/uncertain、移动/战斗及已有共享门禁，不读取本 UI busy；其他操作的共享门禁纳入本 UI busy。
- 正常全量状态调用 `sync`，live 事件准入与派发增加 `skill_learning`，正常世界更新后调用 `event`/`paint`；这样余额、技能或实体变化在确认前即时使草稿失效。旧流由 live generation 屏障过滤。
- 收起面板可以调用 `cancel()` 清未提交草稿；已提交操作不撤销。断开/重连沿已有 `clear()`/phase 事件；sync 提供 `npc_session.dialog`、完整 world、last_event_id。

## 验证与边界

`node tests/js/test_skill_learning_ui.js`：19 组通过。包括费用展示/实际费用核算、取消零 POST、单次严格请求、共享 gate fail closed/无递归、畸形候选/收据、旧候选/前态/实体失效、SSE/快照先于迟 HTTP、pending/终态锁存、不完整中间快照保留未决、其他请求隔离、历史只读、一次恢复、恢复失败与真实 LiveConnection 换流。相邻 `test_skill_allocation_ui.js` 20 组、`test_starter_reward_ui.js` 20 组通过。测试全部使用合成 DOM、状态和网络替身，无真实学习或资产操作。

公共接线、真实 Chrome 布局/输入、实际原菜单、真实 46/BE/49/A7、实服学习后 SP 分配与恢复保存留给 root 集成验收，不将离线结果宣称为实服完成。未访问凭据、真实 journal、SQL、缓存、进程或网络；没有仅留在 var 的产物。里程碑后的工作树与分支清理由 root 核查成果集成、补丁等价、干净及无独有材料后统一执行。交付后停写。
