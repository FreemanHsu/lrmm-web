# T1315 · 固定880有限资产守卫

共同基线a8dc697e3e0849b66672e366c01464224b12c76a。按T1315/T1308合同，仅扩既有tests/browser/refined_attack_assets.py、新tests/unit/test_refined_accuracy_assets.py和本文。公开asset_observation(initial,previous,state,receipts,*,mode=None,profile_id=ATTACK_PROFILE)保持；封闭新增ACCURACY_PROFILE refined-accuracy-stone-880-v1，880必须显式acquisition/prepared。未新建驱动/认证/transport，不改产品源。

取得仍是201→880各一次真实OrdinaryPurchase完整收据；动态首空、当前目录槽/实体/revision、NPC33/57、tax100、2500/5000000上限，初始无普通201/任何880、至少两空/5002500预算。prepared仅唯一普通201/880，真实EquipmentEnchant完整三证32/1才归一；末件清槽与多件扣1均核。600秒、取得24移动、prepared零移动和owner budget固定沿原门。acquisition的budget/实际移动归属仍由root原包与导航门核；本helper不新增该投影权限。

四旧201的2/1、4/1、8/1、16/1全八字段和旧876/8593显式保护；1018/1027、9003/9004、其余库存、GP/XP/SP/free_points/quest/effects、八宠原120B与decoded、九timer保持既有完整资产比较。各receipt.before/after和晚于before但早于after的完整前写快照分别检查，不能被后续归一遮盖。_normalize/T1174完整窗、原timer/跨entry例外及十个辅助函数原文不变；没有新增容差或rows参数，不改旧测试。

## 有限验证

旧48项首轮通过，日志var/t1315/legacy-01.log。8组旧876/877/878/879完整输出在修改前、修改后与冻结新provider下均严格同值；compatibility-before.log、compatibility-after.log、compatibility-frozen.log及old-results.json保留。原helper保存在helper-before.py。

root冻结T1314后，仅将两个实际provider复制到独占var/t1315-dependency并临时sys.path优先、核__file__；本树产品文件未改。enchant_profiles.py SHA6e8e1d60c4647278ab3006fb001fe40ced70303ab8139f4f977d8476b9c9939e，enchant_purchase_profiles.py SHAaf6b1df20544eb606a7e23f40f853d35ca36215f5431f97b5e44babcb24976d6。运行前后依赖SHA保持。

命令python3 -B var/t1315/run_frozen.py，新9+旧48共57项首轮全过，日志combined-01.log。新9项覆盖双采购动态首空/完整UUID目录税价GP、完整三证32/1及恢复不补ACK、错mask1/2/4/8/16/缺证/未知/伪bool/新entry/错误顺序、四旧目标全字段与其他物品/八宠原包/九timer、完整前写窗及600秒/24移动/零移动边界。本批没有测试失败，没有覆盖旧日志；未跑完整默认回归。

fixture接口initial()、purchase(state,item)、acquired(base=None)、prepared(count=1)、enchant(before)沿旧，records精确kind/before/after/receipt四键。历史793八宠九timer只作离线基底，四旧附加201及计数是明确synthetic；不假称当前833前像、880已取得/施用或新实服原包。真实OrdinaryPurchase/EquipmentEnchant生成收据，没有模型或资产门替身。raw_rx_sse_verified_by_this_helper=false、selected_sql_verified=false保持，root后续独立核原RX/SSE与全部实际资产。

冻结helper SHA59041a485d6d51dabf9828ce82e3ce368c576bf9cd0532e3ea63508be2f9a026；fixture/test SHA3e709ef6ff9a0e13bac37bd65df9b65432d48afd112694150c9bad13249938e5。完整依赖闭包、原helper、专属日志/产物指纹见var/t1315/sha256.json；冻结依赖目录也须归档。git diff --check通过。仅三指定文件单提交，停止待root顺序集成；本树没有T1314产品支持，单跑新测试前需root集成该依赖或使用已核独占副本。没有网络/SQL/凭据/浏览器/实服/服务/共享缓存操作，无新消费验收声明。
