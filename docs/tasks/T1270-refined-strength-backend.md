# T1270 · 普通878后端和购买provider

共同基线4b186d02，遵守T1270/T1266。只在enchant_profiles追加第六STRENGTH_PROFILE：878/普通201与5910/quantity1/option8/level1/randomfalse，以及精确普通材料白名单。旧875 legacy与五对象保持。EquipmentEnchant原模型直接派生新后像，未改状态机、Session/API、共享owner/锁、Standalone或通用201购买规则。

ordinary-878-v1独立显式记录type4/maxCnt999/restrict326、零duration/make_synergy及完整22字段。来源T1182原49值与item offset112139，当前证据只绑定T1269报告SHA74000ac8d81e07d753acc5ad8b0d9628362da5103a44b530b4dd177e02a79318，不借877 offset或当前报告。原T1269 3×54完整核同已作为静态测试证据；fresh9C仍决定营业、税/槽位/价格，85+BE决定成交，不扩大5910售卖。

## 有限离线检查

`PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest test_refined_strength_enchant test_refined_evasion_enchant test_refined_attack_enchant test_equipment_enchant test_equipment_enchant_session test_nonstack_purchase`：108项首轮全部通过。没有真实失败需要改写；tests-01.log原样保留。

新测试使用真实EquipmentEnchant与Standalone/API/on_packet、既有假运输，包含201/5910、末件清槽/多件、材料85→C4→目标85、重复UUID只一C3、完整源/body/死亡/owner/epoch/请求锁/共享锁、晚终态/断线历史/缺证full68不补ACK；固定2/3/4与错误option1/2/4均conflict而不能成功。provider核当前49与原22投影、offset/所有来源SHA、正价严格类型、堆叠/首空及真正购买dispatcher双证/唯一9D/未决恢复。

旧test_refined_attack_enchant/test_refined_evasion_enchant仅更新必要能力枚举：追加878、未知材料反例改879、原四项指纹取前四/购买指纹排除两个后续材料。旧业务、SQL、source与公共断言未删减。独立old-profiles.json保存改前完整五cap/全部purchase对象；新增测试逐对象规范化SHA证明全部保持，并保护legacy875调用。

var/t1270/public-fixtures.json由build_public.py调用真实模型生成14组合/29 public快照，明确synthetic，供UI只读跨核；包含两目标/单件与多件成功、拒绝0、固定2/3/4冲突、错option、三类缺证及unconfirmed历史，不伪造实际施用。没有额外source epoch或host字段。

原证/当前配置只读，未网络/SQL/凭据/浏览器/实服/服务或共享缓存；没有重新操作旧875/876/877/1018/1027。产品后端有限交付不等于正常UI、当前部署、真实采购施用、收益或持久化完成。单提交后停止待root顺序集成。
