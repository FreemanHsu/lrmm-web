# T066 普通商店与单件 3704 静态契约

2026-12-07；任务基线 `09e8d5a`。有限独立研究，待主验；仅本报告、研究工具和任务单。本轮没有网络、登录、SQL、控制台、服务重启、真实消费或生产代码修改。

## 结论与证据边界

原1707普通商店使用 **9B→9C 目录，9D 购买，85 背包及 BE 金币结果**，不是 A6/A7 Lua 任务菜单。可复用已有 NPC 身份、位置、epoch、互斥与失效机制，但不能把商店伪装成 `NPC_QUEST_90` 或复制一套硬编码 NPC。

离线原镜像中 `s_npc_sale.MYD` 唯一 `sale_idx=3704` 的有效固定行属于资源 **90**，`sale_type=2, buy_ratio=50`。同镜像 `s_npc` 资源90为 `type=2, birth_zone_idx=57, x=100,y=104`；原 `N0090.sct` 为「普通道具商人」，客户端menu type2，显示「买@卖」。这建立本项目静态部署中的候选店铺和商品，不证明**当前运行实例**已加载该行、店铺当前营业、玩家当前可见、当前目录槽号或税率。已有 T014 现服配置查询仅覆盖51/52任务NPC，不能借用作90的当前部署证明。

原脚本 `script/*.lua` 及 A6 的加载/分派已由 T014 审核；本次9B/9D可达链为原生函数，不进入 `CQuest::doQuest`，故无应复制或执行的购药Lua。未打开任意 Lua 分支；没有因Lua目录存在就推断商店营业。

静态物价 `s_item.price=10000`，店铺50%倍率得到**目录基础单价5000**；最终GP价再按9C返回的地图税率乘数计算。不能把5000写死成实服承诺。已有T011现服只读证据确认3704类别/堆叠/效果，查询不含price或商店行，因此不证明当前售价。本轮不扩其他商品、出售、宠物、付费商店。

## 协议与原生依据

下表均为解密正文，不含外层封装；所有多字节整数LE。

| 阶段 | 格式 / 范围 | 直接依据 |
|---|---|---|
| 打开购买目录 | `9b npc:u8 mode:u8`，普通购买mode=0；npc为当前地图kind5索引0..63，非资源90 | C `48639e–4863e1`；Z `80dfd10`两次ExtractByte，`80cab00`→type2跳表→`80c8370` mode0→`80c8170` |
| 普通目录 | `9c npc:u8 mode:00 tax_ratio:u8 count:u8`，count组`kind:u8 resource:u32 base_price:u32`，共`5+9*count`字节，最多100项 | Z `80cab51–74`头，`80c8395/83b8`mode，`80c8170–823e`目录；C 9C分派`414bbe→40f620`，`40f6a0–733`读取同结构 |
| 购买 | `9d npc:u8 tax_ratio:u8 line_count:u8`，逐行`catalog_slot:u8 quantity:u16` | C `481f7e–482011`，Z分发表9D→`8088983`→`80dfc80`→`80c9950`；税率先校验，行数1..100，每槽0..99 |
| 背包 | 现有 `85 slot:u8 mode:01 record:12B` | `AddMyPocketItem@80a3ff0`→`80a414b SendRefreshPocketItem`；已有gameplay codec可复用 |
| 金币 | `be gold:u32`，恰好5B；是当前绝对值，不是delta，无actor/请求/NPC字段 | `SetAsyncGold@809c6b0`；C BE分派`414ce0→403230`，`403249–250`读取并替换`891a30` |
| 入图金币 | `66`内106B角色record的`record[20:24]`，即正文`[27:31]` | `MakeHeroPacketData 80b415d–4163`从hero+28写record+14hex；`80b42b7–42c9`AddStruct106B |

购买处理器调用IsValidNPC时传NPC自身type，并非单独强制NPC type2；网页仍必须用已审核服务和真实目录收窄，不能因服务器可能接受而开放任意NPC。

目录kind=2为普通物品类别，**不是货币种类**。9D不含商品ID、单价、总价、货币类型或请求ID；服务器用NPC资源的目录槽查商品与基础价，然后扣hero+28的GP。`tax_ratio`是百分比乘数（100=1.0），不是税率增加量：`HGMS_ZS_CHANGE_TAX 808dd61–79`除100写float和原u8；`GetCurTaxPrice@80cdb70`计算基础价×当前乘数+0.5后截断，乘数1直接返回基础价。客户端`4ab550/4ab5e0`同样缓存比例并换算展示价。

加载商店SQL字面为 `select * from s_npc_sale where sale_type = %d`，调用传2（`808515d–5176`）。`8085720–58ac`把行按加载顺序加入目录并计算 `trunc(item.price * buy_ratio / 100)`。静态MYD物理顺序中3704是资源90的第15行，但**SQL无ORDER BY，绝不能将槽14写死**；实际9C的逐行位置才是本次目录槽。目录不另发slot字段，客户端`40f713`存循环序号。

3704 `maxCnt=999`：请求quantity单位是**单个物品**，不是一组999个；单件quantity=1。`80c9afe–9b14`要求1..maxCnt（非堆叠物品上限按1）；`80c8711–19`把请求量写入新记录数量，普通堆叠不乘店铺“包数”。本任务只允许将来单行、单件，禁止多行购物车部分成功语义混入首实现。

## 成功顺序、容量与拒绝

单件普通购买的原生顺序：

1. `80c99a2`校验NPC；`80c99ae–9a12`比较请求税率与地图当前税率；随后解析目录槽与数量、类型2及有效商品。
2. `80c8619–862b`算含税总GP并比较当前余额；不足返回false，没有扣款、没有背包改动。
3. `80c863b`调用AddMyPocketItem：先扫描同ID可容纳完整新增量的堆叠槽，再扫描空槽；80槽均不可用返回负值。单件3704堆叠从986到987可以容纳，满80槽也不等于一定无法堆叠。
4. 成功先写背包并`80a414b`排入85；`80c86eb`才减GP，然后记税；外层`80c9b71`总是SetAsyncGold并排入BE，包括已进入商品循环却购买失败的路径。

因此同一连接正常单件成功发送队列顺序是 **85 → BE**。没有独立购买成功ACK，也无线上事务ID。若在85之后断线，客户端已观察到物品但未观察到扣款，不可将尚未收到BE填为成功，更不可补发9D。重新认证后的66/68仅提供新的权威资产，不足以倒填旧请求成功。

| 条件 | 原服务端行为与客户端后果 |
|---|---|
| NPC索引>63 | `80dfc9b–80dfcbf`主动断开；只做离线边界拒绝，不实服探测 |
| NPC不活跃、类型校验失败、距离Chebyshev>16 | `IsValidNPC@80c9210`返回1，无购买ACK；位置必须来自同epoch权威实体 |
| NPC服务关闭 | NPC+e0非0返回2；`SendCheckValidNpc`发`52 00 npc:u8`，不扣款。52无请求ID，亦可来自其他服务/状态变化 |
| 角色内部state字节client+1d8a5非0 | `80c997a–998e`静默退出；不赋未经证实的业务名字 |
| 税率变动 | `80c99b9–99fa`发`f3 09 00 00`，不买；F3通用、无请求ID，不能全局解释成购药拒绝 |
| 行数0或>100 | 静默返回，无BE |
| 单行槽>99、数量0/超堆叠、无效商品或非type2 | 跳过该行，最后可发同值BE；不是成功ACK |
| 金币不足、背包无法容纳 | 内层false，循环提前结束，最后可发同值BE；不扣GP、不发新增85。不能仅靠同值BE确切区分这两个原因 |
| 重复9D | 原请求无去重号；每次重新执行条件与购买。网页必须本地幂等，不可把TCP可靠性当经济幂等 |
| 发送前取消 | 网页可纯本地取消/关窗，零9D；原商店关闭UI完整分支未在本有限批次全部追完，不能直接套A7关闭实现作其完整原版证明 |
| 发送后取消或断线 | 未发现9D交易撤销/取消令牌；关闭UI不撤销购买，未知只同步、不回滚、不重发 |

原客户端购买前另有本地金币与空格检查（`48d2b2–48d377`）：检查空槽数≥购物车行数，可能比服务端允许堆叠更保守。网页若采用服务端堆叠容量判断，应明确这是UI差异；首批也可保守要求至少一个空槽，不宣称复制原客户端所有购物车体验。此处没有操作重要现装备/宠物或满包试探。

## 最小下一实现契约（有条件，尚未实现）

先实现被动金币和目录codec，补`66`金币及严格`BE`绝对值投影（新epoch清旧值；非online冻结旧操作），保持未知金币时不消费。`gateway/entry.py`目前未暴露record20金币，`gameplay.py`已有85/68；`npc.py/dialogs.py/npc_policy.py`仅A6/A7菜单，不能把9C塞入现有A7 options或以文字匹配批准购买。

通用服务描述可含 `service=ordinary_shop, client_menu_type=2, server_type=2` 与证据版本；资源90仅是已研究候选。运行时必须绑定新鲜9C的npc/当前资源/epoch/连接/本地revision、完整row字段和税率。浏览器只表达“当前目录中3704买1件”，不提供任意协议、数量、单价或货币。锁内重验目录未失效、同一可见kind5身份、权威距离/稳定移动、角色活着、完整背包/金币及其他资产/NPC/移动/战斗/技能互斥。目录关闭/身份变化/服务52/切图使revision失效；pending存在时关窗不释放资产锁。

单请求记录发送前金币、全部相关3704槽完整记录、总数量与RX屏障；单行单件9D只在显式确认后发送。发送后只有同client/world/epoch且屏障后的**准确新增1件3704权威85/68后置条件 + BE权威余额减少本次含税单价**都成立才confirmed。85单独或BE单独、意外槽/金额变化、发送异常/超时、相冲突52/F3均unconfirmed/conflict并重同步；金额不从本地先扣，物品不先加，不靠收到9C或BE推成功。与现有统一256 request_id及资产锁合用，同ID不重复发送，新epoch不重放；所有HTTP/SSE/超时回调保留原连接身份隔离。

建议首实现只放行正整数基础价、税率100的单件3704（本地有限策略，非协议限制）；非100目录可只读展示原始比例但禁买，直到对应浮点舍入与价格边界专项核验。即使本次静态基价5000整除，不要将通用价格计算未经核对扩到所有商品。没有余额变化且无85不得自动判定服务端拒绝；自然超时恢复即可，不主动制造金币/容量不足。

**开始任何真实单件测试前仍需主独占核验**：当前90配置及3704售卖/price、服务端版本、当次可见npc索引和服务状态、真实9C目录税率/数量/商品、初始66金币、原八宠/30物品基线。本次复验的entry-packets及gameplay-fixture没有9C/9D/BE购买样本；本报告不是当前开店或成交验收。当前证据足以定义codec和条件契约，尚不足直接启用生产购买入口。

## 复验与来源

默认命令 `python3 -B tools/research_basic_shop.py` 只读取本报告归档和仓库历史fixture，无/tmp依赖；检验机器码/静态行摘录SHA、目录和金币边界、原66金币偏移。默认明确不重新认证原EXE/镜像。完整复验须显式提供六个路径：

```sh
python3 -B tools/research_basic_shop.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm \
  --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw \
  --npc-sct '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/N0090.sct'
```

服务器临时副本仅用于可选full-source，其SHA与T056当时核验一致，不代表本轮读取现服。镜像只读解析白名单6个S_Data表、不挂载、不读账号表、不启动MySQL；SHA按成员文件计算，不宣称整个大镜像已哈希。MYD偏移/10B行只适用于固定哈希版本，不能当通用数据库解析器。NPC表名称的历史字符编码与SCT不同，保留原UTF8解码结果，不用乱码名称定位服务。合成9C/9D/BE向量明确为虚构字节，只测试结构，未发送。

下方保存精简机器码（右端由hex长度决定）、固定静态行、SCT原文及源SHA；机器码锚覆盖目录、请求、拒绝、加袋/扣款/金币顺序和分派。默认工具不能凭校验和证明完整控制流，报告控制流来自上述完整源审；full-source逐锚对齐并复验整表唯一3704引用。

<!-- T066-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "server": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "server_asm": "dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea"
  },
  "table_sha256": {
    "s_npc.frm": "c37b5f7bcc5cd92c2b3e348abfead395baaa48f70489c81184d843e4c3d4bc46",
    "s_npc.MYD": "8920ce8cba7fc502ef6c9ee002de486d31c7ab656d84123e5bdb19e276fd1aed",
    "s_npc_sale.frm": "77aeae8dc385be92461e0c219cc725dd152576c48cf0eb6c736e0f2618d04323",
    "s_npc_sale.MYD": "21829745513dab0aa02983073a61915701920f33cd9efac39180817374d5b9bc",
    "s_item.frm": "33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b",
    "s_item.MYD": "73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348"
  },
  "static_rows": [
    {
      "file": "s_npc.MYD",
      "offset": 4286,
      "hex": "02393012e8849fe58dafe8849be99a86e9a9b4e6af9b01320235370331303003313034013001320235300130",
      "sha256": "7df54f41de6454bb7e4e770c92c1b5c9c4d399fded1b9a03147074201344fd70"
    },
    {
      "file": "s_npc_sale.MYD",
      "offset": 13820,
      "hex": "ff5a0002780e00003200",
      "sha256": "94aceb33b2537a1b446b2b74885f15ffe1ff5fff031124965715045c78cf08d7"
    },
    {
      "file": "s_item.MYD",
      "offset": 202643,
      "hex": "04333730340a4850b2b9b3e4d2a9cbae05313030303001300130013203393939013001300130013001300130013001300130013001300131013001300130013001300130023130013001300130013001300130053332373637013001300130013001300130013001300130013001300130013001300332363201300130",
      "sha256": "6f3aff902fa857b4241c6e718d0a365a1f5007103f22a7692a66233c90e9dfbb"
    }
  ],
  "npc_sct_sha256": "d7c22ff9e23de84093b99ac4404d26f987338f82de272eceede160294a208925",
  "npc_sct_plain": "90\t普通道具商人\t44\t5\t0\t2\t2\r\n我是马吉利塔的道具商人。全城都没有像我卖那么便宜的\r\n如果有没用的东西就给我吧！给你丰厚的价格..\t\t\t\t\t\r\n买@卖\t\t\t\t\t\t\r\n",
  "fixtures": [
    {
      "path": "tests/fixtures/entry-packets.json",
      "sha256": "b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a",
      "historical_gold": 4172224935
    },
    {
      "path": "tests/fixtures/gameplay-fixture.json",
      "sha256": "94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f"
    }
  ],
  "anchors": [
    {
      "source": "client",
      "address": "00481f7e",
      "hex": "689d000000eb0d",
      "sha256": "53850c89cf09f97285a13f7f8f70f398420da0e80de8ef233cd23b9669120353"
    },
    {
      "source": "client",
      "address": "00481f9b",
      "hex": "33c0a0a0729f018d4c240450e814f6fcff33c98a0d40d55200518d4c2408e802f6fcff33d28a15e4729f018d4c240452e8f0f5fcff393de4729f017e3456be440889008bff33c08a46028d4c240850e8d1f5fcff33c9668b0e518d4c240ce8e2f5fcffa1e4729f014783c6143bf87cd55e8d54240452e8ca21f9ff",
      "sha256": "c9d6918a09a4f1d93e4c3f0d51f9822309a2061a89556a4b63bc693fd4707e7f"
    },
    {
      "source": "client",
      "address": "0048639e",
      "hex": "8d4c2410e889b1fcffc78424ec2b000003000000689b0000008d4c2414e800b2fcff33d28a15a0729f018d4c241052e8eeb1fcff568d4c2414e8e4b1fcff8d44241050e971feffff",
      "sha256": "46ab186dac96cbb42c86bc05f9d5c7c8f66905389276ffe3c91322e41bfe7d2b"
    },
    {
      "source": "client",
      "address": "0040f6a0",
      "hex": "8bcee81920040084c00f858e000000e88c1effffe8d71effff8bcee800200400b928d5520050e885be09008bcee8ee1f04000fb6c033ed85c0894424147e44bf1c6698008bcee8d51f04008bcee80e2004008bce8bd8e80520040050b928d55200c647fc01891fe8d4be09008947048b44241466896f0a4583c7143be87cc58a5c2413",
      "sha256": "b7aba36fc87a3a645a18fe57a37b1490faed72e4778e9e872cdd4a069b873c9f"
    },
    {
      "source": "client",
      "address": "00403249",
      "hex": "e8b2e404003bc6a3301a8900",
      "sha256": "4868107a6b89c56e9dad452894ea46348c612cdc14c0e3680c3ed46c15ec43d1"
    },
    {
      "source": "client",
      "address": "004ab550",
      "hex": "8a4424048841180fb6c089442404db442404dc0d40b75100d95908c20400",
      "sha256": "0d42b0a7faea3a46fbdd7f302a7f5720f7a3fc6cc82b85cf80d96ac8d46893e0"
    },
    {
      "source": "client",
      "address": "004ab5e0",
      "hex": "8b442404db44240485c07d06d80548b75100d84908d8055cd45100e88cd10400c20400",
      "sha256": "4c8777504612295652c835d2166eb74238d8ea91ca8d2e27aaf7559e86c877d4"
    },
    {
      "source": "client",
      "address": "0048d2e0",
      "hex": "80380075014183c0183d5c2489007cf03bce7c7483ff03742a83ff0474253b15301a8900770fe8154cffff",
      "sha256": "1ff92e65697010dd256370e0a7c3f6ac928994f09ee95de0e3823dea9263ff5b"
    },
    {
      "source": "client",
      "address": "00414bbe",
      "hex": "68b05d5300e858aaffff",
      "sha256": "e2843a64de4be01222f153ecdce13a658d0b2f96e259c44478264585e83edee7"
    },
    {
      "source": "client",
      "address": "00414ce0",
      "hex": "68b05d5300e846e5feff",
      "sha256": "5f5aa1876c218fd9cad65d26a1430b5ec2b3fecdf845e4a70c5466250e702828"
    },
    {
      "source": "client",
      "address": "004150c0",
      "hex": "4e",
      "sha256": "8ce86a6ae65d3692e7305e2c58ac62eebd97d3d943e093f577da25c36988246b"
    },
    {
      "source": "client",
      "address": "004150e2",
      "hex": "62",
      "sha256": "3e23e8160039594a33894f6564e1b1348bbd7a0088d42c4acb73eeaed59c009d"
    },
    {
      "source": "client",
      "address": "00414f74",
      "hex": "be4b4100",
      "sha256": "1b8ac1fbe4baa3988cfe6dfcb078ba5a96294f72c9850ac6504b5a0b9020b70e"
    },
    {
      "source": "client",
      "address": "00414fc4",
      "hex": "e04c4100",
      "sha256": "aa72eb0f587d05f3f34c9547b1459a06f79c1bd7683a9542f610e0efae3cd819"
    },
    {
      "source": "server",
      "address": "0808896c",
      "hex": "8d95e2efffff89542404893c24e892730500e9cdf9ffff8d85e2efffff89442404893c24e8eb720500",
      "sha256": "53d4942f5685ab4f15e26b777da5befc3046b9729f5c4cc894bd9ae788cbc27e"
    },
    {
      "source": "server",
      "address": "080dfc93",
      "hex": "893424e855cbfeff3c3f89c2762f",
      "sha256": "a8c5f552e6ecce0258821283e474e897e5eafb4ce47cd23b26c0b38770933628"
    },
    {
      "source": "server",
      "address": "080dfd26",
      "hex": "891c24e8c2cafeff891c2489c6e8b8cafeff89f280fa3f7631",
      "sha256": "bef66ed9489b799f19fafb477dbca7f666b859c45a38fedf612ef2b7add3eaf3"
    },
    {
      "source": "server",
      "address": "080cab51",
      "hex": "c74424049c000000c70424403a2508e86b1c00000fb64304c70424403a250889442404e8571c0000",
      "sha256": "e870e48ac57e4dbfe7c9ffd5b571b594ac35a2e55c0988a13d49359b35df9b5f"
    },
    {
      "source": "server",
      "address": "080c838b",
      "hex": "0fb6c389442404893424e83644000080fb017431721031c080fb02746f83c41c5b5e5f5d90c389742404893c24e8b3fdffff83c41cb801000000",
      "sha256": "cd8fbf44ac1a9643bd5ebf9816e91b37553a0822ef2fbcf490ab93fff6a18c6b"
    },
    {
      "source": "server",
      "address": "080c8183",
      "hex": "8b42300fb6804ca22b00893c2489442404e8374600008b55080fb74202893c2469c0c00b00000fb6809c62750889442404e817460000",
      "sha256": "5f241cd3f0f64aef2577a16ffef47baaf18d20082a8108ca0d60e0ae548dc113"
    },
    {
      "source": "server",
      "address": "080c81c0",
      "hex": "0fb680a462750883c601893c2489442404e8fa4500008b55080fb74202893c2469c0c00b00008b8403a862750889442404e84a5200008b55080fb74202893c2469c0c00b00008b8403b062750883c31889442404e82752000083fe6474198b55080fb7420269c0c00b00008d040380b8a0627508007589",
      "sha256": "b3f8ea97667f69c3704c5ba276d4cc092211f2f76499cc9c1cd553e169329da9"
    },
    {
      "source": "server",
      "address": "080c997a",
      "hex": "80bc02a5d8010000740c81c46c2000005b5e5f5dc3",
      "sha256": "c472fcf2873bcb520e27716b8f13e560d70200dbe1dd03e15e9e5507e925590c"
    },
    {
      "source": "server",
      "address": "080c99ab",
      "hex": "893c24e83d2e00008b4d088b513038824ca22b0074518db5c6dfffff893424e8113d0000c744240c00000000c744240800000000c744240409000000893424e82152000084c0740c89742404891c24e8c1ad0100",
      "sha256": "92cc371ecdb953c39391389abd4a7ca603b97c0de74913032c2262ec4abbc3ba"
    },
    {
      "source": "server",
      "address": "080c9a12",
      "hex": "893c24e8d62d00008885bfdfffff83e8013c630f8759ffffff",
      "sha256": "81d7d21104077aaf6b89c938f8a0e33ed346036c36ed7a8aa24fa44772c3c05b"
    },
    {
      "source": "server",
      "address": "080c9ac3",
      "hex": "893c24e8252d000089c3893c24e8ab38000080fb6389c177548b55080fb742020fb6d38d145269c0c00b00008d14d08b9aa862750869c3b80000000fb780b2cf3c086685c07502b0016639c8721f6685c9741a80baa062750800741185db740d80baa462750802745d",
      "sha256": "bce2f1c057cf215f750d97909b4a3a843125c221f377caaa5fc8f87e183071c3"
    },
    {
      "source": "server",
      "address": "080c9b55",
      "hex": "8b85b8dfffff0305dc0510098b909400000083c06c89042489542404e83a2bfdff",
      "sha256": "b6157666553f87f221199ef6fe08d666b2ac3ed07e8ca6c943850b0f1cd1d8cd"
    },
    {
      "source": "server",
      "address": "080c9b89",
      "hex": "8d85d4efffff894424208b82b0627508c744241c02000000c744241400000000c744241000000000894424180fb7c18944240c0fb7c3894424088b85b8dfffff0305dc05100983c06c894424048b5508891424e82fe9ffff84c00f8454ffffff8385c0dfffff01e93bffffff",
      "sha256": "333859a9b78e47b4772b9d08e1b913c2b1def16170766e14c08f234b090f33fc"
    },
    {
      "source": "server",
      "address": "080c8609",
      "hex": "8b45208b5508894424048b4230890424e8525500000fb75dac0fafd88b450c3b58280f8712ffffff8d559889542404890424e8b0b9fdff6685c00f88fafeffff",
      "sha256": "3c1bfa104d9a08789699d840bddb8e9f998bdb44d3f423feac929237987de1f4"
    },
    {
      "source": "server",
      "address": "080c86e4",
      "hex": "8b550c0fb745ac295a288b5508894424088b4520894424048b4230890424e8f9790000b801000000e934feffff0fb75588668955ace9abfeffff",
      "sha256": "e32e52f3eda60aaa9655c6f722b10dcfa96a6249e303c76b628a2841df08ba5d"
    },
    {
      "source": "server",
      "address": "080a4080",
      "hex": "83c60183c32883c22883fe500f84c600000080babc8a01000074e53b8ac08a010075dd0fb7bad08a01000fb7c70345ec3b45e80f8ef00000008b45e480b8b1cf3c083c75bb",
      "sha256": "ed714f16358347cb714e048e26bcb848ed282524a340ed5bc50f069858c7fb02"
    },
    {
      "source": "server",
      "address": "080a4134",
      "hex": "89f00fb6d88b5508c744240800000000895c2404891424e8f0b7ffff0fbfc6e9bafeffff",
      "sha256": "29076fb18b9668269a11fa1398b56ca275769d18e645af3564116c03207b49a8"
    },
    {
      "source": "server",
      "address": "080a4158",
      "hex": "8b45086631f6eb0f83c60183c02883fe500f849efeffff80b8bc8a01000075e88b450c8b5508894424048d04b68d84c2bc8a0100890424e83c0efcff",
      "sha256": "7a44aadaef5ba281c68520a3ef325a19e0ccb74dc784d9e385e60c70a64effcd"
    },
    {
      "source": "server",
      "address": "0809c6b7",
      "hex": "8b5d088b450c894328c70424c0092508e8c4000300c7442404be000000c70424c0092508e8f00003008b4328c70424c009250889442404e84d0d0300c7450cc00925088b83d0ae01000fb7400289450883c4145b5de9af800400",
      "sha256": "8c929dd226a1901dceecc5d14f2d05ac8d01b1aa516befd3e03085f996e08d0c"
    },
    {
      "source": "server",
      "address": "080b415d",
      "hex": "8b4328894614",
      "sha256": "efdd87cbc327ab251a7f76051e963c8a8407a7df1249600779e1e04945c90ead"
    },
    {
      "source": "server",
      "address": "080b42b7",
      "hex": "8b550cc74424086a000000895c2404891424e8e2900100",
      "sha256": "6076e0d5fc41c7b610065910591fe10ba237225a00db05971eaf9528081d2f65"
    },
    {
      "source": "server",
      "address": "080c92b4",
      "hex": "e8277cfcffba010000006683f81077ab80bfe00000000119d2f7d283e202eb9b",
      "sha256": "c850090d0c6b21006b21a614aab4f90f462dfb15d2e75e92976c5019f28c1e3b"
    },
    {
      "source": "server",
      "address": "080c9338",
      "hex": "e8d3feffff3c0289c374100fb6c38b75f88b5df48b7dfc89ec5dc38db5e6efffff893424e87f430000c744240452000000893424e85f340000c744240400000000893424e84f3400008b55080fb6420489342489442404e83c34000089742404893c24e820b40100",
      "sha256": "5f0b33a550c71cc80cf72ba51367cb8ea63b2352357a172f0a3bac468d025cec"
    },
    {
      "source": "server",
      "address": "0808515d",
      "hex": "8d95e0fbffffc744240802000000c744240444c81208891424e8fd72fcff",
      "sha256": "b026058818b67e17ccba0ff352525b079a18fe7f20de12e551d1677ea9f8ed00"
    },
    {
      "source": "server",
      "address": "08085749",
      "hex": "e8b250fdff8d4de08883a4627508c74424080200000089742404890c24e89550fdff8d93886275088942208d4de089957cfbffffc74424080300000089742404890c24e86f50fdff80bba46275080189c1668983ac627508742680bba4627508020f84890000000fb7979c627508b89062750883c201668954070ce911faffff",
      "sha256": "44626846d5ee3bbc6210bebb7bd607de4bfb82ae9f6d22261dff30089b89762c"
    },
    {
      "source": "server",
      "address": "08085839",
      "hex": "8b857cfbffff31d2694820b800000052d9bddefbffff8b81accf3c08500fb783ac627508df2c2483c408500fb785defbffffdb042483c404dec9b40cd835c07b1208668985dcfbffffd9addcfbffffdfbdd0fbffffd9addefbffff8b85d0fbffff8983b06275088b81b4cf3c088983b4627508",
      "sha256": "8c58fa7190ae277c43e7c2748d62f55fb783b5d5bfb2c46902f69a7bd4e2deee"
    },
    {
      "source": "server",
      "address": "080cdb7c",
      "hex": "d98048a22b00d9e8d9c9dde1dfe0ddd99e75117a0fddd8c989d031d2c38db4260000000089d031d25250df2c2483c408dec9d905847b1208dec1dd1c24e8aaf1f7ffc9c3",
      "sha256": "a19c9697df57da179ad766de4385afddd099102150902e1431e61a4a20517737"
    },
    {
      "source": "server",
      "address": "0808dd61",
      "hex": "0fb6fa5789fadb042483c404d835c07b120888904ca22b00d99848a22b00",
      "sha256": "3d8c78f093366d77fd4f03ebbf0a7cf3448ddb03f7a340c92b84ca29545977ac"
    },
    {
      "source": "server",
      "address": "0812c844",
      "hex": "73656c656374202a2066726f6d20735f6e70635f73616c652077686572652073616c655f74797065203d20",
      "sha256": "cd41c3dbe88b60be324afea565b5c53f22d2c8e10de6f822ad700099daaac676"
    },
    {
      "source": "server",
      "address": "08127b84",
      "hex": "0000003f",
      "sha256": "d99e58435243d9fef9c88273b8d553b4fba4d0baf8009d29eae74fa99e0d9f57"
    },
    {
      "source": "server",
      "address": "08127bc0",
      "hex": "0000c842",
      "sha256": "2238f30df488055daf5e8f362cf904e370011a172d20df193c1b7ae8e5db8e01"
    },
    {
      "source": "server",
      "address": "0812e0d8",
      "hex": "e2ab0c08",
      "sha256": "36896ec98737b4a852e930861a5c82062c97dc61cc15e9e6a40839887e915a3c"
    },
    {
      "source": "server",
      "address": "0812cf48",
      "hex": "6c890808",
      "sha256": "b942308e9a8524d0d140e2c3a6d0a618635cdbe9d88ff4bf45ab2424102a37f2"
    },
    {
      "source": "server",
      "address": "0812cf50",
      "hex": "83890808",
      "sha256": "51d635afe845c775c58e0f362e86a7231d58fdbd3c9d36ec4bbee8a50ac41884"
    }
  ]
}
```
