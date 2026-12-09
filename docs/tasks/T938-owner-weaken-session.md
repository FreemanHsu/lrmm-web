# T938 · 同一角色目标技能会话扩展9

基线root建树SHA（包括T936 pure和T935候选，root学习公共接线尚未提交且本任务不依赖）。目标：复用现MonsterStunSession同一共享角色pending/CD/收据历史/生命周期，扩精确9，不复制400行第二Session，不开启任意skill输入。当前9五级部署已root核同，学习公共接线root进行，角色当前仍未学9。

必读CURRENT/CONTRACTS、T936研究、owner_weaken_intent/profiles、monster_stun_session/monster_skill_observations及现client/skill_cast和对应tests。接口约定：保留cast_monster_stun(obj)及全部既有4行为；新增cast_owner_weaken(obj)、_owner_weaken_profile()默认None、owner_weaken_capability_view()，profile由root Standalone实现且fresh完整4A匹配9/level1..5。精确9 payload通过skill_cast.owner_weaken_request与GameClient.send_owner_weaken_guarded封装，复用原底层写屏障，零私有尾。root另持HTTP/Standalone/UI/可信部署。

只拥有gateway/monster_stun_session.py、gateway/monster_skill_observations.py、gateway/client.py（仅9守卫方法/import）、gateway/skill_cast.py（仅9固定编码器）、新增test_owner_weaken_session/client及必要修改对应旧测试、本任务。不改root学习文件、Standalone/HTTP/UI/cache/config/docs公共入口。若观察模型需要明确skill参数，原observe_success(level,sequence)默认4保持；9成功仅部分观察，45自然结束按skill9，不赋固定duration，不改攻击力/HP。新会话kind owner_weaken、OwnerWeaken纯对象；所有4/9间旧request/history共锁共CD/目标代际/晚到结果隔离。原0/14保守unconfirmed恢复策略保持，不扩成宠技能终态。公开请求只按固定路由期望skill9；HTTP不能设置profile/持续时间/任意技能或raw。

测试：先现monster4/family及实际GameClient守卫回归；再新9成功/异序MP99/目标45/旧代/写锁前变动/已学0或缺失/同4互斥/取消无请求/不明恢复/历史跨角色。测试可复用fixture，不拷整套同构测试。原则上4/9共用一次收据实现选择pure/profile，不全量重构其它技能。来源足够立即实施，遇接口差异先发root具体问题；无实服/API/SQL/Chrome/网络/进程/共享cache权。输出提交+测试+必要产物清单后停止待root审查。
