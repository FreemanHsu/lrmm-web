# T790 · E12 首批：875 对背包 5910 增加附加属性

结论：可以直接实施一个不依赖 NPC 制造配方的原版装备强化流程：玩家在背包使用 **875「精炼的命中石」**，选择背包内尚无附加属性的 **5910「奇卡项链」**，预览并确认单次操作。原服务器将目标 `option=1, option_level=1`，消费一件 875，不收金币。875 的原限制位跳过随机分支；这不是网关人为保底。首批只支持这两个精确配置、普通无时效完整记录，不据名称泛化 311/319/其他石头或制造。

状态：**静态机制已确认，可实施；未实现、未实服验收。** 本任务没有登录、SQL、进程、配置、缓存、Chrome 或真实资产操作。研究启动基线为 30eef2f，root 后续集成不属于本报告的新实测。没有修改共享生产代码或公共记录。

## 可重跑材料

```sh
python3 -B tools/research_equipment_upgrade.py > var/t790-research/evidence.json
```

脚本只读四个白名单静态表、原客户端和归档服务器，校验整文件/整表 SHA-256 后输出有限反汇编窗口、窗口原字节哈希、精确表行和原分派表项。不是在线 SQL，也不修改 raw image。输入：

- 客户端 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`：`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。
- 服务端 `var/research-sources/ZoneServer`：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；同目录 `.asm` 也校验已有基线。
- 原 `item.sct`：`57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`。
- `root-read.raw` 中 `s_item.frm/MYD` 和 `s_ItemEffectiveData.frm/MYD`：复用 `research_hp_item.TABLE_HASHES`，输出含四表的完整哈希。只认本次精确偏移行，不把一字节字段扫描误称通用 MyISAM 解析器。

## 原玩家入口及分派

1. 原客户端 `0048400f..004840ed`：背包使用路径对目标型物品保存材料 item/slot 到 `19ec164/19ec168`，设 `19ec160=1`；材料子类型 1/2/4/6/7/8/9 进入 `19ec161=3` 的背包目标选择。875 的 SCT `target flag=1/type=4/subtype=1`，原文字为“强化道具@@增加属性”，说明命中率+1、已有强化时不可强化。首批网页沿正常背包选择源→选择目标→确认/取消提供入口即可。Windows 点击/拖动的精确手势与焦点仍待视觉验收，不能把反汇编当亲测截图。
2. `00487533..004876a9` 验目标格有效、未锁及材料选择状态，然后构建 `C3 00 target_slot material_slot`，调用 `004141e0` 发送并清掉原选择状态。目标槽在先，材料槽在后；两者都是 **背包** 0..79，不能传装备槽。已穿装备先沿现有独立脱下流程处理。
3. 服务端 `Handle_Client_Packet` 表 `0812cdd8 + (C3-3F)*4 = 08088aec`，调用 `080dd300 HZC_Request_Enchant`，首模式 0 分派 `080bc6c0 UseItemToItemPocket(target,material)`。材料 `type=4/equip_type=1` 经 `0812dedc[1] → 080bc817` 调 `080a8680 EnchantItem`。这是原实际分派，不按“强化”名称猜测。
4. 原结果 `C4` 客户端压缩分派索引100→`00414d7f`→`00403d70`，先读 result，再读 target-kind；kind0 是物品。result1 再读取目标槽。结果显示文本，不自行替代服务器背包记录。

## 输入与配置门槛

|对象|原静态证据|首批支持条件|
|---|---|---|
|875 精炼的命中石|`s_item.MYD@111731`；type4、equip_type1、maxCnt999、duration/type0、restrict_type326；`s_ItemEffectiveData.MYD@36276 = [875,物品名字,3,1,0,暂无]`|完整源记录；count1..999；duration/option/option_level/synergy/synergy_level均0；消费1|
|5910 奇卡项链|`s_item.MYD@337383`；type1、equip_type23、equip_part=[6,0,0]、duration/type0、restrict2；现有 equipment_profiles 已有该物品|背包完整单件记录，option=option_level=0，首批 synergy/synergy_level/duration均0；源目标槽不同|

服务端还要求槽位≤79、两记录 `IsValid(false)`、材料type4；角色状态字节不能大于2，交易/操作状态的私有字节阻止部分调用。地图私有限制位8会回系统消息5；若不符其它若干条件则静默返回。沿现有完整入图、存活、停止移动且位置权威、共享经济锁/写锁guard即可复用已证公共门槛；未知私有条件以真实服务器结果为准，不能为“复现”补造拒绝包。

`EnchantItem` 检查目标type1，三个非零 equip_part 均≤10。首批5910满足。材料type1效果取 `GetEchData(3,1,value)`，这里 value=0；目标 `option_level` 必须0，否则回 `C4 00 00` 且从该分支直接返回，不扣材料。

**必成依据**：`080a8a58..080a8a6a` 调材料 `IsRestrict(6)`，该函数 `08064330` 读取restrict字段后右移6并取bit0。`326 & 64 != 0`，因此直达 `080a8a70`，写目标 option_level=1、option=`1<<0`=1。该路径不调用随机数函数，不会走目标删除或降级。目标基础属性文案和强化后实际穿戴属性不在网关合成；正式穿戴后由已有服务器属性投影决定。

原 function 本身没有角色等级检查，不能把5910穿戴所需Lv5冒充强化门槛；仍须经已有装备穿戴流程验证穿戴。SCT价格10000000仅目录值，不是此操作收费或已确认可购价格。

## 最小协议与权威结果

以下均为解密正文，现有传输封装不变。

|方向|精确正文|意义|
|---|---|---|
|C→S|`C3 00 target:u8 material:u8`，4字节|单次物品→物品强化；无NPC/金币/概率/数量参数|
|S→C|`85 material 01 record12` 或 `85 material 00`|原 `RemoveMyPocketItem(material,1,false)`；堆数减1，原count1则清槽|
|S→C|`C4 01 00 target`，4字节|物品强化成功回执；含目标槽，无材料槽和事务ID|
|S→C|`85 target 01 record12`|目标完整权威记录，除option/option_level=1/1外所选普通前像不变|
|S→C|`C4 00 00`，3字节|原已附加/不符分支可出现的业务拒绝；非成功，不等于材料已消费|

本正常分支顺序在 `080a885b..080a8900` 为 **材料85 → C4 → 目标85**。任何一证单独都不能记经济完成。`record12` 复用原 `item:u16,count:u16,option:u8,option_level:u8,duration:u32,synergy:u8,synergy_level:u8` little-endian；`0809f6a0` 将 GAME_ITEM_DATA `+0x16/+0x17` 映射到 option/option_level，`0809f940`发送标准85。

最小纯意图必须冻结源/目标完整前像、槽、epoch与当前能力；源count-1（或清空）＋目标预期1/1＋本次当前写后匹配C4三证才confirmed。唯一pending严格路由C4；不接受kind1宠物/2交换回执。重复一致证据幂等，矛盾则conflict；缺证/静默/超时则unconfirmed，重建全量且绝不自动重发。新68不能给旧操作补confirmed。收到未知result或畸形C4不能猜成功；保留原包并恢复。

result0可在唯一pending、匹配写后floor和kind0下记录拒绝；若已有资产变化须判冲突而非宣称未消费。它没有目标槽，不可跨代或把通用C4送给多个消费意图。无可归属包时仍需超时恢复。

## 随机范围和命名纠正

311「弓师之情」也是type4/subtype1，effect(3,1,0)，但restrict0；`080a8b88`实际调用GetRandom(101)并以`>50`走成功，否则依目标kind配置决定不变或删除。319「泪之星」是subtype2，依目标option_level、kind和等级表决定成功/失败/删除/降级。它们确实属于装备强化，但本任务不调查概率表，也不开放发送。875必成是本版原配置的独立有证路径，不能拿它替代普通强化随机验收。

3746「强化云」表行@208227为type1、equip_part0=12、equip_type16、时效物品，并非本次type4强化材料；不能据它把E12标为支持。制造type50模板及NPC生产为另队列，未调查。

## 当前代码复用与下一具体实施

- `gateway/equipment_session.py` 的完整背包/角色快照、写前冻结重核、共享request_lock、经济互斥、唯一请求去重、超时重建及只读历史可复用；**强化不是equip/unequip**，不要复用旧“穿脱双资产+属性”收据判成功。建议独立小型纯强化意图与C4解析，正常背包单入口；复用已有85投影。
- `web/equipment-ui.js` 已显示option/option_level及服务器名称；用现有背包普通选择入口加入875材料→5910目标→消费1预览→确认/取消。返回目标option1/1后可沿现穿戴UI继续玩。保持确认前不改背包/属性，晚HTTP不覆盖SSE，关窗不释放已发送的锁，epoch/stream更换只读旧记录。
- 第一批先由root**一次有限部署核查**：实际875/5910精确配置、875效果(3,1,0)、restrict bit6；已有材料或原正常商店/掉落取得路径。原离线静态表不证明部署相同或已持有；未查明取得来源，不按目录生成材料。5910已有普通装备能力可复用；875不足只阻塞此项真实样本，模型/UI实施可以继续。
- 实施后做有意义的离线三证/乱序/重复/缺证/矛盾、拒绝和换代验证，正常UI确认与取消；不为纯文案或图标重复全经济验证。
- 实服最小闭环：自然取得材料→正常入口预览/取消零发送→一次唯一C3→三证/全部资产核对→完整重登恢复零重放→正常下线。所选保存字段复用 `check_equipment_save.py` 已有 `u_item socket_type/socket_num,item_idx,count,opt,opt_level,synergy,synergy_level`；目标与材料为pocket/socket_type0，普通duration0另核。当前未做SQL，不宣称已保存。

## 验收欠项

正常消费、真实拒绝、取消、材料85/C4/目标85间中断、重登/所选保存、Windows表现全部待实服或专项验收。普通311/319随机成功/失败/删除/降级、更多材料、协同、宠物强化、制造另排队；875没有随机抽样义务，但仍须保留完整E12随机范围欠项。未确认部署/资产时不得直接开放经济发送。

本次验证：可重跑脚本成功，17个有限原指令窗口、6个精确物品行、875效果行及C3/C4分派断言均通过；Python语法检查通过。`evidence.json` SHA-256 `d278e0c2e3d71f66bd2f364fe12a47e07b4d16223bb12a946c412963bedfc20e`，脚本SHA-256 `91e5de3a78d882e3fa6b6aaab65708f16377fa0eae20dc165a8eafad065217dc`。只证明原静态机制，未把未运行的实服/保存检查标通过。

## root追加：201与5910原50字段对照

201「狩猎拳套」同样满足已定位的EnchantItem门槛：type1、非零装备部位1≤10、普通duration/type0；875的效果与必成限制位来自材料，不依赖目标equip_type23。因而在背包完整未附加的单件201上，C3/三证/option1与level1/耗875一件契约完全相同。201需要先新增并核验自己的普通穿戴profile；不能把5910的角色mask/装备槽6套给201的装备槽1。201的原50字段如下，不替代部署核查。root已另查正常商店路径，这里不重复或声称本任务已查询部署。

|原字段|201（MYD@26262）|5910（MYD@337383）|
|---|---|---|
|idx|201|5910|
|name|狩猎拳套|奇卡项链|
|price|5000|825|
|barter_price|0|0|
|rarity|0|0|
|type|1|1|
|maxCnt|0|0|
|require_level|12|5|
|require_type|0|0|
|require_value|0|0|
|equip_type|4|23|
|equip_part0|1|6|
|equip_part1|0|0|
|equip_part2|0|0|
|block_part0|1|6|
|block_part1|0|0|
|roll_spell_idx|0|0|
|roll_spell_level|0|0|
|ech_type0|1|0|
|ech_type1|1|0|
|ech_type2|0|0|
|ech_type3|0|0|
|ech_type4|0|0|
|ech_type5|0|0|
|ech_type6|0|0|
|ech_typenum0|7|0|
|ech_typenum1|8|0|
|ech_typenum2|0|0|
|ech_typenum3|0|0|
|ech_typenum4|0|0|
|ech_typenum5|0|0|
|ech_typenum6|0|0|
|ech_x0|12|0|
|ech_x1|3|0|
|ech_x2|0|0|
|ech_x3|0|0|
|ech_x4|0|0|
|ech_x5|0|0|
|ech_x6|0|0|
|ech_speed_move|0|0|
|ech_speed_attack|0|0|
|ech_speed_skill|0|0|
|range|1|0|
|duration|0|0|
|kind|2|0|
|rank|3|0|
|duration_type|0|0|
|restrict_type|0|2|
|make_synergy_type|0|0|
|make_synergy_level|0|0|

root合法取得补充（离线原表，非当前9C）：875在057 NPC57(97,104)/77(155,50)；201在057 NPC33(97,95)，另059 NPC11有两原重复行；5910及有限对照101未在原sale表找到，不代表本环境无法取得。当前首选201作为可购强化目标，按原规则它的equip_type4不在type0 mask201318434中，因此不把可强化冒称当前角色可穿戴。5910同机制保留支持，不为找全掉落表延迟模型/UI。root脚本research_enchant_acquisition.py与t790-enchant-acquisition.json保留原四表hash和完整行。
