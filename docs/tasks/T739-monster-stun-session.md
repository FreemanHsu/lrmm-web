# T739 · 昏迷术当前会话与怪物状态接线

root分派；共同基线为创建worktree的已提交集成版本（包含b1da55e后续根验记录）。必读CURRENT/CONTRACTS、T734/T736/T737、fireball_session、skill_effect_session、standalone、client及T731浮点守卫修复。已确认4lv6/90MP/8格/5500ms/6500ms；当前固定SQL见evidence/t739-monster-stun-config-01.json，SHA256 224e7f663f84e2c846c4d6accab9ff9339e200beabcef65e5ea6e801e7fb5655，完整20值吻合且console_logged_out。只开放固定配置，不推广11/9。

目标：真实可用的/api/skill/monster-stun与monster_stun_capability，沿已集成T736/T737精确public。增加新monster_stun_session.py继承FireballSession复用共享锁/RX/请求表/冷却/恢复；新增可信monster_stun_profiles.py与client guarded sender、standalone类/API/snapshot/receive钩子。私有98固定4，HTTP不收raw/uid。只当前精确目标generation、主人权威静止、目标静止6A/B例外、MP/技能/距8与现有业务锁；目标received_ms与skill_observations为诊断/观察投影，不误用包含float的全目标strict_equal；不得删其它权威前像。双证MP+99确认，无伤害投影。

公共状态：entity.skill_observations为T736模型public，complete永false。99当前自有匹配4lv6/result1开始观察（不等待MP），45 kind4/id/action1按skill4结束；新generation/移除/新entry/reset清观察，快照不倒填ACK。root范围首批只自有受控99，不开启未核远端9A（仍保留必要脱敏diagnostic）。每次更新发既有entity事件并附完整当前entity/epoch，UI沿既有实体投影即可；不得把局部observation payload当新entity生命周期或生成新代。主代码若existing entity handler不支持保持generation先消息root，不并发改web。考虑pending移除/死亡、错45action、异常恢复、旧client/world/zone/epoch、原技能未决锁和不同API复用request_id。没有45开始、没有本地timer结束、没有停止怪物移动/伪战斗。

归属仅gateway/client.py、standalone.py、新monster_stun_session.py/profiles.py、相关新tests/unit与本task；如必要最小修现有gateway fireball/skill_effect公共钩子先告root原因。禁止web、配置、共享缓存、工具/公共docs/原报告改动；禁止网络/API/SQL/账号/Chrome/网关进程，禁止spawn。纯合成离线测试明确，不宣称实服。新增有意义生产整合测试与旧技能/共享锁回归，覆盖真实float形状、唯一wire、跨API锁/去重、MP先后/45先后、observer完整unknown及生命周期/新epoch不能补ACK。交付commit、测试、根接线点、限制与独有var清单，停止待root真实验收。

## T739 交付 · 2026-12-08

状态：固定4/lv6会话、HTTP、怪物观察及离线专项完成，待root集成、浏览器与实服验收。专属树 `/Users/jun/.codex/worktrees/t739/lrmm-web`，分支 `codex/t739-monster-stun-session`，基线 `a2562ed`。只写本任务原列gateway/新测试；root在任务中明确批准额外最小修改 `gateway/fireball_session.py`：目标比较副本去除 `skill_observations`。不改strict_equal或其它权威前像，不改web、共享文档、配置、cache或原报告。

### 已接线的玩家请求与状态

- Standalone继承 `MonsterStunSession(FireballSession)`，复用原request_lock、skill_intent/context/requests、RX水位、共享冷却与恢复链。新增固定可信provider、snapshot `monster_stun_capability` 和 `POST /api/skill/monster-stun`；精确 `{epoch,request_id,expected:{skill:4,level:6,mp},target:{key,resource,entry_generation}}`，不收raw/uid/profile/damage。GameClient仅构造已集成固定98/3/4/4与五零尾，真实Connection写锁重验，单ID单次发送。
- 保留完整当前角色/资产/技能前像、主人静止证明、目标代际/HP/status/cell/target/deadline、距8、共享业务锁、精确90MP/配置门禁。6A/B仅cell且同时无target/deadline的静止例外保持；主人不放宽。目标received_ms和skill_observations仅从深拷贝比较副本去除；前者为浮点诊断时钟，后者为不完整观察，均不属于发送前权威目标前像。观察活动4另行门禁，避免当前已观察覆盖。
- 自有匹配99成功立即开始partial观察；收据仍须相邻MP−90与99双证确认。无damage/value/怪物HP变更；自然MP增长、同代死亡先后与终态锁存沿T736。结果2..8早期无证可拒绝，0/9/14保守未确认；未知/部分/发送或确认超时只关闭自有旧上下文恢复，不重发，不用新入图补ACK。
- 每次6A/6B/6C新generation建立 `entity.skill_observations`，始终complete=false；45 kind4/id/action1按skill4结束，未知action清为未知而不开始。每次变化发既有完整entity事件、保留generation与epoch。移除/死亡/新entry/非online phase清观察；同网关快照保留已观察状态，实际新连接未知。无本地效果timer，不生成移动停止或伪战斗，真实78仍正常更新。
- 原6C可见ID范围宽于固定98目标子范围，无法构造T736合法目标的可见实体继续正常保存，省略skill_observations并保持不可施放；不因新增观察器使原可见实体入场失败。未扩大固定codec/API目标范围。
- 9A仅新增 `skill_broadcast` 的严格解析脱敏诊断（source/target/skill/level/result），不读取尾value、不留raw/data、不投影活动状态、不确认任何pending。原45非本人diagnostic和本人效果路径保持。

### 最小公共修补与根接线点

root已批准原Fireball的比较副本只增加 `pop('skill_observations', None)`，否则新45观察更新会使排队火球误拒绝。新专项同时证明：锁内45观察变化/浮点接收时钟变化仍可发送；权威HP变化仍零写并恢复。原火球唯一伤害投影和capture提示不改。

根接线已包含client sender、Standalone继承/provider/state/API/99多态分派/packet末continuity/45旁路/实体entry-remove-death/phase清理，无需另补gateway钩子。T740正常页继续使用既有完整entity投影；本任务未触碰web，未替root验证浏览器操作或实服效果。

### 离线验证与过程失败

最终命令：

```sh
PYTHONPATH=tests/unit python3 -B -m unittest test_monster_stun_session test_monster_stun_client test_fireball_session test_fireball_integration test_skill_effect_session test_monster_stun_codec test_monster_stun_intent test_monster_skill_observations test_skill_cast test_fireball_codec test_fireball_intent test_skill_effects test_standalone test_gameplay test_entry -q
```

**326项通过，3.396s**；其中新会话42项（含复用6个成熟生命周期场景）、新client3项。全部为合成离线生产dispatcher＋真实GameClient/Connection锁；无网络或账号。检查涵盖唯一精确wire、生产float、跨API锁/去重/共享冷却、MP/99/45先后、完整unknown状态、受控与非受控99、9A诊断隔离、6A/B/C换代、移除/死亡、真实78不冻结、旧client/world/zone/epoch/entry/取消/超时/迟到drain、快照不补ACK、原火球和自疗/宠疗/自用持续效果回归。`git diff --check`通过。未运行新整套默认冻结或浏览器。

首次33项唯一错误是测试误导入不存在的skill_event；更正为原skill_broadcast结构后，首次306项唯一错误是测试误以为原capture已有9A文件。实际旧capture不支持9A，按任务要求补Standalone脱敏结构diagnostic，测试核无tail/data而非要求原包留存；之后306项通过。最终添加宽6C ID兼容与真实移动不冻结两例，并合并原dispatcher/parser后326项通过。没有修改历史失败证据或把测试错误当实服缺陷。

可信配置仅复用root既有数字证据；本地重算SHA256与任务头 `224e7f663f84e2c846c4d6accab9ff9339e200beabcef65e5ea6e801e7fb5655` 完全一致。本任务没有SQL、实际98或资产操作。

### 未验范围与清理交接

真实一次施放/90MP/99/45自然结束/恢复、正常浏览器入口、随机0/14、真实拒绝/未决断线、覆盖或群体昏迷交叉、远端9A投影与原表现仍未验；不将此交付称实服完成。无完整怪物效果快照来源，complete始终false。

独有var及必要临时产物：**无**。测试临时runtime自动清理；代码、测试与复现命令均已版本化。`/tmp/t739_*.py`只是此次编辑脚本，不是运行依赖或独有证据，可丢弃。未使用网络/API/SQL/浏览器/游戏进程/账号/共享cache，未spawn。提交交付后停止使用本树，由root验收集成并在里程碑按用户规则归档后安全清理。
