# T938 · 同一角色目标技能会话扩展9

基线root建树SHA（包括T936 pure和T935候选，root学习公共接线尚未提交且本任务不依赖）。目标：复用现MonsterStunSession同一共享角色pending/CD/收据历史/生命周期，扩精确9，不复制400行第二Session，不开启任意skill输入。当前9五级部署已root核同，学习公共接线root进行，角色当前仍未学9。

必读CURRENT/CONTRACTS、T936研究、owner_weaken_intent/profiles、monster_stun_session/monster_skill_observations及现client/skill_cast和对应tests。接口约定：保留cast_monster_stun(obj)及全部既有4行为；新增cast_owner_weaken(obj)、_owner_weaken_profile()默认None、owner_weaken_capability_view()，profile由root Standalone实现且fresh完整4A匹配9/level1..5。精确9 payload通过skill_cast.owner_weaken_request与GameClient.send_owner_weaken_guarded封装，复用原底层写屏障，零私有尾。root另持HTTP/Standalone/UI/可信部署。

只拥有gateway/monster_stun_session.py、gateway/monster_skill_observations.py、gateway/client.py（仅9守卫方法/import）、gateway/skill_cast.py（仅9固定编码器）、新增test_owner_weaken_session/client及必要修改对应旧测试、本任务。不改root学习文件、Standalone/HTTP/UI/cache/config/docs公共入口。若观察模型需要明确skill参数，原observe_success(level,sequence)默认4保持；9成功仅部分观察，45自然结束按skill9，不赋固定duration，不改攻击力/HP。新会话kind owner_weaken、OwnerWeaken纯对象；所有4/9间旧request/history共锁共CD/目标代际/晚到结果隔离。原0/14保守unconfirmed恢复策略保持，不扩成宠技能终态。公开请求只按固定路由期望skill9；HTTP不能设置profile/持续时间/任意技能或raw。

测试：先现monster4/family及实际GameClient守卫回归；再新9成功/异序MP99/目标45/旧代/写锁前变动/已学0或缺失/同4互斥/取消无请求/不明恢复/历史跨角色。测试可复用fixture，不拷整套同构测试。原则上4/9共用一次收据实现选择pure/profile，不全量重构其它技能。来源足够立即实施，遇接口差异先发root具体问题；无实服/API/SQL/Chrome/网络/进程/共享cache权。输出提交+测试+必要产物清单后停止待root审查。

## 2026-12-09 离线实现交付

精确base `aef19fa4366d7f430699faff4896c12ec02099b3`。保留MonsterStunSession及现4所有入口/字段，将既有单次收据实现内部按固定4/9选择pure、可信profile与固定sender。新增 `cast_owner_weaken(obj)`、默认禁用 `_owner_weaken_profile()`、`owner_weaken_capability_view()`；必须可信五级profile与fresh完整skills中唯一匹配已学等级，0/缺失/重复/漂移均拒绝。请求strict expected.skill=9，profile/持续时间/私有尾/任意技能不能由请求设置。

4/9共用原request_lock、skill_intent、skill_requests、_monster_stun_operation/requests/history/uncertain、skill_cooldown_until、收包序号及写锁水位。跨技能相同ID不能重发，同技能同意图重复返回冻结收据；跨entry保留既有最新历史收据并禁止重用该ID，不声明永久记忆全部历史编号。新9入口同时核area三族已有最新历史，避免绕过上层原cast_monster_stun包装。角色切换隐藏旧历史，旧client/world/zone/目标代际不能更新新世界或关闭新连接。

固定编码 `owner_weaken_request(monster_id)` 只生成98/3/9/4/id≤1023/5B零尾；`GameClient.send_owner_weaken_guarded`复用现底层owned-zone与实际Connection写锁屏障，无新低层发送接口。原事件分发、continuity和目标生命周期入口不变。MonsterSkillObservations.observe_success(level,sequence,*,skill=4)保留旧默认，只允许4/9；public仍complete:false、active_skills/ended_skills最多[4,9]。45按skill独立结束，9不清4，重复99/晚MP不重新开启已结束观察。没有固定duration倒计时、HP/攻击力修改或99尾值解释。

新增 `test_owner_weaken_session.py` / `test_owner_weaken_client.py`，复用旧fixture及选定成熟生命周期用例，不拷贝第二套会话。修改既有观察专项补混合4/9及严格等级。原monster4基线62通过；实现后合同相关197通过：五级两种MP99顺序、自然回复相邻消费、互斥/CD、严格请求/学习资格、真实写锁前变更零帧、目标换代/移除/死亡、取消零帧、未决/超时/0/14/9恢复、跨角色历史、区域历史、45独立结束、尾清零及原family回归。

```sh
PYTHONPATH=tests/unit:gateway:tools /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest test_owner_weaken_session test_owner_weaken_client test_monster_skill_observations test_monster_stun_session test_monster_stun_client test_monster_stun_codec test_monster_stun_intent test_target_skill_family test_target_skill_family_events test_skill_cast test_owner_weaken_intent -q
```

197 tests / OK；git diff --check通过。首次新专项一项失败是fixture.heals统计尝试发送而非实际writer帧，已改真实writer.frames断言并全组通过，不是产品写锁失效。

所有必要实现/测试/记录跟踪入Git；无独有var产物或共享缓存改动。未改学习公共文件、Standalone/HTTP/UI或公共CURRENT/FEATURES；未做实服/API/SQL/浏览器/网络/进程操作。root仍负责provider/入口接线、实际学习施放及恢复验收；本离线通过不替代实服与原9伤害、攻击减弱、随机、自然45或表现欠项。交付后停止待root验收。
