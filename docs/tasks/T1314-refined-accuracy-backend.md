# T1314 · 普通880后端交付

共同基线 `a8dc697e3e0849b66672e366c01464224b12c76a`，分支 `codex/t1314-refined-accuracy-backend`。按T1314/T1308合同，仅两profile文件、新accuracy测试、必要旧严格枚举更新及本文；独占var/t1314。没有网络/SQL/凭据/浏览器/服务或实际游戏操作。

第八ACCURACY_PROFILE `refined-accuracy-stone-880-v1` 追加在旧七之后，普通880→普通201/5910，quantity1/option32/level1/randomfalse。完整源count1..999/五aux0及目标count1/五aux0沿原门。普通购买provider `ordinary-880-v1` 的22字段精确由T1307原49投影，原offset112411、唯一effect3/1/5、restrict326；绑定新当前T1313配置报告SHA `bdf8d622758ede71d7a106518c2e9b211671beda3499c6ed3c8d477a88792ff2` 和T1307原证SHA `61ae180adbb1ca3a8ba3f3d6dbc0336debc237992cdd659a4d0fd9539b1f83b5`。当前报告201/5910两目标原49从独立T1182固定SHA取，核inherited_windows_source，未假造T1307不存在的original_targets。

旧七cap及所有旧普通provider逐对象保持；既有EquipmentEnchant/session/ShopPurchase/Standalone源码原文未改，无新状态机、API、共享锁或普通201规则。NPC57当次目录仍控制可用性/槽/税/价，未扩大5910销售或NPC77。当前配置通过只证明provider来源，不是加载/实际库存或施用证明。

旧测试只更新六文件的全枚举、历史provider切片及未知880→881反例：test_refined_attack_enchant、test_refined_evasion_enchant、test_refined_strength_enchant、test_refined_agility_enchant、test_option_upgrade、test_shop_purchase_profile。原历史SHA常量及旧业务断言保持；旧购买测试中“不同resource”与实际目录不符的反例仍保留。

## 有限检查

```sh
PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_refined_accuracy_enchant test_refined_agility_enchant test_refined_strength_enchant test_refined_evasion_enchant test_refined_attack_enchant test_equipment_enchant test_equipment_enchant_session test_nonstack_purchase test_option_upgrade test_shop_purchase_profile
```

首轮167项通过（20新+147旧），var/t1314/tests-01.log保留。覆盖201/5910及材料1/2/999，真实三证32/1、终态锁存、result2/3/4、错误option1/2/4/8/16、拒绝/部分/三种缺证/完整68不补ACK，真实Standalone的唯一C3/UUID、完整前像/owner/旧代/死亡/共享锁与迟到历史；普通购买真实唯一9D、85+BE、堆叠/首空、完整quote/源字段。原旧组保留非堆叠201和其它材料语义。此次无失败运行，未制造失败记录。

`var/t1314/build_public.py` 直接调用新测试的真实EquipmentEnchant/codec生成明确 `synthetic_real_model_not_actual_game` 的public-fixtures.json：16cases/31snapshots，含两个目标×count1/2四阶段、result0/2/3/4、五种错误option、三种缺证结束。不是实际RX或当前角色操作。fixture SHA `7456eeebe918ebeee91c1a72584ca29c780b4ea87aea1507542ac656613996de`。

两产品已提前冻结供root/T1315/T1316独占副本组合：enchant_profiles.py SHA `6e8e1d60c4647278ab3006fb001fe40ced70303ab8139f4f977d8476b9c9939e`；enchant_purchase_profiles.py SHA `af6b1df20544eb606a7e23f40f853d35ca36215f5431f97b5e44babcb24976d6`。之后只增加本文和产物指纹，不改源码。完整旧对象、兼容核、生成器、日志和sources SHA保留var/t1314。git diff --check通过，单提交清洁停止待root顺序审验；全局活动宠生命回退/收益/实际拒绝/保存范围未因此关闭。
