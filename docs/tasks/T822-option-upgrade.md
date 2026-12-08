# T822 · 319「泪之星」升级已附加的普通201/5910

2026-12-09；root分派基线9a13c02。**有限原静态机制已足够实施，停止扩展研究。未改生产、共享工具或公共记录；无提交/worktree；无SQL、网络/API、游戏、Chrome、凭据、进程、配置或缓存操作。**

范围严格为背包319对普通单件201/5910、当前`option=1, option_level=1`。不能套用311的随机条件。201有成功、失败保留、销毁、降级四种消费结果；**level1确实可降级，且降至0时同时清除option，后像为0/0。** 5910在所核原配置中rank0缺行、相关值初始化为0，所以不能成功，只消耗319并返回失败保留；这一静态结论不是实际样本。建议首批玩家可用升级入口聚焦201，若保留5910入口，应明确其所核配置不能升级，不能承诺随机成功。

## 独占产物与复跑

- `var/t822-review/research_option_upgrade.py`：只读固定八张业务表、原exe/汇编和两SCT；输出JSON，不发请求。新等级表已固定完整hash，所有原窗口同时归档机器字节、地址、hash及汇编。
- `var/t822-review/evidence.json`：完整三条50字段物品行、rank3、rank0缺失、**下一等级2**行、319唯一sale、NPC77、原文及13个有界窗口。
- `var/t822-review/recheck.json`：同脚本第二次输出，逐字核同。

```sh
python3 -B var/t822-review/research_option_upgrade.py > var/t822-review/recheck.json
cmp var/t822-review/evidence.json var/t822-review/recheck.json
```

此脚本位于不入版本的var，root归档时须同时保存脚本与JSON；不能只保存本任务文字。复用T790/T804已确认85记录映射、RemoveMyPocketItem和普通购买生成，不重跑旧资产/掉落研究。

## 原入口与配置核对清单

原客户端`0048400f..004840ed`将type4/subtype2纳入背包目标选择；`00487533..004876ae`验证目标并发`C3 00 T M`，T在前、M在后。材料319的SCT为target flag1/type4/subtype2，类别“强化道具@@属性强化”。两槽均背包0..79、不得相同；已穿装备先正常脱下。复用正常背包选择材料→目标→预览→确认/取消，Windows精确手势仍未亲测。

`UseItemToItemPocket`门槛与T790一致：槽位≤79、双方IsValid(false)、材料type4；部分角色/交易状态静默返回，地图限制位8可发系统消息5，不得把所有无响应伪造为result0。分派表`0812dee4`原字节`17c80b08`将**subtype2**送往`080bc817`，最终调用`080a8680 EnchantItem`。该函数要求目标type1，三个非零equip_part≤10；201/5910满足。无直接角色等级校验，不把装备穿戴等级当强化门槛。

|配置|原精确偏移|首批需核字段|
|---|---:|---|
|319物品|s_item.MYD@41315|price0,type4,maxCnt999,equip_type2；除idx319外其余数值全0（包括restrict0、全部ech配置、duration/type、kind/rank、make_synergy）|
|201物品|s_item.MYD@26262|type1,equip_part0=1,kind2,**rank3**,duration/type0,restrict0；完整行可复用T792/T804既有核对|
|5910物品|s_item.MYD@337383|type1,equip_part0=6,kind0,**rank0**,duration/type0,restrict2；完整行可复用T792/T804既有核对|
|rank3|s_ItemRankInfo.MYD@22|rank3,ect_broken_rate60,**ect_up_rate130,ect_up_down_rate34,ect_up_broken_rate40**,g_rank_rate21707,g_opt_rate40；原hex `ff033c822228cb54000028`|
|rank0|同表|确实无行；原表仅rank1..10。不能造rank0默认成功行|
|下一等级2|s_OptLvInfo.MYD@7|**opt_lv2,enchant_rate25**,gamble_rate10000；原hex `ff021910270000`。本流程不使用gamble_rate|
|319普通sale|s_npc_sale.MYD@11070|npc77,kind2,item319,buy_ratio50；原hex `ff4d00023f0100003200`|
|NPC77|s_npc.MYD@3645|type2,map57,x155,y50,sell_type2,sell_ratio50；可复用T804/T811已有NPC证据|

材料完整8字段要求item319,count1..999，option/option_level/duration/synergy/synergy_level全0。目标完整8字段要求item201或5910,count1,option1,option_level1,duration/synergy/synergy_level全0。所有未列附加字段、时效、其他level或option组合排除。消费量固定1，count1清槽，否则仅count减1；无金币收费。

重要：等级表loader`08085e53..08085f3c`以opt_lv为下标，8字节结构基址`08d190c0`，存在位+0、enchant_rate+2。调用端`080a8967`访问`8*current_level+08d190c8`，随机端`080a8be0`访问`8*current_level+08d190ca`，都相当于**current_level+1**行；level1必须核opt_lv2，不能误取opt_lv1的100。

静态普通取得已找到NPC77唯一sale，无需为了闭环继续扫描全掉落表。本任务没有调查或宣称任何怪物掉落来源。price0/sale50沿T804零价原算式为0，但**只有本次可信9C出现319才允许购买**；旧311的真实9C/购买结果不能证明319当前在售。319精确普通生成配置与311同为type4/max999且duration/make_synergy全0，可复用已核普通MakeNew路径；需单独批准319的generation/零价配置，不能全放开未知零价商品。购买成功仍实际新增85+同余额BE两证，单BE不是成交。

## 随机条件与精确后像

材料restrict bit6为0，因此`080a8ad5`进入随机路径；不沿875固定成功捷径。`080a8950..080a8975`要求current_level非0、≤9且下一等级行存在；level0或下一行缺失发`C4 00 00`且不消费。level>9另发`C4 05 00`且不消费，**此首批level1不应出现result5，不为扩大解码而接受它。**

原`GetRandom`实现复用T804：rand乘参数及float32 2^-31后截断；以下严格保留比较边界，不自行抽随机或将阈值包装成精确成功率。

1. `080a8bc0..080a8bed`调用`R=GetRandom(10000)`，读取目标rank的ect_up_rate与**下一等级**enchant_rate相乘；`R < product`成功。
2. 成功`080a8adb..080a8b19`只把目标option_level加1，option保持；当前1/1成为1/2。材料-1，result1。
3. 若失败且rank不存在，`080a8bf3..080a8bfa`直接result2、目标保持。
4. 若失败且rank存在，再`Q=GetRandom(101)`。`Q > ect_up_down_rate+ect_up_broken_rate`保留；否则`Q <= ect_up_broken_rate`销毁；其余降级。
5. 降级`080a8c63..080a8cad`将option_level减1；减后为0时`080a8c94`把option也清0。result4，无目标槽。

|目标/条件|C4|完整目标后像变化|
|---|---|---|
|201：R<130×25=3250|`C4 01 00 T`|option1/level2，其余全部保持|
|201：R≥3250且Q>74|`C4 02 00`|完整前像保持1/1|
|201：R≥3250且Q≤40|`C4 03 00`|目标槽为空|
|201：R≥3250且40<Q≤74|`C4 04 00`|**option0/level0**，其余全部保持|
|5910：所有本范围结果|`C4 02 00`|完整前像保持1/1|

5910不是“缺rank因此必成”：`080e9ade..080e9b26`把rank0的存在位及up_rate等清0；rank表没有0行覆写它。于是成功阈值`0×25=0`，正常非负R不会小于0，随后缺行直接result2；不调用第二次随机。不能在5910 profile接受1/3/4，若出现须判配置/证据冲突并恢复，不能改表迁就结果。

## 85顺序、确认与显示

复用T806唯一pending、纯意图、共享经济锁/写前重核/owner代次/RX屏障及不可自动重发规则。请求仍只有`C3 00 T M`，没有数量、概率、金币、服务器结果参数。record12仍是原完整8字段结构。

- result1/2/4：**材料85 → C4 → 目标85**。降级目标85为1件原物品、option0/level0，不是空槽。
- result3：**目标清空85 → 材料85 → C4 → 目标清空85再次**。两个一致清空幂等，不能把先到目标85当无关变化。
- result0：不消费、直接回执退出；若观察到资产变化则conflict。

消费类结果都须本次实际材料85+本次匹配C4+本次实际目标85三证，才confirmed。result2也必须目标原样85，不能用冻结前像替代；result4也不能只凭降级快照猜C4。confirmed表示结果已核实，不代表升级成功。result2/3/4均无目标槽，只能归属当前会话唯一pending kind0。

在C4到达前，201 profile容纳四个有证候选后像（1/2、1/1、空、0/0），随后按result锁定；任一矛盾结果、未知结果、跨代、缺证、超时沿现有conflict/unconfirmed及恢复，不重发。新全量68不能补旧请求确认。5910仅容纳1/1，875/311旧profile不应因此接受result4。升级成功后的level2不再满足此首批入口；0/0亦不再满足319入口，避免无证连升。其后按已有875/311独立规则可否重新附加由原已有能力判断，本任务不扩大该流程。

客户端result4跳表`00403f80→00403ea3`，消息166原文“因为精炼失败，附加属性消失了”，与**此level1清0/0**后像相符；消息162..165复用已有拒绝/成功/失败/销毁。网页应明确“材料消耗1，附加属性已清除，装备保留”，不能显示未消费或装备销毁。原反馈只展示消息，目标权威状态仍来自85；未取得Windows视觉实测。

## 原hash与下一步边界

服务端`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；客户端`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。汇编、物品/rank/sale/npc与SCT完整hash都在JSON，复用既有固定值。新增：

- s_OptLvInfo.frm：`91c6ad8c76f2e303014689db3df9c08ea7a9c2c606dc6b3e0f087bdc0795369e`
- s_OptLvInfo.MYD：`bd658ec119d7145fbe7690fe44ee2125a1108494e0c6081b0811b0ce6c5c8b0f`

root实施前只需核当前319完整配置、rank3三个升级率、rank0缺失、opt_lv2行以及319 sale；201/5910/NPC77既有可靠配置证据可复用。真实正常取得、预览/取消/确认、随机实际分支、拒绝、完成态恢复/重登/所选保存仍未验。本任务没有把静态分支写成实际成功，不建议为补齐随机分支无限耗材；未出现分支留验收欠项。其他level/option、其他319目标、其它材料、制造及掉落覆盖全部排除。
