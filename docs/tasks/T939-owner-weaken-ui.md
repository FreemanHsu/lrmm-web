# T939 · 共享怪物目标技能UI扩精确9

共同基线root建树SHA，已有T936纯profile/intent。root正在高级学习接线，T938拥有共享后台session/codec；你只负责web/monster-stun-ui.js以及对应tests/js、tests/unit里必要UI静态专项、本task。不改world-player/index/quickbar/Standalone/HTTP/cache，root统一接线。

目标保留原root.MonsterStunUI默认4行为和module.exports既有语义，复用同一实现另导出root.OwnerWeakenUI，避免完整复制200行。建议内部固定4/9工厂闭包（不暴露任意profile参数），各自拥有独立实例预览/异步归属/历史，公共角色锁/CD由hostgate提供。原4 profiles不变；9五级MP40/50/60/70/80，CD6000/6500/7000/7500/8000，duration5500/6000/6500/7000/7500，distance8；current已root只读核同，但UI必须同时有当前完整skills唯一9且level1..5，0级不能施放。

新增9约定：DOM前缀owner-weaken-（select/confirm/cancel/target/state/preview/status/title沿4对应），kind owner_weaken，capability字段owner_weaken_capability，route /api/skill/owner-weaken，hostgate ownerWeakenGate，显示虚弱术。root持html和实例构建，只需交方法/事件字段契约。4和9都读取当前entity.skill_observations原形状，允许active/ended唯一4或9最多2、不可交叉，4仅读4，9仅读9；不填持续倒计时/本地减伤或HP，不将absence说无效果。原9会有服务器即时数值路径，99尾不解读。

必读CURRENT/CONTRACTS、T936研究与现monster-stun-ui.js/test_monster_stun_ui.js、其它world host使用点少量。保留预览取消zero POST、一次确认、迟到HTTP/SSE/旧epoch/目标换代与unknown锁；原4回归不弱化，新增9真实配置候选+完整前件、0级/费用/距离/混合观测/交叉技能收据拒绝/取消/确认/未知恢复/旧代核心测试。UI纯离线，禁止Chrome/API/实服/SQL/网络/共享缓存/进程/原资料修改。所有实现与必要证据进Git，完成提交后停止。

## 已交付的有限实现 · 2026-12-09

共同基线 `cad7dc26`；分支 `codex/t939-owner-weaken-ui`。仅实现与验证纯 UI，未完成9公共接线、fresh已学控制或实服验收。当前部署核同由root持有，本任务只把T936原候选作为精确值测试来源，绝不将原候选标为当前角色施放权限。

- `web/monster-stun-ui.js` 使用模块私有固定4/9工厂，仍由同一状态机处理两技能。`module.exports === root.MonsterStunUI`，新增 `root.OwnerWeakenUI`；构造器只接view，不暴露任意skill/profile参数。原4六级配置、收据、路由及文案保留。
- 新9五级严格值、完整当前skills中唯一9且level1..5、存活/MP/当前目标代际/静止/8格及宿主共享门禁同时成立才可预览；缺失、0级、重复记录、漂移配置均不可施放。
- 两实例预览、flight、收据、历史、已退役请求与单次刷新集独立；角色公共互斥/CD仍交宿主。同一world.skill_operation及同一skill_operation事件中，只接受本技能kind/skill与冻结等级/成本/目标/request/epoch。HTTP不是ACK，未明不重发；原旧stream/epoch/目标替换隔离保留。
- `entity.skill_observations`允许两个数组各最多两个唯一4/9且互不相交；complete必须false、epoch/target同代。各面板只显示自身观察，缺省仍未知；4结束不清9、9结束不清4。无本地持续倒计时、伤害/减伤/HP/MP/移动修改，不读取99尾。

### root接线契约

```js
new window.OwnerWeakenUI({ live, getTarget, ownerWeakenGate })
```

`getTarget()`返回当前已选怪物；`ownerWeakenGate()`仅空字符串放行，须纳入其它技能/经济/移动锁及服务器共享CD，并豁免自身预览以免递归。`busy`只读本实例preview/flight，不调用宿主门禁；`getProfile()`只读当前完整绑定和学级，不调用共享门禁，供标题/快捷栏使用。

实例接口沿4：`sync(state, generation)`、`event(event, generation)`、`clear()`、`getProfile()`、`selected()`、`select()`、`confirm()`、`cancel()`、`paint()`及只读`busy`。DOM节点 `owner-weaken-{target,state,select,confirm,cancel,preview,status}`；`owner-weaken-title`由root正常标题刷新持有，组件不查询title。

同步顶层 `owner_weaken_capability`，skills_state事件可更新同名字段；必须先完成world/skills投影再调用组件。收据读 `world.skill_operation` 或 `skill_operation`事件的`operation`，严格kind `owner_weaken`/skill9。确认仅一次POST `/api/skill/owner-weaken`：`{epoch,request_id,expected:{skill:9,level,mp},target:{key,resource,entry_generation}}`。confirm未得到预览/前件就零POST；取消仅清预览。clear在原上下文未知时保留未决锁，换epoch/map/owner后退役旧请求。

### 离线证据与复现

全部通过，共89个JS测试组（合成DOM/transport，不等于浏览器/实服）：

```sh
node tests/js/test_monster_stun_ui.js             # 原4 31组，原测试未改
node tests/js/test_target_skill_family_ui.js     # 4/8/9共40组，复用既有等级族测试
node tests/js/test_owner_weaken_ui.js            # 新12组，双实例/混合观察/异常恢复
node tests/js/test_monster_stun_integration.js   # 原4生产接线合成DOM 6组

git diff --check
```

五级profile测试直接读取 `tests/fixtures/owner_weaken_contract.json` 原始data行，不从UI常量构造期望。新增双实例测试覆盖：原CommonJS默认、两门禁/预览隔离；缺失/0级/完整快照/唯一性；HP/MP/位置/距离与当前目标；合法混合观察及重复/交叉/异技能/旧代拒绝；交叉4/9收据与独立历史；damage/value/额外字段/不完整收据拒绝；独立结束；0/9/14未知锁及只同步一次；迟HTTP/旧stream/epoch；换代/死亡/预览变化；prior_session历史。第一次新测试失败是夹具把完整快照false后仍期待4可用，已修正测试预期，产品未为夹具放宽门禁。

未执行Python测试、Chrome、游戏/API、SQL、网络、共享缓存或进程管理；无原资料变更。全部新增实现、测试和说明均在Git文件内，无独有var或其它未跟踪必要产物。公共接线、真实学习/fresh完整4A的0级与已学控制、实际施放与拒绝/随机结果/恢复、原视觉留root及独立验收队列。提交后停止，不宣称整体完成。
