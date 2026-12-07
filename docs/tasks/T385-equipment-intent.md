# T385 · 普通装备穿脱最小意图合同

2026-12-07。仅离线研究，新增本记录；未联网、SQL、启动原客户端、读凭据、访问进程、改缓存或提交。已读README、CURRENT、ARCHITECTURE、FEATURES E、T035/T037、T372/T378，以及当前`gateway/equipment.py`、`standalone.py`装备reducer和`web/gameplay-ui.js`。复用T035已证协议，不重做区域/全装备调查。root后续实现接口及调度实服。

## 可以立即实现的结论

**当前专用角色1707120701/type0/lv1，现有5905–5910没有一件可穿：六种都要求5级。** 这是原服务端静态行和原客户端item.sct一致的限制，不能按“新手奖励”假定1级可用。UI应可选择并显示“需要5级，当前1级”，网关也拒绝发送；这属于本地条件反馈，不宣称实服已返回拒绝包。不为制造失败证据发送必然静默拒绝的88。

未来普通最小样本可固定**5910奇卡项链→装备槽6**：type1、maxCnt0、level5、require_type/value0、equip_type23、equip_part=[6,0,0]、block_part=[6,0]、duration/duration_type0、restrict2、全部ech_type/ech_typenum/ech_x及速度字段0。type0静态mask允许type23。当前背包槽11为一件、五附加全0，装备槽6空；等级条件尚不满足。这是后续候选，不是当前成功授权/实测。

现有88/89 codec和8A/8B被动reducer可直接复用；**它们足够表达普通穿脱，但单独8A/8B不足以确认一次操作**。需关联源背包85、自己装备8A/8B、同次角色BC，并接入共享资产锁、请求去重、会话隔离和结果未知恢复。无需等待全装备系统研究。

## 5905–5910条件及证据

服务端数据复用[T372机器归档](T372-npc-sale-semantics.md)的50字段原行；原SCT本轮只读解密再核。六种均type1/maxCnt0、level5、require_type/value0、duration/type0、restrict2、ech6相关字段0。与本次操作直接相关的表：

| ID/名称 | 当前专用背包槽（分派历史） | equip_type | 候选装备槽 | SCT解码行 |
|---|---|---:|---|---:|
|5905 奇卡铠甲|4|15|3|2552|
|5906 奇卡手套|5|21|5|2553|
|5907 奇卡靴子|6|20|4|2554|
|5908 奇卡手镯|7/8|24|7/8|2555|
|5909 奇卡戒指|9/10|25|9/10|2556|
|5910 奇卡项链|11|23|6|2557|

5910原MYD offset337383/行SHA256 `a2411ce30ffaf8eb2d7adfae4851f6a2707d45efa96545a61b85152d6b847f79`；SCT行2557（不含换行、GB18030再编码）SHA `6d3ee755f952d304c5f318bc65790247105d05335f0e89dd76757e9cb87de604`。SCT零基列9=type、10=level、11/12=require_type/value、13=equip_type、14..16=candidates。SCT描述“精准+6”不证明实际服务器必定加6：镜像5910效果字段全0，应展示服务器BC实际值，不在网页硬加属性。

原Zone `080bcb4e..080bcb66`按hero.type×0x6c读取`0x0825c264`的mask，右移item.equip_type后检查bit0；`080bcb68..080bcb71`比较hero+0x22与item+0x38（u8要求等级），不足直接return；`080bcb73..080bcb87`仅非零require_type才比较指定属性。`LoadDefaultSData@08084479..08084532`读取`s_hero order by type`，`080847dd..080847fa`把零基列29放到type记录+0x64。

本轮仅定点读原离线镜像`/var/lib/mysql/S_Data/s_hero.frm`和`.MYD`：schema列29=`equip_able`；type0行offset8/length87，equip_able=`201318434=0x0bffe022`，type15/20/21/23/24/25各bit均1。MYD全文件SHA `4d5c3bfa50a69b4f65369b0f3f29c41fd9ff88dcea405d45083cf6edab7b076b`；FRM SHA `2c81810fd640807de1083cef12ac4911796b9c85fbe1bbded162fd83e83f8322`；type0行SHA `addceadc62e6b3f59e263a6e556db127512b94850782ceb75a7ecc4834f494a9`。未读取其他用户数据、未执行SQL；这是静态mask，不等同当前进程内存重新取证。

T378真实固定查询已核5904–5910的type/maxCnt/duration/type/restrict等，但**没有查询require_level/equip_type/equip_part或hero mask**，不能把T378扩张为全部穿戴条件现服核验。当前源、旧镜像与原SCT构成实施依据；未来发包前仍取新鲜角色/资产快照。

## 原客户端入口、快捷及取消语义

- 原`h002.sct`行2–4明确U键或右下“道具”按钮打开所持道具（装备）；行6–8右键为查看详细信息，**不把右键解释为穿戴**。`h001.sct`行2–4为Y/角色信息。资源文字不冒充Windows键盘扫描/焦点实测。
- 原客户端背包使用入口`004841ab..00484238`调用装备选择`004817f0`，独立拖放入口`0048b6d8..0048b756`也调用同函数。`00481895..004818a3`先按本地要求等级拒绝；`004818c0..004818f3`按SCT三个候选顺序扫描≤10的普通空槽；找到即88，没有普通装备替换确认。它自动选第一个空候选，不按物品ID猜唯一槽。
- 原装备脱下入口`00483bab..00483c17`发送89；装备拖回背包`0048b86e..0048b8da`检查drag-kind=8，只编码源装备槽。拖到哪个背包格不会作为89字段发送；服务器选首空。
- 普通装备的这条发送路径没有“提交后撤回”请求。网页可提供选择/预览/取消；取消仅清本地选择、零88/89。提交后收起面板只隐藏，不取消、不重发。原普通入口具体双击事件标签和Windows实际按键处理未在本轮追全，故不宣称双击/U硬件分派已完成验收；原帮助与两条调用链已足够建立网页正常按钮入口。

## 精确正文及服务器成功/拒绝顺序

均解密正文，多字节LE；沿现有GameClient封装，不自行改传输。actor为裸u16，不是packed kind/id。

|消息|精确结构|含义/原证据|
|---|---|---|
|88|`88 pocket:u8 equip:u8`，3B|C004819bd..004819f4；Z080e0380两次ExtractByte→080bca90|
|89|`89 equip:u8`，2B|C0048b8a9..0048b8da；Z080e0310一次ExtractByte→080b34d0；无目标背包槽|
|85删除|`85 pocket:u8 00`，3B|RemoveMyPocketItem→SendRefreshPocketItem|
|85新增|`85 pocket:u8 01 record12`，15B|AddMyPocketItem→SendRefreshPocketItem|
|8A|`8a actor:u16 equip:u8 record12 appearance:u16`，18B|Z080bcd72；C0040e470|
|8B|`8b actor:u16 appearance:u16 equip:u8 reason:u8`，7B|Z080b313f；C0040e820；普通reason0，时效删除可reason2|
|BC角色|`bc 03 stats[14]:u16 free_points:u16 budget:u8`，33B|SendRefreshSTS；同值合法，不以差值判断成功|

`record12=item:u16,count:u16,option:u8,option_level:u8,duration:u32,synergy:u8,synergy_level:u8`。完整记录比较时只剥离容器派生的`slot`，不能把背包slot11和装备slot6这一预期位置变化当记录冲突。

**普通穿上**：Z080bcbd7复制记录到装备并count=1；080bcd25 RemoveMyPocketItem(source,1,false)发85；080bcd2d Refresh，080bcd35 SendRefreshSTS发BC；080bcd72..080bcdf7构造8A、加入本人发送队列，然后邻域广播；080bce72/080bce7a处理option/synergy与RefreshHenchData。主调用顺序是**85→角色BC→8A→后续宠物刷新**，不伪造实际抓包；确认器应允许分侧到达，原状态只随包更新。

**普通脱下**：080b3558 AddMyPocketItem成功先发85；080b358e调用SendEquipOff。SendEquipOff在080b30ad/30b1清装备标志，080b3105 Refresh、080b310d发角色BC，080b3126扣option/synergy、080b312e刷新宠物，随后080b313f..080b31bd发8B。因此主顺序是**85→角色BC→可能宠物刷新→8B**。没有专门交易ACK；BC不携带request_id。

### 追加检查：宠物属性刷新与事务结束边界

`RefreshHenchData@080ac530`扫描3个出战槽（080ac62f/080ac78d），存在且有关联对象才标记刷新；先`XBATTLE_HENCH::Refresh`与`RefreshEffectOfHench`，再处理synergy，最后080ac918..080ac98a按出战0、1、2调用`XBATTLE_HENCH::SendRefreshSTS@08092b90`。后者08092c09明确写opcode BC，随后写本宠slot、28B属性和1B标记，08092c75入本人发送队列。因此这些**宠物BC在穿上的自己8A之后，在脱下的自己8B之前**；不要求每次都有3条，空/无关联的槽跳过。当前专用角色没有出战宠，不能凭空等待3条宠物BC；T175旧角色有出战宠，其fresh状态要另取。

本轮追到的这条显式最终发送链是BC，不是BD或6E。`XHERO::Refresh`内部另有`CallPESkill`回调，未穷尽所有效果导致的BD/6E等间接广播，因此**不能把BD或6E固定为普通装备事务必要尾包，也不能把未见它们称作所有宠物效果缺失或全部完成**。穿上没有已证事务结束marker，8A+源85+BC03只能确认资产及角色属性子结果；任意安静延时不证明后续宠物效果全部刷新。可以额外记录已收本次相关宠物BC，但“完整效果验收”须另有具体状态证据；不要把此未知扩成阻断普通资产穿脱开发的全加成审计。

**普通不交换**：源空/type非1、装备槽已有记录/blocked、非候选、角色不允许/等级不足/属性不足、hero内部state>2或flag(+1d839)非0，都可静默return。占用分支080bce97/080bcec5只有IsRestrict(5)特殊例外；5910/6162/9004的restrict2不走该例外。不能发送88期待旧装备自动回袋，也不提供“交换”按钮来暗发一串请求。

**满包脱下**：非堆叠maxCnt0，AddMyPocketItem@080a40d0..080a410a按0..79找首空；全满返回-1，080b355d..080b3561直接return，不清装备，不发本次85/BC/8B。没有“满包拒绝包顺序”，因为此分支无操作回复；超时不能独断为服务器已拒绝。穿上本身不需要额外空背包格，会清自己的源格。

**结构非法**：88背包>79/装备>14、89装备>14由handler发Disconnect(1,7,7)，不是业务拒绝。网关发送前严格int/range检验；slot0仅结构允许、没有普通可用语义；11..14特殊分支不放进本普通接口。禁止用畸形包测试拒绝。

**时效区别**：080b35a0..080b3670可在到期后不回背包直接8B(reason2)。这不是普通脱下成功，也不能据8B本地补物品。8326、8115、已售5904都不进入本普通候选。

## 权威前后状态与最小接口建议

普通5910（假设未来fresh level≥5且条件满足）：`before pocket[11]=I,equipment[6]=empty`；仅一次`88 0b 06`；后态`pocket[11]=empty,equipment[6]=I`。若其他槽保持当前分派历史，随后脱下发`89 06`，服务器首空是**槽3**，不是原槽11；后态`equipment[6]=empty,pocket[3]=I`。这组hex只是未发送codec示例。金币不变，没有费用字段；未知外观或属性值不由客户端预测。

建议正常UI使用“选择物品→穿上/显示限制→确认”和“选择已装备→脱下→确认”，预览可取消。单一普通操作模型可接收：`kind(equip|unequip),epoch,request_id,equipment_slot,expected_item`；equip另有`pocket_slot`，unequip不接受客户端指定目标背包格。后端计算首空格并记录预期。可以分两个HTTP action，但同一共享资产锁/去重/receipt；不在此规定root模块命名。

发送前锁内重核当前client/world/epoch、完整背包装备快照、角色level/type、源完整12B/数量1、profile/候选槽、目标空、可用状态、稳定移动和无战斗/其它资产pending。profile由服务端代码选择，不能信客户端自报“普通”或等级；禁止把ready或HTTP 200当作穿戴成功。

正常确认至少收齐：equip源85清空+同actor/目标槽8A的完整I；unequip同actor/原装备槽8B(reason0)+预期首空85完整I。角色BC作为本次属性同步完成信号单独记录；同值亦接受。已到的一侧照常更新权威world，尚缺另一侧保持pending，不能先发confirmed再补字段。他人8A/8B不确认自己；当前被动reducer已做actor分流，可复用。

不重发处理：单侧、错误记录、意外reason、超时/发送异常、断线或新epoch均进入unconfirmed/conflict，并保留收据与原前像。正常恢复拿完整66/67/68及属性：后态符合可标“同步后状态符合”，原态符合可标“同步后未发生变化”；不能伪称原服务器某个拒绝原因或事务ACK。不本地回滚、不自动脱回/穿回、不重播旧88/89。页面刷新/收起/正常同步不产生新意图。锁释放条件及恢复hook沿现有资产操作基础设施实现。

最小离线验收只需针对新增意图：精确codec复用、等级/type/占用/满包本地反馈、取消零发送、85/8A/8B单双侧与不同到达顺序、同值BC、他人事件、记录变化/时效reason2、重复request_id、旧epoch、断线全量恢复。现有8A/8B解析和被动UI测试已可靠，不为新任务反复重跑无关全套；真实成功/拒绝/恢复/保存另由root执行并保留实际结果。

## 追加检查：arlen1707历史成功样本候选

按root追加范围，仅查已归档[T175-02 report](../evidence/t175-creation-prepare-live-02/report.json)，SHA `1aaa98f5a306330c841470f7a76ee11cbe5c866dc8f2154e8f895d90bd5d1236`：公开选角列表level200/name arlen1707/type0；`steps[5] selected_online`和`steps[6]`完整inventory相同，20背包+11装备。该report没有单独player.level字段，等级证据来自其公开角色列表，不能声称新鲜在线player.level。

背包槽5为**6162邪恶佩斯项链×1，option/option_level/duration/synergy/synergy_level全0**；SCT行2799 level102/type23/slot6。只读原MYD定点提取6162 offset368639/length123/SHA `acf3bf0d893d99192b4e7cb574e69355933cb9b31b75d2e3f3f0cfe42968761b`，证实type1/maxCnt0、level102、require_type/value0、type23、候选6、duration/type0、restrict2、所有ech及速度0。

但equipment[6]已为9004×1，option8/level10、synergy194/level24、duration0。因此**6162不能直接穿上**。9004原MYD offset541475/length127/SHA `ad3e94edab55cfc3a1dda8197ab597db22bdf4aa056b57a863263017d1c72578`，type1/maxCnt0、level140、require_type/value0、type23/slot6、duration/type0、restrict2、ech_type6/typenum6/x6=0；另ech_type0=7/typenum0=20/x0=125、kind10。它是无时效普通装备，但非“零附加”记录；穿脱触发option/synergy和宠物属性刷新，不应用5910的零附加profile冒充兼容。

若root采用这条成功对照，需fresh确认arlen角色、源装备完整记录与首空背包后，正常逐步**脱9004→穿6162→脱6162**；如要恢复原装，再单独明确穿回9004，每一步均等本步服务器完整结果。按T175历史未改布局，第一次脱9004的首空为19；6162穿上清背包5；随后脱6162回首空5；恢复9004则源19→装备6。这里不是自动多步宏、不是当前已执行或保证结果。最窄首轮也可仅9004“脱→穿”对照，但要接受其非零附加模型及属性验证。用户最新允许测试服虚拟资产使用，旧“重要装备不可动”文字不自动排除此候选；限制来自实际规则/未实现profile，而非额外审批。

当前合同开发不必等成功样本：专用角色能先验等级限制、取消与意图入口；真实成功样本选择和fresh资产由root调度。本任务不升级角色、不借物、不改库、不操纵掉落、不新增候选盘点。

## 原证据指纹与未证边界

本轮重算四源全SHA与T035/T372一致：

|源|SHA256|
|---|---|
|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|同目录`ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|原`data/script/item.sct`|`57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`|
|原`data/script/h002.sct`|`58a354a3945fa85f65d4f43583c8ec775468c4a1dc8f03c15615550165b1e8da`|
|原`data/script/h001.sct`|`4c7a988defb6502e096d14ec6f78b4801b5c08eee581ae6e15e14a3cce9df6cb`|
|镜像`S_Data/s_item.MYD`（本轮重核）|`73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`|

本轮新增关键机器窗从固定二进制VA读取，end不含：

|范围|用途|窗SHA256|
|---|---|---|
|Z080bcb4e..080bcb8d|角色mask/level/require_type|`b2a322545f8046b46ceb545f05db6b6956df0205d0c55143ba0f74e1aa36cc11`|
|Z080847dd..080847fd|s_hero列29→type0基址+0x64|`25c89ef9e736a5ad2e5e84c357c9abb4bff59775592318f64b954ea68f45a3a4`|
|Z080b3548..080b3593|先加背包、失败不脱、正常reason0|`331987ae9e29c51807d334bb331101adb6b428b6a03611bcfe53a48c8500c36a`|
|C00481895..004818a9|客户端先验等级|`5eae397b19def694d6e9c12bbfdb26f7291bb2d5dc49ef551957f5cfe7de4ed8`|
|C004818c0..004818f3|普通候选首空、不自动交换|`2c9fd53bf542de0d2f3c5093828db3bf802e32371696ad2cb3151813e86b9a7d`|
|Z080bce5e..080bce7f|8A之后的AdditionValue/RefreshHenchData|`c97b7a5159c4ce6a04859d515996327378fc61e2357eb5b40582965326946a79`|
|Z080ac918..080ac98c|已标记出战宠0/1/2最终属性发送|`25eea5dd8c6ea0f4fbb000902cf6927e33c304818676c555a23194b943df39d3`|
|Z08092c09..08092c7a|宠物BC构造并入本人发送队列|`6cdd1332fe90c70341da5262a740310b92acfe834e154fc50ad5dca3266ec633`|

原镜像路径`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`；仅经已有RawExt/Ext3Snapshot读指定静态成员；未摘录账号或凭据。已有协议锚字节和双端dispatch可复用T035机器归档/`tools/research_equipment_basic.py`，本任务不另造重复验证工具。

未证：真实88/89及8A/8B成功包、真实业务拒绝、断线中途恢复、穿脱正常退出保存/重登、当前服务器穿戴配置、Windows实际键鼠/像素行为；9004非零附加及宠物属性完整效果、全时效/特殊槽/覆盖行为亦未由本任务验收。不能把静态源读通过、现有codec测试或旧T175资产持有当作本轮穿脱成功。
