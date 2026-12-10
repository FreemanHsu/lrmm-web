# T1366 · 807不同色染发的普通取得来源

**可以保留807为下一玩家操作：普通来源已有历史实证，当前待补的是购买provider与购买完整配置准入，并非找不到商店。** T1354“本次有限材料未找到807正常取得闭合证据”需要按下面直接引用材料修正；原报告保持不改。本轮没有新购买、消费、配置查询或当前现场结论。

## 已有来源，不能再按相邻ID猜测

- `docs/evidence/t089-bumai-shop-context.json`实际只读配置：NPC66/type2、出生地图111/(175,120)；sale行中`[2,66,2,807,50,0,0]`出现两次。角色/服务当前位置未由此证明。
- `docs/evidence/t090-shop-catalog-live.json`是实际、非synthetic、只读目录，三次正常收到目录事件在`events[27]`、`[30]`、`[51]`。每次resource66/mode0、tax_ratio100、21行；807分别为独立slot1和14，kind2/base_price100。重复商品是两个目录槽，不能去重后重新编号。
- 直接后续 `docs/evidence/t099-shop-purchase-live.json#/catalog`再次同样显示807两行，实际角色map111。T099真正购买的是806，**不能称807已经购入或消费**。本次材料保留的是9C权威decoded目录/SSE及真实状态，未包含可直接重新逐字解码的9C原hex，不能虚称已重新解析原9C字节。
- `docs/research/shop66-purchase-candidate.md`（T091）已把807/808列同价、同普通购买分支备选；T783归档原807行`item_offset=102690`给出完整原字段，唯一定色效果在`effect_offset=32829`为5/200/23017。原普通非堆叠生成和当前染色并非未知随机机制，不需重扫反汇编。

以上说明普通来源明确，不证明当前商人仍售、当前价格/税率/目录slot仍同历史；不建议再研究其它商店或路线来重复证明它。

## 当前实现缺口与最小配置条件

现`gateway/dye_profiles.py`已经接受807完整普通count1记录（option/option_level/duration/synergy/synergy_level全0）；`DyeItemUse`/`DyeItemSession`、`/api/inventory/use-dye`及正常UI均可直接复用。固定请求`84 source_slot 03`，结果需实际`FC 00 E9 59`（23017）和源85清槽双证；新66/68只能核恢复，不能补旧ACK。T784实际只验806同色；T789的807截图/结果是synthetic，不能当新色实样。

**购买门尚未含807。** 当前shop_purchase_profile直接准入806/3704，后续三个封闭provider加入的药品/精炼材料也没有807；shop_purchase_session通过ordinary_purchase_profile判定资格。只需独立追加807普通购买profile及有限模型/页面验证，不改通用购买session/API或开放所有染料。

原807普通购买22字段已经可从T783完整item_row提取：idx807/type2/price200；其余maxCnt、require_level/type/value、equip_type、equip_part0..2、block_part0..1、duration/duration_type、restrict_type、make_synergy_type/level、roll_spell_idx/level、rarity、barter_price全部0。全22名和值、原item/effect字节SHA已留evidence.json，无原目录读取。

T784历史当前配置`dye-config-01`确实核了807唯一效果5/200/23017及17列，但其中只有11个购买item字段；缺少price、equip_part0..2、block_part0..1、duration、roll_spell_idx/level、rarity、barter_price。T092完整18字段只针对806，不能借其值批准807。

因此root最少后续条件是：

1. 对固定807独立核当前上述完整22 item字段、item行恰1、effect行恰1且5/200/23017；复用既有受审固定只读配置方式，不给任意ID/SQL参数。可以一次固定查询同时覆盖购买和消费，**本轮不执行**。不必因历史sale已明再扫NPC表或其它商品。
2. 在普通导航可达的真实map111、当前NPC66实体附近，正常只读打开目录；保存完整实际9C/mode0/resource/tax/全部行，确认807当前存在、可报价且普通生成配置已批准。目录slot和新背包首空均现场选定，历史slot1/14/价格100不写成执行值。若不存在或配置不符，停止807，不探未知NPC/换物/GM。
3. fresh选择的角色存活、无其它未决、当前色**不同于23017**且装备组合有精确头像资源、至少一个背包空槽、余额满足当次受限quote；若已经23017，此次不为了制造新表现先染其它色。T787已导出type0 `(weapon9315,armor9001)`及`(0,0)`的23017组合；实际角色若不匹配，不能拿旧色或demo图替代，也不能仅为资格自动穿脱装备。当前角色到111的普通导航及预算需root另定，本轮不展开地图研究。

## 最小可玩验收范围

批准807购买profile后，复用正常购买UI预览/取消→一次9D数量1→真实85普通807全八字段与BE精确扣价，保留所有旧资产；再用刚实际取得的源slot/完整expected和fresh expected_color，正常染色预览取消零POST→唯一84→FC23017/85清槽双证→正常页面精确发色变化→有限完成态恢复/正常退出。购买不明就不消费，消费缺证不重发、不补买。最终只允许这一件购入后消耗和相应GP，不能借同机制扩大808、重复806或多人/Windows声明；正常保存如需另核由root沿既有固定字段方式安排。

备用一句：**7首次普通学习仍是同一已实现NPC学习机制、现provider已许可group0/4000GP/0SP，T1354/T840界限仍将其首次学习实样列欠；807当前前件受阻时可另立单7，但必须fresh确认未学，不能把既有自用7或刚完成3当成学习7已验。**

## 本次交付边界

`check.py`仅仓库已脱敏JSON/代码AST核对：9项首轮通过，三次T090与T099两807目录行、T089来源、T784唯一效果、T783原22字段和来源SHA均保持。没有新失败，不制造失败记录；没有import生产provider、研究脚本或任何实服入口。只写var/t1366，未改T1354/产品/公共docs。未扫研究目录、未读任何记住登录/配置凭据文件、未新反汇编、未SQL/网络/浏览器/登录。来源与精确摘录在evidence.json，最终产物SHA在SHA256.json。完成停止。
