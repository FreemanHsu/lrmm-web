# T877 · 技能13有限实现

目标与接口：严格遵守CONTRACTS末尾T877–T879、T875研究和T876当前两级配置。共同基线为本任务创建提交；root提供独立worktree。必读CURRENT/CONTRACTS、research/t875-area-damage-scope、对应旧11/12/8实现及测试。已确认两级profile、95逐行伤害、99(0)随机失败、同代6E先于95；未验当前持有/成功失败真实样本/原表现。

独占修改：gateway/area_damage_profiles.py、gateway/area_damage_codec.py、gateway/area_damage_intent.py、tests/unit/test_area_damage_core.py及本任务记录。禁止其它公共文件、实服/API/SQL/Chrome/凭据/进程/共享缓存操作；可读其它实现，不能覆盖root改动。输入原证/已冻契约，输出可审查提交、专项测试命令/结果、限制及必要var归档清单。缺依赖用契约/当前提交而不私造接口；需要改约定先消息root。

完成标准：玩家正常流程所需模块完整，相关失败/旧事件/重复/恢复隔离有有意义专项，已知failed不误恢复。交付仅待root验收，不能称实服完成。停止写入后给提交hash及所有独有产物。

## 交付 · 2026-12-09（离线待root验收）

本树基线4af66f6f，仅新增三个gateway模块、独立test_area_damage_core.py及本记录。固定provider保留T876配置来源路径与SHA256，精确两级成本70/100、CD6000/4500；profile必须由调用方传入，不能让HTTP选择级别。无运行时研究JSON依赖。

98固定角色3/技能13/中心怪物4、ID≤1023、尾5字节零；95严格12+6*N、13位源/行ID与独立u16中心ID、逐行重复结果检查。按root补充澄清，只有总1的kind4/行1公开u16施加伤害，kind4/行14且原值0公开0；所有kind0..3及其余值null并清零capture相应2B，reason=unsupported_area_damage_value。怪物行14非零保留null并使意图unconfirmed，不制造抵挡0。

AreaDamage沿冻结API，匹配源/中心/级别、全通道RX水位、相邻MP成本和首份有效95双证。首份有效95及行顺序和值冻结；重复无变化，pending期间新名单/数值/总码冲突保留首份并conflict。匹配99(0)无MP/95直接failed和failure_reason=random_failure，无需同值MP包；已有MP/95时conflict且保留已观察rows/value，raw_result记录报警码，不带failure_reason。2..8无证据rejected、有证据conflict；其余unconfirmed。旧事件忽略、新坏输入原子、终态及恢复不补ACK、不重发。纯模型不操作HP/世界、CD或连接，这些仍归T879/root会话。

检查均为合成离线数据：
- `/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_area_damage_core.py -v`：18组通过；两级双序/空与混合名单/逐行值/完整结果码域/脱敏/最大u16条数/随机失败/证据冲突/原子性/冻结/恢复及实际codec形状到intent路径。
- `/Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_area*intent.py'`：既有11/12纯意图29组通过。
- `git diff --check`通过；未构建共享资源、未写独有var，无需归档var清单。

未访问实服/API/SQL/Chrome/凭据或控制任何服务进程。真实13持有/成功/失败/多目标/死亡/拒绝/未决恢复及原表现均不由此交付声明通过。提交后停止写入，由root审查集成并交接T879；本任务不改公共契约/总记录。
