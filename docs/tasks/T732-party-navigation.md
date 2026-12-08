# T732 · 正常整队短段导航修复

root分派短期实现，输入T730真实111绕障与T729原出口宠物距离门禁。共同基线以worktree创建提交为准，独立codex/t732-party-navigation；不依赖root未提交火球改动。必读CONTRACTS移动/区域、T730、T729与web/navigation.js/world-player.js及相关JS测试。

交付一个共享纯短段整队规划器，普通正常command及travel复用；基于每actor当前参考/真实稀疏槽，验证角色channel0与活宠channel1的native完整可达，沿原路线远到近缩短候选，保持原native规则与服务端权威。对不可整队安全走完的直接长点选可仅执行安全下一段并明确反馈剩余路程，不增加隐式无限循环或自动收回/重登。若牵涉大幅改变原入口语义，先告知root。测试preview应复用产品计划器，root后续改实服driver；禁止子agent修改tests/browser/test_fireball_live.py。回包停止≠达到请求终点，不假造角色宠物位置。

仅可改web/navigation.js、web/world-player.js、必要tests/js有限测试和本任务记录；公共gateway/CONTRACTS/FEATURES/CURRENT/资源/配置禁止改。新增web文件须由root协调白名单。离线默认可无缓存，必要fixture只引用现有docs/evidence实际图数据，不新增完整巨大快照。测试固定第5段、稀疏槽/variant1、取消/换图丢弃、计划与实际command body一致，跑相关旧寻路与follow回归。无网络/API/SQL/Chrome/进程/共享cache权限，不spawn。交付本地提交/测试/未验证边界后停止，root审查集成并有限实服验收；不得自行清树。
