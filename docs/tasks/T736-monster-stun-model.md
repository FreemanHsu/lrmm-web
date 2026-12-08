# T736 · 固定怪物昏迷协议与纯状态

主agent明确接口/范围，共同基线以worktree创建提交为准。必读T734（已修spl135两attach2）、T722/T728/T731、CONTRACTS技能、skill_cast/fireball_intent/skill_effect解析。已原证4lv6：90MP/距8/5500ms/共享6500ms，MP+99成功，不等45开始；45 kind4 action1按skill结束；无全量monster效果恢复。

接口：skill_cast增加monster_stun_request(monster_id)固定3/4/4且尾5零，保留原严格99/9A/45解析、所有4的tail不解释。MonsterStun(request_id,target,before_mp,barrier)保持Fireball同方法observe_owner_stats/observe_alarm/observe_death/finish/public及水位，固定kind monster_stun/skill4/level6/cost90，public无damage/value；明确拒绝与0/9/14未确认策略复用既证，单99可success_observed但仍需MP确认。不得把timer或新entry补ACK。

新增MonsterSkillObservations(epoch,target)，target为key/resource/entry_generation同火球格式。public固定{epoch,target,complete:false,active_skills:[],ended_skills:[],sequence}，只支持skill4。observe_success(level,sequence)仅可信host已匹配99/9A调用，必须level6；observe_end(parsed45,sequence)验证当前kind4/id/action1，按skill4条目清活动并记ended，不因其他effect/skill清错对象；重复/旧水位幂等。未知action不得开始，明确ValueError或保守invalidate，不伪complete。invalidate()清观察但保持complete:false；新代必须新建模型。无本地计时清状态。若实际parser字段妨碍该接口先消息root。

仅允许gateway/skill_cast.py、gateway/monster_stun_intent.py、gateway/monster_skill_observations.py、相应新tests/unit及本task；禁止client/session/standalone/UI/公共docs/config/当前证据改动。纯离线不账号/资源/cache依赖，不网络/API/SQL/Chrome/进程/实服，不spawn。新增测试真实结构/畸形原子性/自然MP增长/同代死亡/换代caller契约/失败尾不泄露/45按skill结束/未知全量。跑相关旧codec/Fireball/效果回归。交付commit、测试、未验证边界、独有var清单并停止，root验收集成。

## 实施交付 · 2026-12-08

独立树 `/Users/jun/.codex/worktrees/t736/lrmm-web`，分支 `codex/t736-monster-stun-model`，基线 `b6f6e2a`。已读T734修正版（spl135两个active槽都是attach2）、T722/T728/T731及技能契约；复用root已核原证，不重启原件研究。当前SQL本任务未核，不能据纯实现宣称能力已启用或实服可用。

新增固定 `monster_stun_request(monster_id)`，严格整数ID0..1023、固定98/3/4/4、规范零尾；不改通用99/9A/45解析或原火球语义。`MonsterStun(request_id,target,before_mp,barrier)`持有固定4/lv6/90MP收据；相邻自然增长推进MP基线，仅精确90下降与匹配99成功双证确认，不等待45、目标HP或own9A，所有结果的尾value/damage均不读取/公开。明确2..8拒绝和冲突、0/9/14及未知未确认策略与Fireball一致，终态锁存、不重试、不补ACK。

root接口纠正：原任务的`observe_death`是简写误称；实际复用Fireball的方法名 `observe_target_state(entry_generation,status,seq)`，不增加别名。同代死亡只是观察；移除/替换应由host结束旧意图，不能把旧99交给新代。

新增 `MonsterSkillObservations(epoch,target)`，public恰为`epoch/target/complete/active_skills/ended_skills/sequence`，两个skill列表为整数ID，complete始终false、初始sequence0。可信host先匹配99/9A当前上下文、skill4/lv6/result1，再调用`observe_success(6,sequence)`；状态投影与收据MP确认独立。`observe_end(parsed45,sequence)`验证结构、当前kind4/id/action1，仅按skill4清活动并记录结束，effect字节不决定技能；未知匹配action抛ValueError且原子不变，host可随后invalidate。所有观察方法及invalidate返回独立public快照；旧/重复水位不改变状态，valid无关45推进水位，invalidate清观察并保留水位。

host责任仍明确：绑定client/world/zone/epoch/目标generation、发送屏障和当前可信配置；99/45不携带generation，新6A/6B/6C/移除/换图/重连必须新建观察模型并过滤旧context。不能把新模型初始空列表、66或怪物entry当完整无状态，也不能靠timer清状态。没有新增session/UI/网络接线。

### 离线验证

- `PYTHONPATH=tests/unit python3 -B -m unittest test_monster_stun_codec test_monster_stun_intent test_monster_skill_observations test_skill_cast test_fireball_codec test_fireball_intent test_skill_effects -q`：91项通过，0.045s，其中新增22项（单独确认22项，0.019s）。
- `PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_session test_fireball_integration test_skill_effect_session -q`：172项通过，2.790s。合计263个不同发现项；不把单独重跑22项重复计数。
- 覆盖规范wire/严格长度、全部result尾不泄露、MP先后/自然增长/错误累计扣费、同代死亡、换代host关闭契约、跨通道旧水位、畸形原子性、45按skill结束/共享effect不误清、未知action、观察失效与全量未知。
- `git diff --check`通过。无build、无当前config/cache依赖；未运行全套默认集成。

未验证边界：当前SQL/运行配置、实际施法及90MP/99/45结束、远端9A路由、会话/网页接线、随机0/14、真实拒绝/断线切点、同槽覆盖/群晕交叉、完整怪物效果恢复与Windows表现均不在本交付验收内。新测试是离线真实结构的合成向量，不冒充新的实服样本。

独有var/临时必要产物：无。全部实现、测试、复现命令与边界都已在版本文件内；没有网络/API/SQL/Chrome/原程序或服务进程操作，未spawn，未改主库/cache/原项目。仅本独立任务树写入需sandbox提升，已按明确T736授权通过审核；初次普通写入被文件系统拒绝，未产生部分改动。提交交付后停止，待root验收集成和里程碑清理。
