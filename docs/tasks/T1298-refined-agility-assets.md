# T1298 · 固定879有限资产守卫

共同基线523af639b715d3540777feece63e8512e04d2b0e，按T1298/T1293合同，仅扩现tests/browser/refined_attack_assets.py、新test_refined_agility_assets.py与本文。公开asset_observation(initial,previous,state,receipts,*,mode=None,profile_id=ATTACK_PROFILE)保持；封闭新增AGILITY_PROFILE refined-agility-stone-879-v1，只显式acquisition/prepared。没有新驱动、transport、认证、rows或时效接口。

取得复用原双采购：201→879各一次真实OrdinaryPurchase完整收据，动态首空、目录槽/实体/revision、NPC33/57、tax100与2500/5000000上限；初始无普通201/任何879、两空格和5002500预算。prepared唯一普通201/879，真实EquipmentEnchant材料85→C4结果1→目标85三证完整16/1才能归一；末件清槽和多件扣1均核。600秒/取得24移动、prepared零移动及owner budget严格不变沿原门；acquisition budget/实际移动归属仍需root原包和导航门核，不声称本helper覆盖该投影。

三旧附加201 option2/1、4/1、8/1及876/8593完整记录受显式保护，1018/1027、9003/9004、GP/XP/SP/free_points/effects/任务、八宠原120B与decoded、九timer继续由全资产比较保护。每笔before/after和晚于before但早于after的完整前写快照单独比较，不能用后续归一隐藏部分交易或非目标变化。_normalize/T1174完整窗、timer/跨entry例外及十个辅助函数原文不变。没有改变原876/877/878输出或旧测试断言。

## 离线验证与依赖

旧39项通过，六组旧876/877/878完整输出与改前严格相同，见var/t1298/legacy-01.log、compatibility-before.log、compatibility-after.log和old-results.json。原helper全文保留helper-before.py。新9项+旧39项最终组合首轮48项全过，日志combined-01.log；命令python3 -B var/t1298/run_frozen.py。新测试覆盖动态首空/完整201→879两收据、唯一UUID/目录/税/GP、16/1末件与多件三证、错序/缺证/未知/伪bool/新entry、三旧附加目标全八字段及其他物品、完整前写窗、八宠原包、九timer、预算和600秒/24移动边界。本批没有测试失败或覆盖旧日志，也未运行完整默认回归。

合成fixture接口initial()、purchase(state,item)、acquired(base=None)、prepared(count=1)、enchant(before)保持既有习惯，record精确kind/before/after/receipt四键。历史793八宠九timer只作离线基底；三旧附加201和材料计数是显式synthetic，不假称当前827前像或879已实际取得/施用。测试使用真实OrdinaryPurchase与EquipmentEnchant，不提交模型替身。root仍独立核原RX/SSE和实际资产；输出raw_rx_sse_verified_by_this_helper=false、selected_sql_verified=false保持。

不访问网络/SQL/凭据/浏览器/服务/实服/共享缓存，不修改主库或另一活跃树。T1297未冻结前不读取其活跃源码作为依赖。交付有限单提交后停止，root顺序审查集成及实际运行。

冻结T1297依赖仅复制到独占var/t1298-dependency，组合runner通过临时sys.path优先加载并核__file__，不改本树产品：enchant_profiles.py SHA7d5ab09ec6e88c4ebc48150a6e6247de7c92b71ef5941922f8c49cec425e0b1d；enchant_purchase_profiles.py SHAab2365b97bef3819d7c1f7e3e53a28511a6f13366b773eaec426a39dce507d24。运行前后SHA保持。冻结依赖下六组旧完整输出仍严格相同，见compatibility-frozen.log。该树单独不含879产品实现；root须顺序集成T1297后运行新测试，不能将未合入依赖时的缺能力误判为产品回归。

冻结helper SHA9092d650701007a39ce8d04a9d4807471b438e873307c74ea885e7b0efc9b70b；新fixture/test SHAceadfa58070126483d431e59896a53e76947d8c80562bab37c52e6cf7c64d206。完整源闭包、原helper和验证产物指纹见var/t1298/sha256.json；冻结依赖也须随本树独有var一并归档。git diff --check通过；交付仅三文件，不改旧兼容测试。
