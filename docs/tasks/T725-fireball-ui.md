# T725 · 火球正常面板组件

状态：实施完成，离线专项通过，待 root 集成验收；无新实服。

必读README、docs/CURRENT.md、CONTRACTS.md最后T723–T725、T722-fireball-contract.md与自己所需代码。原证root核19窗口/1075B，当前配置未核；无新实服。root已授权全部测试服虚拟资产，但本任务无任何游戏/API/SQL/网络/浏览器/进程/配置/共享cache操作权。仅隔离树约定文件，其他文件不改；不推送、不删除树，不额外spawn。以本任务提交时共同基线开始，不依赖root未提交改动。实现+有意义专项+diffcheck+本记录交付提交，列失败和未验证边界后停止，由root验收。新文件若被ignore只精确git add -f，不改.gitignore。

范围仅新web/fireball-ui.js、tests/js/test_fireball_ui.js、本记录；不改index/world-player/gameplay/quickbar或其它UI，root后续接线。参考pet-heal-ui、自用UI与现有live-owned上下文，复用模式不要复制宠HP三证。

输出window.FireballUI(view)，需clear/sync(state,generation)/event(e)/paint/select()/cancel()/busy；DOM前缀fireball-，交付具体HTML片段在记录供root接入。view={live,fireballGate,getTarget}，getTarget返回当前正常GameplayUI所选entity对象或null；能力来自state.fireball_capability。POST /api/skill/fireball与收据精确CONTRACTS；固定65MP/8格/3500ms，不接受其它等级/目标。getTarget仅当前world.entities同对象或同key/resource/entry_generation，存活kind4裸id≤1023且cell==target、owner motion0静止有效、无pending。显示目标名/当前HP/MP消耗、预览、确认、取消、权威结果/恢复与失败说明。不会自动接近/普通攻击/自动施放；所有文本安全textContent。

同world/map/owner/epoch/stream隔离；预览冻结MP及目标代际；SSE完成优先于迟到HTTP；重复点击/未知结果不重发；死亡后本次confirmed允许显示（不能要求目标仍存活），换代/移除不影响旧收据为历史但不能误归新目标。收据只是说明，绝不本地扣HP/MP；正反HTTP/旧SSE/重复结果无二次提交。可readonly refresh拿当前state，不能用快照升级ACK；新连接只显示prior_session历史。

专项涵盖选目标/取消零POST、正常唯一POST、缺配置/技能/MP/距离/移动/代际门禁、目标死亡先到+正确收据、移除换代、HTTP晚到与SSE、恢复/未知不重发。片段/接口变化先通知root；不做浏览器/新实服或配置声明。

## T725 交付 · 2026-12-08

共同基线 `2d0e7a4`，隔离树 `/Users/jun/.codex/worktrees/t725/lrmm-web`，分支 `codex/t725-fireball-ui`。仅新增 `web/fireball-ui.js`、`tests/js/test_fireball_ui.js` 并更新本记录。正常页 HTML、GameplayUI、world-player、快捷栏和公共锁由 root 接线；本任务未改这些文件。已阅读 README、CURRENT、CONTRACTS 的 T723–T725、T722 固定火球契约和既有 PetHealUI/GameplayUI/LiveConnection 所需上下文。

### 公共接口与正常页片段

`window.FireballUI` 同时提供 CommonJS 导出用于离线专项；构造参数保持 `new FireballUI({live, fireballGate, getTarget})`。`clear()` 清未发预览并隐藏旧上下文，保留同 epoch 未决请求锁；`sync(state, generation = live.generation)` 消费当前权威快照；`event(e, generation = live.generation)` 消费已投影的事件；`paint()` 更新纯文字/按钮；`select()` 返回能否建立预览；`cancel()` 零 POST；`busy` 为布尔 getter，不调用 shared gate。`confirm()` 由正常确认按钮唯一调用，不应被快捷栏直接调用。

```html
<section aria-label="火球术">
  <h3>火球术 · 5 级</h3>
  <p id="fireball-target">请在地图或怪物列表选择目标。</p>
  <div class="row">
    <button id="fireball-select" type="button" disabled>预览火球术</button>
    <button id="fireball-confirm" type="button" disabled>确认施放</button>
    <button id="fireball-cancel" type="button" disabled>取消预览</button>
  </div>
  <p id="fireball-preview">选择目标后预览，再确认施放；取消不会发送请求。</p>
  <p id="fireball-status" role="status" aria-live="polite">等待火球术状态同步。</p>
</section>
```

在正常技能面板装入上述片段并在初始化前加载 `fireball-ui.js`。`getTarget` 只返回正常 GameplayUI 当前选择的 entity（例如 `gameplayUI.world?.entities?.[gameplayUI.selected] || null`）；该组件再核对自身当前 world.entities 同 key/resource/entry_generation、kind4 与裸 id。名称优先 entity.name，其次原 GAME_CATALOG.monsters，最终明确显示资源号；文本全用 textContent。

root 在 GameplayUI 目标选择、地图点选及目标清除后调用 `fireballUI.paint()`；权威事件先投影 world，再调用本组件 event。正常清除/同步顺序沿现有技能 UI，sync 使用完整 state 而非 world。fireballGate 返回空字符串才允许，不可递归将本组件自身 busy 当作阻塞；它应覆盖公共经济/其它技能/普通攻击及 root 已有位置守卫。其它业务门禁应将 fireballUI.busy 纳入。select 只预览；正常快捷入口可调用 select，不能绕过确认。

### 已实现行为

- 只接受严格固定能力 8lv5/monster/65MP/8格/3500ms；完整已学技能、存活主人/目标、有效 MP、主人 motion0 generation0 权威静止/无 pending、目标 cell==target、切比雪夫范围和公共 gate 均必须满足。
- 预览冻结 MP 与目标 key/resource/entry_generation、world/map/owner/epoch/stream；目标生命值自然变动在预览中更新，死亡使未发预览失效。取消和选择均零 POST，不自动接近或启动普通攻击。
- 确认只发送契约精确 `/api/skill/fireball` body；HTTP 结果不作 ACK，必要时只读 refresh 一次。SSE/权威快照仅接受匹配收据，MP/HP 数值快照不补 ACK；确认、拒绝、未决或冲突终态不被迟到 HTTP/重复 pending 改写。重复点击与未知结果均不重发。
- 收据只解释服务器结果，不改 HP/MP。死亡6E先到、已清选择、目标移除或重入换代都允许保存本请求的正确收据；旧目标收据明确显示历史，不归到当前同编号怪物。无当前目标也能看到已确认结果。
- confirmed 需 MP 与成功两证、raw1 和 u16 damage；success_observed 后可在 pending/conflict/unconfirmed 保存已证 damage。2..8 只在无 MP/成功观察时接受 rejected；0/14/9/未知保守未决并恢复，说明随机未生效/抵挡与冷却。新 epoch 仅将明确 prior_session 当历史，不把旧收据升级为本次完成。

### 专项与失败记录

`node tests/js/test_fireball_ui.js`：22 项通过。覆盖选目标/取消零 POST、唯一精确 POST、配置/技能/MP/状态/距离/移动/代际门禁、预览变化、错误收据、死亡先到、移除/换代、HTTP 与 SSE 顺序、仅数值快照不能确认、2..8 早退、0/9/14 未决、成功先到而 MP 未到、重复收据、旧 epoch/stream/map/owner、离线和恢复失败等。`node --check web/fireball-ui.js` 和 `git diff --check` 为交付检查。

首轮 21 项通过后补充部分成功值/MP 未到、damage0/65535 边界，并将产品文案中的内部代际编号换为“此前所选怪物”。无产品测试失败。一次 shell 文件写入被沙箱文件权限拒绝，未产生文件；改用 apply_patch 在授权隔离树写入。一次读取推测文件名 web/live-owned.js/gateway/entities.py/gateway/state.py 不存在，随后直接读取现有 LiveConnection/GameplayUI；没有据此放宽规则或派生任务。

未运行浏览器、真实游戏/API/SQL、网络、资源构建或配置查询。未宣称 root 当前配置查询或真实火球样本为本任务验证。正常页接线/浏览器、实服成功/随机拒绝/未决中断恢复、效果轨迹与原 Windows 对照仍待 root 按队列验收。未创建独有 var 产物；实现及可复现专项全部入本提交。交付后停止，不删除工作树、不推送。

### 根审接口修补

首提交 `cc47d55` 后，root 对照 T723 发现：成功99之后再收到2..8会保留已证 success_observed/damage，更新 raw_result 并标 conflict；0/9/14同样保留历史证据，标 unconfirmed。首版 UI 要求任何 damage 都伴随当前 raw1，因而丢弃这类合法保守收据。本次仅允许 conflict/unconfirmed 在 success_observed=true、damage u16 且新 raw_result 为合法 u8 时保留该值；pending 和 confirmed 仍要求 raw1，confirmed 仍需 MP/成功双证。文案保持冲突或未完整确认，不将历史 damage 称为新结果成功，不改 HP/MP。

新增 success→raw2/conflict、success→raw14/unconfirmed 两个专项，核对收据值保留、只读恢复一次、不重发、不扣 HP/MP、迟到 HTTP confirmed 不升级及保守文案。`node tests/js/test_fireball_ui.js` 共24项通过；语法及 diff 检查通过。没有扩大文件、接口或操作权限，无独有 var。

root接线：正常I面板/共享操作门禁/完整sync/event/关闭取消及F1来源选择已接，Chrome01共11与02追加F1共12离线检查通过、无API/错误且hash稳定；root已目视桌面/移动截图。T724指出生产静止6A/6B怪物无target/deadline，root核entry.py后同步UI只接受该完整静止形状，主人严格motion不变，新增专项；正常浏览器03改用实际静止entry形状，12检查通过，140静态GET/0API，hash稳定。旧UI专项原将无target一律拒绝，新增静止规则后该假设失败；按真实6A/B结构改为无target却有deadline的非法移动片段，并另测合法静止、错误字段与主人不得套用。没有删除门禁断言。
