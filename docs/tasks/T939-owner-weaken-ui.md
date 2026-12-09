# T939 · 共享怪物目标技能UI扩精确9

共同基线root建树SHA，已有T936纯profile/intent。root正在高级学习接线，T938拥有共享后台session/codec；你只负责web/monster-stun-ui.js以及对应tests/js、tests/unit里必要UI静态专项、本task。不改world-player/index/quickbar/Standalone/HTTP/cache，root统一接线。

目标保留原root.MonsterStunUI默认4行为和module.exports既有语义，复用同一实现另导出root.OwnerWeakenUI，避免完整复制200行。建议内部固定4/9工厂闭包（不暴露任意profile参数），各自拥有独立实例预览/异步归属/历史，公共角色锁/CD由hostgate提供。原4 profiles不变；9五级MP40/50/60/70/80，CD6000/6500/7000/7500/8000，duration5500/6000/6500/7000/7500，distance8；current已root只读核同，但UI必须同时有当前完整skills唯一9且level1..5，0级不能施放。

新增9约定：DOM前缀owner-weaken-（select/confirm/cancel/target/state/preview/status/title沿4对应），kind owner_weaken，capability字段owner_weaken_capability，route /api/skill/owner-weaken，hostgate ownerWeakenGate，显示虚弱术。root持html和实例构建，只需交方法/事件字段契约。4和9都读取当前entity.skill_observations原形状，允许active/ended唯一4或9最多2、不可交叉，4仅读4，9仅读9；不填持续倒计时/本地减伤或HP，不将absence说无效果。原9会有服务器即时数值路径，99尾不解读。

必读CURRENT/CONTRACTS、T936研究与现monster-stun-ui.js/test_monster_stun_ui.js、其它world host使用点少量。保留预览取消zero POST、一次确认、迟到HTTP/SSE/旧epoch/目标换代与unknown锁；原4回归不弱化，新增9真实配置候选+完整前件、0级/费用/距离/混合观测/交叉技能收据拒绝/取消/确认/未知恢复/旧代核心测试。UI纯离线，禁止Chrome/API/实服/SQL/网络/共享缓存/进程/原资料修改。所有实现与必要证据进Git，完成提交后停止。
