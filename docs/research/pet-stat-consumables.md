# T743 · 普通即时HP/MP药品用于自有出战宠

结论：T683已列出的十项，原客户端均有自有出战宠目标入口，原服务器均走相同单一HP/MP即时分支。这里只新增独立纯profile/意图，未接公共API/UI、未进行真实消费；当前运行配置和实服验收由root处理。不是所有type2物品、所有宠物状态或所有目标都支持。

## 有限数据与原入口

复用已归档的T683十行完整物品/effect原字节，不再扫描517项或任何数据库。归档 `docs/evidence/t683-original-family/ordinary-consumables-source.json` SHA256为 `85d21452d91ac3ce6113a7f72e991fcc9ceb2c191eec9284bb7240593fe536d2`。所有十项均require_level/type/value=0、equip_type=0、duration_type=0、maxCnt999，恰一effective_type1，原客户端delay0。

|物品|属性索引|加值|原restrict_type|SCT目标列8|
|---|---|---|---|---|
|3704|HP10|65535|262|1|
|3705|MP11|65535|262|1|
|8101|HP10|350|262|1|
|8127|HP10|600|1|1|
|8143|HP10|1000|0|1|
|8144|MP11|1000|0|1|
|8205|HP10|600|1|1|
|8344|HP10|50000|14|1|
|8345|MP11|50000|14|1|
|9391|HP10|5000|10|1|

客户端解析 `00425d59..00425e5c` 从ID、名称、价格等连续列读到列8，`00425e3f`写item+`d2e6da`，下一列type写`d2e6db`。十行列8均1。`00433270..00433304` 的已选目标入口区分actor kind1/2；kind2必须目标owner ID等于本机主人ID、item目标值1，才将宠物对象`+2c`的活跃槽交给`46ce20`。这不能给他人宠使用。`00476e1c..00476ed3` 处理只有一个已选actor的直用，否则进入目标选择；`00486e5b..00486ec7`快捷物品也进入目标选择；`0048ae2c..0048ae79`宠物面板选择换算到0..2并调用同发送器。此次只有静态证据，没有原Windows点击复测。

`0046cf48/61/72`三个AddByte写 `84 source_slot active_slot`。0..2目标无需附加主人ID、资源ID、口袋槽或私有身份；kind4才额外写word，本任务不开放。例 `841200/841201/841202` 都是synthetic，未发送。

## 原服务器条件与结果

`HZC_Request_Use_Pocket_Item@080e0410..080e04be`按当前连接索引取得XHERO，再交`UseMyPocketItem`；source>79或target>4原服会断开，因此模型先严格拒绝。本任务target固定0..2，不能传角色3或其他实体4。

共用前置条件保留原限制：`80bd5f1..630`地图flag8及源占用/数量，`80bd682..721`合法物品、主人等级/类型/状态、模式和guild bit7，`80bd77f..7a3`时效及type2分派。部分条件未在当前网页公开，不能凭本纯profile承诺一定成功，也不为探测拒绝发送非法请求。

宠物专门分支 `80bd908..80bda78`：

- target0..2选择 `XHERO + slot*0x554 + 0x210` 的自有出战宠；`80bd94b`须occupied非0，`80bd958`主人显式状态1拒绝。
- `80bd924`拒require_type3；`80bd987`对require_type2才核宠种族。十项均type0，因此不需要猜当前宠资源种族或复用技能mask。资源和generation仍必须绑定，防止槽位被换宠。
- `80bd965..981`把item `IsRestrict(4)`与宠物`+0x32 == 1`（战斗对象B+0x2e，显式死亡状态）比较。十项bit4均0，死亡宠会静默返回；没有HP>0门禁。复用T675已证status语义，纯模型有限开放**status0**，允许HP0；缺失、bool、未知或死亡status均拒绝。status0不是服务器所有非1状态的全称，其他状态不声称支持。
- `80bd9af..9ca`只取effective_type1；`80bd9ed..a49`按属性索引取此宠当前值，加无符号effect，经`LimitWord@80904f0`饱和到65535，再调用宠物 `SetAsyncSTS@80931c0`。
- `8093270/3284`分别夹此宠maxMP（B+7c）/maxHP（B+7a）；`80931ed..3269`保存服务器实际值并排 `BD active_slot stat_index value:u16`。即使数值不变也排BD。没有主人BD03替代、没有把主人上限搬到宠物。
- 后续`80bda78..bdbfa`在equip0/duration0范围将consume标志置1；`80bdbd0..bf0`调用 `RemoveMyPocketItem(source,1,false)`；`80a72ac..7316`减一/末件清占用，再由`SendRefreshPocketItem@809f940..fa7a`发85源完整记录或清槽。因此静态正常排队顺序是**宠BD先、源85后**；模型也接受合法反序观察，不能用预期顺序、静态加值或单证替代实际两证。

满HP/MP没有提前return，仍消耗1。MP0/maxMP0可被夹为0并消耗；模型要求maxHP为正，但允许HP0。效果预览仅 `min(maximum,65535,before+amount)`，实际值由BD保留，可受自然回复/战斗影响，不能宣称精确因果增量。无操作ID回显，超时/隐藏门禁静默拒绝都只能不明；不把99技能结果或无变化当药品拒绝ACK。

## 纯接口与root接线边界

`gateway/pet_stat_consumables.py`：

- `pet_consumable_profile(item)` / `pet_consumable_profiles()`仅显式十项，返回独立副本。不会随主人profile未来增加ID而扩大；`live_pet_use_verified`始终false。
- `pet_stat_use_request(source,slot)`返回上述三个字节，只负责严格整数范围；构造不授权发送。
- `PetStatItemUse(request_id,source,item,*,target,pet,barrier)`冻结完整源八字段；`target`严格 `{slot,generation,resource}`，slot为出战槽；`pet`严格 `{status,hp,mp,max_hp,max_mp}`。profile不接受浏览器指定。`public()`返回kind=`use_pet_stat`、完整item/target/pet_before、stat/stat_index、预览、status和observed深拷贝。
- `observe_source(pocket,slot,sequence,*,opcode=0x85)`调用时必须显式传opcode，pocket来自实际85归约后的完整权威背包。只有源精确减1/末件清槽累计source；同值85或其他槽85都不能确认随后未观察的减少。
- `observe_pet_stat(pocket,target,index,value,sequence,*,opcode=0xBD)`也须显式传opcode。只有选定活跃槽、generation、resource和对应10/11的真实BD累计stat；另一宠/另一属性不累计。同槽换代或换资源立即unconfirmed。两方法共享RX水位，floor以下、重复或乱序不能跨通道补证；无效新事件原子拒绝，不推进水位。
- 新67/68/BC传入会永久unconfirmed，不能作为任何旧ACK；`finish('unconfirmed'|'conflict')`供换代/超时/断线调用，不能强行confirmed，终态含confirmed均锁定。无网络、资产写入、自动重试或恢复补发。

root须在共享锁与实际write guard内重新核完整入图、owner context/角色、source完整前像、目标当前归属/状态/属性/代际及相关其他资产，成功write后才开放该RX barrier上的新85/BD。BD原包只有slot，不含generation/resource，**调用者必须从成功应用的当前OwnerPet lifecycle取得这两项，不能信HTTP身份给旧包贴标签**。先处理移除、死亡、替换或entry/connection失效，再路由属性；67/68/BC直接结束旧意图，不倒填。角色/私有身份/完整记录不由浏览器自报授权。

建议玩家流程：正常背包选择支持药品→选择当前出战宠→显示源数量、回复HP/MP、宠物名和满值仍消耗→明确确认1件。预览取消不发送；最终body中第三字节是活跃槽。当前任务未改API、session、capability、UI或公共资源；root接线后另做有限代表实服验证。原3704/3705主人消费与T713/716宠治愈的身份、恢复证据可复用，但均不等于宠物用药已实服通过。

## 可复现证据和测试

运行 `python3 -B tools/research_pet_stat_consumables.py`，只读四个原EXE/ASM白名单、item.sct及已跟踪T683归档；没有读取system.dat/配置/账户表、没有SQL或网络。工具hash-pin后输出十行、全部代码hex/窗口SHA/反汇编，复核纯profile等于原表。原输入SHA：

|输入|SHA256|
|---|---|
|MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|client ASM|baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e|
|server ASM|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|
|item.sct|57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323|

关键窗口SHA256：宠分支`080bd908-080bda78`=`2d2e8e7cc956856fc97ae3fffca8ff7b127acfe336659c63a17408feaf42f981`；宠BD+夹值`080931c0-08093293`=`4e465c375d4dc94f4e2d72a8542b68b358d09329baab594672fb6519d2a12688`；源85`0809f940-0809fa7a`=`dbbcad851da8fe3e74cb597852c3c6057d4fbbe4707ad1b01e981bdf0b87ed1d`；客户端选择自有宠`00433270-00433304`=`9e67b6e1097d765050f9c926205550ea425f2177f9fdae5c9372916df7e9e42e`。

本次16项新synthetic测试通过（0.008s），涵盖10物品×3活跃槽×2顺序×3数量、HP0/满值/实际偏离预览、严格源/状态/身份、代际、RX水位、恢复不补ACK、冲突/终态及副本隔离。旧主人Stat13项回归通过（0.003s）。命令分别是 `python3 -B -m unittest discover -s tests/unit -p test_pet_stat_consumables.py -v` 与 `-p test_stat_consumables.py`。未跑默认全量，也没有实服消费、恢复、保存、拒绝、原Windows操作或API/UI验证。

仅本隔离树 `var/t743/` 有3个唯一产物，root须先归档再清树：

|文件|字节|SHA256|
|---|---|---|
|pet-stat-consumables-source.json|58858|eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e|
|pet-stat-unit.log|2693|5983f78b3b320e0f171c1f3dc1f385b231a3ac711e5f0559d984fabcefb9c440|
|character-stat-regression.log|2186|887662ff0191a3101f40a942b659427748db6073c1fd4865d1fda8df271cfcf5|

原表当前DB一致性已有T688整族证据；部署前复用或按具体差异核对，不由本离线结果宣称当前内存加载一致。未验边界并入验收欠项，不阻塞其它系统覆盖。
