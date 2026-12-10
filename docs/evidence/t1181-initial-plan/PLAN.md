# T1181 · 原failed报告的效果结束尾段兼容方案（待正式授权）

结论：可对T1173的显式876分支增加一个受root审计绑定的有限路径，不改原report，不伪造 `refined_before_close`，不把失败标成功。原成功路径/旧模式/固定41列SQL/源码与引用SHA检查保持。当前仅完成本方案和只读probe，工具源码未修改，工作树仍clean。

## 实际原证已核

`var/t1176-prepared02/report.json` SHA `7497568a2bc037899967d5c1573db93f2cfd3d7b2b9c53d876583248dbd6146d`；packets SHA `b21083aab052e77f4dcd4dff75c93b46d4c080163f296125379f71b43482ff17`。

- 原status严格failed，failure精确 `{type:AssertionError,message:Protected asset list changed}`，errors=[]；唯一C3在803已确认，804恢复完整八宠入图真实原包重新核通过。请求仅login/select/enchant/resync/logout，最后offline805、last_close804/login-manager-zone完整。
- 已重放实际材料85/C4/目标85，公共proof核同。恢复之前含root实际arm/dispatch在内15份完整快照再次通过原资产helper；直接将原root_failed_current送入原helper仍精确复现 `Protected asset list changed`。
- recovered时钟 `2298856883.857375`，最后failed快照 `2298858625.213958`。此后原包至归档EOF恰两行，零晚经济包：零基原行57在 `2298858213.327` 的 `4503160001011d0e`；原行58在 `2298858215.195041` 的 `bc0300005c048b03cc02c10299005300eb00ef000000779a9303779a9303000005`。原行号不是RX/SSE序号。
- skill_effects纯decoder严格得到kind3/entity22/action1/唯一skill29-effect14。从已验recovered完整状态建立SelfSkillEffects，再reduce得到effects空、known_absent[14]，精确等于final.world.skill_effects及player.effects投影。
- BC严格33B/actor_kind3，14属性、free_points、HP/maxHP全部等于recovered和final；**budget是7→5**，latest唯一owner slot0也7→5，其余latest全同；transport与业务发送计数全同。除player.effects/player.budget/world.skill_effects三个原包投影外，这次actual完整world所有字段均相同。不能写成完整player全对象不变。
- 只在比较副本恢复player.effects后，原全资产helper通过，原stats/全部八宠120B/库存/九timer继续严格核，不引入新的duration或vital豁免。非本owner、start、其他slot、其他skill四个局部原包反例均拒绝。
- `refined_before_resync`实际恰2份，整个state严格相同，bridge_ms `2298853901.388083` / last_event479。`refined_attack_observed`和`normal_logout_owned_by_root`均实际缺失，因为finish未执行；不可补造。
- 574项原报告冻结执行源再次逐SHA核同，无变化。见 `source-check.json`。本probe没有生成root-audit，也没有执行SQL/HTTP/凭据/浏览器/服务。

## 建议冻结的准入

1. 只在 `--material876` / mode=prepared内启用。正常成功仍走原严格分支；例外必须是上述唯一failed/failure，errors空、真实/source稳定/正常offline等其余原条件全部真。`refined_before_close`必须不存在，`root_failed_current`必须唯一；最终实际selected快照取后者。内部单独返回真实final标签/快照，不往原steps或内部states造一个before_close别名。
2. sibling root-audit保持status严格 `root_prepared_enchant_verified`，report/raw SHA绑定完整未改原件。增加明确 `original_status:'failed'` 和独立 `post_recovery_effect_end` 收据；建议其固定分类 `post_recovery_owner29_slot14_effect_end_v1`，含original_failure、before_step=refined_recovered、final_step=root_failed_current、epoch、entity、完整原两行、effect_before/after、skill_effect_state_before/after、BC的14stats/free_points和budget_before/after。具体字段由root正式合同冻结，工具独立从原包重算后逐类型逐字段核同，不能只信审计分类字符串。
3. Require实际root_assets里唯一recovered阶段，并独立重跑从fresh直到recovered的所有已存online完整snapshot/root_write_preimages；保持原803强化三证/完整receipt/单POST和随后一次resync验证。例外分支允许缺失finish派生标志（明确仅允许缺失，不把false当成功），但不接受出现伪造refined_attack_observed=true作为替代条件。
4. 严格同804 epoch/entry_generation、同owner/角色/map/cell、同transport，无新entry/retry或业务请求。recovered原effect必须精确唯一29/14，final须空；真实45的kind3/entity必须绑定该owner，action1且恰1对29/14。纯reducer完整结果要和world.skill_effects精确相同，不允许泛化任意effect结束/重复幂等45/未知action。
5. 从recovered时刻到**归档EOF**只允许这唯一45后唯一BC，二者在final快照之前且严格归属同epoch、按原接收顺序；不去重、不排序、不把原行号猜作sequence。BC严格33B且actor3，stats/free_points保持，budget按原BC精确核到player及latest（本次7→5）。接收计数只45/BC各增1，发送业务计数不变；零85/BE/C4或任何经济尾包。未来其它尾包或另一个效果不默默纳入此窄路径。
6. tail验证通过后只在独立比较副本恢复player.effects前像，调用原asset_observation(fresh,recovered,copy_final,完整原receipt)。原final与收据/steps绝不修改；skill_effects状态和budget另按上面原包独立精确核验，不能依赖资产投影原本未包含这些字段而跳过。额外要求本实际样本其余完整world字段相同（如root认为应仅沿既有protected投影，也必须明确，不默扩大）。
7. 最终所选8593/876/201/GP取实际root_failed_current，等于已确认/恢复像；正常close805完整按该实际final epoch804核。结果输出保留 `source_report_status='failed'`、original_failure、`accepted_tail`，业务confirmed与selected_save结果分列，不改原驱动status，也不说效果结束是第二次施用/强化ACK。
8. 唯一重复标签兼容：**只** `refined_before_resync`允许1份，或恰2份且整个JSON严格类型/值相等。3份、差异、其它所需label重复均拒。保留两原steps，读取时选既有第一份；不能广泛去重。这也适用于正常876路径，因为真实snap+boundary结构如此；旧mode完全不变。

## 正式实施时的最小文件与验证

仅原工具、新876 unit、T1181独立task、var证据；不改T1173历史任务/原报告/公共产品/纯资产helper。新mode内部 `_refined_steps`返回实际final及窄tail说明，`refined_expectation`分前缀与尾段验证；SQL文本、列、query次数、console/offline/source检查不动。

窄测以实际原件只读probe为证据，另用明确synthetic合法fixture覆盖：当前精确尾段；audit分类/原status/failure/hash不符；缺/重复/反序/晚45或BC；wrong owner/action/skill/slot；stats/free_points/不符budget/latest/额外经济包/新entry；final其他资产及timer变化；两个严格相同resync state接受而不同/3份/其它label重复拒；原成功876和旧保存模式仍过。所有网络/SQL/凭据都mock；不重放C3，不做真实查询。

本建议待root正式合同与实现授权。`probe.py/probe-result.json/probe.log`保留实际有限核验和反例，原failed始终不变。
