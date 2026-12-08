# T723 · 固定火球纯协议与意图

状态：实现与有限离线验证完成，停止交付，等待root验收。共同基线 `2d0e7a4`；工作树 `t723/lrmm-web`、分支 `codex/t723-fireball-codec`，本记录与实现一并提交。

必读README、docs/CURRENT.md、CONTRACTS.md最后T723–T725、T722-fireball-contract.md与自己所需代码。原证root核19窗口/1075B，当前配置未核；无新实服。root已授权全部测试服虚拟资产，但本任务无任何游戏/API/SQL/网络/浏览器/进程/配置/共享cache操作权。仅隔离树约定文件，其他文件不改；不推送、不删除树，不额外spawn。以本任务提交时共同基线开始，不依赖root未提交改动。实现+有意义专项+diffcheck+本记录交付提交，列失败和未验证边界后停止，由root验收。新文件若被ignore只精确git add -f，不改.gitignore。

范围：gateway/skill_cast.py只新增fireball_request(monster_id)与fireball_damage_alarm(packet,level)；新gateway/fireball_intent.py，新tests/unit/test_fireball_intent.py、test_fireball_codec.py；本记录。旧通用skill_alarm/skill_broadcast不变；不改client/capture/session/root文件。

请求固定98/3/8/4/idLE/5零，严格bool/范围。fireball_damage_alarm先按旧skill_alarm严格结构，level必须int5；返回普通parsed字段，仅caster3/target4/skill8/result1时附damage u16。其它合法包不附damage；错误level拒绝。不能读取失败尾、泛化技能或依赖网络。

Fireball(request_id,target,before_mp,barrier)；target={key,resource,entry_generation}。public见CONTRACTS，epoch/started_ms由session加。observe_owner_stats(values,seq)跟踪相邻MP，delta恰好65才记mp_observed；自然恢复更新基准，HP/其他合法stats不污染确认。observe_alarm(parsed99,seq)只匹配本目标/caster3/skill8；成功需合法damage，2..8早退rejected，0/9/14/未知unconfirmed；已见成功后冲突拒绝conflict。observe_target_state(entry_generation,status,seq)仅同代status1记death_observed而不取消；移除/换代由session finish unconfirmed。finish(unconfirmed/conflict)，终态锁定、公共深拷贝。跨channel单一序列水位，旧/重复序列不取证，非法新输入原子失败。确认只MP+99，不强制death或HP。同99重复不能改damage；相互冲突的成功值应conflict，不任意覆盖。

验证正常两顺序、自然回MP相邻扣费、致死先来、非致死无HP、旧seq、结构类型/范围、失败尾未知、终态/防重复、原selfheal/petheal codec不回归。新代码不证明实服，当前配置仍root负责。输入T722；输出可供session稳定调用的以上API。

## 交付与调用边界

- `skill_cast.fireball_request(monster_id)` 固定11B零尾；`fireball_damage_alarm(packet, level)` 先复用原严格99结构解析，仅整数level5且caster3/target4/skill8/result1附加 `damage`。旧通用99/9A完全不变。
- `Fireball(request_id, target, before_mp, barrier)` 与约定API已实现；target精确三字段，规范key `4:0..1023`，resource正u16，entry_generation正JS安全整数，before_mp为65..65535。请求ID沿宠疗的1..80位ASCII字母/数字/连字符/下划线。
- `observe_owner_stats(values, seq)` 相邻MP扣65取证，恢复和其它合法MP更新推进基准，HP/其它stats不影响MP基准；`observe_alarm(parsed99, seq)` 仅匹配本目标的成功99取伤害；`observe_target_state(entry_generation, status, seq)` 接受u8状态，同代status1仅记录死亡。每个合法新输入（含无关输入）推进同一序列水位；非法新输入原子失败，旧/重复序列忽略，终态锁定。
- 同值成功重复不能补MP或覆盖伤害；不同成功值在pending期间为conflict并保留首个damage。按root交付前统一的保守规则，2..8仅在未见MP扣费且未见成功时为rejected，已有mp_observed或success_observed则conflict并恢复，不宣称免费拒绝；其余非1均unconfirmed。失败尾即使外部误附 `damage` 也不读取。已有成功证据后出现拒绝/未知，保留首个成功damage作为历史证据，不将失败尾覆盖进去。
- `public()` 深拷贝，固定kind/skill/level/target/expected/status及三bool；观察到成功才附damage，匹配99才附raw_result。epoch/started_ms由session增加；移除/换代必须由session `finish('unconfirmed')`，此模型不拥有world或写包权。确认不要求死亡或HP。

## 有限验证

2026-12-08在本隔离树执行（全部合成离线输入）：

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_fireball*.py' -v
PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_codec test_fireball_intent test_skill_cast test_skill_intent test_pet_heal_intent test_self_evasion_intent -q
git diff --check
```

首轮新专项31项通过、联合101项通过；随后按root统一规则补相邻扣65后2..8全部conflict专项，最终新专项32项、联合102项通过，diffcheck通过。联合包含原自疗codec/意图、宠疗codec/意图、自用回避意图。专项覆盖全部1024合法请求id、所有u8结果、无关caster/target/skill组合、错误等级/结构、两种确认顺序、致死先到、自然MP相邻扣费、无HP非致死、单一水位与原子失败、重复/冲突和终态锁定。没有失败测试或跳过。一次必读路径查找误用根 `CONTRACTS.md`，立即定位并读取 `docs/CONTRACTS.md`，未改文件或影响产品。

未运行完整默认、浏览器、真实施法、随机失败、拒绝、未决恢复或资源表现验证；没有把纯模型测试当实服证据。root已通知唯一当前配置查询匹配T722候选，可信profile/当前角色门禁、会话接线、99一次伤害投影和真实验收仍由root/T724完成，本提交不复制配置事实为发送许可。

仅修改约定五文件。独有 `var` 产物列表：空（本树无var目录）；测试以 `-B` 运行，未生成pycache。未联网、操作API/SQL/浏览器/服务进程/配置/共享cache，未修改其它树，未推送或删除工作树。停止等待root验收和里程碑安全清理。
