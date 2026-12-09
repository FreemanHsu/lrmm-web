# T1020 · 遮蔽术本人目标界面

基线 `a19f02cc`；独占分支 `codex/t1020-pet-positive-ui`。只新增 `web/pet-positive-ui.js`、`tests/js/test_pet_positive_ui.js`、本任务和 `var/t1020/`。测试文件沿现有下划线命名约定，已通知root。未发现适用AGENTS.md。已读T1015/T1016、`gateway/pet_positive_skill.py`、宠目标和主人解毒界面及其合成测试。原名来自`web/skill-catalog.js`的18条目：“遮蔽术”。没有修改公共接线。

## Host接口

`new PetPositiveUI(view, document)`，document可注入；支持 `hydrate(state, stream)` / `sync(state, stream)`、`onEvent(event, stream)` / `event(event, stream)`、`paint()`、`cancel()`、`clear()`、`select()`、`selectCaster(slot)`、`confirm()`、`hasPreview()`、`busy` getter。busy包括预览、提交中、pending和unconfirmed；取消仅撤销未发送预览，不释放已发送未决锁。

view依赖 `live.ready/epoch/generation/pending/motion/bridgeNow()/post()/refresh()` 及 `petPositiveGate()`；可提供`view.$(完整id)`。共享gate只在空串时放行，缺失或非字符串拒绝；root应检查其它手动预览、未决操作及自动战斗，排除本组件自身busy以免递归自锁。其它入口则需检查`view.petPositive?.busy`并在切换操作时取消它的未发送预览。每次权威world/motion/连接/操作变化须转发event或paint。

顶层snapshot明确新增`state.entry_generation`，值取session的`self.entry_generation`。这是root检查真实snapshot后指定的新公共字段；现有world/player均不提供它，UI不猜测、不使用宠generation代替。缺失、0、boolean或非安全整数时不能预览。目标固定 `{kind:3,id:world.player.entity_id,entry_generation:state.entry_generation}`，owner id限制0..1023。

`state.pet_positive_capabilities`严格为`{casters:[{caster,profile,cooldown_until}]}`；caster四键`{slot,generation,resource:278,level:35}`，slot0..2，generation正安全整数。profile与Python完全同值同字段：

```json
{"profile_id":"own-pet18-level3-self-v1","skill":18,"level":3,"resource":278,"pet_level":35,"pet_generation":7,"mp_cost":16,"max_distance":8,"cooldown_ms":5000,"effect":5,"target":"owner"}
```

示例pet_generation7须等于对应caster.generation。空/缺失/异常capability不提供资格；不会从资源号或等级自行授予。当前完整宠列表、存活variant0、当前14项stats、MP≥16、本人存活、完整技能快照、本人完整效果表且effect5为空、本人/宠物静止、宠到本人≤8格、无待移动/普通攻击、共享操作锁与服务器时钟冷却均在预览和确认重核。

`state.pet_positive_operation`来自纯模型public加必需`epoch,started_ms,write_started_ms,cooldown_until`，可带boolean`prior_session`；额外字段拒绝。T1018已对齐：预约时间started_ms固定；预写write_started_ms=null、CD0、三证false；实写后write_started_ms固定且≥started_ms，CD严格等于write_started_ms+5000。写时MP可比预览/预约自然恢复，首次实写前允许expected.mp重取；已有实写回执以后冻结MP与两个时间。

事件沿现有envelope：`{type:'pet_positive_state',epoch,id,capabilities,operation}`、`{type:'pet_positive_operation',epoch,id,operation}`，可带匹配stream。递增id、水位、epoch/stream均验证；phase本地无envelope事件、phase.state和ready沿PetTargetUI约定处理。迟到旧HTTP不会改变当前操作；HTTP成功正文不作为收据，未知结果最多请求一次refresh、绝不自动重发。

POST固定 `/api/skill/pet-positive`：

```js
{epoch, request_id,
 caster: {slot, generation, resource:278, level:35},
 target: {kind:3, id:ownerEntity, entry_generation:sessionEntry},
 expected: {skill:18, level:3, mp_cost:16}}
```

前端不传身份字节/额外技能参数，不改HP、MP或效果，不补发、退款或预测收益。已确认必须同时mp_observed、result_observed/raw_result1、effect_observed。六种证据到达顺序可逐步pending；pending全三证、错误终态证据、非布尔值、错误时间/未知字段拒绝。原始结果码仍按纯模型严格验证，但不显示在玩家界面。所有终态封存；unconfirmed保留共享锁。旧登录非pending收据可展示历史，但不补成当前成功。

当前遮蔽效果只读取精确形状的`world.skill_effects`。历史effect_observed不代替当前效果；先收到结束、后补齐施放三证不会重挂效果。无本地6000ms到期、收益数值或原表现模拟。

## Root公共接线片段

在现有正常技能区域加入以下元素，加载脚本并在建立view后构造controller；不要为技术字段增设玩家输入：

```html
<section aria-label="宠物遮蔽术">
  <label for="pet-positive-caster">施法宠物</label>
  <select id="pet-positive-caster"></select>
  <button type="button" id="pet-positive-select">预览遮蔽术</button>
  <button type="button" id="pet-positive-confirm" disabled>确认施放遮蔽术</button>
  <button type="button" id="pet-positive-cancel" disabled>取消预览</button>
  <p id="pet-positive-preview"></p>
  <p id="pet-positive-status" role="status" aria-live="polite"></p>
</section>
<script src="pet-positive-ui.js"></script>
```

```js
view.petPositive = new PetPositiveUI(view, document);
// 完整状态、单个事件（在live应用到world/motion之后）以及周期绘制：
view.petPositive.hydrate(state, live.generation);
view.petPositive.onEvent(event, live.generation);
view.petPositive.paint();
```

root负责index/viewer/play-shell/quickbar/live-connection等唯一公共接线及跨技能锁；本提交不改这些文件，不添加快捷栏拖拽或自宠/他人目标。

## 有限验证和交付边界

验证记录见`var/t1020/`。`ui-initial.log`为初次22组通过；矩阵测试改为复用一份内存UI以消除重复创建VM的开销，`ui-efficient.log`同22组通过。追加从T1016 Python纯模型实际生成的profile与六排列public fixture兼容性测试后，`ui-final.log`为23组全部通过；`build-primitives-fixture.py`可离线重建fixture。`node --check`及暂存diff空白检查通过，`checks.json`记录命令与退出码，`source-hashes.json`记录最终源/参考的SHA256。没有实服、HTTP游戏请求、SQL、浏览器、服务管理、缓存或账号操作；所有Node HTTP桩都是内存Promise。UI离线合成覆盖精确单POST/取消0POST、三个宠槽、六排列三证、全部256结果码×五种可判定状态×八种证据组合、严格字段、能力/效果未知、身份代际/entry/epoch/stream与水位、静止/距离/共享锁、预约到实写MP重取、冷却、晚HTTP/旧收据/新登录历史及无本地效果到期。新JS可能被ignore，提交使用精确force-add。

尚未验证公共页面接线、真实成长/召唤资格、真实消费和45、收益/覆盖、原视听表现与Windows。本任务完成离线代码提交后停止，交root顺序验收。
