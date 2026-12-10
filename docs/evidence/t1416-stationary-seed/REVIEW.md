# T1416 — 真实召唤后的静止位置前件修正建议

结论：此次失败来自验证外壳对真实有效初始位置的类型假设过严。862已经唯一完成543袋0→active0召唤；`pet0_candidate`及`confirmed0`后，下一`pet1_before`进入旧`test_map113_live.party_motion`，因为deadline为None抛出 `Complete native party motion fields required`。原报告failed及正常close863保持；没有第二次召唤或native结果。本次没有改原报告/公共代码/外壳，也没有执行登录、浏览器、SQL或服务。

## 原来源与实际匹配

- `gateway/owner_pet_session.py:100` `_owner_pet_seed`：8F新增活动宠时initial=False，因此deadline明确为None。真实owner静止、position_valid、无pending/combat、motion_proof且未attack taint时，原实现标记`owner_stationary_report`、position_valid=True、motion_revision=0、delay_ms=0，使用owner的真实cell/target；budget为min(当前宠budget,31)。不是缺时钟需要补值。
- `gateway/owner_pet_session.py:168`：仅新增active/当前generation变化时调用该seed。BC/BD后续更新保留原motion。
- `tests/unit/test_owner_pet_session.py:192`现有`test_sparse_active2_summon_uses_current_owner_not_old_world_cell`明确断言动态召唤deadline=None、revision0、真实owner当前位置与stationary标签。后一个测试覆盖缺任何位置证明时只能owner_projection/invalid。
- `tests/browser/test_pet_leaf_collection_live.py:325` `pet_navigation`已区分真实76与owner_stationary_report初始位置；非零budget分支不要求deadline整数。零budget的额外fresh-entry规则与本次budget3无关。本次未调用该导航或Node进程。
- 实际862唯一原8F `8f0000e6880000e6880000e6880000`，received_ms=2331535550.092916。活动motion为slot1/active0/generation9/revision0、budget3、None deadline、cell=target=[94,107]、position_valid=True。离线提取生产seed方法，以真实owner前像/当前记录/该原包时间及其stationary前件调用，返回全字典与实际motion严格相同；没有制造实际包或改快照。

## 最小 root 私有修法

候选`stationarity_scope.py`保留原party_motion完整函数，唯一原条件改动为deadline整数分支额外允许`_stationary_seed`。该窄门只接受显式存在的None deadline，且是活动槽1..3、active_slot正确、真整数revision0、owner_stationary_report及valid=True、无resync、owner同样有效且静止、全部cell/target相等、无pending/combat、真实宠budget对应、delay0、有限当前received_ms及180秒内seed。原generation与完整owner/active槽集合检查仍在原函数中。owner的None、缺deadline、未知来源、owner_projection或动过后的revision>0均拒。

`current()`自身也调用party_motion，因此只删root scope第二次显式party_motion不会修复。`root-wiring.txt`给出root私有map模块实例hook：仅该实例的party_motion替换为候选；current和显式party_motion均取该私有实例。公共test_map113_live模块及其它任务不变。新文件必须纳入root冻结来源。没有对快照删宠、补坐标、补deadline或改clock。

该修法只证明位置静止，不取代原完整PetLifecycle、owner/八宠全资产与写前预期源守卫，也不扩大移动权限。后续接续必须另由root基于实际862和新fresh独立授权；**不得重放active0的已确认召唤**。

## 有限离线检查

`check.py`只提取生产纯方法和current/party_motion函数，未import wrapper或执行任何现场入口。

- 原party_motion在实际`pet1_before`重现同一断言，保留`original-failure.log`。
- 生产seed输出与实际motion逐字段相同。
- 候选经完整current检查实际pet0_before、pet0_candidate、pet1_before、root_failed_current四快照，所有输入保持不变。
- 17个反例拒绝：缺deadline、未知来源、owner_projection、invalid、resync、旧generation、错active、非零/布尔revision、错坐标、owner移动、错budget、delay、未来时间、owner None、pending和combat。
- 普通无活动宠原整数deadline分支仍通过；没有扩大测试矩阵或声明完整实际审计通过。

首轮check01保留16项通过；随后仅把缺deadline与显式None严格区分，check02含17项通过。探索时一次预期路径不存在及shell通配无匹配，随后定向定位实际文件，无文件或服务副作用。源码/实际report/raw SHA见checks.json，产物SHA见sha256.json。
