# T739 · 昏迷术当前会话与怪物状态接线

root分派；共同基线为创建worktree的已提交集成版本（包含b1da55e后续根验记录）。必读CURRENT/CONTRACTS、T734/T736/T737、fireball_session、skill_effect_session、standalone、client及T731浮点守卫修复。已确认4lv6/90MP/8格/5500ms/6500ms；当前固定SQL见evidence/t739-monster-stun-config-01.json，SHA256 224e7f663f84e2c846c4d6accab9ff9339e200beabcef65e5ea6e801e7fb5655，完整20值吻合且console_logged_out。只开放固定配置，不推广11/9。

目标：真实可用的/api/skill/monster-stun与monster_stun_capability，沿已集成T736/T737精确public。增加新monster_stun_session.py继承FireballSession复用共享锁/RX/请求表/冷却/恢复；新增可信monster_stun_profiles.py与client guarded sender、standalone类/API/snapshot/receive钩子。私有98固定4，HTTP不收raw/uid。只当前精确目标generation、主人权威静止、目标静止6A/B例外、MP/技能/距8与现有业务锁；目标received_ms与skill_observations为诊断/观察投影，不误用包含float的全目标strict_equal；不得删其它权威前像。双证MP+99确认，无伤害投影。

公共状态：entity.skill_observations为T736模型public，complete永false。99当前自有匹配4lv6/result1开始观察（不等待MP），45 kind4/id/action1按skill4结束；新generation/移除/新entry/reset清观察，快照不倒填ACK。root范围首批只自有受控99，不开启未核远端9A（仍保留必要脱敏diagnostic）。每次更新发既有entity事件并附完整当前entity/epoch，UI沿既有实体投影即可；不得把局部observation payload当新entity生命周期或生成新代。主代码若existing entity handler不支持保持generation先消息root，不并发改web。考虑pending移除/死亡、错45action、异常恢复、旧client/world/zone/epoch、原技能未决锁和不同API复用request_id。没有45开始、没有本地timer结束、没有停止怪物移动/伪战斗。

归属仅gateway/client.py、standalone.py、新monster_stun_session.py/profiles.py、相关新tests/unit与本task；如必要最小修现有gateway fireball/skill_effect公共钩子先告root原因。禁止web、配置、共享缓存、工具/公共docs/原报告改动；禁止网络/API/SQL/账号/Chrome/网关进程，禁止spawn。纯合成离线测试明确，不宣称实服。新增有意义生产整合测试与旧技能/共享锁回归，覆盖真实float形状、唯一wire、跨API锁/去重、MP先后/45先后、observer完整unknown及生命周期/新epoch不能补ACK。交付commit、测试、根接线点、限制与独有var清单，停止待root真实验收。
