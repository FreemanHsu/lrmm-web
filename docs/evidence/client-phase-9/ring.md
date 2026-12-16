# 九 B · 057 传送戒指单件购买

地图 057 的「普通道具商人」是资源 90。只有当前目录给出 170「猎人-传送戒指」的 0 GP 报价且税率为 100 时，才允许逐货位购买一枚。没有目录、价格缺失、正价、同名物品 119 或其他商人均不开放。此次只验证购买路径，传送条件和费用需分别查证。

## 价格与生成依据

|仓内依据|核对结果|
|---|---|
|[NPC 表](../../../research/s0/c/npc.csv) 的 `s_npc@4280`、[原菜单](../../research/basic-shop.md)|资源 90，type 2，057 的 (100,104)。下单绑定当前可见的 kind 5 实例。|
|[出售表](../../../research/s0/c/npc_sale.csv) 的 `s_npc_sale@13680`|资源 90 有 44 条静态记录，170 仅有这一条，sale_type 2、buy_ratio 50。静态顺序不用于下单。|
|[物品表](../../../research/s0/c/item.csv) 的 `s_item@22352` 和 [T1797 完整字段](../t1797-entry-monster153/audit.json) 的 `item170.named_fields`|前者标记记录块，后者核对从 22363 开始的 50 个字段。170 的 price、type、maxCnt、duration、duration_type、make_synergy_type、make_synergy_level 均为 0。equip_type 25，装备位 11/12。|
|[普通商店报价](../../research/basic-shop.md) 与 [T804 零价分支](../../research/t804-random-enchant.md)|基础价为 price × buy_ratio ÷ 100 后截断，0 × 50 ÷ 100 得 0，税率 100 下总价仍为 0 GP。依据不含脚本提示文字。|
|[T798 普通生成链](../../research/t798-enchant-shop-generation.md)|目录 kind 2 进入普通购买。物品 type 0 与目录 kind 分属不同字段。maxCnt 0 的数量上限为 1，使用首空槽，选项、选项等级、时限、协同和协同等级应均为 0。|

## 购买与复核

商人 90 独享 `ordinary-170-v1`。网页确认前绑定目录版本、商人、货位、价格、税率和数量，网关在发送前复核当前角色、位置、金币、背包、目录和商人身份。相同物品出现在不同货位时各自保留报价。只有显式确认才发送单行 9D，买入后不自动使用或装备，也不因此开放卖出或通用零价购买。

同一连接和入场代次内，写入之后要同时看到 85 在原首空槽新增 170 × 1、其余物品保持预期，以及 BE 返回购买前的相同金币余额。收据中的 `catalog_slot` 表示目录货位，`slot` 表示背包位置。只有同值 BE、只有物品、完整快照或迟到的旧数据均不足以确认。冲突、超时或断线按已有流程冻结并等待权威同步，不自动重发。

## 离线验证

```sh
PYTHONPATH=tests/unit python3 -B -m unittest test_shop_travel_ring test_shop_purchase test_shop_session test_shop_catalog_session test_shop test_ordinary_purchase
node tests/js/test_shop_ui.js
node tests/js/test_shop_list.js
```

119 个 Python 用例、64 组网页行为和购物清单回归通过。新增用例涵盖静态表交叉核对、同号不同价、错误商人、满包、同一请求去重、写前变价、缺证、冲突与迟到回执。测试使用合成目录和内存传输，当前营业、实际成交与重登后持有情况仍需单独验证。
