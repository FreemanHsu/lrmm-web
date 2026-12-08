# T736 · 固定怪物昏迷协议与纯状态

主agent明确接口/范围，共同基线以worktree创建提交为准。必读T734（已修spl135两attach2）、T722/T728/T731、CONTRACTS技能、skill_cast/fireball_intent/skill_effect解析。已原证4lv6：90MP/距8/5500ms/共享6500ms，MP+99成功，不等45开始；45 kind4 action1按skill结束；无全量monster效果恢复。

接口：skill_cast增加monster_stun_request(monster_id)固定3/4/4且尾5零，保留原严格99/9A/45解析、所有4的tail不解释。MonsterStun(request_id,target,before_mp,barrier)保持Fireball同方法observe_owner_stats/observe_alarm/observe_death/finish/public及水位，固定kind monster_stun/skill4/level6/cost90，public无damage/value；明确拒绝与0/9/14未确认策略复用既证，单99可success_observed但仍需MP确认。不得把timer或新entry补ACK。

新增MonsterSkillObservations(epoch,target)，target为key/resource/entry_generation同火球格式。public固定{epoch,target,complete:false,active_skills:[],ended_skills:[],sequence}，只支持skill4。observe_success(level,sequence)仅可信host已匹配99/9A调用，必须level6；observe_end(parsed45,sequence)验证当前kind4/id/action1，按skill4条目清活动并记ended，不因其他effect/skill清错对象；重复/旧水位幂等。未知action不得开始，明确ValueError或保守invalidate，不伪complete。invalidate()清观察但保持complete:false；新代必须新建模型。无本地计时清状态。若实际parser字段妨碍该接口先消息root。

仅允许gateway/skill_cast.py、gateway/monster_stun_intent.py、gateway/monster_skill_observations.py、相应新tests/unit及本task；禁止client/session/standalone/UI/公共docs/config/当前证据改动。纯离线不账号/资源/cache依赖，不网络/API/SQL/Chrome/进程/实服，不spawn。新增测试真实结构/畸形原子性/自然MP增长/同代死亡/换代caller契约/失败尾不泄露/45按skill结束/未知全量。跑相关旧codec/Fireball/效果回归。交付commit、测试、未验证边界、独有var清单并停止，root验收集成。
