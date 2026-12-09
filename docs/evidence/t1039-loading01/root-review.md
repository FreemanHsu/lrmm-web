# T1039 loading01 零业务加载独立审查

结论：724新入场的原66/八份67确认主人及两只宠物的经验值与actual03最终值一致；其余受保护非生命字段和有界装备计时核同。**活动宠1/2 MP从788加载为712，未接受为完整vitals保存通过；本次末快照恢复至731也不能补这个缺口。** 没有DB查询、原子保存或全局vitals修复结论。

只读证据：`var/t1039-loading01/{report.json,packets.ndjson,root-release.json}`、actual03原报告/原包及既有纯解析器。没有网络、角色或服务操作，没有改主库。核对脚本 `/private/tmp/t1039-loading-review.py` 实际运行通过，仅写 `/private/tmp/t1039-loading-review.json`；本报告与这两个文件为本次全部产物。

## 认证、零业务及关闭

原归档auth helper完整证明复算通过：从offline722发唯一login，723原manager0拒绝并完整关闭login/manager；724 manager1成功选角slot0 arlen1707，最终正常exactclose至725，retry1。仅login/select/logout三次HTTP且均200；zone只64/69各1，无98、移动、普通攻击、宠操作、经济、resync或再施放。

保存的terminal_state为offline725、world/pending空、ready/connected false、latest空、zone0、handoffs空，last_close精确属于724的login/manager/zone。root-release中fresh725和released记录核同，原“按单次成功假设offline724”的首次只读断言失败及纠正说明保留。它没有造成额外动作，不能把失败说明删掉或把本次说成无认证重试。

本次只核已保存证据，不访问当前网关。旧721施放receipt在724仅prior_session展示，逐字段等于旧receipt加prior_session=True；不把它当724新的施放或补ACK。

## 原66、八67及完整字段

对724 fresh_entry与final_assets分别按bridge_ms截止重放：原66所有主人字段与快照相等；原66之后八份原67和三条BD经PetLifecycle得到全部八宠完整dict，与两个快照逐字段相等。原66前36条BC按正常入场重置边界不带进新容器。原68完整库存解析与fresh/final库存相等。

所有配置捕获opcode计数逐快照闭合；46同received_ms/同正文由两条既有capture路径重复记录，仅该已证重复折为一次。未捕获正文的65/CE仅留计数，不构造不存在的包。新入场没有B6/B8或任何战斗/经济结果，经验值直接来自新66/67。

- 主人原66经验：1965490030347400，与actual03最后值相等。
- active1/2035和active2/2034原67的37:45八字节：均1965491745605408，与actual03最后投影值相等；相对actual03施放前各实际增加300。
- actual03旧67这两段仍是施放前值；新加载原67更新这两段是实际XP加载证据，不能误报为未知身份变化。其它原始非生命/非计时字节完全相同。
- active0/543新67 HP13036，与actual03最后HP一致；八宠其余身份、成长、完整stats、equipment内容和口袋字段均逐项核对。
- 所有口袋宠原67完整120B不变。active0 raw仅HP字节和三件装备duration字节改变；active1/2 raw仅上述XP字节改变，没有忽略其它未知字节。

## 装备计时及原check失败保留

直接 `check(actual03.failed_current, actual03.failed_current, loading.fresh)` 抛 `Unexpected item duration change`，该原失败保留。原因是actual03最后快照的库存duration仍来自早先入场68；最后快照时间已晚约11秒，不能误把这个显示快照时间当duration的更新来源。

真实来源时间：旧68=2262901958.753083ms，新68=2263184565.1565ms，间隔282.606403秒；而旧最后快照→新fresh只有271.801387秒。

- 六个现有允许的口袋计时字段各减少283秒，符合原68来源时间差及既有5秒容差。
- 主人装备1/3/11的duration各减少12。
- active0/543的三件3709装备原67 duration从35070各到35058，减少12；原67内三处u32值与投影完全一致。

只在**离线审查副本**将比较参考的bridge_ms绑定到旧68实际来源时间，所有状态值仍取actual03最后快照；没有扩大600秒限额、没有改实际报告时间或产品checker。正文和JSON都保留原check失败、来源时间、原始差异和完整timer审查结果。这不是泛化经济豁免。

时间来源修正后，未调整的check只剩active1/2旧原67到新原67的两处已证明XP字节差异。另一个明确命名的比较副本仅将这两段raw XP表示对齐旧raw进行字段比较，原origin别名/hash同步保持一致；实际新67与旧最终XP的精确相等已在此之前独立断言。**没有修改任何HP/MP。** 随后原完整check的protected_differences为空，GP/SP、物品数量/槽位/属性、技能、任务、其它stats和原始字段均保留保护。

## MP回退及验收边界

|对象/字段|actual03最后|724 fresh原加载|724 final|
|---|---:|---:|---:|
|主人MP|915|915|915|
|active0/543 HP|13036|13036|13046|
|active1/2035 MP|788|712|731|
|active2/2034 MP|788|712|731|

新入场三条BD只解释active0 HP+10、active1/2 MP各+19；原67明确是712，不是快照错读。fresh比较保留两条 `cross_entry_vitals_requires_root_review`（0:1和0:2，index11，788→712），及原有 `cross_entry_pet_equipment_seconds`；没有调用auto-review把vitals待审清掉。

原checker的safe仅表示其protected字段比较，不包含自动接受这些待审理由。JSON因此分开记录 `protected_loaded_values_verified=true`、`all_vitals_save_verified=false`、`db_or_atomic_save_verified=false`。本次可以接受特定保护字段与已获得XP的零业务加载匹配，不能写成完整生命/魔法保存通过、全脚本恢复成功或全局问题已修。
