# T1140 · 普通口袋宠物脱下4D：原证与实现复用

结论：普通3709的口袋脱下可进入有限合同设计。**成功原队列是85 → 口袋BC → 4C → 第二个口袋BC**，不是4C→85→BC，也不能直接套穿装的三证状态机。既有codec/不可变投影/实际写前守卫/共享锁/正常页面与OwnedSession可复用；本报告没有实现、发送或实测。当前穿装实际尚未执行，历史或离线材料不代表当前可脱下。

研究针对本项目固定1707客户端/配套ZoneServer：复核T1120八个直接相关原窗口，并仅补五个直接依赖窗口。原二进制/反汇编全文件SHA核同；地址、原bytes、窗口SHA见source-evidence.json。T1124/T1129、FEATURES D11仍把4D保留为未实现操作，本项不改变该状态。

## 请求、前件与失败

客户端4816d0函数的4816fd先要求装备索引<3；48170b读取当前显示宠索引，减10，调用41bf30。后者只接受口袋0..19且对应记录有效；481733/49/5a依次写4D、口袋索引、装备索引，481769正常发送。正文恰3B：`4D pocket:u8 equipment:u8`，没有storage、背包目标、物品ID、金币或request ID。该局部客户端入口未见背包空位/金币/等级预检，不能把网页的有限前件冒充原客户端规则。

服务端分发表4D→80886e0→C_Hench_Item_Equip_Off@80dc490；两次ExtractByte，80dc4dd调用EquipOffHenchItem@80ab0d0。后者逐项核口袋<=19、宠存在、装备索引<=2且该槽内部item存在；核心EquipOffItem@8093e90还要求索引小于开放capacity。无效地址/空源/无效item等返回ff。角色内部状态（+1aed7、+b8、+1d839）、宠内部状态(+2a)、配置有效性不符返回2；保留这些精确原字段，不臆造各个UI拒绝原因。核心另有同equip_type的高阶依赖检查，详见下段。这里没有穿装时的require_level检查，也未见GP扣费。

80dc4e2仅非零返回时发 `4B 02 code`；普通可达code为2或ff，干净前像才能当明确拒绝。客户端402d65..402df0虽然识别kind2/code1,2,ff，但此次服务调用链未证明code1可达，应作为“客户端认识、当前服务分支未见”，不得编具体原因。未知kind/code、超时、HTTP异常不能变成成功或无消费拒绝。

## 背包目的地、容量、物品字段

3709当前可信profile在pet_equipment_profiles.py：maxCnt=0、equip_type=9、equip_part0=1、duration_type=1；与T1128已核49字段一致。不是重读DB。EquipOffHenchItem@80ab187读取maxCnt；maxCnt==0走80ab294..2ae，从0递增扫描80槽（0x50），取第一个内部未占用槽。全部占用直接返回2，发生在8093e90移除源之前。**不会固定回原穿装袋23**，除非它此时恰是首空。非零maxCnt的堆叠分支存在，本范围不实现也不借它支持其它物品。

核心8093e90成功时先把源完整GAME_ITEM_DATA复制到临时对象、reason写0，再清源存在位。随后80ab2e0调用AddMyPocketItem@80a3ff0；该函数对maxCnt0同样扫描首空并复制记录、强制count1，再SendRefreshPocketItem@809f940。85新增格式是 `85 bag:u8 01 item_record:12B`：item:u16/count:u16/option:u8/option_level:u8/duration:u32/synergy:u8/synergy_level:u8，复用现gameplay.inventory_delta/parser。确认必须核唯一首空新增，其余库存与金币不变；只看到85不能确认宠已移除。

GAME_ITEM_DATA::Set@8064fd0..508a保留实际源+20 duration及四附加字段，不读取配置600重置/换算。85 serializer经MakeItemPacketData@809f6a0，从副本取duration，并有对应duration-list节点时调用CheckDurationToType再出包；因此“内部复制当前值”不等于已证明所有时界下返回wire duration必然与旧页面缓存相同。本轮不扩计时研究。有限准入应绑定刚确认普通源/当前current和实际3D；没有额外已证时差时先严格核当前duration，异常保留并停止，不能自行给宽泛时差。若root要支持定时衰减，则最小后续材料是这一个对象的duration-list归属/CheckDurationToType直接分支及真实3D→85关系，不需重扫其它版本。

67和4E仅公开装备item/duration，不含四附加字段。将一件“历史已装3709”说成普通无附加，光凭当前67不足。本次最窄可用范围是前一独立穿装操作已确认的普通3709源（其原完整八字段证据仍在），随后fresh证明同目标/装备并核实际85全部返回字段。没有该来源证据时，可显示已装物品，但不能假称隐藏附加字段已核普通。

## 成功四段及被动移除区别

|阶段|精确原调用与字段|可证明的事实|
|---|---|---|
|85|80ab2e0→80a414b→809f940|首空袋新单件，完整12B返回字段；未证明4C|
|BC前段|80ab25c→SendHenchItemEquipOff口袋分支80ab04a Refresh(1,0)、80ab063 SendRefreshSTS|actor=10+pocket，31B，14u16+synergy，必须保存实际统计|
|4C|同sender跳80aaf8f，80ab017入队|`4C 01 pocket equipment 00`，清所选当前item/duration；不返还背包、不自带统计|
|BC后段|返回80ab274 Refresh(1,0)、80ab28a SendRefreshSTS|第二份完整口袋统计；正常脱下完成的最后证据|

两次BC数值可能相同，但序号及位置不同，不能按payload去重；不能只收到前段BC就宣布完成。原顺序是同发送队列入队的静态证明，仍须下一实际收据验证，不能宣称已发生四包实测。每份统计、HP/MP下降、synergy均应单列，不以“恢复一致”洗白生命保存债务或推定装备效果。

核心8093ee0..3f49仅当所选equip_part0<=2时扫描开放槽，发现同equip_type且更高equip_part0就返回2；3709为type9/part1。仅支持本profile可保守要求其它已装槽为空或全部有可信profile且已证明无更高依赖，不把未知配置当无依赖。该条件是服务端真实限制，不是任意等级门。

被动过期原证复用T1127：CheckHenchItemDuration@80ab540→RemoveBattleHenchEquipItem@80ab3c0→同sender，已证活动分支只有BC→4C而无背包85、无显式脱下的第二BC。4C带storage/reason，reason原值保留；不能把所有4C都当4D ACK，也不能把reason0本身当归属证据。当前PetView.removed_equipment保留stats_current正是为适配先BC后4C；无需为新业务改为无条件False。

异常非原子性必须保留：80ab2e0之后AddMyPocketItem若负返回，80ab2ee..30b仅记log仍继续sender/后BC；因此理论上可“装备移除但无85返还”。不能凭4C+BC补造85、重发或自动回滚。当前正常单线程原容量预检并不等于这种异常不可能，模型仍须记录partial/unconfirmed或conflict。

## 建议的最小接口与复用（待root冻结，非已实现）

建议单独 `unequip_request(pocket_slot,equipment_slot)->bytes`，严格真int 0..19/0..2；复用parse_pet_equipment(4C/4B)、parse_pocket_pet_stats与inventory_delta。不改4F公共收据形状或把kind1拒绝扩成脱下。

API建议 `/api/pets/equipment/unequip`，精确六字段 `{epoch,entry_generation,request_id,pocket_slot,equipment_slot,expected_pet}`；expected_pet仍完整公开行。背包目的地不由客户端指定，完整库存/金币/宠集合由session在唯一最终write guard内部冻结并检查首空与共享锁。能力仅可信3709普通来源、已开放占用槽、current完整、无未知依赖；不要求“首个空装备槽”（那是穿装前件）。正常页面选择已装项→预览服务器首空返回/完整取消→唯一确认，不新增购买、整理或移动。

纯模型可以复用T1130的copy(before).apply真实生命周期重放、库存绝对更新、全状态连续性/原子性、epoch/sequence隔离、终态锁存；需要独立脱下的四阶段，不可直接把现PetEquipmentIntent参数换opcode。建议kind=pet_equipment_unequip，observations分别inventory_return、stats_before_removal、removal、stats_after_removal、rejection；确认必须四段有序同目标、generation/origin不变、唯一源移除和单件返还、GP不变。两BC各自保存seq/stats/synergy，不预测数值，保持原67不可变。新67/68只结束旧意图，绝不补ACK。

会话可复用T1131同一个pet-equipment owner和reservation、完整check_shop_idle共享锁、最终send_guarded、同ID/同意图幂等、unknown恢复；不新造绕过兄弟owner的锁或复制认证。4F与4D须同owner互斥，写前重新核目标/能力/库存首空/current/context。已有LiveConnection/UI/OwnerPetSession均需root显式接新路径与收据，不修改旧owner行为。

实际流继续使用OwnedSession与root认证/一次完成后恢复/正常退出；硬刷新零POST。新入图比较空装备目标及返回袋完整85/68/原120B，stats变化、计时变化单列，非目标八宠/经济/九库存timer原保护不减。不要自动再穿上，不把脱下作为未知穿装的“补救”。root另授权真实流程；本轮没有此权限。

## 尚未证明

1. 当前fresh角色确有此前已证普通3709、原槽及背包空间；穿装主线尚未实际执行，本报告不提供操作基线。
2. 当前原分支四包真实表现、实际拒绝/中断及新67/68观察；静态分析不等于实服/Windows对照/SQL保存。
3. 如要接受返回duration与最新current不等，仍需上述单一计时关系证据；不得用配置600/旧36000猜值。未知配置依赖、附加物品、堆叠、交换、活动宠与其它物品不在本次接口范围。

源码核验首次通过，无失败隐藏；source-check01.log留存。未执行原二进制、未读DB、未运行产品驱动或无关测试，所有新产物只在此目录。
