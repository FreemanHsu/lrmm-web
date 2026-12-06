# T011 · 3704 角色 HP 药水使用契约

状态：**待验收，仅研究交付**。基线 `688a40cf16e91117f9b97265ca8b126da77191cf`；2026-12-06；macOS / Python3。子任务仅读取原 EXE、反汇编、静态表快照和已有项目代码，未联网、登录、发包、消耗、制造受伤、改库、改公共代码或提交。

结论：3704 为 `type=2`、`equip_type=0` 的即时属性消耗品。实际使用表是 `s_ItemEffectiveData` 的 `(effective_type=1, effective_sub_type=10, effective_value=65535)`。在本服务端代码路径中，角色 HP 加值先饱和到65535，再夹到角色最大HP，随后源槽减1。**满 HP 不拒绝，仍发送同值 HP 刷新并消耗1。** 因此网页可先实现仅3704、仅角色、单次使用、本地满HP保护和权威状态确认；不能上线通用“type=2均可使用”，也不能承诺服务器满HP拒绝。

## 证据级别与同一性

- 原客户端 `MixMaster.exe`：独立确认 `84 slot:u8 03` 发包和本地按物品ID的延迟管理。客户端物品资源只用于名称、类型、延迟、说明，不能当服务端回复数值。
- 带符号 `ZoneServer`：控制流和算术静态证据。原路径 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，反汇编同目录 `ZoneServer.asm`；主agent已核验现服两个运行进程及部署EXE哈希与该副本相同，见 [current-server-fingerprint.json](../evidence/current-server-fingerprint.json)。这提高静态代码归属可信度，仍不是实际药水请求/响应验收。
- 离线静态数据来自 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 内 `/var/lib/mysql/S_Data/` 的四个白名单文件。只读读取ext分区，未挂载/启动镜像，未读取账户表。哈希以提取出的表字节为单位，不假称整块8.7GB镜像已哈希。
- 主agent于 `2026-12-06T13:33:36.803228+00:00` 对现服仅3704执行SELECT，结果与下面使用的静态配置一致：[t011-hp-item-server-data.json](../evidence/t011-hp-item-server-data.json)。这是主agent的只读核验，不是子任务联网；查询时点不证明未来数据库不变，也未读取运行进程内已经加载的表内存。
- 历史槽18×988仅用于合成例；本轮不读取实时角色状态，不能将它写死为未来请求参数。没有真实84使用样本、药水拒绝样本或持久化通过记录。

## 表字段及准确解释

客户端 `data/script/item.sct` 经既有 `crypt(bytes,123,TABLE[500])` 解码；零基列如下：

| 列 | 3704值 | 证据/用途 |
|---|---|---|
| 0 / 1 | 3704 / HP补充药水 | 唯一白名单ID/名称 |
| 4 | 141047 | 图标，不参与使用语义 |
| 7 / 9 | 999 / 2 | 最大堆叠/类型；原加载器00425e21/00425e56 |
| 22 | 消耗道具@@HP全部恢复 | 文案，只作交叉印证 |
| 26 | 0 | 加载至 `item*0x538+0xd2eaf8`，0042606d；本地延迟毫秒 |

服务端 `LoadSItemData@08080f50` 从 `s_item` 获取字段并存入184字节结构：

| 字段 | 值 | 结构偏移 / 读取位置 |
|---|---|---|
| type | 2 | +0x31 / 08081138；选择可消耗使用路径 |
| maxCnt | 999 | +0x32 / 08081158；堆叠上限，**不等于一次使用量** |
| require_level | 0 | +0x38 / 08081173 |
| require_type / require_value | 0 / 0 | +0x39 / +0x3a，08081193/11ad |
| equip_type | 0 | +0x3c / 080811ce；避开持续生效物品管理路径 |
| duration_type | 0 | +0x82；避免时效分支 |
| restrict_type | 262 (0x106) | +0x86；IsRestrict(n)=(value>>n)&1，08064330 |

`s_item` 旧列 `ech_type0=1, ech_typenum0=10, ech_x0=32767` **没有在此加载函数作为效果读取**：字段索引17之后直接读取39 (`08081283→080812a1`)，跳过18..38整组旧ech列。随后 `08081435–080815c7` 另查询 `s_ItemEffectiveData` 并 `SetEchData`。3704该表仅一行，type=1、subtype=10、value=65535；全文件哈希固定后的范围提取见附录。不能把32767误作回复量。

该effect表的 `effective_type=1` 是属性效果类别，`effective_sub_type=10` 是HP索引；和 `s_item.type=2` 是不同字段。加载器 `080815a7 cwde` 将低word作short传入，`SetEchData@080657f9` 保存原16位；使用处 `080bea63 movzx eax, word [eax+2]` 又按无符号读，因此65535在这里不是“减1”。

本轮只允许ID3704。只有逐条核对 `type=2/equip_type=0`、仅effect类别1/subtype10、非时效、要求/限制相同、数值合法、无类别5/6等额外副作用后，其他ID才能列为同机制；未提供其他ID白名单，不扩宠物/箱子/卷轴/合成。

## 请求、回复和消耗

解密正文为 `84 slot 03`，共3字节。slot是当前源槽0..79；03是角色，不是背包类型。没有数量、item_id、事务ID。历史槽18的**未发送**合成向量为 `84 12 03`。

原 EXE `0046cf48/61/72` 分别写opcode、slot、target_kind，均调用AddByte；`0046cf7c`仅kind4多写word，本任务禁止kind4。服务端 `HZC_Request_Use_Pocket_Item@080e0410` 按相同布局解析；非法slot>79或kind>4走Disconnect(1,7,7)，必须本地拒绝，不用线上探测。

角色3704正常路径：

1. `080bd797–080bd90d`：type2且kind3进入 `080bdfe6`。
2. 角色要求与死亡条件通过后，GetEchData(6)为空；equip_type0避开持续道具；GetEchData(5)为空；`080be9f7` GetEchData(1)得到HP效果。
3. `080bea57–080bea8a` 读取 `hero+0x66` 当前HP与effect值65535，调用 `LimitWord`、`SetAsyncSTS(10,...)`。
4. `LimitWord@080904f0` 对本例非负加法返回 `min(hp+65535,65535)`；`SetAsyncSTS@0809c800` 再取 `min(result,word(hero+0x6a))`。所以正常条件下 `new_hp=max_hp`，实际净回复为 `max_hp-old_hp`，不越上限。
5. `SetAsyncSTS`先调用SendPartyHP（可能额外有队伍消息，未在此扩展），再将HP写回，并排入 `bd 03 0a hp:u16LE`。不是“回复量包”，是绝对HP。满HP时也发送同值。
6. `080bea9d→080be8b1→080bda78→080bdbc8`，`080bdbe1`固定数量1、bool=false调用 `RemoveMyPocketItem`。`080a72bf`扣1，剩余>0发 `85 slot 01 record12`，剩余0清占用并发 `85 slot 00`。无通用成功ACK。

**静态预期排队顺序：HP的0xbd → 源槽0x85**（可能夹杂其他消息）。只可称预期，尚未通过真实药水包证实。0x85模式1为完整槽记录替换，模式0为空；现有gameplay解析器已支持。0x68是全量权威快照，不是此次使用ACK。

## 冷却、状态、满HP与拒绝反馈

| 条件 | 静态行为 | 网页可否精确判断 |
|---|---|---|
| 满HP | **继续回复同值并消耗1**，HP路径不比较old_hp与max_hp | 当前权威HP可做本地保护，见精度段；不称“服务器拒绝” |
| 源槽空/数量0 | `080bd61c–62c`静默返回；数量0会清内部occupied，无刷新 | 使用新快照可本地阻止；竞态仍按未知结果处理 |
| 地图表flags+0x28含0x08 | `080bd5fa→640`系统消息ID5 | 消息正文 `f3 05 00 00`；只表示系统提示，不具事务ID |
| 不满足要求等级/角色类型 | `080bd6a8/080bd8c5`静默返回；3704要求均0 | 可本地查level，但不能编造其他未同步状态 |
| hero+0xb8>2 | `080bd6c1`静默返回 | 内部状态业务名称未定，不随意标为交易/战斗 |
| hero+0x1d839不为0或3 | `080bd6ce→080bd8b6`静默返回 | 当前网关未同步该完整状态 |
| 角色死亡 | `080bdffb`restrict bit4必须与dead==1匹配；3704bit4=0，dead时静默返回 | +0x1aed7在 `XHERO::Dead@080accfc`置1，已确定死亡标志；UI HP=0时阻止，但HP并非完整死亡状态协议 |
| guild限制bit7 | 此药水262 bit7=0，绕过 | 不需要额外实现其他道具限制 |

原客户端 `0046cf2c→004a2bb0` 按item_id检查待使用延迟表，发完调用 `004a2be0` 登记ID和GetTickCount。`004a2c38–55` 用 `now-start > item.delay` 才移除；IAT `0x51b220`解析为KERNEL32.dll/GetTickCount。3704延迟列26=0，即至少等待后续计时清理，不是服务端宣称的0秒事务完成，也不是可连发授权。该客户端表容量20，拒绝入口不发84。

本服务端3704已遍历路径没有独立计时器比较或冷却消息；不能把同一大函数中其他类型分支的5000毫秒比较套用给药水。结论只限这条执行路径，无实服极限频率/网络限流验收。网页用单pending自然限制频率，不做自动连发或通过耗材测极限。

多数拒绝没有包，因此超时不能确定“拒绝/未消耗”；收到系统提示也不替代资产同步。当前standalone未解析0xf3，不应静默映射为“药水使用失败”或成功。

## u16 HP与65535边界

现有网关保存 `stats[10]`当前HP、`stats[12]`最大HP，0x66初始/0xbc全量均是14个u16，0xbd索引10/12为单值更新。静态代码证明有效战斗HP存于 `hero+0x66` word、有效最大HP存于 `hero+0x6a` word；MakeHeroPacketData `080b4199–080b41d7`、SendRefreshSTS `0809de0e–38`复制同一 `hero+0x52` 数组，没有仅在序列化时压缩或截断HP。Refresh中 `080b2697–26a3`使用LimitWord累计最大HP，`080b288c–2896`将HP夹到最大HP。因此**对已核验此二进制的有效战斗HP域**，可用已接收且有效的 `hp==max_hp` 判定满值；`65535==65535`在这个域同样可判满，不能臆测还有隐藏高位需要补猜。

这不证明未截断的基础属性/数据库数学上限也相等，不应向用户显示“角色真实未封顶HP一定只有65535”。也不消除事件滞后、两项更新分别到达、断线旧快照的竞态。最低实现须区分“已同步有效HP”与未知；未ready、hp/max缺失、hp>max、max=0、换epoch或快照未就绪均不允许发送。如果主agent对现服版本同一性证据失效，65535边界重新列未知，不把本结论套到别的服务端。

离线算术向量：(1,1000)→1000；(1000,1000)→1000且仍消耗1；(65534,65535)→65535；(65535,65535)→65535且仍消耗1。只是模型与机器码的边界核对，没有执行原EXE或真实使用。

## 可实施的最小输入输出与恢复契约

建议新增独立意图 `/api/inventory/use-hp`（尚未实现），输入 `epoch,request_id,source_slot,expected`；expected为当前完整12字节记录对应字段，保持与已集成移动操作一致。目标由网关固定角色3、数量固定1、ID固定3704，浏览器不能提供任意kind/item/count。输出区分 `pending,confirmed,unconfirmed,conflict`；本地未发包拒绝用验证错误。为免误报，confirmed可显示“已消耗1个药水，生命值已同步”；不要仅凭HP变大显示“药水成功”。

1. 在同一request_lock内重验epoch严格整数、ready/world/client、完整源记录、slot0..79、item3704、count1..999及非时效普通属性预期；对可变/未知option、synergy记录首实现不放行。hp/max必须是本epoch已知有效值，`0<hp<max_hp`才开放；满HP本地不发送并提示“HP已满，无需使用”。这是网页节省耗材策略，原客户端/服务器满HP行为另见上文。
2. 复用经济操作全局互斥：有移动、拾取待确认或其他资产操作时拒绝；药水pending期间禁用拾取/移动/装备等入口。请求ID去重，同ID同payload仅返回既有结果，换payload拒绝。达到会话ID上限要求同步/重登，不能驱逐历史后重发。单凭UI按钮禁用不够。
3. 在await send之前建立pending，记录epoch、源完整记录、count、最新HP/max、发送时点、所见相关消息。只发送一次 `84 slot 03`；HTTP成功仅为pending，不乐观扣药或加HP。发送异常可能已写socket，应转unknown并同步，不能直接回滚。
4. 当前epoch发送后收到角色HP的0xbd（或已验证全量stats）及同源0x85，且数量恰好减1（原count1则清槽）、其余稳定属性不变，才确认“消耗已同步、HP已收到”。不要求HP一定增加或最终等于发送前max：受伤、自然回复或属性变动可并发，0xbd也无事务ID。静态预期顺序用于采证，不要求程序死等特定顺序；重复刷新只替换不累减。
5. 仅HP包不能证明消耗，只有源槽减1但缺HP包则只能说明资产变化已观察到，继续等/转未完整确认。若无关自动回复包先到也不能独自完成药水；缺事务ID意味着无法严格归因HP变化由此请求造成。首实服验收选择无并发战斗/回血干扰的自然缺HP状态，才核对净回复量。
6. 0x68全量应立即替换状态；前置记录不变也不能简单断言请求永不生效。超时（例如3秒，本地策略）/异常/槽变化不符/只有半组消息一律保持资产锁，转unconfirmed/conflict。不要把满HP、超时、系统消息文案当已知无消耗拒绝。
7. 受控重连取新epoch和完整0x68/角色stats，由主agent协调现有reconcile机制，旧pending不跨epoch确认、旧请求不重放。新快照可核对源/总量相对操作前差1或不变，只报告观察状态；复合并发时报告归因未知。HTTP `/api/state`只是重读网关缓存，不是服务器全量请求。禁止发送非法84索取刷新。
8. 重连/浏览器刷新后只有权威最新快照驱动数量和HP。药品为消耗品，没有“恢复原988”的补偿动作；恢复是重同步，不是反向造回一瓶。不得改库、购买补数或假装未使用。重新正常下线/登录后的持久化检查仍由主agent单独安排。

## 验收方案（均待实施/实服执行）

- 正常：合成请求严格3字节；本地校验拒绝bool/float/string槽、旧epoch、旧expected、空源、其他item/kind、非ready、HP未知/0/已满； mock核验未发包。标准count>1与count1最后一瓶清槽只做离线包回放。
- 单次实服：主agent重新读取最新状态；仅自然出现的缺HP且允许的普通药水，不由本研究安排受伤；记录发送前完整源/HP/max、一次84及白名单BD/85/68/系统提示，核对净回复与仅减少1、其他资产不变。若当前满HP，验证网页本地拒绝且无84即可，不为追求样本浪费药品。
- 满HP：离线回放同值BD→减1槽更新，验证不会误认为“不消耗”；UI已满必须本地拒绝。真实满HP消耗验收若将来需要由主agent明确排程，当前不声称已执行。
- 拒绝：先离线验证静默无响应、map提示、死亡/状态条件和全量恢复；实际死亡/地图限制不靠非法请求或主动制造危险取得。超时不重发，不虚构精确拒绝原因。
- 恢复：回放BD后断线、85后断线、发包异常、乱序/重复包、切图、浏览器刷新；确保最终全量数量权威、没有旧epoch确认或自动重发。实服故障注入由主agent另行调度。
- 持久化：确认一次消耗后正常退出并重新登录，核对新0x68数量确少1且槽与稳定属性相符；必要只读SQL核物品记录。HP有自然回复/战斗/登录刷新，不把重登后不同HP当作凭空失败；不以SQL修改恢复消耗。

## 已执行离线检查与剩余限制

执行 `PYTHONDONTWRITEBYTECODE=1 python3 tools/research_hp_item.py` 和 `--excerpts`：通过固定EXE/反汇编/四表/SCT哈希、固定3704行字段、精确机器码读取、合成请求和四组边界算术。验证器纯标准库，只读打开文件；不导入bridge/client、不写配置/缓存，不接游戏网络。基线反汇编/tmp文件消失时工具会失败，附录仍保留精确摘录及哈希；不能静默接受替换版本。

剩余：运行内存表是否与查询时数据库相同未直接核验；真实药水BD→85次序、队伍附带消息、状态拒绝、极限频率、实际断线恢复及持久化均未执行；未确认的hero内部状态保持偏移表达。可先按最小契约实现离线模块，真实启用须由主agent完成正常单次验收。

## 精确资源与机器码记录

以下为验证器输出的固定资源哈希、3704行原字节、关键机器码及其SHA-256；地址区间右端不包含。完整指令摘录紧随其后。表偏移是固定哈希MYD的字段起点；不是可用于任意MYD的解析器。工具先验证全文件哈希才按一字节长度解出本行50/6列，字段名顺序来自同哈希FRM。

```json
{
  "baseline": "688a40cf16e91117f9b97265ca8b126da77191cf",
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea",
    "s_item.frm": "33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b",
    "s_item.MYD": "73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348",
    "s_ItemEffectiveData.frm": "b589cb91ece3ed815371042e4896f8c9fd97691fbe13e007dc7b7046757310ed",
    "s_ItemEffectiveData.MYD": "8346dd0a0ccc05160bcb0092ec24ca567a6c8f7be819f460bbbe61534981b11a",
    "item.sct": "57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323"
  },
  "sct_3704": [
    "3704",
    "HP补充药水",
    "0",
    "0",
    "141047",
    "0",
    "0",
    "999",
    "1",
    "2",
    "0",
    "0",
    "0",
    "0",
    "0",
    "0",
    "0",
    "0",
    "0",
    "0",
    "2",
    "0",
    "消耗道具@@HP全部恢复",
    "巧夫博士发现的神秘的泉水做成的HP药水",
    "0",
    "0",
    "0",
    "FFFF00"
  ],
  "s_item_3704": {
    "idx": "3704",
    "name": "HP补充药水",
    "price": "10000",
    "barter_price": "0",
    "rarity": "0",
    "type": "2",
    "maxCnt": "999",
    "require_level": "0",
    "require_type": "0",
    "require_value": "0",
    "equip_type": "0",
    "equip_part0": "0",
    "equip_part1": "0",
    "equip_part2": "0",
    "block_part0": "0",
    "block_part1": "0",
    "roll_spell_idx": "0",
    "roll_spell_level": "0",
    "ech_type0": "1",
    "ech_type1": "0",
    "ech_type2": "0",
    "ech_type3": "0",
    "ech_type4": "0",
    "ech_type5": "0",
    "ech_type6": "0",
    "ech_typenum0": "10",
    "ech_typenum1": "0",
    "ech_typenum2": "0",
    "ech_typenum3": "0",
    "ech_typenum4": "0",
    "ech_typenum5": "0",
    "ech_typenum6": "0",
    "ech_x0": "32767",
    "ech_x1": "0",
    "ech_x2": "0",
    "ech_x3": "0",
    "ech_x4": "0",
    "ech_x5": "0",
    "ech_x6": "0",
    "ech_speed_move": "0",
    "ech_speed_attack": "0",
    "ech_speed_skill": "0",
    "range": "0",
    "duration": "0",
    "kind": "0",
    "rank": "0",
    "duration_type": "0",
    "restrict_type": "262",
    "make_synergy_type": "0",
    "make_synergy_level": "0"
  },
  "effective_3704": {
    "item_idx": "3704",
    "name": "物品名字",
    "effective_type": "1",
    "effective_sub_type": "10",
    "effective_value": "65535",
    "shuoming": "暂无"
  },
  "row_hex": {
    "s_item@202643": "04333730340a4850b2b9b3e4d2a9cbae05313030303001300130013203393939013001300130013001300130013001300130013001300131013001300130013001300130023130013001300130013001300130053332373637013001300130013001300130013001300130013001300130013001300332363201300130",
    "s_ItemEffectiveData@62417": "043337303408ceefc6b7c3fbd7d6013102313005363535333504d4ddcede"
  },
  "machine": {
    "server:080904f0-0809050b": {
      "sha256": "bd10f458fdc3372aae5f87655a1b4ce0f2390b8ea21d94e162070cff2e0fe479",
      "hex": "55b8ffff000089e58b550c03550881faffff00007f030fb7c25dc3"
    },
    "server:080bea47-080bea9d": {
      "sha256": "e164a1256932038567ec1c0e92dff629e8ea0919dfa7c2d35147ad23c3dc8639",
      "hex": "8d049d000000008b4d0803855cffffff0fb6100fb7545152895424040fb74002890424e8811afdff0fb7c0894424088b855cffffff0fb60498894424048b4508890424e891dcfdff0fb68568ffffff83c30139d87faa"
    },
    "server:0809c800-0809c829": {
      "sha256": "6bf051c71dbef4186c668605c94e36297dd827075f5d3629bb5f7fdeb349c86a",
      "hex": "0fb7406a6639c6760289c60fb7fe0fb7c0897c2408894424048b45f0890424e84cf2ffffe929ffffff"
    },
    "server:080bdbd0-080bdbf5": {
      "sha256": "4107feca9a78f9650d78bc077e532467ec02a4d71924484ec44a928f71da78bb",
      "hex": "8b8554eeffff8b5508c744240c00000000c74424080100000089442404891424e84b96feff"
    },
    "client:0046cf48-0046cf7c": {
      "sha256": "a1d884da9bec2aca39c2f6686a1f59b0d7f9ee37290b052d4d47e585bfe1e91d",
      "hex": "68840000008d4c2410c784240416000000000000e85f46feff538d4c2410e85546feff8b9c240c160000538d4c2410e84446feff"
    },
    "client:004a2c38-004a2c55": {
      "sha256": "0f669d41e751add41567fae3f4565e6c5118557dbd167c4904f1c69f72799541",
      "hex": "ff1520b251008b0f8b6f0469c9380500008b91f8ead2002bc53bc2762e"
    }
  },
  "synthetic_request_not_sent": "841203",
  "client_clock_import_0051b220": "KERNEL32.dll/GetTickCount",
  "offline_heal_vectors": [
    [
      1,
      1000,
      1000
    ],
    [
      1000,
      1000,
      1000
    ],
    [
      65534,
      65535,
      65535
    ],
    [
      65535,
      65535,
      65535
    ]
  ]
}
```

```text
8081283:      	mov	dword ptr [esp + 0x8], 0x11
 808128b:      	mov	dword ptr [esp + 0x4], esi
 808128f:      	mov	dword ptr [esp], edx
 8081292:      	call	0x805a800 <CMySQLRes::GetFieldIntData(int, int)>
 8081297:      	mov	word ptr [ebx + 0x83ccfc4], ax
 808129e:      	lea	eax, [ebp - 0x1c]
 80812a1:      	mov	dword ptr [esp + 0x8], 0x27
 808155a:      	lea	eax, [ebp - 0x1c]
 808155d:      	mov	dword ptr [esp + 0x8], 0x2
 8081565:      	mov	dword ptr [esp + 0x4], esi
 8081569:      	mov	dword ptr [esp], eax
 808156c:      	call	0x805a800 <CMySQLRes::GetFieldIntData(int, int)>
 8081571:      	lea	edx, [ebp - 0x1c]
 8081574:      	mov	byte ptr [ebp - 0x421], al
 808157a:      	mov	dword ptr [esp + 0x8], 0x3
 8081582:      	mov	dword ptr [esp + 0x4], esi
 8081586:      	mov	dword ptr [esp], edx
 8081589:      	call	0x805a800 <CMySQLRes::GetFieldIntData(int, int)>
 808158e:      	mov	ebx, eax
 8081590:      	lea	eax, [ebp - 0x1c]
 8081593:      	mov	dword ptr [esp + 0x8], 0x4
 808159b:      	mov	dword ptr [esp + 0x4], esi
 808159f:      	mov	dword ptr [esp], eax
 80815a2:      	call	0x805a800 <CMySQLRes::GetFieldIntData(int, int)>
 80815a7:      	cwde
 80815a8:      	mov	dword ptr [esp + 0xc], eax
 80815ac:      	movzx	eax, bl
 80815af:      	mov	dword ptr [esp + 0x8], eax
 80815b3:      	movzx	eax, byte ptr [ebp - 0x421]
 80815ba:      	mov	dword ptr [esp + 0x4], eax
 80815be:      	lea	eax, [edi + 0x83ccf80]
 80815c4:      	mov	dword ptr [esp], eax
 80815c7:      	call	0x80657e0 <S_ITEM_DATA::SetEchData(unsigned char, unsigned char, short)>
080904f0 <LimitWord(int, int)>:
 80904f0:      	push	ebp
 80904f1:      	mov	eax, 0xffff
 80904f6:      	mov	ebp, esp
 80904f8:      	mov	edx, dword ptr [ebp + 0xc]
 80904fb:      	add	edx, dword ptr [ebp + 0x8]
 80904fe:      	cmp	edx, 0xffff
 8090504:      	jg	0x8090509 <LimitWord(int, int)+0x19>
 8090506:      	movzx	eax, dx
 8090509:      	pop	ebp
 809050a:      	ret
 809c800:      	movzx	eax, word ptr [eax + 0x6a]
 809c804:      	cmp	si, ax
 809c807:      	jbe	0x809c80b <XHERO::SetAsyncSTS(unsigned char, unsigned short)+0xeb>
 809c809:      	mov	esi, eax
 809c80b:      	movzx	edi, si
 809c80e:      	movzx	eax, ax
 809c811:      	mov	dword ptr [esp + 0x8], edi
 809c815:      	mov	dword ptr [esp + 0x4], eax
 809c819:      	mov	eax, dword ptr [ebp - 0x10]
 809c81c:      	mov	dword ptr [esp], eax
 809c81f:      	call	0x809ba70 <XHERO::SendPartyHP(unsigned short, unsigned short)>
 809c824:      	jmp	0x809c752 <XHERO::SetAsyncSTS(unsigned char, unsigned short)+0x32>
 809de0e:      	mov	eax, dword ptr [ebx + 0x52]
 809de11:      	lea	edx, [ebx + 0x52]
 809de14:      	mov	dword ptr [ebp - 0x24], eax
 809de17:      	mov	eax, dword ptr [edx + 0x4]
 809de1a:      	mov	dword ptr [ebp - 0x20], eax
 809de1d:      	mov	eax, dword ptr [edx + 0x8]
 809de20:      	mov	dword ptr [ebp - 0x1c], eax
 809de23:      	mov	eax, dword ptr [edx + 0xc]
 809de26:      	mov	dword ptr [ebp - 0x18], eax
 809de29:      	mov	eax, dword ptr [edx + 0x10]
 809de2c:      	mov	dword ptr [ebp - 0x14], eax
 809de2f:      	mov	eax, dword ptr [edx + 0x14]
 809de32:      	mov	dword ptr [ebp - 0x10], eax
 809de35:      	mov	eax, dword ptr [edx + 0x18]
 809de38:      	mov	dword ptr [ebp - 0xc], eax
 80a72ac:      	mov	edx, dword ptr [ebp + 0x8]
 80a72af:      	lea	eax, [esi + 4*esi]
 80a72b2:      	lea	ecx, [edx + 8*eax]
 80a72b5:      	lea	edx, [ecx + 0x18ac0]
 80a72bb:      	movzx	eax, word ptr [edx + 0x10]
 80a72bf:      	sub	ax, di
 80a72c2:      	test	ax, ax
 80a72c5:      	mov	word ptr [edx + 0x10], ax
 80a72c9:      	jne	0x80a7304 <XHERO::RemoveMyPocketItem(unsigned char, unsigned short, bool)+0xc4>
 80a72cb:      	imul	eax, dword ptr [ecx + 0x18ac0], 0xb8
 80a72d5:      	cmp	byte ptr [eax + 0x83cd002], 0x2
 80a72dc:      	je	0x80a7362 <XHERO::RemoveMyPocketItem(unsigned char, unsigned short, bool)+0x122>
 80a72e2:      	mov	edx, dword ptr [ebp + 0x8]
 80a72e5:      	lea	eax, [esi + 4*esi]
 80a72e8:      	mov	byte ptr [edx + 8*eax + 0x18abc], 0x0
 80a72f0:      	movzx	eax, byte ptr [edx + 0x18aba]
 80a72f7:      	test	al, al
 80a72f9:      	je	0x80a7304 <XHERO::RemoveMyPocketItem(unsigned char, unsigned short, bool)+0xc4>
 80a72fb:      	sub	eax, 0x1
 80a72fe:      	mov	byte ptr [edx + 0x18aba], al
 80a7304:      	movzx	eax, byte ptr [ebp - 0xd]
 80a7308:      	mov	edi, dword ptr [ebp + 0x8]
 80a730b:      	mov	dword ptr [esp + 0x4], esi
 80a730f:      	mov	dword ptr [esp + 0x8], eax
 80a7313:      	mov	dword ptr [esp], edi
 80a7316:      	call	0x809f940 <XHERO::SendRefreshPocketItem(unsigned char, bool)>
 80a731b:      	mov	eax, 0x1
 80a7320:      	jmp	0x80a7324 <XHERO::RemoveMyPocketItem(unsigned char, unsigned short, bool)+0xe4>
 80b2697:      	movzx	eax, word ptr [esi + 0x6a]
 80b269b:      	mov	dword ptr [esp], eax
 80b269e:      	call	0x80904f0 <LimitWord(int, int)>
 80b26a3:      	mov	word ptr [esi + 0x6a], ax
 80b288c:      	movzx	eax, word ptr [esi + 0x6a]
 80b2890:      	cmp	word ptr [esi + 0x66], ax
 80b2894:      	jbe	0x80b289a <XHERO::Refresh()+0xaba>
 80b2896:      	mov	word ptr [esi + 0x66], ax
 80b4199:      	lea	edx, [ebx + 0x52]
 80b419c:      	mov	byte ptr [esi + 0x32], al
 80b419f:      	movzx	eax, word ptr [ebx + 0xb6]
 80b41a6:      	mov	word ptr [esi + 0x61], ax
 80b41aa:      	mov	eax, dword ptr [ebx + 0x52]
 80b41ad:      	mov	dword ptr [esi + 0x33], eax
 80b41b0:      	mov	eax, dword ptr [edx + 0x4]
 80b41b3:      	mov	dword ptr [ecx + 0x4], eax
 80b41b6:      	mov	eax, dword ptr [edx + 0x8]
 80b41b9:      	mov	dword ptr [ecx + 0x8], eax
 80b41bc:      	mov	eax, dword ptr [edx + 0xc]
 80b41bf:      	mov	dword ptr [ecx + 0xc], eax
 80b41c2:      	mov	eax, dword ptr [edx + 0x10]
 80b41c5:      	mov	dword ptr [ecx + 0x10], eax
 80b41c8:      	mov	eax, dword ptr [edx + 0x14]
 80b41cb:      	mov	dword ptr [ecx + 0x14], eax
 80b41ce:      	mov	eax, dword ptr [edx + 0x18]
 80b41d1:      	lea	edx, [ebx + 0x9c]
 80b41d7:      	mov	dword ptr [ecx + 0x18], eax
 80bd5f1:      	movzx	ecx, word ptr [eax + 0x1c]
 80bd5f5:      	mov	eax, ecx
 80bd5f7:      	shl	eax, 0x6
 80bd5fa:      	test	byte ptr [eax + 4*ecx + 0x874f6a8], 0x8
 80bd602:      	jne	0x80bd640 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x70>
 80bd604:      	mov	edx, dword ptr [ebp + 0x8]
 80bd607:      	movzx	eax, bl
 80bd60a:      	mov	dword ptr [ebp - 0x11ac], eax
 80bd610:      	lea	eax, [eax + 4*eax]
 80bd613:      	lea	eax, [edx + 8*eax]
 80bd616:      	lea	edx, [eax + 0x18ab0]
 80bd61c:      	cmp	byte ptr [edx + 0xc], 0x0
 80bd620:      	je	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bd622:      	cmp	word ptr [eax + 0x18ad0], 0x0
 80bd62a:      	jne	0x80bd682 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0xb2>
 80bd62c:      	mov	byte ptr [edx + 0xc], 0x0
 80bd682:      	mov	eax, dword ptr [eax + 0x18ac0]
 80bd688:      	cmp	eax, 0x4e1f
 80bd68d:      	ja	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bd68f:      	imul	eax, eax, 0xb8
 80bd695:      	mov	edx, dword ptr [ebp + 0x8]
 80bd698:      	add	eax, 0x83ccf80
 80bd69d:      	mov	dword ptr [ebp - 0x11a0], eax
 80bd6a3:      	movzx	ax, byte ptr [eax + 0x38]
 80bd6a8:      	cmp	word ptr [edx + 0x22], ax
 80bd6ac:      	jb	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bd6ae:      	mov	eax, dword ptr [ebp - 0x11a0]
 80bd6b4:      	cmp	byte ptr [eax + 0x39], 0x1
 80bd6b8:      	je	0x80bd8c5 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x2f5>
 80bd6be:      	mov	eax, dword ptr [ebp + 0x8]
 80bd6c1:      	cmp	byte ptr [eax + 0xb8], 0x2
 80bd6c8:      	ja	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bd6ce:      	movzx	eax, byte ptr [eax + 0x1d839]
 80bd6d5:      	test	al, al
 80bd6d7:      	jne	0x80bd8b6 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x2e6>
 80bd6dd:      	mov	eax, dword ptr [0x82456cc]
 80bd6e2:      	mov	dword ptr [esp + 0x8], ecx
 80bd6e6:      	mov	dword ptr [esp + 0x4], 0x874f680
 80bd6ee:      	mov	dword ptr [esp], eax
 80bd6f1:      	call	0x80d0480 <CRootZoneMgr::GetGuild(S_ZONE_DATA*, unsigned short)>
 80bd6f6:      	mov	ecx, dword ptr [ebp - 0x11a0]
 80bd6fc:      	mov	dword ptr [esp + 0x4], 0x7
 80bd704:      	mov	dword ptr [esp], ecx
 80bd707:      	mov	word ptr [ebp - 0x119a], ax
 80bd70e:      	call	0x8064330 <S_ITEM_DATA::IsRestrict(RESTRICT)>
 80bd713:      	test	al, al
 80bd715:      	jne	0x80bd8df <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x30f>
 80bd71b:      	mov	edx, dword ptr [ebp - 0x11a0]
 80bda78:      	mov	ecx, dword ptr [ebp - 0x11ac]
 80bda7e:      	lea	eax, [ecx + 4*ecx]
 80bda81:      	lea	ebx, [8*eax]
 80bda88:      	mov	eax, dword ptr [ebp + 0x8]
 80bda8b:      	lea	esi, [ebx + eax]
 80bda8e:      	imul	eax, dword ptr [esi + 0x18ac0], 0xb8
 80bda98:      	cmp	byte ptr [eax + 0x83ccfbc], 0x2
 80bda9f:      	je	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bdaa5:      	mov	edx, dword ptr [ebp - 0x11a0]
 80bdaab:      	movzx	eax, byte ptr [edx + 0x82]
 80bdab2:      	sub	eax, 0x3
 80bdab5:      	cmp	al, 0x1
 80bdab7:      	jbe	0x80be1d7 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0xc07>
 80bdabd:      	mov	ecx, dword ptr [ebp - 0x11ac]
 80bdac3:      	mov	ebx, 0x1
 80bdac8:      	mov	edx, dword ptr [ebp + 0x8]
 80bdacb:      	lea	eax, [ecx + 4*ecx]
 80bdace:      	imul	eax, dword ptr [edx + 8*eax + 0x18ac0], 0xb8
 80bdad9:      	cmp	word ptr [eax + 0x83ccfb2], 0x0
 80bdae1:      	je	0x80bdaf0 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x520>
 80bdae3:      	cmp	byte ptr [ebp - 0x1197], 0x0
 80bdaea:      	je	0x80bdbc8 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x5f8>
 80bdbd0:      	mov	eax, dword ptr [ebp - 0x11ac]
 80bdbd6:      	mov	edx, dword ptr [ebp + 0x8]
 80bdbd9:      	mov	dword ptr [esp + 0xc], 0x0
 80bdbe1:      	mov	dword ptr [esp + 0x8], 0x1
 80bdbe9:      	mov	dword ptr [esp + 0x4], eax
 80bdbed:      	mov	dword ptr [esp], edx
 80bdbf0:      	call	0x80a7240 <XHERO::RemoveMyPocketItem(unsigned char, unsigned short, bool)>
 80bdfe6:      	cmp	byte ptr [edx + 0x39], 0x3
 80bdfea:      	je	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80bdff0:      	mov	dword ptr [esp + 0x4], 0x4
 80bdff8:      	mov	dword ptr [esp], edx
 80bdffb:      	call	0x8064330 <S_ITEM_DATA::IsRestrict(RESTRICT)>
 80be000:      	mov	edx, dword ptr [ebp + 0x8]
 80be003:      	cmp	byte ptr [edx + 0x1aed7], 0x1
 80be00a:      	sete	dl
 80be00d:      	cmp	dl, al
 80be00f:      	jne	0x80bd630 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x60>
 80be015:      	mov	ecx, dword ptr [ebp - 0x11a0]
 80be01b:      	lea	eax, [ebp - 0xa4]
 80be021:      	mov	dword ptr [esp + 0x8], 0x6
 80be029:      	mov	dword ptr [esp], eax
 80be02c:      	mov	dword ptr [esp + 0x4], ecx
 80be030:      	call	0x80654d0 <S_ITEM_DATA::GetEchData(unsigned char)>
 80be035:      	mov	edx, dword ptr [ebp + 0x8]
 80be038:      	sub	esp, 0x4
 80be03b:      	cmp	byte ptr [edx + 0x1d839], 0x3
 80be042:      	je	0x80be606 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x1036>
 80be619:      	mov	edx, dword ptr [ebp - 0x11ac]
 80be61f:      	mov	ecx, dword ptr [ebp + 0x8]
 80be622:      	lea	eax, [edx + 4*edx]
 80be625:      	lea	esi, [8*eax]
 80be62c:      	add	ecx, esi
 80be62e:      	imul	eax, dword ptr [ecx + 0x18ac0], 0xb8
 80be638:      	mov	dword ptr [ebp - 0x11b0], ecx
 80be63e:      	cmp	byte ptr [eax + 0x83ccfbc], 0x1
 80be645:      	jne	0x80be8cc <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x12fc>
 80be9eb:      	mov	edx, dword ptr [ebp - 0x11a0]
 80be9f1:      	lea	ebx, [ebp - 0x84]
 80be9f7:      	mov	dword ptr [esp + 0x8], 0x1
 80be9ff:      	mov	dword ptr [esp], ebx
 80bea02:      	mov	dword ptr [esp + 0x4], edx
 80bea06:      	call	0x80654d0 <S_ITEM_DATA::GetEchData(unsigned char)>
 80bea0b:      	sub	esp, 0x4
 80bea0e:      	lea	ecx, [ebp - 0xa4]
 80bea14:      	mov	dword ptr [esp + 0x4], ebx
 80bea18:      	mov	dword ptr [esp], ecx
 80bea1b:      	call	0x809a2a0 <std::vector<ECH_VALUE, std::allocator<ECH_VALUE>>::operator=(std::vector<ECH_VALUE, std::allocator<ECH_VALUE>> const&)>
 80bea20:      	movzx	eax, byte ptr [ebp - 0x78]
 80bea24:      	mov	byte ptr [ebp - 0x98], al
 80bea2a:      	mov	eax, dword ptr [ebp - 0x84]
 80bea30:      	test	eax, eax
 80bea32:      	je	0x80bea3c <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x146c>
 80bea34:      	mov	dword ptr [esp], eax
 80bea37:      	call	0x804c628 <_ZdlPv@plt>
 80bea3c:      	cmp	byte ptr [ebp - 0x98], 0x0
 80bea43:      	je	0x80bea9d <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x14cd>
 80bea45:      	xor	ebx, ebx
 80bea47:      	lea	eax, [4*ebx]
 80bea4e:      	mov	ecx, dword ptr [ebp + 0x8]
 80bea51:      	add	eax, dword ptr [ebp - 0xa4]
 80bea57:      	movzx	edx, byte ptr [eax]
 80bea5a:      	movzx	edx, word ptr [ecx + 2*edx + 0x52]
 80bea5f:      	mov	dword ptr [esp + 0x4], edx
 80bea63:      	movzx	eax, word ptr [eax + 0x2]
 80bea67:      	mov	dword ptr [esp], eax
 80bea6a:      	call	0x80904f0 <LimitWord(int, int)>
 80bea6f:      	movzx	eax, ax
 80bea72:      	mov	dword ptr [esp + 0x8], eax
 80bea76:      	mov	eax, dword ptr [ebp - 0xa4]
 80bea7c:      	movzx	eax, byte ptr [eax + 4*ebx]
 80bea80:      	mov	dword ptr [esp + 0x4], eax
 80bea84:      	mov	eax, dword ptr [ebp + 0x8]
 80bea87:      	mov	dword ptr [esp], eax
 80bea8a:      	call	0x809c720 <XHERO::SetAsyncSTS(unsigned char, unsigned short)>
 80bea8f:      	movzx	eax, byte ptr [ebp - 0x98]
 80bea96:      	add	ebx, 0x1
 80bea99:      	cmp	eax, ebx
 80bea9b:      	jg	0x80bea47 <XHERO::UseMyPocketItem(unsigned char, unsigned char, unsigned short)+0x1477>
00426050 lea eax, [esp + 0x20]
00426054 push eax
00426055 push ebx
00426056 mov byte ptr [esi + 0xd2e9f3], bl
0042605c call 0x4f8fd1
00426061 push eax
00426062 call 0x4f8f53
00426067 lea ecx, [esp + 0x2c]
0042606b push ecx
0042606c push ebx
0042606d mov dword ptr [esi + 0xd2eaf8], eax
0046cf48 push 0x84
0046cf4d lea ecx, [esp + 0x10]
0046cf51 mov dword ptr [esp + 0x1604], 0
0046cf5c call 0x4515c0
0046cf61 push ebx
0046cf62 lea ecx, [esp + 0x10]
0046cf66 call 0x4515c0
0046cf6b mov ebx, dword ptr [esp + 0x160c]
0046cf72 push ebx
0046cf73 lea ecx, [esp + 0x10]
0046cf77 call 0x4515c0
004a2bb0 mov edx, dword ptr [ecx + 0xa0]
004a2bb6 push esi
004a2bb7 xor eax, eax
004a2bb9 test edx, edx
004a2bbb jle 0x4a2bcb
004a2bbd mov esi, dword ptr [esp + 8]
004a2bc1 cmp esi, dword ptr [ecx + eax*8]
004a2bc4 je 0x4a2bd6
004a2bc6 inc eax
004a2bc7 cmp eax, edx
004a2bc9 jl 0x4a2bc1
004a2bcb inc edx
004a2bcc cmp edx, 0x14
004a2bcf setle al
004a2bd2 pop esi
004a2bd3 ret 4
004a2bd6 xor al, al
004a2bd8 pop esi
004a2bd9 ret 4
004a2bdc int3 
004a2bdd int3 
004a2bde int3 
004a2bdf int3 
004a2be0 push esi
004a2be1 mov esi, ecx
004a2be3 mov eax, dword ptr [esi + 0xa0]
004a2be9 mov ecx, dword ptr [esp + 8]
004a2bed mov dword ptr [esi + eax*8], ecx
004a2bf0 call dword ptr [0x51b220]
004a2bf6 mov edx, dword ptr [esi + 0xa0]
004a2bfc mov dword ptr [esi + edx*8 + 4], eax
004a2c00 inc dword ptr [esi + 0xa0]
004a2c06 pop esi
004a2c07 ret 4
004a2c38 call dword ptr [0x51b220]
004a2c3e mov ecx, dword ptr [edi]
004a2c40 mov ebp, dword ptr [edi + 4]
004a2c43 imul ecx, ecx, 0x538
004a2c49 mov edx, dword ptr [ecx + 0xd2eaf8]
004a2c4f sub eax, ebp
004a2c51 cmp eax, edx
004a2c53 jbe 0x4a2c83
PASS: pinned static inputs and synthetic arithmetic; no live action or file output.
```
