# T1307 · 原880精炼准确石有限审查

结论：原1707的880确属现有固定C3 kind0强化机制，可作为下一独立profile候选。它是**精炼的准确石，固定option32/level1**；这个结果来自880完整原配置、唯一effect和已核代码的实际移位，不是按相邻编号、名称或“下一个bit”猜测。当前产品尚无880能力与普通购买provider。**当前服880配置、新fresh目录及实际施用均未核；不能据此声称现在可购或已验收。** 本轮不实现。

## 精确原件与字段

原镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，仅用现有RawExt以rb读取白名单静态路径 `/var/lib/mysql/S_Data/`。没有SQL连接、账号表、凭据或服务读取。整镜像不作重新扫描/哈希，实际取出的每张静态表先核既有完整SHA再允许offset解析。

- `s_item.MYD` SHA `73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`：880唯一合法50字段记录（name外49数值），offset **112411**。非零九项为 `idx880, price10000000, type4, maxCnt999, equip_type1, ech_type0=3, ech_typenum0=1, ech_x0=5, restrict_type326`，其余40数值全0；全字段/原hex见evidence.json。和879只idx/name/ech_x0三字段不同，所有其它字段逐值核同。
- `s_ItemEffectiveData.MYD` SHA `8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a`：唯一880 effect offset **36416**，值 `3/1/5`。原hex `0338383008ceefc6b7c3fbd7d601330131013504d4ddcede`。
- 客户端 `data/script/item.sct` SHA `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`：880唯一项为“精炼的准确石”，文案“100%的成功率来准确+1的技能提升……”。名称及描述仅辅助；不据此推断穿戴后的实际命中收益、服务端当前值或长期保存。
- `s_npc_sale.MYD` SHA `21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc`：NPC57/kind2/item880/ratio50在offset **7860**，原10B `ff390002700300003200`；NPC77同项在 **11140**，`ff4d0002700300003200`。首批只建议复用现已支持NPC57，不新增NPC77或远程服务。

所有原文件路径、schema表SHA、原完整字段/字节、协议窗口、客户端整行与历史目录在evidence.json；manifest另列解析器及产物SHA。

## 复用的代码分支与原包

复用T1284证据SHA `4243f4a9819953456800c4ed93ab1cae484c60d5a1586c9f5fa81d7c14ebb5ae`、T1182协议证据SHA `5226fe7116f7591c35ccde44c08181cf7d21996373ac56d73446004afc9878b1` 和普通生成证据SHA `18e043e13e41bcae84e4663c77576565c958ae26752ad95690a94232f75f72b6`。按原binary虚拟地址读字节复核既有17协议+6生成窗口SHA；未运行新的反汇编或扩扫其它分支。

客户端MixMaster.exe SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；ZoneServer SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。精确相关窗口：

- `0048400f..004840ed`材料type4/equip_type1正常使用入口；`00487533..004876ae`目标选择，发送四字节 `C3 00 target_slot material_slot`。
- `08088aec`分派 → `HZC_Request_Enchant@080dd300` → `UseItemToItemPocket@080bc6c0` → `EnchantItem@080a8680`。目标type1/装备部位≤10的原前件不变；已核原201/5910可继续作为产品更窄普通目标count1/五aux0，而非扩大所有装备。
- `080a8a18..080a8a45`调用GetEchData(3,1)，880读取到5；`080a8a4e..080a8a52`要求目标旧option_level0；`080a8a58..080a8a6a`调用IsRestrict(6)。326&64非零，因此不会跳到`080a8b88`随机分支。
- `080a8a7a`将结果设1，`080a8a9f`写level1；`080a8aa3..080a8aa9`读取5并执行`1 << 5`，写低8位option=32（范围内，无u8溢出）。32为目标option mask，不是C4结果码。
- `080a885b..080a8900`仍为材料扣1/末件清槽的85 → `C4 01 00 target` → 目标完整85（32/1）。消费函数`RemoveMyPocketItem@080a7240`不变。正常施用不扣GP，原目标已附加的拒绝C4 00 00及静默/非原子路径仍保留。随机结果2/3/4、错mask、缺包/错序/旧代不可确认，恢复68不能补ACK或支持重发。
- 6个既有普通生成窗口仍核同：MakeNew `08064dd0..08064eb5`、BuyItem容量 `080c8510..080c8649`、扣款/堆叠 `080c86e4..080c871e`、普通目录与余额 `080c9afe..080c9bef`、口袋分配 `080a3ff0..080a41c1`、无serial网络记录 `0809f6a0..0809f799`。880 type4/max999、duration/synergy/roll字段0，符合已有普通生成子集。

两个关键既有反汇编文本摘录保存在server-windows.txt，原全文SHA先核同；所有17/6窗口均保留精确start/end及bytes SHA/hex，便于有限复核。

## 历史普通目录与当前缺口

T800实际原报告 `docs/evidence/t800-enchant-actual02/report.json` SHA `e1a6666f4a37ad62437c9c9c3106a5c9da3c637cab559627168d854183e62845`：步骤4 initial_quote_875（revision3）和11 purchase_catalog_875（revision7）两份NPC57真实目录均有880，kind2、slot27、base_price5000000、tax100。步骤12–15只是第二目录在后续快照中保持，报告保留六处原投影，**只计两次独立目录**。它们是旧875流程中的目录，不是880购买证明；实体11、槽27、revision与价格都不能代替新fresh请求。

现真实 `enchant_capability(880)` 抛ValueError，`ordinary_purchase_profile(880)`为None，合法cap列表止于875/311/319/876/877/878/879。最小可实施范围仍为既有family：建议后续合同冻结 `refined-accuracy-stone-880-v1`，material880/targets201,5910/quantity1/option32/level1/randomfalse，加ordinary-880-v1；session/API/owner锁、普通201非堆叠购买、三证模型与正常UI可以复用。名称只是本次接口建议，未创建或承诺公共API。

## 最小下一依赖与可玩验收

1. root另行有限核当前 **201/880/5910完整49字段 + item_count/effect_count/type/subtype/value**，固定3×54/LIMIT4，末五应为1,1,3,1,5；任何差异停止，不能借879配置报告。普通880 provider的22生成字段从本880原49字段投影，并绑定实际新报告和offset112411。本轮未写SQL或运行查询。
2. root的新fresh必须在879已完成并审核的资产之后，保护四张既有附加201（2/1、4/1、8/1、16/1）及全部其它资产/八宠/九timer。是否已有普通201/880、余额和空间由fresh确定；不假设新槽/serial。
3. 若需要正常取得，只复用NPC33普通201×1≤2500和NPC57普通880×1≤5000000，每笔当前目录/税/动态槽/完整85+BE；建议沿原有限两phase总GP≤5002500。历史目录支持普通来源，但不是当前可售授权。无须新地图/账号/GM/宠物召回或新随机研究。
4. 正常材料/目标选择→取消零POST→唯一C3→真实材料85/C4/目标85固定32/1；完整非目标资产、刷新零重放、完成后一次必要恢复、正常退出仍由后续有限合同/root执行。施用实际失败、未决、保存与穿戴收益分别留证，不用测试或原描述代替玩法。

read_source.py首轮成功；check_evidence.py的12项有限原证检查首轮通过，无失败运行可保留，不制造失败记录。全部产物仅var/t1307；未修改产品、文档、原源、缓存，未访问网络/SQL/凭据/浏览器/服务/实服。本任务交付后停止。
