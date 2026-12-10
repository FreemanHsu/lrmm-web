# T1186 · 877精炼回避石下一有限玩家流程

在875/311/319/876已支持机制上只新增877，不扩878或其它材料。依据evidence/t1182-evasion-source，source-evidence.json SHA5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1。原完整49数字、唯一877 effect3/1/2、restrict326含bit6，故原固定分支产生option4/level1。201/5910原目标type1且非零equip_part≤10；普通目标完整八字段count1、五aux0。已有附加201保持原样，不能再作普通目标。

精确追加能力：

```json
{"profile_id":"refined-evasion-stone-877-v1","material_item":877,"target_items":[201,5910],"quantity":1,"option":4,"option_level":1,"random":false}
```

旧四能力及legacy单875形状保持，顺序875/311/319/876/877。只改既有profile/provider与正常EquipmentEnchantUI可信材料集合/能力长度5；复用同一EquipmentEnchant模型、API、owner、序号/代次、共享锁和历史，不新建intent/派发器。材料count1..999且五aux0，消耗1；普通201或5910count1。真实C3 00 target material，唯一材料85→C4 01 00 target→目标85；只C4或新68不能确认，固定材料结果2/3/4不能当成功，GP不变。不声称实际穿戴回避收益或随机机制样本。

普通购买还需精确追加ordinary-877-v1：原type4/maxCnt999/零duration与synergy生成，复用enchant_purchase_profiles及正常NPC57现有服务。未知878不开放；不增加5910售卖资格。历史NPC57目录877槽24/base5000000仅证明既有来源，动态NPC键/报价/槽位必须fresh，初次每件最高500万。当前配置未核前不得部署准入为已核；provider元数据不得伪造current_server_verified_here。201如果需要另以NPC33正常2500以内购买一件，保持旧option2/lv1的袋19完整不动。

T1185现代码/完整原六窗口/实际前像的模型、生产会话假传输及正常ShopUI有限复核（evidence/t1185-existing-nonstack-review）确认T801当前通用购买模型/会话/UI早已支持重复非堆叠201，不再修改产品购买规则。T1182初版沿用旧T798文字的错误及修正版均保留。T1176专用driver/资产helper有唯一201前件；后续应在既有enchant流程有限复用中选择唯一新的普通201并保护其它已附加201，不将取得前件当成通用产品缺陷。

## 首个独立交付T1187：当前配置只读工具

只扩tools/check_enchant_configuration.py、新tests/unit/test_refined_evasion_configuration.py、docs/tasks/T1187-refined-evasion-config.md。显式互斥--material877与旧--material876；configuration增加keyword布尔material877，所有非bool/双true拒。默认875、876的SQL/返回形状/期望及可用性保持；877证据lazy读且固定SHA，缺该包不应使旧mode失败。固定唯一SELECT201/877/5910完整49值+item_count+877effect_count/type/subtype/value，共3×54，效果3/1/2；原ordered字段恰同FIELDS。不得接受任意item或SQL参数、不得读取角色/银行/认证表、不写DB。现classify_rows严格整数/唯一身份检查复用。调用既有run_fixed_query一次、无重试；子任务全部mock，root另登记console操作权再执行。

后续后端/正常UI子任务将以当前配置结果与统一新基线派发，公共接线/实际服务部署/缓存/普通Chrome集成/实服均由root负责。新worktree缺本地配置缓存不是回归；独立var目录保留失败。每个有限交付提交后停止待主审。

完整验收继续要求：正常取得入口/服务器85与BE→选择取消零POST→唯一877施用三证→必要刷新/完成后恢复/正常关闭→保护全资产及可追踪证据。来源/配置/离线/浏览器/实服/随机/保存分别报告；总项目未完成，活动宠HPMP和其它已有欠项不动。
