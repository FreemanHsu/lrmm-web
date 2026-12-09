# T879 · 技能13有限实现

目标与接口：严格遵守CONTRACTS末尾T877–T879、T875研究和T876当前两级配置。共同基线为本任务创建提交；root提供独立worktree。必读CURRENT/CONTRACTS、research/t875-area-damage-scope、对应旧11/12/8实现及测试。已确认两级profile、95逐行伤害、99(0)随机失败、同代6E先于95；未验当前持有/成功失败真实样本/原表现。

独占修改：gateway/area_damage_session.py、tests/unit/test_area_damage_session.py及本任务记录。禁止其它公共文件、实服/API/SQL/Chrome/凭据/进程/共享缓存操作；可读其它实现，不能覆盖root改动。输入原证/已冻契约，输出可审查提交、专项测试命令/结果、限制及必要var归档清单。缺依赖用契约/当前提交而不私造接口；需要改约定先消息root。

完成标准：玩家正常流程所需模块完整，相关失败/旧事件/重复/恢复隔离有有意义专项，已知failed不误恢复。交付仅待root验收，不能称实服完成。停止写入后给提交hash及所有独有产物。


## 实施交付 · 2026-12-09（离线通过，待root验收）

仅新增 `gateway/area_damage_session.py`、`tests/unit/test_area_damage_session.py` 并更新本任务。AreaDamageSession继承AreaHealSession；沿当前完整唯一已学级、可信profile、共享请求锁/发送guard/冷却/旧族历史ID与恢复边界。13不读取11/4的昏迷观察来阻止施放，不引入治疗HP义务。

发送guard冻结全部当前可见怪身份。首个实际合法95以同代/资源绑定，逐行1按各自value饱和扣HP并只发一次entity；先到6E/HP0仍可归属，14/非怪物/新目标不投影。同一95重复幂等，变更名单/value冲突保留首份结果。首95绑定、death_observed和damage_applied在发布前冻结，后续副目标离开、死亡、恢复或终态不按世界重算。纯模型转换和整批HP前像先暂存核验，避免MP已到时坏HP导致部分投影或错误confirmed。confirmed只用MP+95，不生成死亡状态、经验或掉落。

99(0)失败释放pending且不恢复、不重发，仍保共享CD；95或精确MP后99失败冲突恢复，保已知伤害首证。中心换代/移除或连接归属丢失关闭未决，副目标失去归属只保服务器行。跨epoch/历史/迟timer/迟drain均不能回放或误关闭新连接。

测试依赖均为已提交成果，未复制未提交代码：root公共接线 `489745f` → 本树 `06924598`；T877纯协议 `0e7542e5ee669a39f00b868491f82086ae4fc537` → 本树 `77303104`。这两个是依赖提交，不属于T879交付，不应由root再次集成。专项通过真实生产Standalone的HTTP分派、on_packet归约与真实GameClient/Connection写锁，仅传输writer为离线合成。

验证：
- `python3 -B -m unittest discover -s tests/unit -p test_area_damage_session.py`：40项，0.609秒，通过。
- `python3 -B -m unittest discover -s tests/unit -p 'test_area_damage_*.py'`：58项，0.760秒，通过（含T87718项）。
- `PYTHONPATH=tests/unit python3 -B -m unittest test_area_stun_session test_area_heal_session test_fireball_session test_monster_stun_session`：258项，5.015秒，通过（含既有导入fixture兼容检查）。
- `git diff --check`通过。一次最初的unittest `-k`复合表达式匹配0项，不计验证；已改用上述显式模块命令完成回归。

限制：仅离线有限会话实现，不表示当前持有、成功/随机失败/多目标真实样本、恢复存档、原表现或PK完成。root保留公共接线/当前配置/浏览器/唯一实服权；本代理未执行任何实服/API/SQL/Chrome/凭据/进程管理/共享缓存操作。

独有产物：无var目录或独有证据文件；`/tmp/t879-test-area-damage-session.py`仅为已提交测试的早期搬运副本，无唯一内容。提交后停止修改，等root审查及里程碑清理。
