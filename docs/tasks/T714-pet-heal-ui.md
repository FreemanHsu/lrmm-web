# T714 指定自有宠物治愈 UI

基线 `ba9962a`；隔离树 `/Users/jun/.codex/worktrees/t714/lrmm-web`，任务分支 `codex/t714-pet-heal-ui`。仅新增本记录、`web/pet-heal-ui.js` 和 `tests/js/test_pet_heal_ui.js`。交付后停止，待 root 验收与集成；本任务不是实服完成。

## 已实现入口与接口

`window.PetHealUI(view)` 使用固定 DOM：`pet-heal-choice`（select）、`pet-heal-select`、`pet-heal-confirm`、`pet-heal-cancel`（button）、`pet-heal-preview`、`pet-heal-status`（p）。公开 `sync(state,generation=live.generation)`、`event(e,generation=live.generation)`、`paint()`、`clear()`、`select()`、`confirm()`、`cancel()` 和只读 `busy`。CommonJS 导出仅供离线测试。

`busy` 只读自己的未发送 preview 或未决 flight，不调用共享门禁。root 负责 `view.petHealGate()`，只有严格空字符串放行；缺失、非字符串、非空原因均阻塞。此门禁须排除 PetHealUI 自身并纳入其他技能、物品、经济操作、移动、战斗等互锁；本任务不改公共门禁、不操纵原自疗按钮、不发送移动。

可信能力必须精确为：

```js
state.pet_heal_capability = {
  skill: 6, level: 5, target: 'own_active_pet',
  mp_cost: 70, max_distance: 8, cooldown_ms: 4000
};
```

选择只来自 `world.pets['0:slot']` 的 0–2 出战槽。要求 storage/slot 相符、正 generation/resource、`stats_current===true`、完整且数值合法的 14 stats、HP/maxHP 与 stats 一致及存活；口袋宠不进入下拉。主人同样要求完整 14 stats、存活和至少 70 MP，技能全量完整且唯一 skill6/lv5，宠物全量完整。界面显示宠名、等级、HP、主人 70 MP、满 HP 仍消耗与共享冷却；动态文本仅使用 textContent。

从现有 `LiveConnection.motion` Map 读取主人 key0（generation0）及宠物 key(slot+1)（generation 与目标一致）。双方需 position_valid、无 position_requires_resync、合法 cell/target 且完全相等、无 live.pending，切比雪夫距离不超过8。没有按动画时间推断到位、自动接近或猜射线，最终地图/资源/射线条件由服务端判断。

请求只在明确确认时发送一次 UUID：

```js
POST /api/skill/heal-pet
{
  epoch, request_id,
  expected: {skill: 6, level: 5, mp, hp, max_hp},
  target: {slot, generation, resource}
}
```

取消和切换目标为零 POST。绑定 epoch、stream generation、world 对象、map、player.entity_id 与目标 slot/generation/resource；HP、maxHP、主人 MP、技能、连接或目标变化使未发送预览失效。未将 record_hex/raw_hash 当永久身份。root 确认不新增公开私有 entry/owner token：现有 owner_pet_context/entry_generation 只由 T712 服务端守卫；world.entity_generation 是其他实体序号，本 UI 不使用。

## 回执与恢复

只接受精确的 pet_heal、skill6/lv5、target、expected、epoch 与 request_id 归属，校验 T711 public 布尔证据及可选 raw_result/prior_session/started_ms。confirmed 必须主人 MP、目标 HP、成功三证均为 true 且 raw_result1；rejected 仅 raw2/4/6 且未观察 success。不同槽、generation、resource、主人 HP 冒充目标 HP 或宠物 MP 冒充主人 MP 的前像均拒绝。

HTTP 即使携带 confirmed 也不是 ACK；只有 SSE 或当前权威快照中的匹配 operation 可确认，不从当前 HP/MP 数字补证。未知 HTTP、网络异常、部分回执或 unconfirmed/conflict 每 request_id 最多一次 `live.refresh()`，不发 login/resync 或重发技能；同 epoch 刷新保留未决归属。仅在无回执且 `serverRejected` 的安全 HTTP 拒绝时释放；一旦有 pending，迟到拒绝不能解除锁。

confirmed/rejected 解锁，unconfirmed/conflict 保持忙碌直到当前连接恢复或新 epoch。终态锁存；迟到 pending、旧 HTTP、旧 stream/SSE、旧快照、已退休 request_id 不覆盖终态或新操作。目标替换后旧 confirmed 不能确认新宠，未决锁保留等待权威恢复。离线 phase/clear 禁用并清未发送选择，但不清未决 flight；新 epoch/map/主人退休旧请求。prior_session 的非 pending 旧回执只显示历史，不确认当前操作或重新施放。

## 离线验证

`node tests/js/test_pet_heal_ui.js`：20/20 通过，使用合成内存 DOM、状态、motion、HTTP promise 和 SSE；没有账号、资产、网络、SQL、资源缓存、浏览器或真实协议写入。

覆盖三个槽的目标选择/取消、精确 body 与单次提交；能力与完整数据失败关闭；主人/宠物静止和距离8边界；HP/MP/maxHP/目标换代失效；raw hash 更新不冒充身份变化；共享 busy 无递归；错目标与前像、三证、满 HP；HTTP 不确认、部分/未知结果仅一次刷新；raw2/4/6 拒绝与未知 raw 保锁；终态抗迟到；同 epoch 刷新、旧 stream/HTTP/SSE、新 epoch/map/主人、历史记录、目标替换、离线及刷新失败。后续额外运行 `node --check web/pet-heal-ui.js` 和 `git diff --check`。

## 根接线与验收欠项

root 添加公共 HTML/script、创建实例、同步/派发/paint 与共享门禁，提供可信 capability；现有 LiveConnection 在应用 owner_pets 后更新 motion，页面应保持 world.pets 与其权威投影一致。公共 UI、默认全库检查、实际 Chrome 及实服由 root 负责；此任务不声称已覆盖。

实际 skill6/lv5、MP≥70、自有存活出战宠的正常选择/取消/施放、主人扣 MP/宠物 HP/99 三证、真实拒绝、断线恢复、资产核对与原 Windows 表现仍待验。原 T709/T711 未验边界保持，不因离线 UI 测试而标完整验收。本任务无独有 var 产物，验收集成后可按里程碑清理规则安全归档提交并清理工作树/临时分支。
