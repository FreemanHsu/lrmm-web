# T035 基础角色装备穿脱：静态协议与最小实施输入

状态：**待验收，仅静态研究**。2026-12-06；任务基线 `27a79ff`；macOS、本地 Python 3。只新增本报告、`tools/research_equipment_basic.py`、交付说明。未联网、登录、访问网关/控制台/进程、修改游戏资产/配置、写缓存或提交。现有 11 件装备和六只宠物均未操作。

结论：普通角色穿上请求是 **`88 pocket:u8 equipment:u8`**，脱下是 **`89 equipment:u8`**。`84` 是另一条物品使用路径，不能代替穿装备。脱下请求**不携带目标背包槽**；普通非堆叠物品由服务器选择首个空槽。成功必须观察背包与自己的装备状态两侧；当前网关没有 `8A/8B` 增量处理，尚不足以开放穿脱。

## 证据来源和复验边界

原 EXE `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`、反汇编 `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`，ZoneServer `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` 及同目录 `ZoneServer.asm`；完整 SHA 在末尾机器归档。服务端配置取本地只读镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 内白名单 `S_Data/s_item.frm`、`s_item.MYD`，不是当前数据库查询。客户端资源为 `data/script/item.sct`。

本轮读取公共代码的SHA256：gameplay.py=`35bb4291ac4787cbcac597645d9c6774b8f0654426875a04b05236395acc15fe`；entry.py=`a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49`；standalone.py=`db48e1e1796243433bdd55807d662c36e646ff7e3d04106af226bb6078f90de3`。主agent并行工作树的其它改动不在本交付中，不将当前工作树称为全洁净基线。

已读 CURRENT、CONTRACTS、T035、inventory-operations、appearance-mapping、gateway/gameplay.py、entry.py、standalone.py 和既有非认证 fixture。已跟踪客户端 UI→发包→服务端 dispatcher→handler→EquipItem/EquipOffItem→Add/RemoveMyPocketItem→装备广播→客户端接收，不依据一个同名函数作结论。T014 既有部署哈希证据不是本轮的实服验收。

工具默认 archive-only：核对报告归档结构、既有 fixture 完整 SHA、归档 68 确实来自 fixture，运行独立严格长度/槽界合成检查；**不会重新认证外部二进制或数据表**。显式提供全部六个路径才做 full-source，重新核对四源 SHA、PE/ELF VA 锚点、双端跳转表、SCT SHA 与四个服务端静态行。两种 PASS 均不证明线上穿脱成功。

## 请求与原客户端入口

| 正文 | 字段/精确长度 | 双端证据 |
|---|---|---|
| `88 ss ee` | 背包 ss=0..79、装备 ee=0..14，3 字节；无数量、ID、事务号 | EXE `004819bd..004819f4` 连续 AddByte；ELF dispatcher `88→080888cb→080e0380`，两次 ExtractByte，边界79/14，调用 EquipItem@080bca90 |
| `89 ee` | 装备槽1字节，2字节总长；没有背包目标 | EXE 拖到背包分支 `0048b86e..0048b8da`，drag-kind=8，只读拖动源槽；ELF `89→080888e2→080e0310`，一次 ExtractByte，边界14，尾调 EquipOffItem@080b34d0 |
| `84 ss kind [target:u16]` | 既有使用协议；不用于本次普通装备 | EXE `00484195` 调用使用@0046ce20；普通装备另从 `00484229` 调用装备选择@004817f0。ELF `84→080888b4→080e0410→080bd5d0` |

客户端 `004817f0` 检查本地限制/等级后，从 item.sct col14..16（零起始）加载的3个候选槽中选择：`00425ece/e5/ef6` 写表+e3/e4/e5；`004818c0` 循环、普通槽≤10查占用，再走 `004819bd`。特殊11..14走另一路 `004818f3`，可能弹替换确认；不纳入最小普通方案。另有 UI 脱下入口 `00483be7`，与拖动入口独立相符。客户端检查仅供 UX，不能替代服务器状态约束。

ELF 普通装备要求静态表 type=1（`080bcaf3`），而 `UseMyPocketItem@080bd797..080bd7b5` 仅将常规 type2/3/9/10路由到使用，type1落静默返回；duration_type3/4另有路径，故只否定“普通装备使用84”，不声称审计所有特殊道具。

无效88槽或89槽走 `Make_ZC_Disconnect(client,1,7,7)`，不是普通失败 ACK。网关必须在发送前严格拒绝错误类型/范围，禁止用非法请求测试或刷新。

## 成功更新、属性和外观

以下均为解密正文，不含现有 GameClient 传输封装。`record12` 与现有物品一致：`item:u16,count:u16,option:u8,option_level:u8,duration:u32,synergy:u8,synergy_level:u8`，所有多字节 little-endian。

| 消息 | 布局及解释 |
|---|---|
| 85 | 既有背包槽刷新；穿上源减1，脱下服务器选中的背包槽新增；不是装备槽消息 |
| 8A | `8a actor:u16 equip_slot:u8 record12 appearance:u16`，**18字节**；完整替换该角色该装备槽，末尾是外观值，不是成功码 |
| 8B | `8b actor:u16 appearance:u16 equip_slot:u8 reason:u8`，**7字节**；清该角色装备槽；普通脱下 reason=0，已过期分支可为2。不要把 reason 当目标背包槽或拒绝码 |
| BC | `bc 03 stats[14]:u16 free_points:u16 budget:u8`，**33字节**；服务器刷新角色属性和速度，更新必须接受同值 |
| 68 | 既有全量：背包+装备，各自 count/slot/record12；全量状态本身不是穿脱 ACK |

穿上 `080bcbd7` 拷贝记录、装备count强制1；`080bcd25` RemoveMyPocketItem(source,1,false)→85，随后 Refresh/SendRefreshSTS→BC，`080bcd72..080bcdf7` 构造8A并发本人，再广播邻域；后续 AdditionValue/RefreshHenchData 可更新宠物。脱下普通路径 `080b3558` AddMyPocketItem→85 成功后 `080b358e` SendEquipOff；其 `080b3105..080b312e` 刷角色与宠物，`080b313f..080b31bd` 生成8B，亦发本人+邻域。这是所读同步调用的顺序，待确认器不应依赖网络观测顺序，也不能凭BC或任意他人8A认定自己成功。

AddMyPocketItem@080a3ff0：maxCnt=0的非堆叠分支从槽0起找首个空槽（`080a40d0..080a410a`），copy并count=1；背包满则返回-1，EquipOffItem静默退出且不清装备。可堆叠分支会先寻找同item可合并槽；因此“脱下→空槽”必须限定已核验非堆叠物品，不能假设所有物品如此，也不应把UI落点当协议目标。特殊类别返回-2等分支不在本最小策略内。

客户端收包跳转表 `00415024[opcode]→00414e3c[index]`：8A→00414ace→0040e470，8B→00414add→0040e820。两处理函数独立读取上表顺序，用 actor 与本机 ID@00548964 比较。自己的≤10槽写 `0089245c+24*slot`；slot1更新武器，slot3更新身体，appearance更新对象+0x12；远端角色更新对应对象。`0040e6c7..0040e718`、`0040e9ce..0040ea32` 和既有 appearance-mapping 一致。装备8A/8B发生时需要使当前组合缓存键、appearance光效及异步generation失效重选；不能乐观加载或靠重新进图才反映。

现网关 gameplay 仅有68全量与85背包；standalone 没有8A/8B分支，capture白名单也尚不含它们。BC已有角色stats/HP/速度更新，但没有把free_points解析到状态；宠物BC并非现有角色BC分支支持范围。entry的远端角色结构也不是完整装备模型。后续至少补自己8A/8B、严格actor隔离、完整属性事件和外观更新，再考虑远端装备；不能把“装备已穿上”推成“所有效果已复现”。本报告没有修改公共代码。

## 15槽的含义与最小范围

服务器 SendMyItemData `0809f8a9/0809f910` 遍历15个位置 **0..14**；现有limit=15是范围，不是15个普通身体部位。物品允许槽的0值在 `080bcb25/35/45` 被当作“无候选”，故不应向UI开放slot0；没有足够证据为slot0命名。

| 槽 | 已证实语义/历史样本 | 本轮范围 |
|---|---|---|
| 0 | 结构接受，允许槽表中0是终止/无候选；未见有效样本 | 不开放 |
| 1 | 武器，9315；独立客户端外观链 | 普通候选，现有物品不可测试 |
| 2/3/4/5/6 | 头盔9003/铠甲9001/靴9006/手套9007/项链9004 | 名称与SCT候选槽/既有68交叉，不凭图标猜槽 |
| 7/8 | 手镯9002同一物品可放两槽 | 明确指定空候选槽，不能只按item定唯一槽 |
| 9/10 | 戒指9005同一物品可放两槽 | 同上 |
| 11 | 既有9485 VIP徽章；SCT另有传送戒指候选11/12 | 特殊槽，不概括成仅VIP |
| 12 | SCT 94长效精准之源、792技能力量，也有传送戒指 | 特殊槽，统一名称未知 |
| 13 | SCT 883等变身铠甲；客户端独立额外造型路径 | 特殊，排除 |
| 14 | SCT 4303龙卷轴等；客户端独立额外字段 | 特殊，排除 |

末尾归档的68来自已有gameplay-fixture，11条正是槽1..11；只证明历史持有，不是穿脱抓包。四条服务端静态行与SCT候选槽一致：9315→1、9001→3、9002→7/8、9485→11。9315/9001/9485的服务端duration_type=1，9002=0；前3件不可作为“普通无时效”样本。所有既有重要装备仍禁止操作，9002无时效也不构成消费或测试许可。

## 限制、拒绝和未覆盖语义

| 条件 | 证据/结果 |
|---|---|
| 穿上源空、type!=1 | 080bcab6 /080bcaf3：静默返回 |
| 角色内部state@+b8>2，或flag@+1d839!=0 | 穿上080bcb02，脱下080b3514：静默返回；本轮不把未证实名称的flag叫死亡/交易 |
| 目标slot占用/blocked | 080bcadf、080bcb14、080bcbb2：普通分支拒绝；IsRestrict(5)有另行特殊覆盖路径，**不是通用交换** |
| 非候选槽 | 080bcb21..080bcb4c：仅非零equip_part0..2之一相等才继续 |
| 角色类型不允许该equip_type | 080bcb4e..080bcb66：hero类型表bitmask右移equip_type，低bit不成立则拒绝 |
| 等级不足 | 080bcb68..080bcb71：hero+22比较item+38；静默 |
| 非零require_type，其选定角色属性不足require_value | 080bcb73..080bcb87：索引hero+52的u16；不等同所有客户端require_type文案，先保留原数值 |
| 脱下源空、item>19999 | 080b34f6 /080b3509：静默 |
| 背包无非堆叠空槽 | AddMyPocketItem返回-1，080b355d..3561退出；无独立拒绝消息 |
| 时效1/2已过期 | 080b35a0..080b3670：CheckDuration后为0可不入背包而直接SendEquipOff(reason2)，有资产消失语义；不能允许试穿重要时效装 |

EquipItem还执行GetEchData(6)→UseFuncItem（080bccc2..080bccfe），duration维护、option/synergy与宠物刷新；仅type1不保证没有额外副作用。Restrict(5)的覆盖分支会清已有槽，不能把它当安全原子交换。未审计强化/制作、宠物装备、所有时效/限制位、全物品与全类型配置、异常数据。没有足够证据时保守保留unknown，不能拿静默当确定业务拒绝。

## 后续无资产破坏的实施与测试输入

1. 先实现离线严格8A/8B解析和回放，保持记录原值；actor是裸u16身份，不能套87 packed-kind身份公式。自己事件才能更新自身inventory/确认pending；他人只更新远端模型。接受0..14结构但UI首片仅1..10且allowed-slot非零。
2. 首实现必须显式审核物品白名单：服务端type1、maxCnt0、duration_type0、无时效记录、已核对限制位/角色允许mask/require_type、GetEchData(6)为空；源count1，目标装备空且未blocked。不提出一个未经审核的真实物品ID。需要由主agent以后取得可用且获准测试的普通低值新样本，不能挪用现有装备或制造资产/改配置。
3. API携带epoch/request_id、完整expected源记录、目标空状态/快照版本；88穿上明确equipment_slot，89脱下只equipment_slot。网关锁内重验ready、完整资产快照、角色状态、无移动/战斗/其它经济pending，和现有move/use_hp/pickup/core共用单锁、ID防重。客户端不能自行提交count或伪造目标背包槽。脱下可展示“服务器选择首个空槽”，锁内记录预期首空槽。
4. 非时效、非堆叠、count1：穿上必须自己的8A指定装备槽完整记录等于原源，且85源清空；脱下必须自己的8B原槽清空、reason0，且请求前首空背包槽的85收到原记录。先到的权威更新立即同步，但只到单侧仍pending。属性BC另设同步标记；不能凭属性数值增减推定操作因果；无值变化也合法。68满足双方后置条件可以标“同步后状态符合”，但不是服务器事务ACK，也不能替代缺失外观/属性同步。
5. 8B reason2、意外槽变化、非预期记录、只到一侧、发送异常/超时，均结果未知或冲突；保持资产锁，受控重新认证/入图拿完整66/67/68，不重发、不本地回滚、不用非法88/89触发刷新。不把原状态仍在直接归因某个业务拒绝；旧epoch/client回调不影响新世界。
6. 离线测试必须覆盖截断/尾部、14与15边界、别的actor、68全量、双状态各先后/单侧缺失、同值BC、重复HTTP/网络迟到、epoch替换、满背包本地拒绝和意外reason。合成item100仅任意序列化编号，未查询它是否装备，绝不能直接拿该向量实服发送。无新增生产测试或协议实现。

## 机器归档（只读、非认证）

下面归档固定源SHA、选定机器码与历史68；不是新实服包。服务端静态行仅摘录白名单字段和整行hash/长度/偏移（MyISAM中既有50个长度前缀字段的定点读取，不声称通用数据库解析）。full-source逐一核对；archive-only只验证自包含归档与已固定fixture。

<!-- T035-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "anchors": [
    [
      "client",
      "0x004819bd",
      "6888000000"
    ],
    [
      "client",
      "0x004819cb",
      "8b942408160000528d4c240ce8e4fbfcff33c08a8437e3e6d2008d4c240850e8d1fbfcff"
    ],
    [
      "client",
      "0x0048b8a9",
      "6889000000"
    ],
    [
      "client",
      "0x0048b8c5",
      "33c98a0d98c19e01518d8c24f0000000e8e65cfcffe902580000"
    ],
    [
      "client",
      "0x0040e47b",
      "8bcee85e3204008bce8bf8897c2410e8313204008ad86a0c8d44241c508bcee8c13204008bcee83a320400"
    ],
    [
      "client",
      "0x0040e82b",
      "8bcfe8ae2e04008bcf8bf089742414e8a12e04008bcf8be8e8782e0400"
    ],
    [
      "client",
      "0x00425ece",
      "8886e3e6d200e8f8300d0050e874300d008d54244452538886e4e6d200e8e1300d0050"
    ],
    [
      "server",
      "0x080e0399",
      "e852c4feff891c2489c6e848c4feff89f280fa4f77043c0e7630"
    ],
    [
      "server",
      "0x080e0321",
      "e8cac4feff3c0e7629"
    ],
    [
      "server",
      "0x080bd797",
      "0fb642313c020f84650100003c030f846f0400003c090f84a50400003c0a0f8575feffff"
    ],
    [
      "server",
      "0x080bcb21",
      "0fb6423d84c0740538459f74208b55a40fb6423e84c0740538459f74108b55a40fb6423f84c074ac38459f75a7"
    ],
    [
      "server",
      "0x080bcb4e",
      "0fb6471a8b55a46bc06c0fb64a3c8b8064c22508d3e8a801748d660fb642386639472272820fb6423984c074120fb6c00fb7444752663b423a0f8268ffffff"
    ],
    [
      "server",
      "0x080bcd0e",
      "c744240c00000000c74424080100000089742404893c24e816a5feff893c24e8ae50ffff893c24e8c610feff"
    ],
    [
      "server",
      "0x080bcd72",
      "c74424048a000000c70424c0092508"
    ],
    [
      "server",
      "0x080b313f",
      "c74424048b000000c70424c0092508"
    ],
    [
      "server",
      "0x080b3548",
      "8b550831f68d443a0489442404891424e8930affff6683c0017430"
    ],
    [
      "server",
      "0x080a40d0",
      "83c60183c02883fe500f842effffff80b8bc8a01000075e8"
    ],
    [
      "server",
      "0x0809f8a9",
      "83ff0f746780bb"
    ]
  ],
  "fixture_sha256": "94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f",
  "historical_68_hex": "681100ac03010000001224250000000191216000000000000000000002b31f0600000000000000000003830501000000925d1100000004840501000000925d11000000071a040100000012242500000008811001000000120c10000000093405010000000000000000000aaa00010000000000000000000ba20ee30300000807000000000c1b04010000001224250000000d0304570000000000000000000efa035e0000000000000000000f6c030a00000000000000000010a31101000000c0a80000000012780edc030000000000000000177d0e01000000a08c000000000b0163240100080a5b682700c218022b230100080a00000000c2180329230100080aa5682700c218042e230100080a00000000c218052f230100080a00000000c218062c230100080a00000000c218072a230100080a00000000c218082a230100080a00000000c218092d230100080a00000000c2180a2d230100080a00000000c2180b0d2501000000b18e00000000",
  "historical_equipment": {
    "1": 9315,
    "2": 9003,
    "3": 9001,
    "4": 9006,
    "5": 9007,
    "6": 9004,
    "7": 9002,
    "8": 9002,
    "9": 9005,
    "10": 9005,
    "11": 9485
  },
  "sct_sha256": "57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323",
  "server_item_rows": [
    {
      "offset": 586815,
      "length": 136,
      "sha256": "728c71463c2666b94609367aa5ca4bb11f9d3f7facc377d2a8ebbc4cacda46cb",
      "fields": {
        "idx": "9315",
        "type": "1",
        "maxCnt": "0",
        "require_level": "140",
        "require_type": "0",
        "require_value": "0",
        "equip_type": "1",
        "equip_part0": "1",
        "equip_part1": "0",
        "equip_part2": "0",
        "block_part0": "1",
        "block_part1": "0",
        "ech_type6": "0",
        "ech_typenum6": "0",
        "duration_type": "1",
        "restrict_type": "262"
      }
    },
    {
      "offset": 541047,
      "length": 135,
      "sha256": "acf36d81888918212a35cb28bd0b1169e2bcaae6a2f604ad2622007a499704d1",
      "fields": {
        "idx": "9001",
        "type": "1",
        "maxCnt": "0",
        "require_level": "0",
        "require_type": "0",
        "require_value": "0",
        "equip_type": "15",
        "equip_part0": "3",
        "equip_part1": "0",
        "equip_part2": "0",
        "block_part0": "3",
        "block_part1": "0",
        "ech_type6": "0",
        "ech_typenum6": "0",
        "duration_type": "1",
        "restrict_type": "262"
      }
    },
    {
      "offset": 541195,
      "length": 127,
      "sha256": "ee07cbd357321bdee1c04bed3b20fc561d0f7f1d45780594151a3f39b8f3cbb8",
      "fields": {
        "idx": "9002",
        "type": "1",
        "maxCnt": "0",
        "require_level": "140",
        "require_type": "0",
        "require_value": "0",
        "equip_type": "24",
        "equip_part0": "7",
        "equip_part1": "8",
        "equip_part2": "0",
        "block_part0": "7",
        "block_part1": "8",
        "ech_type6": "0",
        "ech_typenum6": "0",
        "duration_type": "0",
        "restrict_type": "2"
      }
    },
    {
      "offset": 609235,
      "length": 141,
      "sha256": "4d4273acb59d9cc56c91c5bd46dd21452d939269992562d1b2370a9575e429f4",
      "fields": {
        "idx": "9485",
        "type": "1",
        "maxCnt": "0",
        "require_level": "0",
        "require_type": "0",
        "require_value": "0",
        "equip_type": "16",
        "equip_part0": "11",
        "equip_part1": "0",
        "equip_part2": "0",
        "block_part0": "0",
        "block_part1": "0",
        "ech_type6": "0",
        "ech_typenum6": "0",
        "duration_type": "1",
        "restrict_type": "294"
      }
    }
  ]
}
```
