# T091 · 商人66普通低值单件候选（静态研究，待主验）

2026-12-07；输入基线 `5eb8c1f`、[T089真实配置](../evidence/t089-bumai-shop-context.json)。本任务没有网络、SQL、游戏操作、购买、缓存构建、原目录写入或公共实现修改；只交付本报告、只读复验工具和任务单。T090实服目录由root独占，本报告不将其他任务的正在进行状态视为验收结果。

## 有条件的最小候选

**806「靛蓝色染色药-头发」买1件、留在背包、不使用**可作为下一有限购买任务的最小静态候选；807和808是同价同购买分支的备选。选择806不是根据名字判断价值，而是已核原SCT和服务端s_item的价格、非装备字段、非时效字段及普通购买控制流。它不是材料，也不是3704药水；购买不触发染色，不需要移动、穿脱、出售或消耗现有装备/宠物。它会新增普通背包资产并扣GP，不能称为没有经济影响。

| item | 原SCT与s_item同名 | s_item.price / SCT列2 | type / maxCnt | SCT列22 / 列23原文 |
|---|---|---:|---|---|
| 806 | 靛蓝色染色药-头发 | 200 | 2 / 0 | 角色装扮道具 / 把头发染成蓝色的药 |
| 807 | 棕色染色药-头发 | 200 | 2 / 0 | 角色装扮道具 / 把头发染成棕色的药 |
| 808 | 橄榄绿染色药-头发 | 200 | 2 / 0 | 角色装扮道具 / 把头发染成橄榄绿色的药 |

三行共同的服务端字段：`barter_price=rarity=0`；`require_level=require_type=require_value=0`；`equip_type=0`，三个`equip_part`及两个`block_part`均0；`roll_spell_idx=roll_spell_level=0`；`duration=duration_type=restrict_type=0`；`make_synergy_type=make_synergy_level=0`。SCT零基列7是maxCnt、9是type，10..12是要求，13..18对应装备/阻挡；均与本次服务端行交叉一致。`restrict_type=0`仅表明该静态位图没有置位，不代表运行时任何状态均允许购买。原s_item列18的旧`ech_type0=5`及列32的8569/23017/22176只归档，不当作本轮使用效果证明：已知加载器跳过旧ech列，使用还要查s_ItemEffectiveData；本轮不读/实现/测试使用。

**maxCnt=0是非堆叠，单次上限按1处理，不是不能购买，也不是无限堆叠。** 806既有槽即使count=1也不能追加为2；需要至少一个当前空的普通背包槽。不能复用3704的986→987后置条件。

T089的21条sale行（均sale_type2、buy_ratio50）按证据原顺序保留：

`806,807,808,4369,4370,4371,4372,4373,4377,4378,4379,4380,4381,806,807,808,4372,4373,4379,4380,4381`。

其中806/807/808各出现2次，3704不存在。按**静态**price200和当时SQL ratio50计算基础价为100；这只是低值候选的静态依据，不能硬写当前价格、税率、目录槽，不能按该列表位置直接发9D。T089没有查询这三项的当前s_item价格。后续必须由root核对当前配置与实际9C；同一商品重复行保持独立slot，不排序去重。9D指定当次目录槽，不含item ID；不得绕过66目录硬发3704。其他10种商品不属于本轮完整交叉候选白名单，也不声称806是全目录唯一最低价。

## 同一普通购买路径及非堆叠差异

继承[T066](basic-shop.md)原生9B/9C/9D协议，重新核验本轮所依赖的ZoneServer与反汇编SHA以及下列机器码锚；虚拟地址为原ELF地址。`sale_type/kind=2`是目录的普通物品类别，与`s_item.type=2`字段不同，不能混同。

| 地址 | 本候选的结论 |
|---|---|
| 080c9afe–080c9b14 | 读maxCnt；0转换成1；数量必须1..上限，因此本候选只允许1 |
| 080c9b16–080c9b2a；080c9b89–080c9be3 | 检查有效目录行、item非0、目录kind2；进入同一个普通BuyItem，不调用宠物或使用函数 |
| 080c8552–080c85c9 | 清空40B新物品结构，MakeNew；maxCnt0走quantity=1分支，两个option参数从调用方传0；堆叠分支才采用请求数量 |
| 08064e08–08064e89 | 非堆叠生成新serial；duration_type0避开时效初始化；synergy从静态字段（本候选均0）读取。生成的是新物品，不改原装备/宠物 |
| 080a401f–080a4054 | maxCnt0改有效上限1并直接跳空槽扫描，跳过同ID合并 |
| 080a40d0–080a4153 | 扫80槽，首个空槽写新物品，count固定1；duration_type0避开额外时效分支，调用SendRefreshPocketItem |
| 0809f981–0809fa12 | 排入`85 slot 01 record12`；85是槽完整记录替换，不是字面count增量 |
| 080c8619–080c8643 | 当前含税单价×数量、余额检查、加背包；无容量失败不扣GP |
| 080c8649–080c86eb | 非堆叠多走对象日志分支，然后才扣GP；不是额外购买ACK或额外资产扣除 |
| 080c9b55–080c9b71；0809c6b0–0809c70c | 最后SetAsyncGold发送`BE absolute_gold:u32`，不是delta，也不是成功码 |

正常单件仍是**85新增槽 → 扣GP → BE绝对余额**；两包可隔着其他事件。非堆叠只是空槽、新serial和对象日志分支不同。`MakeItemPacketData@0809f6c1–0809f6ee / 0809f77d–0809f78e`的12B网络记录不携带serial；完整SQL serial持久化证明不能由85反推。当前gateway/shop.py只有纯codec及已实现只读目录；`buy_one_request`存在不代表购买接口已放行。gateway/consumables.py是仅3704使用确认，不能用其固定999、减1、HP观测逻辑确认806购买。

## 未来单件验证必需证据（未实现）

1. root在经济测试前确认当前806的price/type/maxCnt/require*/equip_type/duration_type/restrict_type/make_synergy字段，当前服务端版本，以及当次真实9C的kind2/resource806、原始slot/base_price/tax_ratio。目录必须仍绑定同client/world/epoch/NPC身份、revision、可见性、营业与权威距离；税率变化不自动重发。100只是静态基础价推导，不是测试写死金额。若沿T066首批策略仅接受tax_ratio100，应明确是有限实现策略。
2. 发送前有完整80槽语义的权威背包快照（记录缺失可作为空槽必须建立在完整68屏障上）、金币、装备及宠物基线；记录全部806槽完整记录与总数、空槽集合、全部其他资产，至少一个空袋槽。历史19袋/11装备/8宠及3704×986只作保护基线，实际操作仍取当次状态，不猜接收槽。已有806记录如不普通或数量异常应停止，不自行归一化。
3. 单行quantity1；共有资产锁及请求锁、唯一request_id与防重、发送前RX屏障、活着、无未决移动/战斗/技能/其他经济操作。这些是未来必要门禁，当前没有购买状态机。不要测试满包、余额不足、重要资产替换或自动清袋。
4. 同连接/epoch且RX屏障后，权威85在**原空槽**新增806/count1，option/option_level/duration/synergy/synergy_level均与本普通分支预期0一致；其他已占槽不变、806总数量仅+1、装备和宠物没有购买导致的变更。同时BE权威金币相对发送前减少当次审核单价。状态一律按服务器更新；不能本地加1、先扣钱、生成serial或制造合成成交。任一预期不符先保存真实状态并标不明/冲突，不回滚权威数据。
5. 85单独、BE单独、同值BE、超时、发送异常、目录失效或F3/52都不能单独证明成功。服务端9D无事务ID，未来需与已有单pending/256ID模式整合；关窗不撤销已发送请求。同ID绝不重发；发送后不明只重新认证获取全量权威状态，旧操作保持unconfirmed，不借新epoch的66/68倒填旧成功。正常完整双证后可重登检查新增记录和余额仍在，但持久化/新serial需另由root明确验证。

原购买分支还保留T066的静默拒绝边界：NPC无效/太远、内部state、税率改变、非法数量/目录、金币不足/背包满。当前type2/require0等静态字段不证明营业、玩家当前可买或任何实服成交。没有购买ACK意味着双证只是本轮隔离请求的观测确认，不是协议级事务因果证明。

## 来源、复验和未覆盖范围

原文件均只读：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/item.sct`；`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`中白名单`s_item.frm/.MYD`；`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`及同目录`ZoneServer.asm`。只核成员表SHA，不宣称核了整个9GB镜像。按固定SHA版本的已知MYD偏移读取50个长度前缀字段，不是通用MyISAM扫描器，不读账号表、不挂载、不启动数据库。SCT原文按既有crypt/GB18030解码。列名完整保存在下方归档，候选MYD偏移806=102555、807=102690、808=102823。

默认复验仅检查归档、T089输入及候选字段，不访问原镜像；完整复验才重新读取显式原路径。两种模式均不联网、不发包、不写缓存；代码设dont_write_bytecode，并建议保留`-B`：

```sh
python3 -B tools/research_shop66_candidate.py
python3 -B tools/research_shop66_candidate.py \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw \
  --item-sct '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/item.sct' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm
```

本轮完整静态复验通过不等于当前SQL、内存表或实服采购成功。尚未取得本任务的真实9D/85/BE购买样本；未实现购买接口、价格算法/确认状态机/使用/出售/宠物/堆叠物品购买。原SCT使用文案不证明有效表效果；原非堆叠日志和新serial也不证明数据库已经持久化。原字节摘录下限/上限只覆盖说明中的锚，完整控制流依赖已核SHA反汇编源审。

<!-- T091-ARCHIVE -->
```json
{
  "baseline": "5eb8c1f",
  "t089_sha256": "e3fd85532d1d73b73a093d08830f91237cf8f501be6c7e6490b6a7f3d79c45b8",
  "source_sha256": {
    "item.sct": "57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323",
    "s_item.frm": "33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b",
    "s_item.MYD": "73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "sale_rows": [
    [
      2,
      66,
      2,
      806,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      807,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      808,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4369,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4370,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4371,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4372,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4373,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4377,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4378,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4379,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4380,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4381,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      806,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      807,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      808,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4372,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4373,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4379,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4380,
      50,
      0,
      0
    ],
    [
      2,
      66,
      2,
      4381,
      50,
      0,
      0
    ]
  ],
  "fields": [
    "idx",
    "name",
    "price",
    "barter_price",
    "rarity",
    "type",
    "maxCnt",
    "require_level",
    "require_type",
    "require_value",
    "equip_type",
    "equip_part0",
    "equip_part1",
    "equip_part2",
    "block_part0",
    "block_part1",
    "roll_spell_idx",
    "roll_spell_level",
    "ech_type0",
    "ech_type1",
    "ech_type2",
    "ech_type3",
    "ech_type4",
    "ech_type5",
    "ech_type6",
    "ech_typenum0",
    "ech_typenum1",
    "ech_typenum2",
    "ech_typenum3",
    "ech_typenum4",
    "ech_typenum5",
    "ech_typenum6",
    "ech_x0",
    "ech_x1",
    "ech_x2",
    "ech_x3",
    "ech_x4",
    "ech_x5",
    "ech_x6",
    "ech_speed_move",
    "ech_speed_attack",
    "ech_speed_skill",
    "range",
    "duration",
    "kind",
    "rank",
    "duration_type",
    "restrict_type",
    "make_synergy_type",
    "make_synergy_level"
  ],
  "items": [
    {
      "item": 806,
      "offset": 102555,
      "sha256": "712adf70b6ce20744f7059fc13baf91b64c667fa1f5183dc4b29be34271973d2",
      "hex": "0338303611b5e5c0b6c9abc8bec9abd2a92dcdb7b7a20332303001300130013201300130013001300130013001300130013001300130013001350130013001300130013001300130013001300130013001300130043835363901300130013001300130013001300130013001300130013001300130013001300130",
      "sct_row": "806\t靛蓝色染色药-头发\t200\t0\t140138\t0\t0\t0\t0\t2\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t2\t0\t角色装扮道具\t把头发染成蓝色的药\t0\t0\t0\t0",
      "description": "把头发染成蓝色的药"
    },
    {
      "item": 807,
      "offset": 102690,
      "sha256": "bc8d2b5629e15f6de1e31dced3f06652c9ff02ac74596dc1f2edb67f94f49059",
      "hex": "033830370fd7d8c9abc8bec9abd2a92dcdb7b7a2033230300130013001320130013001300130013001300130013001300130013001300135013001300130013001300130013001300130013001300130013005323330313701300130013001300130013001300130013001300130013001300130013001300130",
      "sct_row": "807\t棕色染色药-头发\t200\t0\t140141\t0\t0\t0\t0\t2\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t2\t0\t角色装扮道具\t把头发染成棕色的药\t0\t0\t0\t0",
      "description": "把头发染成棕色的药"
    },
    {
      "item": 808,
      "offset": 102823,
      "sha256": "465cf20625b5f58c93e949bd957d00c2bd906a399f83bce81ca9121af75bcf64",
      "hex": "0338303811e9cfe9adc2ccc8bec9abd2a92dcdb7b7a2033230300130013001320130013001300130013001300130013001300130013001300135013001300130013001300130013001300130013001300130013005323231373601300130013001300130013001300130013001300130013001300130013001300130",
      "sct_row": "808\t橄榄绿染色药-头发\t200\t0\t140144\t0\t0\t0\t0\t2\t0\t0\t0\t0\t0\t0\t0\t0\t0\t0\t2\t0\t角色装扮道具\t把头发染成橄榄绿色的药\t0\t0\t0\t0",
      "description": "把头发染成橄榄绿色的药"
    }
  ],
  "anchors": [
    {
      "address": "080c9afe",
      "hex": "0fb780b2cf3c086685c07502b0016639c8721f6685c9741a80baa062750800741185db740d80baa462750802745d",
      "sha256": "8fd48d353b3093ce7cd78d733a347f91696d60831776270c649393af614a7aba"
    },
    {
      "address": "080c9b89",
      "hex": "8d85d4efffff894424208b82b0627508c744241c02000000c744241400000000c744241000000000894424180fb7c18944240c0fb7c3894424088b85b8dfffff0305dc05100983c06c894424048b5508891424e82fe9ffff84c00f8454ffffff",
      "sha256": "3c22532bf0bbd94481820b408f37eed9e7aa05118cdb14150206bae95ecc7d4d"
    },
    {
      "address": "080c8552",
      "hex": "8d55980fb6db89957cffffff891424e88abff9ff8bbd7cffffff31c0fcb90a0000000fb7d6f3ab69c2b800000089559c895d8c8b550c0580cf3c088945900fb6421c8d5598895c240489142489442408e829c8f9ff8b459066837832000f855c0100000fb655840fb6458066c745ac01008855af8845ae",
      "sha256": "e9f8641d9e131ed03e06fa6bb6945c104ccc541d435bdfe12551b2fb555f35a6"
    },
    {
      "address": "08064dfc",
      "hex": "69c2b80000008d9880cf3c0866837b320074518b4304c7460c00000000c74610000000008946040fb693820000008d42ff3c01765a8d42fd3c0176740fb68388000000b9010000008846180fb683890000008846198b5df489c88b75f88b7dfc89ec5dc389fa0fb6c2894424080fb645f3c7042498b8250889442404e873c4020089460c8b4304895610894604eb980fb783800000006bc03c894620c7042400000000e8047efeff89462489461ceb8c0fb78380000000ebe0",
      "sha256": "666b8e287f88b12d08c3ec062fe9c99e0eb7afeadd0f217666419bae26a0dda5"
    },
    {
      "address": "080a401f",
      "hex": "69c1b8000000ba010000000fb7b8b2cf3c086685ff7507bf0100000031d28b450c0fb740146639c7668945f272c031f684d28b45080f8485000000",
      "sha256": "ac98bad9d02f3fea37f8680f66ada300510d5f5c17d517e9a70003e7fe8e3208"
    },
    {
      "address": "080a40d0",
      "hex": "83c60183c02883fe500f842effffff80b8bc8a01000075e88b450c8d1cb68b5508c1e303894424048d8413bc8a0100890424e8c90efcff8b450866c78403d08a010001008080ba8a0100018b550c8b4a0469c1b800000080b802d03c08020f848d00000089f00fb6d88b5508c744240800000000895c2404891424e8f0b7ffff0fbfc6e9bafeffff",
      "sha256": "f54a3c54bd47293d9f8c773da81576d9d92b0f7f04007dc8c39dea3f7c3cdb29"
    },
    {
      "address": "0809f981",
      "hex": "c744240485000000c70424c0092508e83bce0200895c2404c70424c0092508e82bce0200c744240401000000c70424c0092508e817ce02008b5508895c24108d5de8c744240c00000000895c24088d8416bc8a010089442404891424e8befcffffc74424080c000000895c2404c70424c0092508e8b6d902008b5508c7442404c00925088b82d0ae01000fb74002890424e8a94d0400",
      "sha256": "aa1681b8d6351b0f48e047b17563343424d5b944e2c7b5680813e3e6df720989"
    },
    {
      "address": "080c8619",
      "hex": "e8525500000fb75dac0fafd88b450c3b58280f8712ffffff8d559889542404890424e8b0b9fdff6685c00f88fafeffff8b459066837832000f858d000000",
      "sha256": "6af1113195228b538bc3e4ddfb62c9fbb9c28821bc647ae54d1e836419832609"
    },
    {
      "address": "080c86df",
      "hex": "e8fc48f9ff8b550c0fb745ac295a288b5508894424088b4520894424048b4230890424e8f9790000b801000000",
      "sha256": "a074bb556afad91e60112fc42ed628e68d497581e0a24c5a6c98cc1ab975224d"
    },
    {
      "address": "080c9b55",
      "hex": "8b85b8dfffff0305dc0510098b909400000083c06c89042489542404e83a2bfdff",
      "sha256": "b6157666553f87f221199ef6fe08d666b2ac3ed07e8ca6c943850b0f1cd1d8cd"
    },
    {
      "address": "0809c6b0",
      "hex": "5589e55383ec148b5d088b450c894328c70424c0092508e8c4000300c7442404be000000c70424c0092508e8f00003008b4328c70424c009250889442404e84d0d0300c7450cc00925088b83d0ae01000fb7400289450883c4145b5de9af800400",
      "sha256": "d0b478f51fb1ae18fbb801df04accaa1b65d51ed7a9b5b1417b34713b5717e48"
    },
    {
      "address": "0809f6c1",
      "hex": "c70600000000c7460400000000c74608000000008b43046689060fb74314668946020fb643168846040fb64317884605",
      "sha256": "036c1136ec078bc9e3973510f1ce1c6374d981492b30c155ee9d5cc7f294ec59"
    },
    {
      "address": "0809f77d",
      "hex": "8b45ec8946060fb6431888460a0fb6431988460b",
      "sha256": "fd0d991170b64d8619e20a135bd4804b87f86ab8ef9df38112c0a01d142c84fd"
    }
  ]
}
```
