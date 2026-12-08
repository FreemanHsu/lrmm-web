# T776 · 群体昏迷正常操作组件

目标：已有正常I/目标/F1体系下新的11/lv1群体功能UI组件；必读CURRENT、CONTRACTS最后T774节（公共shape）、research/t773-area-stun-mechanism.md、web/monster-stun-ui.js及tests/js/test_monster_stun_ui.js。root独占公共index/world-player/quickbar/gameplay/transport；你只新AreaStunUI组件与独立DOM测试。

基于共同提交独立树，仅web/area-stun-ui.js、tests/js/test_area_stun_ui.js及本任务。面板prefix area-stun，元素需求在任务交付列明供root接；API方法按CONTRACTS，与旧MonsterStunUI同view风格。显示110MP/中心距4/原目标周围范围、共享6秒CD、原配置4.5秒但当前时效未知。每个结果展示服务器成功指示/抵挡/未归属，0对象单列；不把列表缺失当拒绝，不虚构伤害/原粒子或倒计时。不允许玩家选等级、坐标、目标数组；只能当前怪中心/有效已学11lv1能力。readonly未决/取消只限未发、迟HTTP/epoch/stream/事件ID、去重和共享锁防递归沿原入口。

独立合成DOM测试正常选择/取消0POST、单确认body、列表mixed/empty/unknown、同id换代/历史/迟请求、guard/释放。测试只验证组件，不称正常Chrome。无网络/实服/SQL/Chrome/配置/cache/原目录或控制进程权，不递归代理。交付提交、tests结果和未验证边界；停止待root集成验收。

## 有限交付 · 2026-12-09

新增 `web/area-stun-ui.js` 与独立 `tests/js/test_area_stun_ui.js`；共同基线2d12e38，公共页面/会话由root统一集成。本组件只允许完整已学11/lv1、可信固定capability、当前kind4中心、中心距4内与双方权威静止；取消未发预览零POST，独立确认唯一 `/api/skill/area-stun` 请求，body无可选等级/坐标/数组。沿旧组件共享gate、无递归busy、epoch/stream/event ID/请求身份与旧HTTP隔离、未决保锁/一次只读刷新、历史只读与不重发机制。

服务器results按原顺序显示；行实际字段为 `{kind,id,raw_result,target}`，其中id为13位值，非字段名id13（root已确认）。1只称服务器成功指示，不保证写入或刷新时长；14独立显示抵挡；空列表为服务器返回0对象，缺列表不能制造拒绝；未知/重复行不能confirmed，unconfirmed保留逐项结果。`target:null`始终未归属，已有target须当前完整key/resource/entry_generation相等才显示当前归属；新代不能凭编号认领旧记录。不改任何HP/MP/实体/运动，不创建active、倒计时或原粒子。

`entity.area_skill_observations`独立显示reported_success或end_observed，严格当前epoch/代际、complete=false；成功指示不是当前活动效果保证，不由收据本地生成观察。当前未观察/全新连接/移除/换代保持未知。旧单体skill_observations不参与11观察。

### root接线清单

- 加载 `area-stun-ui.js` 并构造 `new AreaStunUI(view)`。需元素 `area-stun-select`、`area-stun-confirm`、`area-stun-cancel` 三button，及 `area-stun-target`、`area-stun-state`、`area-stun-preview`、`area-stun-status`、`area-stun-results` 文本容器。results使用textContent换行，容器须保留换行（例如white-space:pre-line/pre-wrap）以分开有序行；无需innerHTML。
- view提供 `getTarget()`、`areaStunGate()` 和原 `live`（epoch/generation/ready/lastId/pending/motion/post/refresh）；共享gate返回空字符串才允许。父级业务互斥需包含本组件 `busy`，但areaStunGate不得回调本组件gate；busy/getProfile不调用共享gate。
- 调用 `sync(state,stream)`、`event(event,stream)`、`clear()` 与目标变化后paint。能力为顶层area_stun_capability及skills_state同键，精确 `{skill:11,level:1,target:'monster',mp_cost:110,max_distance:4,target_range:4,cooldown_ms:6000,duration_ms:4500}`。收据仍world.skill_operation / skill_operation事件；观察从world当前实体读取。
- 正常I/F1/快捷栏可用getProfile/selected/select/confirm/cancel/paint/busy，和旧MonsterStunUI同风格。显示中心距4/目标周边参数4、110MP/共享6秒、原配置4.5秒与当前时效未知。UI不生成几何命中名单。

### 验证及限制

`node tests/js/test_area_stun_ui.js`：36组离线合成DOM通过，包含mixed1/14、全14、空/缺失/未知/重复列表、未归属/换代、坏字段、观察、shared gate、单POST、取消、旧事件/快照/迟HTTP和释放。不是正常Chrome、原Windows或真实95/45样本，未验证公共页面接线、实服扣费/恢复/随机/区域边界/覆盖。仅改本任务与上述两新文件；无网络、SQL、实服、Chrome、共享cache/配置/进程操作，无专属var产物。交付本地提交后停止，等待root验收。
