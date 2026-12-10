# T1182：推荐只扩普通877精炼回避石（当前购买结论已更正）

2026-12-10追加更正：原报告误把T798历史边界当作当前购买限制。T801及当前model/session/UI已支持保留旧附加201并正常新购普通201；详见CORRECTION.md。原错误报告和原SHA清单完整保留，原49字段/catalog证据未改。

原证足够支持一个新的有限玩家流程：正常 NPC57 取得一件普通877，再对普通201或5910进行一次固定附加，服务器目标为 option=4、option_level=1。878也有完整同类证据（option=8、level=1），留作第二候选，不同时扩展。两项当前都未进入购买provider／强化能力，不是已支持875/311/319/876的重复包装。本轮仅原证与现代码差距研究，未实现、未查询当前部署、未执行任何游戏动作。

## 完整数据与实际商店来源

`source-evidence.json.item_rows` 保存每项原s_item的name+完整49数值字段、表内偏移、原hex和客户端SCT原行；`effects`保存唯一完整六字段effect原行。

|候选|原名称|唯一effect(type/subtype/value)|restrict|固定目标option/level|原普通商店|
|---|---|---|---|---|---|
|877|精炼的回避石|3/1/2，MYD@36332|326，bit6=1|4/1|NPC57与77，kind2，buy_ratio50|
|878|精炼的力量石|3/1/3，MYD@36360|326，bit6=1|8/1|同上|

两项非零数值字段恰为idx、price10000000、type4、maxCnt999、equip_type1、ech_type0=3、ech_typenum0=1、ech_x0=2或3、restrict_type326，剩余40数值字段全0。逐字段与876比较只idx/name/ech_x0不同。不能由中文描述宣称实际穿戴回避率或力量收益已验。

s_npc_sale.MYD原877位于7830(NPC57)/11110(NPC77)，878位于7840/11120，完整10B行附原hex。原表SHA21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc。

独立实际旁证为主库 `docs/evidence/t800-enchant-actual02/report.json`（source_commit2bec4ca3b0a22af9ead2bcec4c97f5819f12e63e）。steps[4] initial_quote_875与steps[11] purchase_catalog_875两次真实catalog均resource57、tax_ratio100：slot24=877、slot25=878，kind2、base_price5000000。动态npc键为11，不能把该键当resource11。两份完整目录及其上下文已保存`generation-and-catalog.json`。这是当时目录投影，**不是877/878已成交证据，也不冒称归档含9C原payload**；不能把旧槽/价格作为下一次报价。当前NPC57已在057正常商店政策内，毋须新增NPC或远程买卖规则。

## 具体原控制流

17个T790已审窗口全部重新从原client/server提取并核bytes SHA，见source-evidence的reused_t790_windows；未全面重扫反汇编。

- 客户端0048400f..004840ed：type4/equip_type1材料入口；00487533..004876ae选择目标并发送`c3 00 target_slot material_slot`，不传任意属性/概率。
- 服务器08088aec..08088b03→HZC_Request_Enchant@080dd300→UseItemToItemPocket@080bc6c0→EnchantItem@080a8680。
- 080a86bd..080a8706：目标type1，每个非零equip_part≤10。已重取201/5910完整49值，二者满足；继续收紧普通count1、option/level/duration/synergy/level全0。既有附加2/1的201不能作为这次新目标。
- 080a8734..080a873e：material equip_type1进入080a8a18；GetEchData(3,1)返回实际value2或3。080a8a4e要求目标level0。
- IsRestrict@08064330..08064347取bit6；326含64，080a8a6a不进入080a8b88随机分支。080a8a9f写level1，080a8aa3..080a8aa9计算`1<<value`，即4或8。不是随机结果码4/8，不改现C4解析范围。
- 080a8850..080a8910：材料85→C4成功`01 00 target`→目标85。RemoveMyPocketItem@080a7240..080a7331仅扣1；count1清槽，多件减1。动作不扣GP。C4不携物品ID/事务ID，必须原完整三证。
- 原前置/地图/状态可能拒绝或静默。失败、缺证、乱序、部分变化、full68、恢复按现模型保守终态处理，不补ACK、不重发。固定材料的随机结果2/3/4不可确认为成功。

普通取得直接复用T798：六个原BuyItem/MakeNew/PushItem/85序列窗口重新核原bytes。080c9afe..080c9bef普通9D零option参数；080c8510..080c8649构造普通源；08064dd0..08064eb5按duration_type/make_synergy生成。候选这些配置全部0、maxCnt999，生成普通八字段/stack serial0沿旧机制；不能把其他材料一并加入。完整代码窗口与SHA保存在generation-and-catalog.json。购买实际必须新9C唯一条目+85/BE双证，不凭原price生成成功。

## 最小后续合同与当前阻碍

建议仅追加`{profile_id:'refined-evasion-stone-877-v1',material_item:877,target_items:[201,5910],quantity:1,option:4,option_level:1,random:false}`。名称为建议，未启用。

1. 精确扩现`gateway/enchant_profiles.py`和`web/equipment-enchant-ui.js`的可信profile/白名单及固定数量能力列表；纯模型已依profile生成预期，不新建intent、API、owner、锁、随机算法。`/api/inventory/enchant`原完整两个源八字段/写前guard保持。
2. **取得也是缺口**：`ordinary_purchase_profile(877)`及878当前None。只扩现`enchant_purchase_profiles.py`的普通877配置profile，复用既有NPC57目录/购买UI与85/BE/共享锁；不能仅添加强化能力却没有正常取得。原875生成规则只在候选完整配置已核同后复用。
3. root最小当前配置前件：201/877/5910每项唯一完整49数值；877唯一effect及3/1/2；用于普通购买的22生成字段由同一49行投影精确核对。NPC57现resource、map057、menu_type2/普通买卖与sale877 kind2/buy_ratio50须受控确认（或将新fresh权威目录作为营业/价格依据；不得拿历史配置声明当前相同）。若复核原source/运行部署变动需root另核，子任务未连接任何配置服务。
4. fresh资格：角色有合法普通201或5910、一件普通877、对应完整资产与足够当前报价余额。历史500万仅建议首批每件价格上限；当前报价高于上限停止。首次推荐NPC57买877×1；若需201另按NPC33正常取得×1、≤2500，必要导航按已有OwnedSession；不重跑T800登录/仓库/875购买动作。
5. **当前已支持保留旧附加201并新购普通201**：T801已集成非堆叠购买，当前OrdinaryPurchase只在max_count>1的堆叠同ID记录上要求附加字段全0。201 max_count1、旧count1不能合并，新购写首空槽；旧完整稳定字段受_matches保护，旧同IDduration仅可保持或下降。旧附加2/1的201仍不能直接作为877强化目标，但正常NPC33新买普通201并非新产品缺口，无需改规则、出售或销毁旧目标。fresh仍须核当前目录、余额、首空和完整资产，并取得85/BE双证。5910没有因此获得商店售卖授权。
6. 完整玩家验收：正常目录选择与购买预览取消零POST→唯一购买85/BE；正常附魔预览取消→唯一C3、材料85/C4/目标85附加4/1；非目标全资产/GP与计时器守卫、完成后恢复/正常退出、零重放。恢复只证当前资产不补ACK；实际收益/穿戴效果/长期保存另列欠项。离线必须覆盖材料count1及多件、错option1/2/8、result2/3/4不可成功、缺证/partial/恢复不补ACK，以及旧四profile不变。

## 有限验证与边界

read_source.py实际重新只读取877/878、必要876对照与两目标；四原源、四业务表和SCT均与既有固定SHA核同。check_evidence.py的20个有限断言首轮通过（完整49/唯一effect/固定分支/原sale/真实catalog/当前不支持/目标gate/六生成原bytes）。成功日志checks.log。未运行产品默认测试或任何真实接口。

读取时两个非存在的候选文件路径`gateway/shop_item_profiles.py`、`docs/tasks/T798-enchant-acquisition-profile.md`搜索报missing，随后分别定位实际shop_purchase_profile与T798-enchant-shop-generation；属于只读路径定位，不是原证/产品失败。无核验失败需要掩盖。sha256.json列本次读取关键文件及产物；原大磁盘镜像仅按明确静态表提取/hash，未宣称全镜像SHA。主库、旧树、缓存、配置与凭据均未写入，输出仅本目录。交付后停止。
