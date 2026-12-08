# T740 · 昏迷术正常入口、共享门禁与快捷栏

root分派；共同基线以创建worktree提交为准（含T737组件e102d59）。必读CURRENT/CONTRACTS、T734/T737/T739，fireball正常接线、QuickbarIntegration及正常操作测试。固定4lv6能力与POST/public按T737，后端T739并行；无新接口猜测。

目标正常I技能面板新增完整昏迷目标状态/预览/取消/确认入口，选地图或怪物列表同目标；F快捷栏可绑定已学4lv6且激活仅选择预览，不发送。同步/phase/pagehide/离线/新entry/目标切换均接T737组件；事件必须先投影world再交组件，entity.skill_observations随现有完整entity更新，不做客户端额外归约。新pending/preview与旧技能、物品、宠物、NPC、移动等互锁，不重复递归gate；未知状态不能显示无效果，不timer清除，不伪冻结怪物。fireball不回归。

归属仅web/index.html、world-player.js、quickbar-integration.js及必要gameplay-ui.js/live-connection.js、相关新tests/js和本task；若必须改其它web共享文件先告root。不改T737纯组件除已证集成缺陷（先说明），不改gateway（T739所有）、公共docs、scripts/test.sh、配置/cache/assets/原证；禁止网络/API/SQL/实服/Chrome/进程，禁止spawn。root负责offline Chrome和真实测试。

最少验证实际正常构造/DOM引用、快捷绑定及选择零POST、取消、所有共享锁、事件先投影、旧epoch/迟到结果、防止角色/宠物旧技能入口绕过昏迷pending。复用已有JS harness，不堆同构断言；跑相关旧fireball/quickbar/共享动作专项。交付commit/测试/接口或界面限制/独有var清单，停止待root审查。T741只新火球表现文件，不与你共享world-player。


## T740 离线交付 · 2026-12-08

基线 `a2562ed`，工作树 `/Users/jun/.codex/worktrees/t740/lrmm-web`，分支 `codex/t740-monster-stun-playable-ui`。正常页接线完成，等待 root 的浏览器与实服验收；不标昏迷完整验收。

- I 技能面板新增 T737 完整七个 DOM 节点，显示目标、状态观察、预览/取消/确认及结果；地图点击与怪物列表沿 GameplayUI 同一选择。面板关闭取消未发送预览，发送后沿组件保留未决。
- 已学精确4/lv6且能力存在时可绑定快捷栏，F1–F10或点击只调用正常 select，零POST；确认唯一交 T737 `/api/skill/monster-stun`，不改其协议或公共收据。
- hydrate、事件、phase、pagehide、正常退出、共享paint均纳入MonsterStunUI。当前epoch/stream完整entity先写世界，再通知组件；只skill_observations变化保留remote actor对象与正在进行的运动，不做第二套归约、不计时清效果、不伪停止怪物。其它权威实体变化仍走原upsert。
- 新预览/flight与旧技能、角色分配、物品、装备、仓库、商店、NPC、宠物、奖励、移动双向互锁；自身gate不检查自身busy，不引入递归。beforePost分别核宠疗/火球/昏迷owner，仅豁免该owner自身endpoint与既有连接/聊天路径，旧heal-pet/fireball共同白名单不再允许跨技能绕过。

### root确认的文件归属扩展

主agent已明确同意在原world-player/gameplay/index/quickbar之外，最小修改 `web/{npc,shop,shop-sale,equipment,inventory-transfer,pet,pet-revive,pet-revive-scroll,pet-synthesis,starter-reward}-ui.js`。原因是旧面板直接检查selfEvasion/petHeal忙碌状态，只有发前阻挡仍会保留错误可用按钮/预览；各现有busy并列加入fireball/monsterStun，pet-synthesis亦纳入遗漏的petHeal。未重写业务组件、未改T737、live-connection、gateway或公共文档。

### 验证与可复现材料

新增 `node tests/js/test_monster_stun_integration.js` 六组通过：实际生产构造/HTML引用、I键与真实QuickbarUI绑定/F1取消零POST、地图/列表目标一致及切换失效、预览/flight全部共享锁及旧技能旁路拒绝、完整entity先投影和观察更新保留运动、旧epoch/stream/HTTP、新entry、phase与pagehide隔离。仅DOM/transport/simulation替身，生产UI/共享gate/dispatcher/quickbar实际执行；不冒充Chrome或服务器验证。

本次26个专项全部通过（统一运行 `node tests/js/test_<name>.js`）：`monster_stun_ui`（31项）、`monster_stun_integration`（6组）、`fireball_ui`（25项）、`quickbar_ui`、`quickbar_integration`、`skill_ui`、`pet_heal_ui`、`self_evasion_ui`、`pet_ui_review`、`pet_recall_ui`、`pet_recall_review`、`pet_revive_ui`、`pet_revive_scroll_ui`、`pet_synthesis_ui`、`starter_reward_ui`、`inventory_transfer_ui`、`equipment_ui`、`shop_sale_ui`、`shop_ui`、`npc_ui`、`storage_ui`、`growth_ui`、`skill_allocation_ui`、`skill_learning_ui`、`quest_action_ui`、`party_navigation`。新接线JS语法检查与 `git diff --check` 通过，未跑Python或全默认集。

初轮新整合夹具缺StorageUI现有使用的DOM `insertBefore`，在构造阶段失败；补齐夹具DOM后六组通过，没有修改产品迁就断言。首轮读取不存在的package.json及猜测文件名只读失败，不影响实现。

### 边界与停止状态

未执行网络/API/SQL/Chrome/账号/实服/服务进程/配置/cache/原资产操作，未spawn。T739后端合并后的正常浏览器、真实MP+99成功、45结束及恢复仍由root执行；随机0/14、拒绝/未决恢复、同槽覆盖、远端与原昏迷表现仍保留原欠项。页面没有把未知显示为无效果，没有本地状态过期或自动重发。

独有var/临时证据产物：无。全部实现与可复现测试入本提交，无未跟踪或ignored必要材料；交付后停止使用工作树，由root验收集成后依里程碑规则归档和清理。
