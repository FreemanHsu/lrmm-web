# T740 · 昏迷术正常入口、共享门禁与快捷栏

root分派；共同基线以创建worktree提交为准（含T737组件e102d59）。必读CURRENT/CONTRACTS、T734/T737/T739，fireball正常接线、QuickbarIntegration及正常操作测试。固定4lv6能力与POST/public按T737，后端T739并行；无新接口猜测。

目标正常I技能面板新增完整昏迷目标状态/预览/取消/确认入口，选地图或怪物列表同目标；F快捷栏可绑定已学4lv6且激活仅选择预览，不发送。同步/phase/pagehide/离线/新entry/目标切换均接T737组件；事件必须先投影world再交组件，entity.skill_observations随现有完整entity更新，不做客户端额外归约。新pending/preview与旧技能、物品、宠物、NPC、移动等互锁，不重复递归gate；未知状态不能显示无效果，不timer清除，不伪冻结怪物。fireball不回归。

归属仅web/index.html、world-player.js、quickbar-integration.js及必要gameplay-ui.js/live-connection.js、相关新tests/js和本task；若必须改其它web共享文件先告root。不改T737纯组件除已证集成缺陷（先说明），不改gateway（T739所有）、公共docs、scripts/test.sh、配置/cache/assets/原证；禁止网络/API/SQL/实服/Chrome/进程，禁止spawn。root负责offline Chrome和真实测试。

最少验证实际正常构造/DOM引用、快捷绑定及选择零POST、取消、所有共享锁、事件先投影、旧epoch/迟到结果、防止角色/宠物旧技能入口绕过昏迷pending。复用已有JS harness，不堆同构断言；跑相关旧fireball/quickbar/共享动作专项。交付commit/测试/接口或界面限制/独有var清单，停止待root审查。T741只新火球表现文件，不与你共享world-player。
