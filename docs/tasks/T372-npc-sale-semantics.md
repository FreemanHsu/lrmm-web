# T372 · 普通 NPC 单件出售最小契约

2026-12-07，分派/读取基线01869d8。仅离线只读原客户端、原ZoneServer副本、既有反汇编及原镜像白名单静态表；没有网络、18800、SSH、SQL、凭据、进程、缓存或游戏操作。仅本报告和`tools/research_npc_sale.py`，无生产/UI修改，无提交。复用T066、T075、T090、T099，不重开区域调查。

## 可立即实施的结论

首个有界机制可选**背包中普通5904奇卡头盔一件，向057普通道具商人90出售**。原静态表price550、maxCnt0、duration/duration_type0、restrict_type2，NPC90 sell_type2/sell_ratio50，故静态单价275GP。这是候选及静态计算，**不是当前部署报价或真实成交**。root须先核当前配置字段及当次9C；玩家点击正常入口后只发一次9E，收到精确源槽删除85及金币+275的BE才确认。无需等其他物品、全部NPC或全地图研究。

原版普通物品出售并不限物品type2：type1装备也走此分支；要求在背包中，不以装备栏为源。首实现限制5904、数量1、记录option/option_level/duration/synergy/synergy_level全0、count1、服务type2和ratio50，是网页当前范围，不是把完整出售范围永久缩成此物品。

## 入口与协议

均为解密正文，多字节LE；npc是当前kind5索引0..63，不是资源90。

| 阶段 | 精确结构 | 证据 |
|---|---|---|
| 原普通NPC菜单“卖” | `9b npc:u8 01` | T075普通type2本地“买@卖”；C4862cb/4863b2写选择序号，卖为1 |
| 出售服务响应 | `9c npc:u8 01 sell_type:u8 sell_ratio:u8`，恰5B | Z80cab00公共9C头、80c8370/80c83d0；C40f73d–40f823 |
| 普通物品出售 | `9e npc:u8 line_count:u8`，每行`pocket_slot:u8 quantity:u16`；单件恰6B | C481210–481372，Z808899a→80dfbf0→80c9fe0，普通分支80ca327 |
| 源槽更新 | 售完：`85 slot 00`恰3B；有剩余：`85 slot 01 record:12B` | RemoveMyPocketItem80a7240→SendRefreshPocketItem809f940 |
| 金币 | `be gold:u32`绝对余额，恰5B | 80ca30d→809c6b0，复用T066/现codec |

9C mode1的末两字节**不是tax/count**；普通sell_type=2，1属于另一宠物分支，本批不开放。9E没有sell_type、商品ID、单价、税率、request_id、撤销令牌。槽位引用实际背包，不能套购买目录slot。合成结构示例`9c03010232`表示npc3/卖/type2/50%，`9e0301030100`表示npc3/一行/背包槽3/一件；仅schema向量，未发送。

C40f745清旧目录及购物车，读取sell_type（该普通客户端分支未按该值筛选）和sell_ratio，然后逐个扫描80个本地背包槽，非空项价按本地物品price×ratio/100截断，保留实际背包槽；调用46b810显示出售窗口并设置内部mode1。**9C并不返回每件物品的服务器价格/可售标记**。因此不能把当前9C倍率与任意网页价格合起来称实服报价；可信价格profile必须有当前配置证据。客户端及服务端价格表可能不同，最终以服务器85/BE为准。

## 数量、确认、关闭及限制

- C48ce2f选中目录项→mode1跳48cfc9；先拒绝静态限制bit0（48cfe5），另拒绝物品本地`d2e6e8`字段值2（48d00d）。后者在物品加载器425f3e写入，本批不单凭该地址将全部绑定/时效制度命名。没有证据支持“任意非零restrict都禁售”。
- 当前余量1直接加入本地购物车（48d059），余量>1打开共用数量窗1dd（48d0a9）。数量确认mode1→48e658，截到本地剩余数量并按maxCnt限制，修改购物车而不发9E；最终控件路径48d379才调用481210，汇总GP且检查最高4200000000后发送。没有额外二次弹框证据；网页显式预览/确认可以采用自身稳健交互。
- 数量取消48dc46–48dcec、商店关闭48d19d–48d1d9沿T075已核无游戏请求；可以隐藏共用窗口。取消未发送选择不卖；已发9E后关窗没有服务器撤销，不得退款、还原源槽或解除未知操作锁。
- 服务端普通分支80ca327要求SendCheckValidNpc(type2)，复用距离Chebyshev≤16、当前NPC有效/服务可用。英雄内部state>2或未命名字节hero+1d839非0静默退出，不擅自命名该状态。
- line_count必须1..80；每行slot0..79，quantity必须1..maxCnt（maxCnt0改按1）。源槽须存在且资源非0，RemoveMyPocketItem再次要求实际count≥q。
- `S_ITEM_DATA::IsRestrict(RESTRICT 0)`（8064330）读取静态restrict_type的bit0；为1则中止当前出售循环。静态restrict_type2只置bit1，**不禁NPC出售**；玩家交易函数另查bit2（8064350），不可把“绑定”泛化成NPC禁售。
- 此普通出售路径没有单独按option、synergy或duration拒绝的分支。RemoveMyPocketItem对duration_type2进入时效处理（80a7331）并可能清时效登记；这不意味着原客户端一定允许此项。首批排除全部时效/附加，完整时效和绑定差异保留后续，不靠服务端宽松绕原UI限制。

## 价格、顺序和异常

加载器8080a83–8080ab9把s_npc列7/8写入sell_type/sell_ratio；s_item price载入83ccfac，restrict_type载入83cd006（结构+86），沿T091/T225字段映射。普通单价计算80ca4cf–80ca549，与GetItemSellPrice80c7c40一致：无符号price×u8 sell_ratio÷float100，再x87向零截断，随后整数乘quantity。正价等于先`floor(price*ratio/100)`再乘数量；**没有地图税率、+0.5或GetCurTaxPrice**。例如825×50%=412.5→412，一件412，两件824而不是825。首批550×50%为精确275，避开高值浮点/整数溢出推广。

成功：80ca5c1（非堆叠）/80ca7bd（堆叠）调用RemoveMyPocketItem，内部809f940排85；成功才80ca686增加hero+28；循环结束80ca841→80ca30d发BE。所以单行普通顺序为**85→BE**。成功总GP上限4200000000；超出发系统消息2且不删该物品。没有独立出售ACK，无事务ID；多行可以部分成功，不属于首实现。

NPC索引>63主动断开（80dfc0b）；NPC无效/距离不符静默，关闭可能52；非法行数静默无BE；无效槽、数量、空槽或Remove失败跳过，末尾可发同值BE；bit0限制中止循环后也可BE。不能从同值BE区分无效物品、数量、限制等原因。F3/52为共享无ID通知，不单独归因成售卖成功或可靠拒绝。断在85和BE间只保留部分证据并恢复，不重复9E；重登快照不倒填旧请求confirmed。

## 当前专用背包静态候选

固定SHA镜像s_item.MYD与T066相同，50列按T091 schema解析，下面仅为静态字段；实际槽/记录须发送前重新取权威完整快照。

| 物品 | 静态price | maxCnt | duration/type | restrict | 90倍率50时单件收入 |
|---|---:|---:|---|---:|---:|
| 5904–5907 奇卡头盔/铠甲/手套/靴子 | 550 | 0 | 0/0 | 2 | 275 |
| 5908–5910 奇卡手镯/戒指/项链 | 825 | 0 | 0/0 | 2 | 412 |
| 8115 宠物复活卷轴 | 0 | 999 | 0/0 | 262 | 0，排除首笔 |
| 8593 回城卷轴(活动) | 0 | 999 | 0/0 | 2 | 0，排除首笔 |
| 8326 勇敢的勇士徽章(3小时) | 8000 | 0 | 180/1 | 46 | 带时效，排除首笔 |

5904属装备但当前在背包且无附加，是最简单单件清槽机制；不研究穿装备、其它强化/合成或任意出售来筹资。不提供收益承诺。root可固定只读核：NPC90的type/地图/坐标/sell_type/sell_ratio；5904的type/price/maxCnt/duration/duration_type/restrict_type/make_synergy字段。真正当次9C继续必须匹配type2/50。

## 实施和验收接口建议

独立出售service/operation或明确mode区分，不能把mode1传现mode0 shop_catalog。建议open绑定epoch/request_id/npc_key/resource，9C建立service revision、sell_type/sell_ratio；单件提交仅epoch/request_id/service身份/源slot/expected完整源/expected_gold/expected_fee回显。可信profile及费用由后端决定。共享请求锁/跨资产锁、当前可见身份/距离、alive、完整背包装备宠物/金币、稳定移动、唯一pending、client/world/zone/entry守卫沿既有商店模式。

发送前冻结完整资产与RX floor；5904 count1源`85 slot 00`必须使源精确消失，其他物品稳定字段/装备/宠物保持（原时效自然流逝单独处理）；随后本次BE必须恰为gold_before+275，两证均屏障后同epoch才confirmed。BE先到、只有单证、其它资产变化、未知结果或服务身份冲突保守unconfirmed/conflict；不本地改资产。源删除与GP成功是通信观察，不是DB持久提交证明。

正常可玩交付：选择商人→出售→选择1件→看实际物品与收入→取消零9E→再次确认唯一9E→权威结果。复用旧可靠移动/恢复证据，保留本机制同ID防重、刷新不重复、正常退出重登数量/GP核对，以及一次相关中断/部分结果恢复不重发的必要验收。root独占实服并按既有范围取得保存证据；此报告无实服成功声明。

## 复验

`python3 -B tools/research_npc_sale.py`仅检查归档机器码/静态行SHA及纯解析边界。可选`--client --client-asm --server --server-asm --root-image`五路径同时提供，认证原文件及白名单静态表/摘录；路径沿T066。归档不能独自证明完整控制流，控制流来自上述有限原反汇编审读。无需新浏览器或生产回归；本任务无生产修改。

已执行默认归档与五路径完整源复验，均PASS：四个原始文件整文件SHA、25个机器码锚、四张静态表SHA、11行摘录，以及14个畸形schema向量拒绝。`git diff --check`无报错（本两新增文件未提交）；未执行任何live入口。任务足以进入单件实现，停止继续扩查；原Windows运行外观、真实9C/9E、拒绝、中断及保存验收均由后续实际结果填写，不把这些离线检查算实服通过。

<!-- T372-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "table_sha256": {
    "s_item.frm": "33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b",
    "s_item.MYD": "73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348",
    "s_npc.frm": "c37b5f7bcc5cd92c2b3e348abfead395baaa48f70489c81184d843e4c3d4bc46",
    "s_npc.MYD": "8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed"
  },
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
  "static_rows": [
    {
      "item": 5904,
      "file": "s_item.MYD",
      "offset": 336635,
      "hex": "043539303408c6e6bfa8cdb7bff8033535300130013001310130013501300130023134013201300130013201300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "647bbb9239a4b007a33c592e58336e07f80432082ae8db9641f4e31f1093b4de"
    },
    {
      "item": 5905,
      "file": "s_item.MYD",
      "offset": 336759,
      "hex": "043539303508c6e6bfa8eef8bcd7033535300130013001310130013501300130023135013301300130013301300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "447707eac225963c337f645abfa12eed7f1f56d847d5453ad06d6bec8b47333c"
    },
    {
      "item": 5906,
      "file": "s_item.MYD",
      "offset": 336883,
      "hex": "043539303608c6e6bfa8cad6ccd7033535300130013001310130013501300130023231013501300130013501300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "2d2d3b562d3f1d3974a9db7086dba7920169008501838cdf3064dfc7b5c3a7f6"
    },
    {
      "item": 5907,
      "file": "s_item.MYD",
      "offset": 337007,
      "hex": "043539303708c6e6bfa8d1a5d7d3033535300130013001310130013501300130023230013401300130013401300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "119402aa897e93499baa6f57953169d4525bad6d3ba5ac4e040aadee767f7b5a"
    },
    {
      "item": 5908,
      "file": "s_item.MYD",
      "offset": 337131,
      "hex": "043539303808c6e6bfa8cad6efed033832350130013001310130013501300130023234013701380130013701380130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "6f353e6236b2224db87e4a22e65a4a407000b8ecf6b2baa5ee9555cafc676e74"
    },
    {
      "item": 5909,
      "file": "s_item.MYD",
      "offset": 337255,
      "hex": "043539303908c6e6bfa8bde4d6b80338323501300130013101300135013001300232350139023130013001390231300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "481cb8bcc7f2910cba8694fc6c9663978b62b98ad11bf5b306e46057fffab3e8"
    },
    {
      "item": 5910,
      "file": "s_item.MYD",
      "offset": 337383,
      "hex": "043539313008c6e6bfa8cfeec1b4033832350130013001310130013501300130023233013601300130013601300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "a2411ce30ffaf8eb2d7adfae4851f6a2707d45efa96545a61b85152d6b847f79"
    },
    {
      "item": 8115,
      "file": "s_item.MYD",
      "offset": 420591,
      "hex": "04383131350cb3e8ceefb8b4bbeebeedd6e10130013001300134033939390130013001300135013001300130013001300130013001360130013001300130013001300231310130013001300130013001300130013001300130013001300130013001300130013001300130013001300332363201300130",
      "sha256": "5c8f9b42081dc28ccfc0df6b7666d146ce07b1248c056295e2ff880c2d51b556"
    },
    {
      "item": 8326,
      "file": "s_item.MYD",
      "offset": 448211,
      "hex": "043833323615d3c2b8d2b5c4d3c2cabfbbd5d5c22833d0a1cab129043830303001300130013101300130013001300231360231310130013001300130013001300137013701370137013701300130013601370133013201350130013003313330033133300332303003323030033330300130013001300130013001300331383001300130013102343601300130",
      "sha256": "6db77ccae352206c54546577b8e195a5e5e98c2cc909f492348c64c71e5b0067"
    },
    {
      "item": 8593,
      "file": "s_item.MYD",
      "offset": 484179,
      "hex": "04383539330ebbd8b3c7beedd6e128bbeeb6af29013001300130013203393939013001300130013001300130013001300130013001300136013001300130013001300130023132013001300130013001300130013001300130013001300130013001300130013001300130013001300130013201300130",
      "sha256": "0d3ca904640c1184eec104e632fa6cba8bfbe14945485900714ed73cfbf7110d"
    },
    {
      "file": "s_npc.MYD",
      "offset": 4286,
      "hex": "02393012e8849fe58dafe8849be99a86e9a9b4e6af9b01320235370331303003313034013001320235300130",
      "sha256": "7df54f41de6454bb7e4e770c92c1b5c9c4d399fded1b9a03147074201344fd70"
    }
  ],
  "anchors": [
    {
      "source": "server",
      "address": "0812cf54",
      "hex": "9a890808",
      "sha256": "1506b7ea934ed5bac0eefc7c19bb21560d2cb7202b2f3ded24dc6f03dbc7d098"
    },
    {
      "source": "server",
      "address": "0808899a",
      "hex": "8d95e2efffff89542404893c24e844720500e99ff9ffff",
      "sha256": "a6e4fa71913dd68ff614081930471c76c22660ffc2b858c88b2f4d5d41ad447f"
    },
    {
      "source": "server",
      "address": "080dfbf0",
      "hex": "5589e583ec188975fc8b750c895df80fb75d08893424e8e5cbfeff3c3f89c2762f0fb7c3c744240c07000000c744240807000000c744240401000000890424e86c4d00008b5df88b75fc89ec5dc366900fb7c30fb6d28974240869d2f40000008944240469c090da01008b0ddc05100981c2107425000394086cda0100891424e86ba3feff8b5df88b75fc89ec5dc3",
      "sha256": "755bd2a96c2821f1c4c8c6659913af4b0bab7e447026245c5e261cdf4fc4bd5a"
    },
    {
      "source": "server",
      "address": "080c8370",
      "hex": "5589e557565383ec1c0fb7450c0fb65d108b75148b7d08668945ea0fb6c389442404893424e83644000080fb017431721031c080fb02746f83c41c5b5e5f5d90c389742404893c24e8b3fdffff83c41cb8010000005b5e5f5dc38db6000000000fb7470289342469c0c00b00000fb6809862750889442404e8e34300000fb7470289342469c0c00b00000fb6809962750889442404e8c643000083c41cb8010000005b5e5f5dc3",
      "sha256": "aaa3419b1d964b49da919c38e8d2dafc03e069215ed9647e3bd51270a2776b27"
    },
    {
      "source": "server",
      "address": "08080a83",
      "hex": "8d55e4c74424080700000089742404891424e8669dfdff88443b088d45e4c74424080800000089742404890424e84b9dfdff88443b09",
      "sha256": "e8d7fc871119214dda9803fa95a8865db0bc697495e92cb1d245a93ced0e0679"
    },
    {
      "source": "server",
      "address": "08064330",
      "hex": "5589e58b45088b4d0c5d0fb78086000000d3f883e001c390908db426000000005589e58b45085d0fb78086000000c1e802f7d083e001c3",
      "sha256": "4492fda7cc04ac151f97f006401ce8d81784d683f0c40eab7b4998e533a4d7b8"
    },
    {
      "source": "server",
      "address": "080c7c40",
      "hex": "5531d289e583ec100fb7450c5269c0b80000008b80accf3c08508b4508df2c2483c4080fb74002d97dfe69c0c00b0000660fb68099627508500fb745fedf042483c404dec9b40cd835c07b1208668945fcd96dfcdf7df0d96dfe8b45f0c9c3",
      "sha256": "a10b40b928577efa5e2d686ca465cdaba63b04ed8ec60b17e720e7355a62183d"
    },
    {
      "source": "server",
      "address": "080c9fe0",
      "hex": "5589e557565381eccc2500000fb75d0c8d8550ffffff890424e8f2a4f9ff8b5510891424e8e7270000899d44daffff88855adaffff69c390da01000305dc05100983c06c898554daffff80b8b800000002772d80b839d801000075248b4d080fb7410269c0c00b00000fb680986275083c020f84cf0200002c01740f8d74260081c4cc2500005b5e5f5dc3",
      "sha256": "92bc9d3fe1857f5024743a049b7cf4970c6d25caac3aab3cc89169786c750e1e"
    },
    {
      "source": "server",
      "address": "080ca30d",
      "hex": "8b8d54daffff8b4128890c2489442404e88e23fdffe939fdffff895c2408c744240402000000890c24e8d5efffff84c00f851dfdffff0fb6855adaffff83e8013c4f0f870bfdffff",
      "sha256": "be0bcc4493b160ce9176c10bd9d54a7d806d5df69ffb273956cc25a820a4eb29"
    },
    {
      "source": "server",
      "address": "080ca410",
      "hex": "83c70189f83a855adaffff0f84fa0300008b4510890424e8c42300008b551089c3891424e8472f000080fb4f89c677d08b8d54daffff0fb6db8d049bc6855bdaffff018b94c1c08a010069c2b80000000fb780b2cf3c086685c07509b001c6855bdaffff006639f072966685f674918d049bc1e003898540daffff038554daffff80b8bc8a01000089853cdaffff0f846cffffff85d20f8464ffffff69c2b8000000c7442404000000000580cf3c08890424e8699ef9ff84c00f854c0300008b953cdaffff0fb7f68b4d080fb782c08a010031d2528b9554daffff69c0b80000008b80accf3c08500fb7410289f1df2c2483c408d9bd76daffff69c0c00b0000660fb68099627508500fb78576daffffdf042483c404dec9b40cd835c07b120866898574daffffd9ad74daffffdfbd68daffffd9ad76daffff8b8568daffff0fafc8b800ea56fa2b422839c1898d64daffff0f876702000080bd5bdaffff000f852f0200008d8550ffffff890424e86d9ff9ff8b9540daffff8b8d54daffff8d840abc8a0100894424048d8550ffffff890424e828aaf9ff8b9554daffffc744240c0000000089742408895c2404891424e87accfdff84c00f8442feffff",
      "sha256": "87cb0cf968bbd40001b479f6962310183b0262bfd2a629960775955c657ddd3b"
    },
    {
      "source": "server",
      "address": "080ca673",
      "hex": "83855cdaffff018b9554daffff8b8d64daffff014a28e982fdffff",
      "sha256": "9e5c764a6d71fa407adbfef78bbc13c8becf155365c6735a9ad268519793208b"
    },
    {
      "source": "server",
      "address": "080ca7a4",
      "hex": "8b8554daffffc744240c0000000089742408895c2404890424e87ecafdff84c00f8446fcffffe9abfeffff8db58adaffff893424e8032f0000c744240c00000000c744240800000000c744240402000000893424e81344000084c074128b8d44daffff89742404890c24e8ad9f0100893424e8452e00008bb55cdaffff85f6740e8d9598eaffff891424e8ed2af9ff8d8d98eaffff890c24e8cf2c0000e9c7faffff8d8d98eaffff890c24e8cc2af9ffe9a6faffff",
      "sha256": "e5916ef57b06ab2bf82e2a93ffc37cdae9b6758bdfb22ae9505bdec7b6361a05"
    },
    {
      "source": "server",
      "address": "080a7240",
      "hex": "5589e583ec288975f80fb645140fb6750c8b5508895df48845f38d04b68d1cc5000000008d0413897dfc0fb77d1080b8bc8a0100000f84a70000006639b8d08a01000f829a0000008b80c08a01003d1f4e00000f878900000069c0b800000080b802d03c08020f84850000008b55088d04b68d0cc28d91c08a01000fb742106629f86685c06689421075396981c08a0100b800000080b802d03c08020f84800000008b55088d04b6c684c2bc8a0100000fb682ba8a010084c0740983e8018882ba8a01000fb645f38b7d088974240489442408893c24e82586ffffb801000000eb0231c08b5df48b75f88b7dfc89ec5dc3807df3000f8571ffffffc7042400000000e86159faff8b5508894424048d8413bc8a0100890424e853dffbffe94affffff",
      "sha256": "9975d748ebdef765ea753bfa74460a0b02b7f1c942044a120602aa572934ebbb"
    },
    {
      "source": "server",
      "address": "0809f940",
      "hex": "5589e583ec38895df40fb65d0c8975f8897dfc0fb67d10c70424c00925080fb6dbe82ace02008d049b8d34c5000000008b450880bc06bc8a0100000f84a3000000c744240485000000c70424c0092508e83bce0200895c2404c70424c0092508e82bce0200c744240401000000c70424c0092508e817ce02008b5508895c24108d5de8c744240c00000000895c24088d8416bc8a010089442404891424e8befcffffc74424080c000000895c2404c70424c0092508e8b6d902008b5508c7442404c00925088b82d0ae01000fb74002890424e8a94d04008b5df48b75f88b7dfc89ec5dc3c744240485000000c70424c0092508e898cd0200895c2404c70424c0092508e888cd020089f884c07516c744240400000000c70424c0092508e86ecd0200eb96c744240402000000c70424c0092508e858cd0200eb80",
      "sha256": "dbbcad851da8fe3e74cb597852c3c6057d4fbbe4707ad1b01e981bdf0b87ed1d"
    },
    {
      "source": "server",
      "address": "08127bc0",
      "hex": "0000c842",
      "sha256": "2238f30df488055daf5e8f362cf904e370011a172d20df193c1b7ae8e5db8e01"
    },
    {
      "source": "client",
      "address": "0040f73d",
      "hex": "3c010f85e8000000e8f61dffffe8411effff8bcee86a1f04008bcee8631f040032db8844241433edbfde1c89008d9b000000008a47fe84c00fb6c3750d8d0c80c6048d1866980000eb788d34800fb707c1e60289861c66980069c0380500008b90ece6d20085d2db80ece6d200c68618669800017d06d80548b751000fb644241489442418db442418dec9dc0d40b75100e8b98f0e00668b4f028a57048986206698008a470566898e246698006689ae26669800889628669800888629669800fec383c7184581ff5e2489000f8c61ffffff8b4c24140fb6542413510fb6c35250b9a8125500e8e8bf0500e929060000",
      "sha256": "97158249f029fea0b506db3069ded9066aa04d316abc413456dda9ccd5aaab21"
    },
    {
      "source": "client",
      "address": "0046b902",
      "hex": "9a50fdff8a4c24188b5424108898190100008b442414880d98729f01a3a0729f01b9f401000033c0bf38088900f3ab5f5e891dd8729f01891ddc729f01891de4729f01891dec729f01891de8729f01881d80729f018915e0729f01c70578729f01010000005bc2",
      "sha256": "8e99ae09a6e45afd9436124412227ce9fa40a5175e74a55246905b4a7d2a39ea"
    },
    {
      "source": "client",
      "address": "00481210",
      "hex": "6aff64a100000000681b89510050b8f415000064892500000000e831600700a13ce452008b15e4729f0133c45733ff3bd7898424f41500000f840101000033c93bd7567e1ab8400889008d9b000000000fb770040faf3003ce83c0144a75f1a1301a890033d233f603c113d68954240c78327f073d00ea56fa762968000000ff6820ffffff68980000006a01e8efdefaff83c40850b9d0405d00e8d115fbffe99a0000008d4c2410e87302fdff689e0000008d4c241489bc2408160000e8ee02fdff33c0a0a0729f018d4c241050e8dd02fdff33c98a0de4729f01518d4c2414e8cb02fdff393de4729f017e30be4408890033d28a56028d4c241052e8af02fdff33c0668b068d4c241050e8c002fdffa1e4729f014783c6143bf87cd58d4c241051e8a92ef9ff83c4048d4c2410c7842404160000ffffffffe8c205fdff5e8b8c24f815000064890d000000008b8c24f41500005f33cce8df5e070081c400160000c3",
      "sha256": "f803dbc20939aa0dc9e17ed1adb8495aff3ed303e33333093c0f9ebb1d5d2711"
    },
    {
      "source": "client",
      "address": "0048cfc9",
      "hex": "8a0d8dc19e0184c90f85240100008b2d90c19e018bd569d238050000f682d2e6d200010f8598200000668bb8266698000fb7cf8d0c490fb714cdde1c890069d23805000080bae8e6d200020f84702000008b35e4729f0183fe630f8d76feffff668b88246698006683f901757333d285f67e1d8b981c669800b9460889003959f67505663939743c4283c1143bd67cee8b90206698008d0cb6c1e10266c78144088900010089a93c088900c68139088900008991400889006689b946088900e9d40000000fb6ca8d0c8966ff048d4408890066c780246698000000e9de0000000f86974b0000892db0f45e00a18cc19e01a3acf45e008b0d94c19e018b1598c19e01890db4f45e008b0db0329f0168dd0100008915b8f45e00e8b938fbff6a018bc8e8f067f7ffa174955e0050e9463f0000",
      "sha256": "1bbeed7a4d538e5a4ae106efd9e735f2b69a761f36dd3ab1bb312946300761cf"
    },
    {
      "source": "client",
      "address": "0048d19d",
      "hex": "55c6058cc19e0100e8268e00005568dd010000e81b4affff5568ba010000e8104affff5568b2010000e8054affff5568b1010000e8fa49ffff83c424e9",
      "sha256": "60767e9b3952aac5db5d5b2fb0193bfe03301270e75d3e36db9193d5cb812a8c"
    },
    {
      "source": "client",
      "address": "0048d379",
      "hex": "e8923effff68b1010000e9600c0000",
      "sha256": "784b25db8968dfba1a717d250eabf66e250d404206d0d9767824723ed1692264"
    },
    {
      "source": "client",
      "address": "0048dc46",
      "hex": "5568e0010000e87f3fffff5568de010000e8743fffff5568b1010000e8693fffff0fb605b8f45e008d0c400fb705b4f45e0083c418c604cdf01c8900008b0db0329f018d1440681c030000c604d5f01c890000e8022dfbff3bc5742d80b8190100000175248b0db0329f0168dd010000e8e52cfbffc780000100001e010000c78004010000910100008b0db0329f0168dd010000e8c12cfbff558bc8e8f95bf7ff6801020000e9",
      "sha256": "fd09432cc9985006d4db23b11e309ca85b9c5700141f884acc88e41363e6c7e3"
    },
    {
      "source": "client",
      "address": "0048e658",
      "hex": "8b2de4729f0183fd63a0b8f45e007c2668000000ff6820ffffff6a316a01e8150bfaff83c40850b9d0405d00e8f741faffe9e80000000fb6c08d0c80c1e1020fb78124669800993bd67f0a7c043bc773048bf88bf233c085ed7e30ba46088900eb068d9b000000008b991c669800395af67510668b1a663b99266698000f84bb0000004083c2143bc57cdd8b1db0f45e008bc369c0380500000fb780d8e6d200993bf27c0f7f043bf876098bf8899424c02c00008a15adf45e006629b9246698008d44ad00c1e0026683b924669800006689b84408890089983c0889008890390889008b9120669800899040088900668b9126669800668990460889007707c681186698000045892de4729f01c705e8729f01ffffffffc68038088900018b0db0329f0168dd010000e81a22fbff6a008bc8e85151f7ff6a00e99f340000",
      "sha256": "e71153b3e45798ca38e58d03b9c9ca041df8d2ffc7abbbbc63a364db654b1ff7"
    },
    {
      "source": "client",
      "address": "004924ec",
      "hex": "c9cf4800",
      "sha256": "59349dcddafbb00b7a05c1185ff3b7cd06089967ffdcc9af76953f1c9e2b7d36"
    },
    {
      "source": "client",
      "address": "004925d4",
      "hex": "58e64800",
      "sha256": "960a6c7b04e877fdae79a4390b2cc8e6ea5716b98b7aa42492f650a94af9867a"
    }
  ]
}
```

root主审复验：默认归档PASS；五个明确路径完整原源模式PASS（四文件SHA/25机器锚/四静态表/11行），14畸形向量拒绝。只证明静态机制，不是现服出售报价。T374已在独立worktree实现5904–5910当前非堆叠count1的纯模型；root保留当前配置核验、报价会话/公共接线和实服调度。
