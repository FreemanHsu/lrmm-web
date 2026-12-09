# T926 · 543宠19lv7负向目标族实现

基线为包含本文的root提交，派发精确SHA。必读CURRENT/CONTRACTS、research/t923-positive-pet-contract.md及source.json、T918/T913、gateway/pet_target_skill.py/pet_target_session.py/client.py、web/pet-target-ui.js及当前15/20/21相关测试。已证543Lv200/race0→火球19lv7、state0、50MP/距8/CD5000、普通mask仅怪、effect0无需45；18是不同正向机制且没有可用当前caster，不能混同。root进行当前配置核同，未通过前不得真服。

公共契约由root批准：现pet_target HTTP/SSE形状不变，只增精确(543,200)→19/7/50MP/state0/5000 profile；现98怪目标身份尾零；99本caster/target/skill19加邻接MP50双证、失败0/抵挡14及既有拒绝与未知恢复沿公共模型；不从尾推伤害，HP/死亡仍原权威消息。不增19效果状态，不扩大15/20/21视觉白名单，不拿主人火球8动画冒充19。

独占gateway/pet_target_skill.py、必要gateway/client.py/pet_target_session.py、web/pet-target-ui.js、必要web/quickbar-ui.js和quickbar-integration.js，以及这些模块的对应有限unit/JS测试和自身task。先列实际需改集合，若发现其它公共文件需改报告root。禁止web/world-player/index/gameplay-ui/presentation、配置检查工具、live driver、当前状态或资源缓存。root负责这些接线、测试角色换宠、实服/最终验收。

完成标准：正常选择543可预览/取消/确认，exactexpected/资格/state0/冷却正确，旧15/20/21不回归；19顺序/单证不完成/旧epoch或generation/拒绝/未决零重发/经济锁/普通攻击干扰按现机制有意义覆盖；原UI/快捷入口不硬编码20错误label。无需写复制driver或重构框架。不联网/SQL/浏览器/游戏/网关、不改原源或共享cache。提交测试结果与明确未实服/未视觉边界后停止。
