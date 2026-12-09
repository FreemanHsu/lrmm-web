# T962 · 28速攻术独立纯候选

共同基线 `229595c1`，独立分支 `codex/t962-owner-speed-profile`。本任务只增加 `gateway/owner_speed_profiles.py`、对应独立单测及本文；有限测试日志在独占 `var/t962/profile-tests.log`。无网络、SQL、浏览器、账号、配置或共享缓存操作。

## 候选与当前配置的边界

原候选来自 T959 `source.json`（SHA256 `3e4d947069ea9e366dd2a56ed72ff457a5497c5f733b09e0069c33371fcc3ac0`），只接受精确整数 skill28/level1..3，返回冻结 `OwnerSpeedProfile`。MP为50/60/70、累计SP门槛18/39/63、名义持续240000/360000/480000ms、共享冷却15000/20000/25000ms、effect13。累计SP不是施放消耗，持续时间不创建本地效果到期或攻击/移动速度预测。

`configuration()` 返回 Data 八字段和 Property 十二字段的新字典，包含 positiveEffect2、maxLevel3、两目标mask `t1111110`、upgrade/rquireUpdate/学习GP/SP；显示名未纳入 T961 SQL 已核范围，不加入该校验或宣称当前名称已核。`session_parameters()` 保持 skill/level/target=self/mp_cost/effect/cooldown_ms/duration_ms 七字段。

`classify_configuration(skill_data, skill_property, *, data_count, property_count)` 逐字段精确类型和值、完整键集合及独立唯一计数1/1检查，缺失/额外/漂移/bool/float/重复都拒绝。单行接口不证明全部等级总数；可信provider仍需独立证明全族恰三行，无重复/额外等级。模块不读取证据、不I/O、不启用默认provider，也不借用旧T697许可。

T961当前配置归档 `profiles.json`（SHA256 `5e69c34a2573b74f4d7895e7950dc46946e3bba7dd458540b004e4721dcb2083`）作为测试中的独立事实：三个候选重建25列精确相等，原始Data字节也核同。当前DB查询事实不等于运行内存、当前已学等级或实服成功；root负责独立verified provider与公共接线。

## 双槽门禁

模块导出不可变tuple `blocked_effect_slots=(12,13)`，冻结profile也可只读访问。`effect_slot_available(profile,effects)` 只接受精确原候选和完整 public 六字段 `epoch/kind/entity/complete/effects/known_absent`。epoch必须非负整数、kind必须整数3、entity为u16、complete必须True；行必须精确skill/effect的u8整数，拒绝重复槽、known_absent重复及与active交集。任意skill占12或13都拒绝；其它有效槽不误阻塞。同一skill占不同槽没有被误作重复，效果0/255按现有公开状态的原u8语义保留。

完整性必须来自66，结束45本身不能建立完整性。这里验证结构；当前epoch/entity/角色绑定由调用方继续负责。无时间推算、抵消/覆盖预测或对公共状态的写入。

## 有限验证与交付

新增10项单测全部通过：三级精确值/七字段、冻结与新返回值、未知id/level与类型、逐字段缺失/额外/漂移、唯一计数、原始字节/当前归档、全部u8 skill对双槽占用、66与45状态流、坏完整结构、伪造profile及旧族拒28。

有限回归命令 `PYTHONPATH=tests/unit python3 -B -m unittest -v test_owner_speed_profiles test_skill_family_profiles` 共17项通过，日志 `var/t962/profile-tests.log`。旧 `skill_family_profiles` 和 `self_effect_profiles` 未修改，旧已核族仍拒绝28。未修改公共session/selector/client/provider/web/manifest，也未接真实发送；root审查集成后另行验收。工作树缺共享缓存不属于本任务回归。
