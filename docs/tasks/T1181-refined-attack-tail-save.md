# T1181 · 已确认强化后效果结束的有限保存准入

基线 `ffd3b785`，按 `T1181-refined-attack-observed-tail-contract.md`。仅原所选保存工具、同876 unit与本文；独占 `var/t1181`。旧t1173的5件方案/probe已复制到 `initial-plan/`并逐SHA核同，`initial-plan-sha256.json`保留恢复映射；旧树不再使用。祖先AGENTS为空。没有实服、HTTP、SQL、凭据、浏览器、服务或主库写入。

原T1176 prepared02依然failed，failure精确 `AssertionError / Protected asset list changed`。803唯一876经济操作已由实际材料85/C4/目标85确认，804完整恢复后，原45结束owner22/skill29/slot14，BC更新budget7→5而14属性/free_points不变，最后805正常退出。该次C3永不重放。本工具不补造refined_before_close，不改原报告或其真实失败状态。

实现仅追加876分支的明确尾段准入：

- sibling root-audit须原状态 `root_prepared_enchant_verified`、`original_status=failed`、精确original_failure、`final_step=root_failed_current`及固定分类 `current_owner29_slot14_authoritative_end_after_completed_recovery`；原report/raw/source SHA继续完整绑定。errors空、root_action_required假、真实/源稳定/正常退出真。缺失的finish派生标志不补造，其它failed拒绝。
- 最终selected快照取唯一真实root_failed_current；要求不存在refined_before_close。恢复前全部已存online快照和root_write_preimages继续原helper核对；原完整经济收据、三包重放、单C3、单resync、恢复仅100/105、刷新计数/收据、引用采购均保留。
- 仅refined_before_resync允许两份完整严格JSON相同state，1份成功格式仍支持。3份/不等/其它label重复拒绝，原steps不去重不改写。
- recovered之后至归档EOF必须恰2行45→BC，均同epoch、有限严格递增原收到时钟、在末快照前；没有晚包或经济包。45严格当前owner/kind3/action1/唯一29:14，原skill_effects decoder/reducer从完整recovered状态推出final完整效果模型。BC恰33B actor3、14stats/free_points严格不变、budget精确7→5。
- 深拷贝recovered.world/latest，按两原包实际字段重放，必须与final**整个world/latest**严格相同；同epoch/entry/retry/map/transport，接收计数只有45/BC各+1。owner和latest预算均单列核验，未知字段、额外timer改变等均不洗白。
- 仅在独立比较副本恢复已证明的player.effects前像，核原protected及完整876资产helper；将重算出的raw/event/model/budget及两份资产观察与root-audit尾段全部字段严格核同。不修改通用asset helper，也不增加泛化effects/timer/vital豁免。
- acquisition映射和所选三物/GP/epoch照旧；若包含loading_reference，固定ROOT/var内原report、root-loading-audit及raw三SHA逐一核同，要求原零业务loading审计状态与no_business真。三份原件一并纳入查询后稳定性检查。

查询和旧模式不变：固定41列、5167字节SQL SHA仍 `1dc81ee82f44a9ea72ec4c4d790f4939cfe51fe12c1d36109563f8330d98210a`。旧非refined顶层AST及main全同，见 `compatibility.json`。实际执行继续要求fresh805/lastclose804、一次固定console SELECT、console退出与after offline、全部source/引用稳定。新结果单列source_report_status=failed/original_failure/final_step/accepted_tail；不将原驱动报告标成功，serial范围和全保存/Windows/vital限制不变。

验证命令：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway:tools:tests/browser python3 -B -m unittest test_refined_attack_save test_enchanted_equipment_save test_option_upgrade_save -v
PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1181/actual_probe.py
```

36项全mock窄测通过（16个876含新5项、20个旧mode）。新fixture明确synthetic，使用真实效果decoder/reducer和资产helper生成完整尾段审计期望；不是制造真实root-audit。覆盖完整有效尾段、错误/缺/重复/倒序/晚包、旧epoch/错owner/action/skill/slot、BCstats/budget、额外经济、whole-world/latest/timer/entry/计数、原失败/audit/finish标记、重复resync严格类型、原成功路径、输出保留failed和唯一mock查询。旧查询函数/main行为AST核同。

`unit-01.log`16项中2个合法tail夹具错误：为效果模型更新了步骤world.skill_effects，但没有同步receipt的完整before/after拷贝，被原绑定门拒绝。仅修合成夹具，同步同一真实快照，不改产品守卫；原测试源码 `test_refined_attack_save.unit01.py`和失败日志保留。`unit-02.log`36项全过，没有默认全回归。

实际本地probe只加载新工具的纯准入，覆盖封禁main/offline/凭据/SQL函数；主var原件只读，原report前后不变。旧工具准入拒绝日志 `actual-before-fix.log`保留；新 `actual-after-draft01.log`通过，原status仍failed，580份去重原件/执行源/引用SHA核同。固定期望：GP4169082335；8593槽1×93；876槽15×9；201槽19×1/option2/level1；201隐藏serial仍仅正整数规则，未查询。原raw、模型、完整恢复八宠及15份前缀快照在initial-plan/probe中也独立复核。

SHA256：

- 工具：`1e9f6844b8d6c3f3b946b6634922d9d59f376523795a39c5d60cc9ed546796cf`
- unit：`f3258090390adcc05707108376b654cdb930cbba1c293bf67b51dd1ee9af4465`
- unit-01原失败：`8c6f7e471bdeb4208bf33b9c9e3bdea6c63f0d191bb423e806c0ace02c59a04e`
- unit-02通过：`d628fa51bf32464f5ad5b0edecc9a022f5516eed77c25e5c1858d24f23e74cc0`
- 实际修前拒绝：`ac097e13f6878785384dfbd1091d1a6d0e4212f162e7024f5d674b3c87fd233f`
- 实际纯准入通过：`b85c2670eec966bc91ae4a8431376450cc60f0cfa94b3925937ec17c7ceaebba`
- 原report：`7497568a2bc037899967d5c1573db93f2cfd3d7b2b9c53d876583248dbd6146d`
- 原packets：`b21083aab052e77f4dcd4dff75c93b46d4c080163f296125379f71b43482ff17`

完整产物指纹在 `var/t1181/sha256.json`。完成有限提交后停止，由root审查集成并决定唯一所选SQL读取；本交付未执行查询或游戏操作。
