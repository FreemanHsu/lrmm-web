# T252 — 8326 未装备物品的时效字段有限静态闭合

2026-12-07，root 分派共同基线 `4828d76`；本任务未运行 Git。仅新增本文、`tools/research_item_duration.py`、`tests/unit/test_item_duration_evidence.py`。没有修改模型、生产、公共文档、配置、var、缓存或历史证据；没有网络、SQL、游戏进程、物品操作、凭据或 system.dat 读取。原 ELF 只读，未执行或仿真。未读取原客户端：服务端原字节已足够闭合本次 wire 数值问题，客户端展示规则不在本结论内。

## 结论与适用条件

**8326 配置 `duration=180,duration_type=1` 的新建内部 duration 是 `180×60=10800`。内部、85/68 和 SQL duration 使用秒量纲；配置此字段使用分钟量纲。它不是 Unix 到期时间。** 依据不是变量名：MakeNew 明确乘60，type1 扣减路径明确以 `time(NULL)` 秒时钟差从同一字段减去，封包和存档没有再除60或乘60。

**限定首次 AddItemCount 正调用、新建非堆叠物品、仍在背包、未装备/使用/转移且配置及原实现一致的路径，type1 不因该路径中的在线等待、保存或离线重登扣减。** AddMyPocketItem、CheckPocketDuration、U_Item_Handle 的背包计时注册均只允许 duration_type=2；背包保存调用的 CheckDurationFixed 也只处理2。不能把 type1 笼统称为“领取后现实时间三小时到期”，也不能把任何未来 SQL/public 差值自动归为耗时。

截至本任务交付，root 确认尚未领取，无实际奖励样本或实际差值。静态语义已不再是完全未知，但**实际保存正确性仍未验证**。未修改 T247 的 unknown/比较逻辑；该模型覆盖的宠物、装备时效仍须各自研究，不能以本结论整体清掉 `duration_units_and_elapsed_time`。

## 来源与归档

|来源|校验和范围|
|---|---|
|已知 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|完整 SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，本轮复算；有限函数字节归档到新工具|
|同目录 `ZoneServer.asm`|SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，本轮复算；仅定向定位函数/相邻分支，不复制整个汇编|
|T228 `docs/evidence/t228-starter-manifest-01.json`|SHA256 `7a0f1a0c87f244ea21e14b35af111f6aca21b9cf09f9d36ee4932dcd025ad739`；8326行 `type1/maxCnt0/duration180/duration_type1`，不是运行内存或生成样本|
|T225、T247 及两原研究工具|复用 s_item 列43/46 映射与 u_item 原SQL列序，未改原结论或证据|

新工具永久保存 **32 窗口/3247B**，包含每窗标签、VA半开区间、SHA256和原始hex，并钉住完整 inventory SHA256。默认 `verify()` 无文件I/O，CLI默认只校验内嵌归档，不依赖临时路径。`--full-source` 才读取上述唯一固定ELF，限制3MB，拒绝符号链接，先核完整SHA再按 ELF PT_LOAD 映射逐窗比较。它没有 SQL/网络/游戏执行入口，不把 PASS 解释成实服验证。

所有下列地址区间右端不含。该 ELF 中这些窗口 file offset=VA−`0x8048000`；工具 full-source 实际解析PT_LOAD，不只相信此减法。

## 配置 → 新建 → 背包 → 85/68

记配置行 S=`0x083ccf80 + item_idx×0xb8`，内部 GAME_ITEM_DATA 为 I，封包12B结构为 P。

|阶段及窗口标签|VA与原字节证明|
|---|---|
|`loader_duration`,`loader_type`|`08081314..1335` 取列43到S+80:u16；`08081380..13b0` 取列46到S+82:u8。不要混淆物品 `type` 与 `duration_type`|
|`lua_default_override`|`08078000..8046` AddItemCount 传 Q_AddPocketItem 的 duration override=`0xffffffff`，即-1；不是 AddItemOnTime 的另行指定值|
|`new_call`|`080a6597..65fa` 设置item ID/count，`080a65bc` 调 MakeNew；`65c1..65d0` 只有override≥0才改I+20，-1保留生成值；`65f5` 调AddMyPocketItem|
|`make_new`|`08064dd0..4eb5`。`4e23..4e2f` 对S+82为1或2跳`4e8b`，读S+80、`imul eax,eax,0x3c`、写I+20；time(NULL)写I+1c及I+24。相邻3/4不乘60，不能推广type1规则到所有类型|
|`set_item`|`08064fd0..508b`。Set复制I+20原值、I+24；目标I+1c重新设为time(NULL)，没有时长缩放|
|`add_pocket`,`pocket_type2_register`|`080a40df..4158` 新槽调用Set；`4127`只在S+82==2时跳`41c1..41e6`注册AddDuration。type1直接`414b`发SendRefreshPocketItem。8326 maxCnt0走新非堆叠槽路径|
|`packet_copy_and_duration`|`0809f6a0..f799` MakeItemPacketData先拷贝整个I到栈上临时副本；按duration检查桶找匹配 `(DB_ITEM_TYPE,slot)`，只有找到才在副本调用CheckDurationToType(time(NULL))。最终`f77d..f783`将副本+20原样写P+6:u32；不是直接修改原I。type1未注册背包条目时不走副本扣减|
|`send85`|`0809f981..fa17` 构造85/slot/1，调同一MakeItemPacketData，AddStruct长度0xc，然后发队列。duration在P+6（此85包offset9）|
|`send68_pocket`|`0809f7ba..f875` 构造68/背包数量，逐槽写slot及同一12B P。duration仍P+6，不是配置180|

AddItemCount与NPC383的8326×1调用关系沿T213/T225既有证据；本次没有重读外部Lua或重新触发首次领取。

## type1 秒量纲与背包不减时的分支证据

`type1_type2_dispatch`=`080652b0..5362` 和 `type1_subtract`=`080653ba..53c4`：CheckDurationToType 在有效物品且S+82==1时，若 now<I+1c 或差值0则返回；否则 `delta=now−I+1c`，I+20变为 `max(0,I+20−delta)`，I+1c/I+24变为now。调用者时间来源见MakeItemPacketData的time(NULL)。这证明I+20以秒为单位，但**函数存在不等于每个背包物品都调用它**。

`pocket_check_type2`=`080a7ac3..7af1` 再次明确 CheckPocketDuration 的S+82!=2直接返回；`save_fixed_type2_gate`=`08064760..47a0` 对CheckDurationFixed亦如此。`duration_check_bucket`=`08064230..425a` 按I+20相对60/3600/86400分桶，返回0/1/2/3；这个检查桶不是配置duration_type，两个枚举不可混用。

只归档一个直接相邻对照：`equip_type1_type2_neighbor`=`080a3fa0..3fdf` 显示装备AddMyEquipItem允许type1/2注册计时。它仅说明背包与装备分支不同，不代表本任务已验证装备启停、消耗、宠物装备或所有转移行为。未实际装备任何物品。

## 保存与重登

|阶段及窗口标签|VA与字段关系|
|---|---|
|`save_clock_and_xhero`|`08056b89..6bae` SetUserSaveData 取time(NULL)，并证明XHERO在ZC_CLIENT_DATA+6c，因此后续C+18b28等于X+18abc背包起点|
|`save_pocket`|`08057aa1..7b78` 遍历有效且count>0背包槽，调用CheckDurationFixed；type1经上述门禁不减时。随后**内联**复制I+20→DB_ITEM+14、I+24→DB_ITEM+18，socket_type=0。不是凭SetDBSaveData名字猜调用|
|`item_db_copy`|`08056590..65ea` 独立SetDBSaveData函数有同一字段布局；仅交叉验证布局，实际save循环使用上一行内联搬运|
|`save_sql_call`,`save_query_duration`|`08082f51..2fdb` SaveGameDB按0x20步长调用MakeUItemQuery；`08069fa0..a020` 将DB_ITEM+14原样传SQL `%u`。没有除60，没有传DB_ITEM+18替代NOW|
|`sql_save`|`0812a58c..a5d3` 原SQL `insert into u_item values(%u,%d,%llu,%u,%d,%d,%d,%d,%d,%u,NOW(),%d,%d)`。duration仍I+20；last_check_time是SQL执行NOW()，**不是**已复制的I+24，不宜将SQL时间误称“最后扣秒时间”|
|`sql_load`,`load_query_call`|`0812939c..9496` 原 SELECT 明列duration、UNIX_TIMESTAMP(last_check_time)、UNIX_TIMESTAMP(NOW())；`08060ad0..0b30` 构造查询并调用U_Item_Handle|
|`load_duration_and_last`,`duration_set_get`|`080607ac..080a` 读列9（row+120）调用SetDurationToType写I+20；读列10（row+140）写I+24。`08064210..422b` set/get都直接访问+20，未乘除60|
|`load_now`|`0806085c..0891` 读列13（row+1a0），保存SQL NOW的低32位供相邻type2分支使用|
|`load_type_gate`,`load_nonstack_and_type2`|`080608f3..0925` 与`080609d0..0a11`：maxCnt0把count规范成1，然后仅S+82==2使用SQL NOW−last_check_time并调用CheckDurationToType。type1直接越过此减时支路|
|`load_pocket_copy`,`load_pocket_type2_register`|`08060956..09ae` 将内部临时物品Set到实际背包；仅type2跳`08060a37..0a57`注册。type1保存的I+20直接重载，并重新建立I+1c，不补扣离线间隔|

type2的相邻分支只用于证明type1不进入，未将其浮点difftime/负时钟、所有边界与全部用途纳入完整结论。T247存档模型目前没有last_check_time/NOW列；它们有助于type2研究或保存来源核验，但**不是未装备type1正常减时的证据缺口**。本任务不新增任何查询。

## 后续实际样本如何判定

1. 若可信首次8326 positive85为10800，后续未改变背包状态的68及SQL也是10800：与本静态路径相符；仍分别核manifest、地址、数量、正常退出和保存来源，不能仅一个数值判完整奖励/持久化成功。
2. 若可信首次85是180或别的值：不能按“180秒”解释。应检查是否同一opcode/同一P+6原始u32、正确item8326/slot、AddItemCount而非override、实际部署映像和运行配置是否符合pin。不擅自把public乘60修成预期。
3. 若同一未装备8326的public与SQL不等，即使恰差几十秒，也**不受已核背包type1路径解释**。保留两侧原值、完整85/68与时序、SQL样本来源/正常保存完成情况、当时socket_type/slot及是否实际发生装备/转移。优先排除比较了不同保存批次/不同生命周期/不同运行配置；本任务不诊断尚不存在的差值，不将其自动归为存档失败或自然过期。

缺的实际证据是首次奖励与后续完整公开记录、对应正常保存SQL及一致的部署/动作来源，不是再扫所有物品或主动消耗测试。root审核后可另行将**只适用8326未改变背包路径**的精确比较接到模型；这里不自动放宽或强化现有生产判据。宠物时效、完整成长/技能/经济/任务/多人/视觉/资源/长期兼容等总目标继续保留，单项研究不代表总任务完成。

## 离线验证

- `python3 -B tools/research_item_duration.py`：archive-only，32窗口/3247B。
- `python3 -B tools/research_item_duration.py --full-source`：固定历史ELF完整SHA、PT_LOAD与全部原字节逐一一致。
- `python3 -B -m unittest discover -s tests/unit -p test_item_duration_evidence.py -v`：7项，涵盖32个窗口逐个篡改拒绝、缺失/重排、无I/O默认、历史配置pin、14个实际call位移目标、乘60/门禁/原样搬运、原SQL时间列以及错误/超限源拒绝。

测试中曾把AddMyPocketItem的远条件跳转误写成短跳转预期；已按原`0f84 rel32`修正为解析目标断言，未改原归档字节。全部验证只读历史源/新工具/历史配置证据，无连接或游戏操作。
