# T1166 · 普通876有限取得与prepared施用组合

共同基线172b3ad5，合同T1165/T1158。仅追加既有`tests/browser/test_equipment_enchant_live.py`、新增`tests/unit/test_refined_attack_live.py`及本记录；独占var/t1166保存验证和指纹。无CLI新增、登录/关闭/服务控制、网络/浏览器/SQL/实服、共享缓存或主库修改。root独占实际授权与验收。本交付不称876实服成功。

## 导出与依赖

- `run_refined_acquisition(session, raw_path, entry_offset)`、`run_refined_prepared(session, raw_path, entry_offset)`返回before_close完整快照。session必须是OwnedSession及有`refined_attack_boundary(stage,before,after)`；回调必须返回True。raw_path是本次sanitized RX路径，entry_offset由root本次登录前冻结，最多8MiB现packet_rows界限。函数无login/logout与自动重试。
- root可复用`REFINED_EXTRA`、`refined_current(s, *, maps=('111','003','057'))`、`refined_selection(s)`（返回API完整六字段中除request_id的五字段）、`refined_entry_proof(rows,state)`。实际request_id仍正常UI产生、OwnedSession fresh守卫绑定。REFINED_EXTRA列直接依赖；root冻结全部实际browser传递导入及公共gateway/web来源，不能只冻结一个新函数。
- T1167纯`refined_attack_assets.asset_observation(initial,previous,state,receipts)`作为正常依赖，未复制、未提交stub。root需先集成T1167再调用两函数；旧CLI导入不依赖它存在。
- `report.refined_attack_receipts`按完成顺序保存精确`{kind,before,after,receipt}`。原包证明先核，append原收据→root boundary True→资产helper比较副本。return_confirmed/gate_arrived/recovered在内部采用新context/全资产核之前交root认领。源快照/report不被归一化修改。

## 有限行为

取得只fresh111/003/057、八口袋无active及已有唯一普通876。无201/空槽/携带至少2500GP后才旅行；这是代表取得保守预算，不允许银行/补钱。111普通slot1/8593一次正常预览取消后确认，实际目的地057直接采购、003仅attr103→057，其他确认结果保存后停。回城原收据沿已有arlen验证器、B0/66/68/可选源85与发送计数；捕获只按原顺序筛时界，不按epoch重新排序。

003→057只薄适配原map Flow.walk/PLAN，最多60段；NPC33两次目录共享12段approach，全部共72段/900秒。当前运动采用map.current/party_motion完整路径证明，允许真实75保留起点cell/终点target；不伪改位置。prepared与回城确认另要求stationary。原目录/购买/cancel/result/close_shop沿原Flow，NPC33当次唯一201/tax100/价格<=2500，首读关店、重开同报价/row、购买一件首空普通201、85/BE双证后关店；不继承默认买875、银行、旧slot2六宠、学习9、召回等行为。阶段完成不额外resync，root正常关闭。

prepared只fresh057/唯一普通876 count1..999/唯一普通201 count1，四profile完整核同且旧顶层875保持。一次正常预览取消后C3，实际三包用真实EquipmentEnchant重放，不以HTTP或后像充ACK；材料恰N-1（1清槽）、目标option2/level1、GP不变。2/3/4、缺包、重复经济包、错option及未知立即停止。600秒/0移动/0采购。硬刷新零POST/计数不变，唯一完成态resync，原66/八67/68/43/44/4A/46重新核；root正常close，不二次登录。

现产品InventoryHistory只保存unconfirmed/conflict，confirmed不会在恢复后变成inventory_previous。按root确认，原confirmed永久封存本报告receipt；恢复world.inventory_operation必须None，既有inventory_previous只保持真实原值，不要求产品补本次confirmed历史。没有修改产品历史协议。EquipmentEnchant.public本来无epoch字段，绑定依赖真实before/after同entry、root请求与原包，而非给mock增虚构epoch。

## 原包与资产范围

`refined_entry_proof`组合现NPC300八宠完整入图证明、pet_equipment_flow.lifecycle，以及44/4A/46原段核；46只沿已有同data/time且一条含redactions的精确双捕获。不可调用pet_equipment_flow.entry_proof本身：它硬锁111/穿装发送预算。本函数不更改原map或包以规避该限制。

普通NPC33的9C仍严格一条+真实9B/9C计数各+1。根审提出双捕获后，逐源核明：当前skill_packet_capture.skill_capture不支持9C，Standalone通用捕获后普通observe_shop_catalog没有第二写；T1114是revive专属第二捕获（两行同schema），带redactions的双捕获是46。root接受这个区别，因此不将别的服务捕获豁免泛化到普通商店。保留原完整目录行，报价由实际9C决定。

资产helper对九已知timer、八宠decoded/120B/hash、全部非目标经济/技能/任务逐段严核；跨entry仅既有96..99例外，原记录不改。原活动vital保存欠项、攻击收益、随机、Windows与完整保存未被本交付解决。

## 验证与原失败

- tests01.log：首轮10新窄测全部通过。
- tests02.log：新增运动/回城原序/gate切面共13项中12过；新map.current正确拒绝mock恢复未更新collision epoch。仅补合成恢复夹具的collision epoch/entry_generation；产品/守卫没有放宽，原失败完整保留。
- tests03.log：13新项+17旧enchant装备driver+10旧普通购买driver，共40项通过。新项用真实EquipmentEnchant、OrdinaryPurchase及原793全entry；完成流使用有限内存页面，资产接口窄mock明确标识，没运行浏览器。真实三证覆盖count1/10/999、错option、2/3/4、缺/晚/倒序/重复包和额外GP变化；正常取消/刷新/恢复、root拒绝、重复调用、零额外业务/预算、003/057不重耗卷轴、最多60门段及root认领顺序均核。
- shared-helper04.log：只读借用已冻结ec078338的真实T1167 helper（SHA d7140c19ad7b3048dc4c1483770572fbd0c0d2b4f6efd35b4db9a6453620e7f2），无未提交依赖；取得/施用内存整链分别17/13次真实资产观察通过。只有entry/网页模型为明确mock，交易/资产模型真实。可用var/t1166/shared_helper_probe.py传入已集成helper路径复现。
- compatibility05.json：共同基线所有旧顶层AST节点逐一保持及顺序一致；新定义只在旧main调用前追加。git diff --check通过。未跑整套默认/实服。

复现窄组：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway:tests/browser python3 -B -m unittest test_refined_attack_live test_enchanted_equipment_live_driver test_ordinary_purchase_live_driver -v`。root首次真实执行仍需独立源码/部署/租约、fresh授权、每次prewrite/dispatch、认证交接、未知cleanup-only与正常关闭；本函数不代替root守卫。
