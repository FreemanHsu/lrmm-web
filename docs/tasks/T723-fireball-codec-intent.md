# T723 · 固定火球纯协议与意图

状态：待执行。

必读README、docs/CURRENT.md、CONTRACTS.md最后T723–T725、T722-fireball-contract.md与自己所需代码。原证root核19窗口/1075B，当前配置未核；无新实服。root已授权全部测试服虚拟资产，但本任务无任何游戏/API/SQL/网络/浏览器/进程/配置/共享cache操作权。仅隔离树约定文件，其他文件不改；不推送、不删除树，不额外spawn。以本任务提交时共同基线开始，不依赖root未提交改动。实现+有意义专项+diffcheck+本记录交付提交，列失败和未验证边界后停止，由root验收。新文件若被ignore只精确git add -f，不改.gitignore。

范围：gateway/skill_cast.py只新增fireball_request(monster_id)与fireball_damage_alarm(packet,level)；新gateway/fireball_intent.py，新tests/unit/test_fireball_intent.py、test_fireball_codec.py；本记录。旧通用skill_alarm/skill_broadcast不变；不改client/capture/session/root文件。

请求固定98/3/8/4/idLE/5零，严格bool/范围。fireball_damage_alarm先按旧skill_alarm严格结构，level必须int5；返回普通parsed字段，仅caster3/target4/skill8/result1时附damage u16。其它合法包不附damage；错误level拒绝。不能读取失败尾、泛化技能或依赖网络。

Fireball(request_id,target,before_mp,barrier)；target={key,resource,entry_generation}。public见CONTRACTS，epoch/started_ms由session加。observe_owner_stats(values,seq)跟踪相邻MP，delta恰好65才记mp_observed；自然恢复更新基准，HP/其他合法stats不污染确认。observe_alarm(parsed99,seq)只匹配本目标/caster3/skill8；成功需合法damage，2..8早退rejected，0/9/14/未知unconfirmed；已见成功后冲突拒绝conflict。observe_target_state(entry_generation,status,seq)仅同代status1记death_observed而不取消；移除/换代由session finish unconfirmed。finish(unconfirmed/conflict)，终态锁定、公共深拷贝。跨channel单一序列水位，旧/重复序列不取证，非法新输入原子失败。确认只MP+99，不强制death或HP。同99重复不能改damage；相互冲突的成功值应conflict，不任意覆盖。

验证正常两顺序、自然回MP相邻扣费、致死先来、非致死无HP、旧seq、结构类型/范围、失败尾未知、终态/防重复、原selfheal/petheal codec不回归。新代码不证明实服，当前配置仍root负责。输入T722；输出可供session稳定调用的以上API。
