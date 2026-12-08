# T752 · 火球与昏迷十一等级的共享后端

状态待分派，基线以本任务与T753/T754共同commit为准（生产8678c85）。独立codex/t752-target-skill-family-backend，树/Users/jun/.codex/worktrees/t752/lrmm-web。目标是同一批支持原8lv1..5与4lv1..6，保留现有两个API/共享目标/锁/恢复语义，不给最高级角色伪选低等级。

必读CURRENT、CONTRACTS、T749研究及source.json、root新evidence/t752-target-skill-family-config-01.json（实际11行全等，console退出）；既有fireball/monster_stun profiles,intent,session与skill_cast/skill_packet_capture/monster观察模块及专项。T728/T742旧最高级实证复用，不重研目标射线/关系/原随机尾。新等级实服仍未验。

公共契约：两个现有capability key/endpoint/body不改；profile shape不添任意字段，每项只代表主人真实当前已学等级，保留skill,target,level,mp_cost,max_distance,cooldown_ms，stun额外duration_ms。profile(level)只认已核精确整数4:1..6/8:1..5，返回副本或None；可保留无参旧默认以兼容，但生产hook必须读取当前本人已学level，未知禁用，不fallback最高级。所有结果/MP/CD/capture冻结操作profile，升级/换代不得重新解释旧操作。纯类新增仅内部可选profile参数，旧固定默认可保留；HTTP不可传cost/profile或任意opcode。98仍无等级；45观察保持complete:false，99火球damage仅当前有效8/1..5/result1，其他尾仍脱敏。原三个最高级不改玩法或本地算伤害。

独占gateway/fireball_profiles.py,monster_stun_profiles.py,fireball_intent.py,monster_stun_intent.py,fireball_session.py,monster_stun_session.py,skill_cast.py,skill_packet_capture.py,monster_skill_observations.py（先核实际名字）；standalone.py只允许两个内部profile hook和必须的capture接线，先报告改点。相关tests/unit可改/新增，本任务单；禁止web、tools、缓存、总文档与其它会话重构。root协调公共接口/正常页，T753只改两个UI，T754只原资源/独立表现，不越界。

测试重点：11级MP下限/相邻扣费/CD精确非单调表；实际已学级/profile不匹配、bool/未知/少字段、写锁等待等级变更、跨级旧99/MP/45和恢复历史、伤害尾capture保密、原最高级全专项。跑有意义的相关回归，不自行全默认/联网。只离线，无API/SQL/Chrome/账号/配置/服务/共享缓存/旧资料写入。新树缺config/cache正常，不复制秘密。

交付单提交、精确测试命令/结果、修改接口说明/未验边界/独有var清单；只进入待root验收并停止树。root统一集成和实服操作，不把离线族覆盖宣称11级均实测。
