# T388 · 普通装备单步穿脱 UI

2026-12-07。基线 `d5abfb4`，工作树 `codex/t388-equipment-ui`。范围为两新增 `web/equipment-ui.js`、本记录，以及修改 `tests/js/test_equipment_ui.js`（原被动 reducer 测试逐字保留，追加交互测试）。未修改共享生产模块、HTML、dispatcher、测试入口脚本、配置或缓存；未联网、读凭据、访问 18800、SQL、进程或实服。

## 已实现

`EquipmentUI(view)` 提供 `sync(state)`、`event(e)`、`clear()`、`paint()` 和仅表示自身请求状态的 `busy` getter。源选择为背包/已装备两个列表，一次只保留一个预览；取消零 POST，确认单次 POST，收起外层面板仅隐藏。允许显示不支持或受限制的物品及理由，不提供自动交换、目标背包格、串行宏或属性预测。

- 严格读取顶层 `equipment_capabilities.items` 的完整五字段 profile，默认无能力时不能提交。当前三件可信物品由网关负责范围，UI 不固定物品 ID、源槽或装备槽 6。候选槽按 profile 的顺序取第一个空槽，全部占用提示先单独脱下。
- 显示角色等级/type、普通物品完整记录、目标占用、满包、死亡和入图未就绪等限制。脱下不以当前等级/type 拒绝；满包不阻止穿上。完整 option/option_level/synergy/synergy_level 保留，9004 的非零附加可预览与提交。
- 预览冻结整份背包/装备、角色与 capability；包括新增任何槽位在内的变化使预览失效，要求重新选择。确认再次检查 readiness、共享操作锁和限制，网关仍须最终锁内重验。
- POST 穿上为 `/api/equipment/equip` + `{epoch,request_id,pocket_slot,equipment_slot,expected_item}`；脱下为 `/api/equipment/unequip` + `{epoch,request_id,equipment_slot,expected_item}`。不附加客户端 profile、属性、目标背包格或金币条件。
- `equipment_operation` 收据核对 kind/request/epoch/actor/源完整记录与装备槽；脱下首次收据才绑定服务器计算的 `pocket_slot`。confirmed 必须同时具备双侧资产证据、assets_confirmed 及角色 stats_observed。界面确认文字仅为“装备资产与角色状态同步”，不宣称所有宠物效果完成或已保存。
- HTTP 仅视作传输结果；权威终态锁存，迟 HTTP 与矛盾 SSE 不改写。明确网关提交前拒绝只有在尚未观察任何收据时才能释放本地等待。无收据、网络未知或 SSE 未确认/冲突每个 request 最多调用一次只读 `live.refresh()`，不重播、不回滚。
- 同 epoch 同步保留本页未决请求；history 先匹配自身 ID，之后才接受另一 tab 最新收据。新 entry 清当前锁，`prior_session` 历史只读；同 epoch 未确认/冲突不会因后续槽位看似成功或矛盾 confirmed 改称原事务确认。
- `busy` 不调用其他模块，防止共享锁递归；`paint` 不调用兄弟模块。root 可按已有模式用提前保存的原始 bound paint 实现单向通知。

## root 接线用最小 HTML

将下列内容放进现有 `#bag-panel`，保留外层 PlayShell 的收起按钮。载入 `equipment-ui.js` 应早于 `world-player.js`，实例名建议 `window.equipmentUI`。移除旧提示中“装备使用未开放”的过时描述，但仍明确能力范围来自服务器。

```html
<section id="equipment-panel">
  <h3>普通装备穿脱</h3>
  <div class="controls">
    <label>背包装备 <select id="equipment-source" disabled></select></label>
    <label>已穿装备 <select id="equipment-worn" disabled></select></label>
  </div>
  <p id="equipment-preview" aria-live="polite"></p>
  <div class="controls">
    <button type="button" id="equipment-confirm" disabled>确认穿脱</button>
    <button type="button" id="equipment-cancel" disabled>取消预览</button>
  </div>
  <p id="equipment-status" role="status"></p>
  <small>一次穿上或脱下一件普通装备，不自动交换。脱下由服务器选择首个空背包格。
    属性与槽位等待服务器同步；发送后不能撤销，结果未明不会自动重发。</small>
</section>
```

root 尚需完成的共享接线：

1. LiveConnection 的精确 epoch 事件组及正常就绪事件组加入 `equipment_operation`；现有 generation、event ID 与 ready 守卫继续生效。
2. 页面 snapshot 把完整顶层 state 交给 `equipmentUI.sync(state)`；现有 GameplayUI 先处理权威资产/属性增量，再转发事件给装备模块；phase/ready 也须触发装备模块。
3. 现有其他资产入口、技能和必要交互的 shared gate 纳入 `equipmentUI.busy`。装备模块已读取现有操作锁；此分支不能代 root 修改其他入口。
4. 把装备原始 `paint.bind(equipmentUI)` 加到已有单向原始 paint 通知组，所有 wrapper 只调用原始 bound 函数。不要互调 wrapper。HTTP finally 的单模块 paint 也要让装备控件解锁。
5. 本仓库 `.gitignore` 忽略 `web/*`，本新文件通过 `git add -f` 明确纳入提交，未改共享 `.gitignore`。

## 定向验证与边界

`node --check web/equipment-ui.js`；`node tests/js/test_equipment_ui.js`：原被动 own/remote/expiry/stats 隔离测试通过，追加 22 组 EquipmentUI 交互组通过。测试使用生产 EquipmentUI、生产 LiveConnection 与合成 DOM/transport，并加载现有生产兄弟模块验证共享锁；禁止 innerHTML。原测试不需适配。

覆盖取消零 POST、重复确认、HTTP 成功不等于确认、双资产无 BC、等级/type/占用/满包限制、满包可穿、9004 非零附加、unequip 无客户端目标、未来 profile 候选槽及任意新槽变化、完整源字段、拒绝与迟 HTTP、未知单次 refresh、终态锁存、history 多 tab、自身收据错误/重复/过长/旧 entry、旧/未来 epoch、stream generation 与 duplicate event ID、生产 read-only refresh、共享锁无递归、单向 bound paint 模式。

**接线边界：** 因 root 尚未加入 dispatcher 白名单，新 `equipment_operation` 事件在这些合成测试中直接送入 EquipmentUI；既有事件通过真实 LiveConnection 验证 epoch/stream/event ID 守卫。单向 paint 组验证的是拟接线模式，尚不声称 root 正常页面接线已验收。未执行浏览器真实点击、真实 88/89、原服务端拒绝、断线在途恢复、存档/重登或所有宠物效果验收。现树没有 config/cache 不是本任务回归，不复制或改动它们，不重跑无关全套。

本交付按可操作完整功能供 root 顺序集成；接入正常地图、真实移动反馈及恢复验证仍属主线。里程碑验收后由 root 核查集成等价、无活动写入或未保存成果，再清理本任务 worktree/分支。本任务无仅存 var 的证据产物，所有必要代码、测试和说明均纳入这三个文件。
