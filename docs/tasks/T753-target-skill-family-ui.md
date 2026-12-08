# T753 · 目标技能等级族正常UI组件

状态：离线实现交付，待root集成验收；与T752/T754共同基线3dcebd9（生产8678c85）。独立codex/t753-target-skill-family-ui，树/Users/jun/.codex/worktrees/t753/lrmm-web。目标：现有FireballUI与MonsterStunUI按主人真实已学级及当前可信capability支持8lv1..5/4lv1..6；同正常I面板选择、预览/取消/确认、权威结果/历史。不是任意技能编辑器或选择较低等级施法。

必读CURRENT/CONTRACTS、T749研究、T752公共profile约定、新t752当前11行证据；两个原UI及相关JS测试、已有T725/T740正常接线。API/body/receipt字段保持原shape，level/cost/CD/持续说明由严格已核profile匹配当前已学级；未知/bool/level0/越界/配置漂移拒绝。预览冻结本人技能和当前target所有权；升级、源world/epoch/stream/代际变化使预览失效；提交后旧结果依原冻结级，不能改级消费或重发。旧最高级视觉独立，不因组件扩级误播lv5火球/6级昏迷效果。只真实权威receipt，HTTP不认成功，snapshot/history不放动画。

独占web/fireball-ui.js、web/monster-stun-ui.js、对应tests/js和本任务单。禁止index/world-player/quickbar/其它UI、gateway、tools、配置缓存、总文档。root持有正常页与快捷栏改标题/门禁接线；请交付必要公开读取方法/原DOM变化建议，尽量保持现有ID/构造器不变。T752后端并行，现有shape一致；需要任何新字段先报root。

离线测试覆盖11级正常精确body/MP/cost显示、级别变化失效、跨级receipt、旧HTTP/SSE/stream、明确拒绝/不明锁、cancel0POST、共享门禁及原最高级专项；无真实后端/Chrome/SQL/网络/账号/游戏/服务/共享缓存/旧目录写入。只跑相关Node，无全默认。

交付单提交、测试结果、root接线说明、未验边界/独有var清单并停止树；待root验收，不宣称实服/Windows完成。

## T753交付 · 2026-12-09

仅改两个UI、新增`tests/js/test_target_skill_family_ui.js`和本任务。已读CURRENT/CONTRACTS、T749研究、T752约定、当前11行配置及旧T725/T740接线；没有重做原表或实服研究。

两组件按原11行精确表校验当前capability（字段集合和类型不放宽），唯一完整已学级必须与能力级一致。火球1..5的MP/CD与昏迷1..6的MP/非单调CD/持续说明均显示当前已学级参数；不提供任意级别选择，参数化select调用也不能降级。未知、bool、0、越界、少字段、额外字段或配置漂移全部拒绝。

预览及flight增加内部冻结level/cost，升级或任何原绑定变化使未发预览失效；POST仍只原epoch/request_id/expected(skill,level,mp)/target三身份字段。结果按自己的合法等级和精确成本解析，sameIntent同时比较level/cost，跨级的合法收据也不能接管旧pending。同连接升级后旧结果仍保留旧等级；新级请求不复用旧结果，prior_session仅历史。收据文案说明“本级需”MP，拒绝记录不冒称已消费。原shared gate、HTTP非ACK、未知锁/单次只读refresh、目标死亡/换代历史语义、MP/HP不本地修改均保留。

### root接线

新增两个组件同名公开只读`getProfile()`，root已确认接口：仅live.ready、当前epoch/stream/map/owner绑定、完整唯一已学级与严格capability一致时返回capability的独立副本，其余null。不调用shared gate，不依赖选怪、不因MP不足或busy抹去已学技能；正常选择/确认仍必须过原gate。

构造器、全部原DOM IDs、两个endpoint/capability/receipt shape不变，不需T752新增字段。root用`getProfile()`更新标题（title id由root增加）和快捷栏来源级别/配置判断；调用`select()`仍只建预览，确认按钮才POST。root继续负责sync/event先投影、正常页和快捷栏接线；本提交未改index/world-player/quickbar。

本组件不触发表现；火球presentation的lv5守卫未改，相关17组专项通过。T754的新昏迷presentation仍应独立限定lv6；本树不含该并行实现，未声称已验其集成。快照/history不调用动画，UI扩级不授权低级复用最高级资源。

### 离线验证

- `node tests/js/test_target_skill_family_ui.js`：25组通过，期望从root核定11行证据读取，与UI常量独立。覆盖11级准确MP边界/文案/CD/持续/精确body/取消零POST/权威结果；配置畸形、错级和禁止伪选低级；getProfile副本与绑定；11级升级/跨级收据、冻结旧成本、旧stream/HTTP/snapshot/history、共享锁、明确拒绝/不明锁和无本地资产变化。
- `node tests/js/test_fireball_ui.js`：原25项通过；`node tests/js/test_monster_stun_ui.js`：原31项通过，最高级守卫及观察状态语义复用。
- `node tests/js/test_monster_stun_integration.js`：原6组通过；`node tests/js/test_quickbar_integration.js`通过。均为本树旧最高级正常接线的DOM/transport替身回归，不代表root新低级页面已接好。
- `node tests/js/test_fireball_presentation.js`：17组通过，保留拒绝低级及旧snapshot/context重放守卫。两产品JS语法和`git diff --check`通过。

新测试首轮在替身构造时引用尚未初始化的ui，触发ReferenceError；改用先声明的可选ui引用后25组通过，仅夹具修正，未放宽产品断言。原两个专项首轮即通过。没有运行Python、全默认、Chrome、网络/API/SQL/游戏/服务或配置缓存操作。

低级真实角色/服务器施放、T752后端和root新正常页集成、Chrome及Windows原表现未验；随机0/14、真实拒绝/未决切点、低级原动画仍沿双队列保留，不声称11级完整实服验收。无独有var、临时日志或未保存材料，无新增进程/连接。实现与可复现测试均入交付提交，交付后停止使用树；由root验收集成后按里程碑归档清理，不推送或自行删树。
