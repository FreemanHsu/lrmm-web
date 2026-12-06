# T014 通用 NPC 对话静态契约

日期 2026-12-06；基线 `790c3f9d00246ccf81dd30a1192778debfe65ac1`。本报告全部新结论为**静态研究**，没有登录、发包、操作角色、控制台、SSH、DB 查询或部署核验。公共工作树同时有主 agent 的修改，不将其归为本任务成果。

## 结论及可实现范围

通用对话为 `A6 + 当前地图NPC索引:u16LE + 选择号:u16LE`，初次选择号固定 1；服务器返回 A7 的首项为正文，后续项为可选择项。选择号是脚本分支号，不是选项序号。关闭为本地 UI 动作，不需要线上包。不能把 9B 特殊服务、原有 057/283 专用传送、另一图像对话路径混成通用 A6。

可先实现完整有界解析、当前可见 NPC 选择、本地会话及只读白名单。不能因为 choice=1 叫“打开”就视为所有脚本均无副作用。纯文本候选是资源 295/脚本 `NPC_QUEST_295`，待主 agent 核对当前部署及地图配置后启用。

## 来源与复现

| 来源 | 路径 | SHA256 |
|---|---|---|
| C 原客户端 | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| CD 客户端反汇编 | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| Z 服务端研究副本 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| ZD 服务端反汇编 | 同目录 `ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| L 脚本目录副本 | `/private/tmp/lrmm-pets.a88Xku/script` | 下面定义的目录清单哈希 `7db0a0d984eb415f387e4cdb2b0b95b288e8a10995fd5e11426d38578e8c8cb9` |

既有 `docs/evidence/current-server-fingerprint.json` 证明当时运行映像等于 Z；本任务未重验运行状态，也**不从映像一致推导 Lua 或 NPC 配置一致**。原目录另找到 `猎人MM/猎人mm单机版服务端1707版.rar` 及 `server-test/original/CentOS/*.vmdk`，本轮不重新解包/挂载，不声称已建立 L 与原归档的字节溯源。临时副本清理后需恢复同 SHA 来源；下文保留关键源码与地址，交付不只依赖临时目录。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --scripts
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --manifest
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --excerpts
```

工具纯标准库，复用已审核的 `research_inventory.virtual_read`，不导入网关配置、不执行 Lua、不写文件。检查四个 SHA、ELF 分发表、客户端 A6 指令、脚本加载字符串、合成请求及解析失败向量；可覆盖四个源路径及 `--script-root`，哈希不同直接失败。`--manifest` 输出每个 `.lua` 的 SHA；目录清单以文件名 Unicode 排序，每条 `UTF8(filename + NUL + lowercase_sha256 + LF)` 拼接后 SHA256。字节码中的符号仅作索引，非函数可达性证明。

## 精确线上字节

所有格式指 `GameClient.send(body)` 的解密正文，不含已有协议封装/加密/序号。

| 包 | 正文 |
|---|---|
| 请求 | `a6 npc:u16LE choice:u16LE`，恰好 5 字节 |
| 响应 | `a7 npc:u16LE count:u8`，后跟 count 组 `id:u16LE text:NUL终止字节串` |
| 系统消息 | `f3 message_id:u16LE argc:u8 args[argc]:u16LE`，此服务端最大 argc=10；没有 npc/request_id |

`npc` 为当前地图实体索引 **0..63**，不是 resource，也不是打包后的 kind/id。Z `MakeNewNpcPacket@080ce6d0` 把 `npc+4` 放进实体索引、`npc+2` 放进资源号；`onQuest` 以 NPC 数组索引定位，再用资源号拼接 `NPC_QUEST_%d`。因此资源295不可以写进A6的npc字段。`request(63,256)` 合成向量 `a6 3f 00 00 01`，未发送。

证据：C `4609b0`（`4609e5`写A6，`460a0a/460a1b`分别AddWord）；Z jump table `0812cdd8 + 4*(A6-3F)`→`080889f6`→`HZC_Request_NPC_Quest@080dcc70`，`080dcc89/93`分别ExtractWord。9B分发表→`0808896c`→`HZC_Request_Npc_Contact@080dfd10`，后者两次ExtractByte。已排除旧报告错关联。

初次联系：C `49273f–492748`、`480aef–480b01`明确传1。后续：C `486846`读取 `[19f691e + selected_index*2]`，即 A7 的第 `selected_index+1` 项 ID，传入同一发送函数；type51通过 `4868cc/486898`两级跳表到`486821`。绝不能用按钮位置+1代替返回 ID。

关闭：A7接收`40fed0`读取项；`410032–410088`给单正文生成关闭文本，或在选项后附加关闭文本。菜单处理`486109–486132`先识别最后一行，调用本地`4038e0`关闭后退出，**不调用4609b0**。关闭不发choice0，不等关闭ACK。服务端收到choice0也不执行脚本，而走`080a0c75`错误记录、无A7；这不是取消事务的协议。

继续：通用A7没有独立“继续”opcode。服务器返回“继续/下一页”项时按该项ID再次A6。首项ID应保留为原始数据以便复审，但本轮**不赋予通用继续语义**；`48fddc`虽会发送`19f691c`首ID，其对应`46e760`另一图像对话路径，不能套入A7→`46e420`菜单。当前`entry.npc_dialog`丢首ID是信息损失，尚无证据证明因此损坏通用继续。

## A7 解析边界

Z `onQuest@080a0b85–080a0bef`构造A7，count来自`CQuest::doQuest`正返回值，逐项AddWord/AddString；C `40fef2/40fefd/40ff52/40ff79`分别读取word/byte/word/NUL字符串。C `451720`证实终止符是NUL，不是长度前缀；中文按现有GB18030替换解码。文本按纯文本展示，不执行HTML或脚本。

- count是正文和选项的总数；count=1是只有正文；count=0结构上可解析，但此`onQuest`正常路径不会发送0项（doQuest返回0直接无包），不可将空A7当成功或关闭ACK。
- 必须先检查4字节头、每个2字节ID、NUL终止、全部消费无尾字节；count不可以控制越界读取。错误字符串解码可替换字符，但缺失终止符必须失败。
- Z `080a0c40`检查构造后正文长度≤1000；超过时重建1项/ID0的错误文本A7（`080a0ce9–0d55`）。`XPACKET::Clean@080cc790/AddByte@080cc7d0`证实此长度不含封装头。建议此已核验入口接收正文总长4..1000，超长报告协议异常，不直接套用当前每串2048作为全包范围。
- C预留10个word ID、正文1024字节、分项128字节间隔（`40ff08–40ff76`）；它没有完整安全边界，不能复制其越界行为，也不能把128/10断言为服务器协议硬上限。网页可按总长有界解析全部u8计数，超过已审核菜单数量时只展示并禁选。工具采用此策略而未编造count≤10的线上约束。
- 不按text关键词批准经济选择；保留 `items[0].id/text`及后续全部原始ID。重复ID或0选项可展示，但应禁用歧义/未审核提交；不能自动补出缺失选项。

## 服务器条件、静默返回及F3

| 静态路径 | 结果 |
|---|---|
| `080dcc98` npc>63 | `Make_ZC_Disconnect(client,1,7,7)`，不是普通拒绝；禁止实服探测 |
| `onQuest 080a0ab5–0ac3` NPC active字节为0或内部type不为51/52 | 静默返回；服务器type52可达，但原客户端上述type51菜单分派不覆盖52，不能宣称两者UI完全相同 |
| `080a0ad2–0afd` 距离>16 | 静默返回；`xGetTileDistance@08090ee0`是`max(abs(dx),abs(dy))`，不是欧氏距离；16可通过 |
| `080a0aff–0b10` choice=0或资源号=0 | 记录错误，不执行doQuest，无A7 |
| `080a0b41/0b63` | 记录NPC索引/资源，调用脚本；不要求先收到过某个菜单，不核验choice属于刚才选项 |
| `doQuest@080721c0`缺函数/执行失败；脚本返回0 | 缺函数或0无A7，失败记录错误；不等于“没有副作用”，脚本可能在返回0或报错前已经改变状态 |
| 构造消息项失败、错误日志路径 | 可能无A7；超1000正常完整结果则替换错误文本，不能把收到A7等同于业务成功 |

`Handle_Client_Packet@08088330`还要求客户端内部state=4才进常规派发（`08088441`）；state=3只收69入图确认。A6在内部client+`1d8a5`==3时被过滤（`0808857a/0808862e–8680`），或client+`1af43`==1时被静默过滤（`080885a7`）。本轮未确定这些字节业务名，不称为死亡/交易/坐下。`onQuest`本身不额外读hero+`b8`或`1aed7`。前端仍应要求ready、稳定位置及无已知冲突操作，属于本地安全策略。

服务器onQuest未检查网页可见集合，也没单独调用`IsValidNPC`或检查NPC+e0服务状态；它使用同地图NPC数组及距离。网页必须以当前可见kind5实体建立身份，移除/切图立即失效，不能因服务器可能接收就允许远程索引调用。当前057专用代码的12格是本地保守值，非A6服务端阈值。

F3由`MakeSystemMsg@080cec10`生成，argc超过10截为10；argc=0是4字节正文。它广泛用于战斗/物品/特殊NPC服务，**不是A6专属拒绝ACK**。本轮读到的A6处理器、onQuest以及doQuest没有直接发送F3路径。特殊NPC复活/合成等`080dfa09/080e1c7d`有message_id=9的F3，但不可移植为A6拒绝码。不为F3 code9或其他号码杜撰用户文案；解析并记录已审核系统文案或编号，若与pending同时出现，只能“收到系统提示，操作未确认”，不能归因、判成功、自动重发或回滚资产。

9B→`XNPC::Contact@080cab00`调用`SendCheckValidNpc`，其校验失败/服务状态可产生`52 00 npc:u8`（`080c9353`），正常构造9C及不同服务子数据。该系统与A6的51/52脚本对话不同；不以9B作为A6无响应后的自动回退。

## 脚本启用范围与安全候选

Z `CreateScriptManager@080e8eb2`传`script`；`CScript::readScript@08074320`逐个readdir，忽略目录、仅匹配小写后缀`.lua`（常量`0812b2a6`），`loadScript@08074290`交给Lua加载。`doQuest@08072228`使用`NPC_QUEST_%d`（常量`0812b0ff`），实参为角色索引和choice；文件名中的数字不是权威函数号。因此带中文名的.lua同样可加载；源码与已编译Lua字节码都需审核，不能只grep明文源码作启用清单。

L目录125个.lua：106个Lua5.1字节码、19个源码。字面名称索引681个不同`NPC_QUEST_201..1610`，**不是连续区间、不是681个当前可交互NPC**。64个字面函数名在`quest554_守护石像.lua`与`quest616.lua`重复；此加载器未排序readdir，不能凭文件名决定最终覆盖者。本轮不执行Lua、不自动反编译所有脚本，不把字面常量出现视为安装/可达证明。当前部署目录、启动加载成功、NPC资源及地图放置仍由主agent核对。

副本中可见的调用类别包括任务/开关（StartQuest/EndQuest/AddSwitchCount）、物品与货币（AddItemCount/AddMoney）、宠物（AddHench）、角色属性（AddSkillPoint/AddHeroExp）、地图（MoveZone/SetReviveZone/SetReturnTimer）。这些是静态风险分类，不能由某脚本含Get*就认定它只读，也不能由当前分支返回菜单就认定后续分支只读。`quest46_移动能手和原PC传送--OK.lua`为字节码，SHA `cd6563c96eb83efd9da579aa66b595ca002dfe94db1fd71c1aad542e0b4c9918`，本轮不扩大既有283传送许可。

候选一：资源295，客户端`data/script/N0295.sct`解密行为 `295 杰里西 23 5 0 51 0`，原文件SHA `b30446aa1063e4d07fdf06e680f378934db0a8a12b55e19376eba03b2aaeeea6`。L/`任务quest_220.lua` SHA `1716eae73117663d47928465c18e5e59ddc5ed8edf504e297615f13eb1a95c73`，首个函数完整分支如下（GB18030解码，行1–8）：

```lua
function NPC_QUEST_295(cnum,reqNumber)
    local req = reqNumber
    if req == 1 then
        return 1, 0,"几个星期前，一群怪物袭击了女神的神殿，抢走了供奉的圣物（祝福的项链、女神的腰带、精灵的戒指）。请你帮助我们找到我的宝贝。你到米格瑞塔东海岸找警卫队长埃克特(X:127 Y: 161)。"
    end
    return 0
end
```

该函数没有外部函数调用；对choice1仅返回正文，预期A7 count1/id0，随后本地关闭。这是最小候选。文本里的127,161是**另一个NPC的提示坐标**，不是295的位置；不能据此导航295。

候选二（较弱）：同一源码行10起`NPC_QUEST_263`在req1分支只调用GetSwitchCount并返回正文或菜单，调用与返回之前没有写操作；资源263客户端名埃克特，`N0263.sct` SHA `1eb6f7ef150ee2a6084f919b66e4b72bbc1bff6a91492e59e7763ba37f6eb877`。其req12开始任务并写开关，req2有任务结束/开关写入，因此最多批准**打开choice1→展示→本地关闭**，禁止点击其他项。首选295。

两候选都需在启用前：核对当前部署对应整个文件SHA、是否存在同名函数覆盖、NPC配置type/资源/地图位置；从当次权威可见kind5实体拿npc索引；稳定坐标≤16（可保守12）。只有二进制相同不足以放行。无法核对则保持离线展示能力，不随机试全NPC。

## 建议网关会话契约（本地策略，非线上新增字段）

1. 打开意图携带`epoch, request_id, npc_key, expected_resource`；网关锁内检查ready/client、当前地图kind5/0..63、资源匹配、稳定移动已确认、距离和动作白名单。choice1由网关构造。不要开放任意浏览器choice。不得从地图缓存/文本名字取索引。
2. 单个pending在await send前设置，记录epoch/连接引用、NPC索引/资源、request_id、本地dialog_revision及所选分支；请求ID去重。HTTP“已发送”不代表成功；任何发送异常视为可能已发出，不自动重发。
3. 只有同epoch同连接、当前可见同资源同NPC且与唯一pending匹配的完整A7才能发布新菜单；替换整个菜单并增加revision。无pending/错误npc/旧连接A7可诊断但不激活可点击会话。A7没有事务ID，不能证明对经济动作成功。
4. 选择携带revision和返回的非零id，锁内重验归属且仅允许独立审核分支。发送即使旧菜单失效；双击、过期revision和重复HTTP不能再次A6。普通“继续”也经过同样选择流程。
5. 关闭只清本地会话，绝不发choice0/9B/未知取消包。关闭不撤销已发请求；pending仍应隔离其迟到A7，不因关窗解除经济结果未知。关闭已完成的纯只读295对话可以安全再次手动打开。
6. 超时是本地“未收到对话”，不是拒绝ACK。脚本可能返回0或已经改变世界；不自动重开/重选。超时或发送异常后，因为同NPC迟到A7无法与新请求区分，保守隔离该会话到新epoch，不在同epoch立刻重发。没有发现通用请求对话同步/取消事务的包。
7. 断线、重连、切图、NPC移除/身份变化立即失效会话与旧revision；旧意图不重放。新epoch必须重新入图ready、权威可见及位置确定后由用户新意图打开。超距/移动中可本地关闭或禁选；不能让网页预测终点通过检查。
8. 通用选择以后可能消费/传送/奖励，必须与背包/药品/拾取及未知经济结果互斥，消费结果由权威包和后置条件确认。当前研究只批准候选级只读契约，没有实现经济选项通用确认。

## 已验证与未验证

已完成四SHA/分发表/静态常量/合成大小端及边界检查，脚本目录清单匹配、候选源码提取；`--excerpts`可重打印上述关键地址，未输出认证信息。仅新增本报告、研究工具及T014交付单，没有修改公共代码/缓存/总状态，没有提交。

待主agent：部署Lua与NPC配置一致性、候选实际地图/可见性、F3系统文案映射、type52专属客户端行为、其他脚本分支、经济后置条件、真实无响应/恢复验收。原客户端菜单关闭无包有静态依据，未做实服抓包；当前候选没有新实服测试。不得把这些未知写为已完成NPC系统。

## 补充核查：111资源281的choice1

主agent随后提供现服只读配置结果 `var/t014-npc-configuration.json`，SHA `cb36909d648b7596d61b259d655ec66757ee1360fb9d3133cd1b0be46511e1c2`；字段顺序结果 `var/t014-npc-schema.json`，SHA `4e169c348ebc9a6ab20990bd0d5fcb22b8e12e99d2f8de1c7a7eeb243e2ffe2d`。本研究只读取这些已生成文件，没有运行查询。相关行摘录：

| resource | DB type | 地图/(x,y) | 本地客户端SCT第6列 |
|---|---:|---|---:|
| 281 莫纳斯 | 51 | 111/(133,89) | 51 |
| 271 沃普 | 52 | 111/(154,106) | 51 |
| 295 杰里西 | 52 | 57/(159,162) | 51 |
| 263 埃克特 | 52 | 17/(202,164) | 51 |

281位于L/`quest41_传送猪和GP场传送.lua`，SHA `4dabc8e6db928c6918d1f1676d9fd3faeb16ef5e21f2f7d5a0d7c857e02b81ae`。不是按文件名猜测：工具读取Lua5.1头`1b4c75615100010404040800`、主chunk的CLOSURE与SETGLOBAL，定位`NPC_QUEST_281`为子原型11，文件偏移`0x2f5d`，调试行277–301。工具只解码字节，不运行chunk。

choice1路径的关键指令（PC从1计数；R1=reqNumber，R0=cnum）：

```text
PC01 MOVE R2,R1
PC03 EQ A=0 B=R2 C=K0(1)   ; req==1时跳过紧随JMP
PC04 JMP -> PC38            ; 非1进入其他分支
PC05 LOADK R5,7             ; 总消息项数
PC06 LOADK R6,0             ; 正文ID
PC07 GETGLOBAL R7,"GetHeroName"
PC08 MOVE R8,R0
PC09 CALL R7 B=2 C=2        ; 唯一调用：取角色名
PC10..35 GETUPVAL/LOADK/CONCAT  ; 正文与六项文字
PC36 RETURN R5 B=16         ; 返回15个值=1个count+7对id/text
PC66 GETUPVAL R5,moveuserto ; 不在choice1已RETURN路径上
PC69 CALL R5 B=3 C=2        ; 其他选择的传送helper
```

因此该副本**choice1只读角色名并返回菜单**，没有物品、GP、任务开关或移动写入，也不先检查传送戒指/扣钱再显示菜单。Z `GetHeroName@080746d0`只从角色记录复制12字节名字并`lua_pushstring`；其内部未调用资产或任务写入。副本直接SETGLOBAL/源码赋值检查没有发现GetHeroName重绑定（未将此有限检查冒充任意动态代码证明）。

预期A7为count7、正文ID0、选项ID2..7，目标文本顺序：贝赫鲁、黑尔斯波、米格瑞塔、马吉利塔、罗林克斯平原、鲁狄斯。正文由角色名加欢迎文本拼接，提到传送戒指和每次500GP；菜单出现不能当作扣钱或传送成功。选择2..7映射目标60/63/59/57/50/67后调用moveuserto；该helper原型偏移`0x46c`、调试行13–33，包含GetItemCount/GetMoney/**AddMoney/MoveZone**。此次**只将choice1→展示→本地关闭作为安全候选，不批准任何传送项**，不把较小选择号或“返回”文字当无副作用。

客户端 `N0281.sct` SHA `e3aec87ca9443353c207920e415d77560d376b1ad9db2f1b8539ba1d7387e322`，解密`281 莫纳斯 28 5 0 51 0`。部署脚本SHA/重复函数核对由主agent进行；本补充不重复核对实服。原研究工具新增可复现命令：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --quest281
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_dialog.py --quest281 --excerpts
```

两个命令已通过。输出原型位置、常量、upvalue名称、逐条PC与源调试行；校验choice1分支仅一次GetHeroName调用、RETURN数量、不含SETGLOBAL/SETUPVAL/SETTABLE、helper外部函数集合，未执行Lua。`--excerpts`新增本节加载/字段/分派地址。

## 补充核查：服务器type52与客户端菜单type的关系

**这是两个独立数据来源的分类值，不能把DB的52直接代入客户端分派表。** 已确认端到端字段读取，不再把服务器52→客户端51当作未解释的线上字段宽度或二进制版本差异；但51/52服务端业务细分的完整含义仍未命名。

服务端链：主agent字段顺序表第3列为type。Z `LoadSNpcData@08080800`使用`select * from s_npc`，`080809d0/09df`读零基列2，`080809eb`直接写`S_NPC+0x11`。`X_ZONE::MakeMyNpc@080d51d0`于`080d524d/5251`直接复制到`XNPC+6`，没有52→51归一化。`onQuest@080a0aba–0ac3`读取该字节，减51后要求≤1，故51和52都进入**同一A6脚本处理路径**；这不是9B专有type。当前数据库值只有在本次进程按该配置加载时才代表对象内存，本任务不检查服务器内存或自动重载。

客户端链：C `4215bc–4215df`遍历本地N####.sct，记录步长0x4c8，资源1名称缓冲起点0x63756c，因此资源0基址为0x6370a4。`42165d–4216dd`依次解析ID/名字/图形号/后续byte字段，第6列经atoi直接写`record+0x40`即`0x6370e4 + resource*0x4c8`。295/263/271的这个值均为51，不是从服务器同步过来的52。

网络链：Z `MakeNewNpcPacket@080ce6d0`和`MakeNormalNpcPacket@080ce9b0`只传打包kind/index/direction、resource/budget、状态/坐标等，并未传`XNPC+6`分类字节。A7同样只带NPC索引与消息项。C在`49272a`决定初次请求，在`46e4a0`接收A7建立菜单，在`486174`分派菜单，均按实体resource查**本地**0x6370e4字段。

于是要区分两种情况：

- **当前295实际组合：服务端type52 + 客户端type51。** 静态代码支持初次A6(choice1)，服务器52通过onQuest，返回A7按客户端51展示菜单及本地关闭。此前纯正文脚本的结论本身没有被DB52否定，但只有部署文件匹配且实际实体可见/配置已加载时才可作为运行候选；本补充未把295标成已验证通用入口。
- **假设客户端本地资源字段也为52。** `49272a`的>50仍会发送A6；`46e4a0`的>50允许显示A7，但`48617b/48617e`做type−2≤49，52会越界跳`486866`。该路径仅selected_index=0时本地关闭，其余非关闭项无A6；菜单最后的关闭项在更早`486109–486132`仍正常关窗。即“客户端type52完整可选菜单”并没有静态支持，不能给这个未知场景套上51分支。这里是假设分派说明，不是声称当前295运行该路径。

所以实现白名单应分别记录`server_type`和`client_menu_type`及来源，不能仅以DB type52排除所有A6，也不能仅以type51/52都能被服务器接收就开放所有分支。资源281两侧均51且choice1字节码已确认，只读展示测试更直接；资源295仍保留纯正文候选，但必须采用主agent当前部署/配置核对结果。
