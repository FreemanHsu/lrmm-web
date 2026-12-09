# T926 · 543宠19lv7负向目标族实现

基线为包含本文的root提交，派发精确SHA。必读CURRENT/CONTRACTS、research/t923-positive-pet-contract.md及source.json、T918/T913、gateway/pet_target_skill.py/pet_target_session.py/client.py、web/pet-target-ui.js及当前15/20/21相关测试。已证543Lv200/race0→火球19lv7、state0、50MP/距8/CD5000、普通mask仅怪、effect0无需45；18是不同正向机制且没有可用当前caster，不能混同。root进行当前配置核同，未通过前不得真服。

公共契约由root批准：现pet_target HTTP/SSE形状不变，只增精确(543,200)→19/7/50MP/state0/5000 profile；现98怪目标身份尾零；99本caster/target/skill19加邻接MP50双证、失败0/抵挡14及既有拒绝与未知恢复沿公共模型；不从尾推伤害，HP/死亡仍原权威消息。不增19效果状态，不扩大15/20/21视觉白名单，不拿主人火球8动画冒充19。

独占gateway/pet_target_skill.py、必要gateway/client.py/pet_target_session.py、web/pet-target-ui.js、必要web/quickbar-ui.js和quickbar-integration.js，以及这些模块的对应有限unit/JS测试和自身task。先列实际需改集合，若发现其它公共文件需改报告root。禁止web/world-player/index/gameplay-ui/presentation、配置检查工具、live driver、当前状态或资源缓存。root负责这些接线、测试角色换宠、实服/最终验收。

完成标准：正常选择543可预览/取消/确认，exactexpected/资格/state0/冷却正确，旧15/20/21不回归；19顺序/单证不完成/旧epoch或generation/拒绝/未决零重发/经济锁/普通攻击干扰按现机制有意义覆盖；原UI/快捷入口不硬编码20错误label。无需写复制driver或重构框架。不联网/SQL/浏览器/游戏/网关、不改原源或共享cache。提交测试结果与明确未实服/未视觉边界后停止。

## 子任务交付（待 root 集成与实际验收）

基线 `edb24fd2`，分支 `codex/t926-pet19-target-family`。仅增加精确543/currentLv200/state0→19lv7，50MP、8格、5000ms；`pet_target_skill.py`提供原形profile与固定怪物codec，`client.py`沿现sender仅同步说明。会话原本已按profile处理expected、写前MP基线、每宠CD、共享锁和恢复，因此未改`pet_target_session.py`。HTTP/SSE与收据结构不变；无19效果观察或伤害推算，HP仍由原权威消息更新，私有98怪物尾保持五字节零。

`pet-target-ui.js`新增火球术7级准确名称及资格；`quickbar-ui.js`、`quickbar-integration.js`增加19白名单，正常选宠→预览→取消/一次确认，以及两页下拉绑定、拖放、F键、持久绑定均消费同一fresh profile。未修改world-player/index/gameplay/presentation、配置检查、live driver、原源或cache；15/20/21表现白名单未放开19，不使用主人8动画。

验证：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest -q test_pet19_target_family test_pet_target_skill test_pet_target_session test_pet_target_integration test_pet_debuff_family test_pet_debuff_integration test_pet_current_active_family`，80项通过。新19十项使用已有真实OwnerPet reducer、Connection写锁及生产HTTP dispatcher的合成包夹具，覆盖严格profile/state/expected、实际加密帧解码后98/19/怪目标/零尾、双证两顺序/单证pending、自然回复/相邻扣50、wrong8/18/20和错caster/target、0/14/拒绝/未知及冲突、经济互斥/不同宠CD、写锁内epoch/身份/MP再核、攻击干扰、旧会话封存及零重发。19不凭99尾推HP，也不建15观察；真实BD仍可更新怪HP。

JS：`test_pet_debuff_ui.js`16组（含19四组）、`test_pet_target_ui.js`21组、`test_pet_target_quickbar.js`8组、`test_pet_target_drag.js`7组、通用`test_quickbar_ui.js`及`test_quickbar_integration.js`均通过；原`test_pet_target_presentation.js`14项、`test_pet_family_presentation.js`17项通过。新增UI覆盖正常入口/准确cost/CD、快捷下拉/拖放/持久/F键、状态与身份门禁、迟HTTP不盖SSE、未决只同步一次/新epoch不补旧ACK；均为Node合成DOM/transport，不冒充浏览器视觉。

首次新测试两项夹具假设修正后通过：未知结果会立即进入恢复，重复旧rid应拒绝而非返回缓存；主人slot3 BD应走生产dispatcher，不能直接塞给仅自宠的OwnerPet reducer。未因此改变产品实现。`git diff --check`通过；没有独有var产物。

root消息已确认当前543/race0、19/7固定27字段及唯一性核同，证据由root归档；本子任务未进行SQL、联网、网关、浏览器或游戏操作。真实换宠/一次施放/收回、资产恢复与视觉验收由root执行；原19音画及随机/罕见切点仍是验收欠项，不据离线测试标记完整完成。提交后停止待root验收。
