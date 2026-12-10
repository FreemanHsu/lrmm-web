# T1266 · 878精炼力量石有限玩家流程

沿现有875/311/319/876/877能力追加普通878，不重演已完成操作。T1263建议及T1182修正版原证为依据：source-evidence.json SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1，878完整49数字、唯一effect3/1/3、restrict326 bit6，原固定分支写option8/level1。普通201/5910完整八字段count1、五aux0；旧附加201不能作目标，必须保持。当前配置尚待root读取，不虚构核同或部署。

唯一新增能力为`{profile_id:'refined-strength-stone-878-v1',material_item:878,target_items:[201,5910],quantity:1,option:8,option_level:1,random:false}`。顺序875/311/319/876/877/878，旧五对象及legacy单875不变。复用EquipmentEnchant及同六字段API、owner/epoch/UUID/共享锁/写前守卫；不新建intent或派发器。材料count1..999且五aux0，普通目标单件；C3 00 target material后材料85扣1或清槽→C4 01 00 target→目标85全字段8/1。固定材料2/3/4不成功，缺包/部分/乱序/旧代/恢复不得补ACK或自动重发，不扩任意目标。不宣称穿戴力量收益。

正常取得仅追加ordinary-878-v1至现enchant_purchase_profiles：type4/maxCnt999，原22生成字段来自完整49值，零duration/make_synergy。原NPC57售卖与历史500万仅作来源；实际NPC57/057资格、唯一fresh9C条目、税/动态槽/报价和85/BE决定成交。首件最高5000000GP；普通201若缺可在NPC33正常买1件，最高2500GP。既有T801通用非堆叠购买支持旧附加201旁新增普通201，不改规则或旧目标。5910不因此获得售卖资格。无移动/回城/学习/活动宠依赖，实际前像与预算另由root冻结。

## T1267配置工具先行

隔离树base0dfcec96。仅改tools/check_enchant_configuration.py、新tests/unit/test_refined_strength_configuration.py及任务说明，必要旧测试只为精确增加模式且保留原断言；var/t1267独占。新增keyword布尔material878与显式--material878，三种可选模式严格互斥，拒非bool/任意ID/任意SQL。旧默认875、876、877 SQL/输出/原证懒加载及可用性保持，878复用T1182固定SHA原源而非复制猜测行。唯一SELECT201/878/5910完整49+item_count+唯一effect_count/type/subtype/value，3×54、LIMIT4溢出哨兵，effect3/1/3。沿现exact allowlist私有工具，一次无重试；子任务只mock，不读取凭据、不执行查询。

完成标准：完整源顺序/严格数值/唯一身份和每字段错误反例，SQL仅固定配置表，旧模式逐字保持，CLI互斥/异常/退出/源漂移不通过且不泄漏mock秘密。禁止产品、UI、公共缓存、实服driver、运行服务/SQL改动；单提交后停止，root顺序审查/集成再登记唯一console读取。配置符合后再派后端/正常UI实现，不把工具交付当玩法完成。

最终新增覆盖仍须正常购买→取消零POST→唯一施用三证→全资产/九timer/八宠→硬刷新与完成态恢复/正常退出→必要所选保存。原失败记录保留，活动宠HP/MP、随机、收益、Windows及完整客户端范围继续欠项。
