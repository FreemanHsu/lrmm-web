# T737 · 怪物昏迷正常选择界面组件

独立基线见worktree提交；必读T734修正版、T736公共纯模型接口、CONTRACTS、web/fireball-ui.js及其tests。原4lv6怪物：90MP、距离8、共享CD6500ms、配置持续5500ms，成功MP+99双证，结束45，不从本地到期判断结束。

仅实现web/monster-stun-ui.js与tests/js/test_monster_stun_ui.js和本task（新web白名单如必要可专属加.gitignore，root会顺序集成），不修改index/world-player/quickbar/shared modules/gateway/public docs。root后续接线。构造window.MonsterStunUI({live,getTarget,monsterStunGate})与FireballUI同clear/sync/event/paint/select/cancel/busy/confirm接口。DOM前缀monster-stun-，target/select/confirm/cancel/preview/status及state。capability来自snapshot.monster_stun_capability，固定{skill:4,level:6,target:'monster',mp_cost:90,max_distance:8,cooldown_ms:6500,duration_ms:5500}。POST唯一/api/skill/monster-stun，body {epoch,request_id,expected:{skill:4,level:6,mp},target:{key,resource,entry_generation}}，当前正常gameplay目标；取消零请求，HTTP不是ACK。

public receipt沿Fireball字段但kind monster_stun、无damage/value、cost90。entity.skill_observations={epoch,target,complete:false,active_skills:[4],ended_skills:[],sequence}；未知或无字段仅未观察/未知，不能显示无状态；4已active显示等待服务器结束；ended4显示已观察结束但其他状态未知。本地时间不清状态，不修改world/HP/MP，不自造停止动作、不发目标选择请求。目标死亡/离开/换代保留原只读receipt，旧epoch/快照/迟到HTTP与事件隔离，pending/未决仅同步不重发；原角色静止/目标6A/B静态例外沿火球。

离线测试正常入口、失败/未决/冲突/取消/断线/旧请求/同代死亡、新代不承旧状态、观察未知与服务器结束及重复、MP自然增长；无网络/API/Chrome/账号/cache/实服操作，不spawn。交付本地commit/测试/未验证边界后停止，root负责HTML/共享gate/快栏/浏览器/实服及最终验收。

## T737 交付 · 2026-12-08

状态：独立组件与离线专项完成，待 root 集成和正常页/实服验收。基线 `b6f6e2a`，分支 `codex/t737-monster-stun-ui`，工作树 `/Users/jun/.codex/worktrees/t737/lrmm-web`。范围仅新增 `web/monster-stun-ui.js`、`tests/js/test_monster_stun_ui.js`、本记录及 `.gitignore` 的唯一新组件白名单；没有修改公共 UI、gateway 或公共文档。

### 接线接口

`new window.MonsterStunUI({live, getTarget, monsterStunGate})`；也有 CommonJS 导出供离线测试。`clear/sync/event/paint/select/cancel/confirm` 与 `busy` getter 沿 FireballUI：`select()` 只预览，`confirm()` 唯一发送，`busy` 不递归调用共享 gate。`getTarget` 返回正常 GameplayUI 当前目标，组件再与自身当前 world 同 key/resource/entry_generation 核对。`monsterStunGate` 仅返回空字符串时允许，root 应涵盖其它技能、经济操作、普通攻击等共享锁，不能把自身 busy 递归放入自身 gate；其它业务需纳入本组件 busy。快栏只能调用 select，确认仍走正常确认按钮。

```html
<section aria-label="昏迷术">
  <h3>昏迷术 · 6 级</h3>
  <p id="monster-stun-target">请在地图或怪物列表选择目标。</p>
  <p id="monster-stun-state">效果状态未知。</p>
  <div class="row">
    <button id="monster-stun-select" type="button" disabled>预览昏迷术</button>
    <button id="monster-stun-confirm" type="button" disabled>确认施放</button>
    <button id="monster-stun-cancel" type="button" disabled>取消预览</button>
  </div>
  <p id="monster-stun-preview">选择目标后预览，再确认施放；取消不会发送请求。</p>
  <p id="monster-stun-status" role="status" aria-live="polite">等待昏迷术状态同步。</p>
</section>
```

加载 `monster-stun-ui.js` 后构造；sync 传完整 snapshot，读取 `monster_stun_capability`。事件需沿现有机制先投影 world，再交给组件 event；目标选择/清除后调用 paint。组件直接只读当前 entity.skill_observations，不再归约原99/9A/45，不从操作收据创建状态，不新增效果计时器。host 负责 T736 的 sequence 顺序与每代观察重建；UI 对快照/事件复用 FireballUI 的 epoch/stream/eventId 隔离，对观察额外严格核对 epoch、完整 target、complete:false、sequence 和当前仅支持4的互斥 active/ended 数组。

### 行为和边界

- 精确固定 capability 为 skill4/level6/monster/90MP/8格/6500ms/5500ms。前置沿完整技能同步、存活主人及怪物、MP、当前代际、主人权威静止和无移动 pending、目标静止、切比雪夫距离、普通攻击和共享 gate。保留6A/B仅cell且无target/deadline的静止例外；不对主人放宽。浮点 received_ms 与 started_ms 保留真实形状，时间字段不作为资产或身份前像。
- 精确 POST `/api/skill/monster-stun`，expected 只有 skill4/level6/mp，target 只有 key/resource/entry_generation。取消零请求，HTTP不是ACK，未决仅同步一次不重发。收据只读，严格无damage/value；confirmed需要MP+success双证且raw1；2..8仅无证据时拒绝，0/9/14保守未决。复用旧请求退休、迟到HTTP/SSE隔离、同代死亡可收据、移除/换代历史收据及prior_session隔离。
- 效果状态与收据独立：缺失/空/格式错/旧epoch/旧代观察均为未知；active4显示已观察活动、等待服务器结束，ended4显示已观察结束且其他效果未知。配置5.5秒仅说明，不清状态、不证明刷新持续时长、不停止怪物移动。死亡或移除停止活动展示但不补ACK。
- 对有效active4增加避免覆盖的网页有限门禁（root已确认）；不宣称原版永久禁止覆盖。新入场未知仍可在其他前件满足时选择，不声称怪物无旧效果，也不把未支持11泛化成已支持模型。

### 验证、失败记录及待验收

`node tests/js/test_monster_stun_ui.js`：31项通过；`node tests/js/test_fireball_ui.js`：25项通过。前者覆盖正常安全文本/取消零请求/唯一精确POST、固定配置/技能/位置/代际/共享门禁、预览失效、畸形与无伤害收据、同代死亡/换代、HTTP和SSE顺序、失败/未决/冲突/恢复/旧请求、MP自然增长、观察未知/活动/服务器结束/重复、刷新恢复/新代隔离。`node --check web/monster-stun-ui.js` 与 `git diff --check` 通过。

首轮专项在复用火球测试时，仍包含“删除damage后应拒绝”的旧伤害收据假设；昏迷合法收据本无该字段，断言失败。已将用例改为任何damage/value都拒绝并校正90MP边界；没有放宽实现。首次阅读猜测的T734文件名不存在，随后按仓库真实文件名读取修正版；没有外部调用。

未执行网络/API/SQL/Chrome/账号/实服/进程/资源缓存操作，未修改原项目或spawn。页面HTML、共享gate/快栏接线、浏览器视觉和真实成功/45结束/断线恢复仍由root验收；随机0/14、罕见拒绝、覆盖及远端9A真实证据仍列原验收欠项，组件测试不替代这些证据。没有独有var或临时证据产物，全部实现和可复现专项入提交；交付后停止，工作树和分支由root里程碑核查后清理。
