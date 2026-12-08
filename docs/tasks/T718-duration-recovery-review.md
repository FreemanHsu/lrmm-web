# T718 — 宠物治愈恢复后的 duration 差异有限复核

2026-12-08；root 分派基线 `9562ed3`。仅新增本文，不提交。复用 T035/T037、T250/T252；只读 actual02 报告/原包、既有研究工具、固定历史 ZoneServer ELF/反汇编与原磁盘镜像中白名单 s_item 静态表。没有读取凭据或用户表，没有 SQL、联网、登录、浏览器、进程/配置操作，没有修改产品代码、缓存或原始证据。没有重读原客户端：既有 T035/T037 已证明 record12 字段，当前分歧是服务器计时/持久化路径，服务端原依据足够。

## 有限结论

**当前九条 duration 差异符合已核原服务器的正常计时机制；它们不是足以证明资产变化的严格不等。** 六件背包为 `duration_type=2`，按秒计算包含离线间隔的剩余时长；三件已装备物品为 `duration_type=1`，保存时扣已装备在线时长，重登不补扣离线间隔。两次68生成时还会在临时副本计算当前剩余值。因此恢复前后严格要求所有 duration 字节相等，会把原有计时行为当成失败。

结论限于这次已钉住的九条记录与调用链，**不是所有物品 duration 均可忽略**。当前样本的精确每秒扣减未被独立的服务器/SQL时钟样本证实，不能声称持久化整体已验收、不能把历史 `report.status=failed` 改成 passed，也不能把结果扩成无限幅度下降可接受。可以另附本复核说明，将“非 duration 资产字段一致、已知时效差异符合原计时”与“原 driver 全项 passed”分开表述。

## 实际差异与时间来源

只读来源：`var/t716-pet-heal-actual02/report.json`（SHA256 `dab8ccb9352901cce217a0ef3203f0ef060e54c3b7b9d13c1093e6852dbaf411`）及 `packets.ndjson`（SHA256 `2ed48f7c0ee0d74409049eb44bac523d4f5080fcdf970d8928d8fe8a8c27ab42`）。root 负责归档，本文未移动/改写它们。report 保持 `failed`，failure 为 `Recovered assets changed or operation replayed`；确认单仍是 `confirmed`，MP/HP/success 三证为 true，恢复后保留 `prior_session=true`，正常关闭 epoch340 的核查为 true。未重做治愈验证。

|位置|item|恢复前 duration|恢复后 duration|差值|静态 duration_type|
|---|---:|---:|---:|---:|---:|
|pocket/0|940|2254176|2254173|−3|2|
|pocket/3|1411|958177|958174|−3|2|
|pocket/4|1412|958177|958174|−3|2|
|pocket/7|1050|2254177|2254174|−3|2|
|pocket/8|4225|871777|871774|−3|2|
|pocket/12|1051|2254177|2254174|−3|2|
|equipment/1|9315|2577936|2577935|−1|1|
|equipment/3|9001|2578010|2578009|−1|1|
|equipment/11|9485|31846|31845|−1|1|

独立比较 `cast_result.world.inventory` 与 `recovered.world.inventory`：两侧20个背包槽、11个装备槽的键集合一致；唯有上表九个 duration 不等。所有 item/count/slot/option/option_level/synergy/synergy_level 及其它记录 duration 精确相等；没有把整个 inventory 排除检查。更广的受保护资产与治愈操作三证沿 root 原验收，不由本研究替代。

**原值并非采于 before_cast 的时刻。** epoch338 的68 `received_ms=2164317596.946083`，epoch339 的68 `2164320727.419166`，两次权威物品记录实际观测间隔 **3.130473083秒**。`before_cast.bridge_ms=2164318359.358833` 至 recovered `2164320922.577291` 的2.563218458秒只是网关快照采样间隔；前快照仍沿用旧68。不能用2.56秒作为 duration 的唯一计时起点。received_ms 本身是本地观测时间，不等于服务端 time(NULL) 或数据库 NOW()。

## 原函数依据：单位、发送、保存与重登

内部物品记 I：`+0x20` 为 duration，`+0x1c` 为 type1 扣时基点，`+0x24` 为 type2 扣时基点。配置记录 S=`0x083ccf80+item_idx*0xb8`，`S+0x80` 为配置 duration，`S+0x82` 为 duration_type；不要混淆物品 type、计时类型和时长检查桶。

|原函数/地址|可复核逻辑与边界|
|---|---|
|T252 `MakeNew@08064dd0`，关键 `08064e23..08064eb5`|type1/2 配置 duration 乘60写 I+20；`time(NULL)` 初始化基点。配置单位分钟；内部/封包/SQL字段为剩余秒数，不是Unix到期时间。3/4没有这条乘60，不能泛化。静态配置 duration 不是既有资产当前剩余值的上限，可能存在另行 override，不据此诊断旧资产。|
|`CheckDurationToType@080652b0`，type1 `08065300..0806533e`、`080653ba..080653c4`|type1 用 `now−I+1c`，仅正差扣到最小0；随后更新+1c/+24。计时以传入 `time(NULL)` 秒值为准，不是每发一次包固定扣1。|
|同函数 type2 `0806533e..080653e8`；`CheckDurationFixed@08064760..0806481c`|type2 用 `difftime(now,I+24)`，负差钳0，截断整数秒后 `max(0,duration−delta)`，更新两个基点；Fixed首先明确只接受type2。|
|T252 `MakeItemPacketData@0809f6a0..0809f799`|复制整个I到栈上临时副本；按检查桶查 `(DB_ITEM_TYPE,slot)`，若存在计时注册，在副本调用 `CheckDurationToType(time(NULL))`；将副本+20原样写 `record12+6:u32`。发包并不直接修改原I的duration。|
|`SendMyItemData@0809f7a0`，背包 `0809f7ba..0809f875`，装备 `0809f875..0809f915`|68背包/装备分别传DB_ITEM_TYPE=0/2，均调用同一MakeItemPacketData；85也调用它（T252 send85）。因此入图/重新发送可以呈现新倒计时，不需要另一次资产操作。|
|T252 `U_DB_USER_DATA::SetUserSaveData@08056b70`，时钟 `08056b89..08056bae`；背包 `08057aa1..08057b78`|保存取得一次time(NULL)；背包逐槽 `CheckDurationFixed`，仅type2减时，然后I+20→DB_ITEM+14。type1未装备背包路径不因此减时。|
|同函数装备 `08057b78..08057c3d`|`08057bbd` 调CheckDurationToType，包含type1已装备时长；`08057be3` 写socket_type=2；`08057c17..08057c20`原样存duration与基点，没有分钟缩放。|
|T252 `MakeUItemQuery@08069fa0..0806a020`，SQL字串 `0812a58c..0812a5d3`|DB_ITEM+14原样 `%u` 入duration；last_check_time由SQL `NOW()`写入，并非直接使用已复制的I+24。因此不能拿本地报告时间代替保存/SQL时刻。|
|`U_Item_Handle@08060640`，`0806065f..0806066e`、`080607ac..08060891`、`080608f3..08060a11`|加载duration原值及SQL last_check_time、SQL NOW；本地time保存到栈−58。只有type2进入 `080609e3`：若SQL NOW−last>0，将+24换算为本地now减该差，再调用CheckDurationToType。type1跳过离线补扣。|
|装备加载 `08060925..08060956` → `AddMyEquipItem@080a3ea0`|`080a3efe` 调Set；Set@08064fd0原样复制duration/+24，重新以time(NULL)建立+1c。`080a3fa0..080a3fdf`仅type1/2注册AddDuration(DB_ITEM_TYPE=2,slot,item)。因此type1恢复后从新基点继续在线计时，离线等待不等同背包type2。|
|背包加载 `08060956..080609ae`、`08060a37..08060a52`|Set后仅type2注册；与AddMyPocketItem仅type2注册、CheckPocketDuration仅type2一致。不能因8326、其它未装备type1的duration不变，就要求本次type2也不变。|

三装备配置复用 T035 `equipment-basic.md` 的固定行：9315 offset586815/length136、9001 offset541047/length135、9485 offset609235/length141，均duration_type1。六背包行仅从同一历史镜像定点提取，并核整个两张静态表SHA；下附字段/行hash，未扩展研究其它物品或执行SQL。部署映像/运行配置一致性沿root现有证据；本任务不把本地历史镜像自动称为实时配置。

## 可接受的有限验收边界

1. 本次已确认的治愈三证、70MP扣费、恢复后零重发和正常退出可复用，不为这九条倒计时再施放一次。保留原failed报告和两次完整68；另附本报告即可解释为何“duration严格不变”不是该样本正确的通用判据。
2. 针对这对原包，只认可上表确切槽/item/type归类、所有非duration字段完全一致、正剩余时间单调下降，以及同组一致的−3/−1。结论用“与原计时语义相符；精确计时及持久化未完整验收”。不据此接受其它编号、换槽、数量变化、duration增长、大幅减少、过期归零或丢件。
3. 将来若统一恢复比较器需要处理时效，应保留原值、类型来源、原包时间和配置来源；已知type1/2只在对应存储/生命周期下做受限计时比较。未知type、type0及未改变背包type1仍需原判据/unknown，不得统一删duration或给所有物品任意误差。
4. 本样本本地原包间隔3.130秒与type2−3相容，type1−1小于总间隔且有在线保存/离线暂停依据。尚无这一轮具体服务端time(NULL)、保存快照时刻、SQL执行NOW/重读NOW；不能证明精确“在线1秒+离线2秒”的时间分割，也不能建立适用于任意等待/时钟回拨/保存队列延迟的数字容差。T250强调SELECT非原子、不是保存屏障的边界仍有效。
5. 没有资产异常的其它证据时，本差异无需阻塞后续新增功能覆盖；精确保存时刻、罕见时钟/过期切点独立列验收欠项。若后来出现非duration变化或不符合已核类型的变化，再按具体未知点调查，不重启全部经济/物品验证。

## 静态来源与离线复核

原 ELF `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` SHA256=`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，反汇编 SHA256=`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，本轮只读复算。原镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw`，仅白名单 `S_Data/s_item.frm` SHA256=`33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b`、`s_item.MYD` SHA256=`73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`，本轮复算。使用既有RawExt只读读取；MYD沿已有50个长度前缀字段布局，非通用数据库解析器。

本轮内存调用 `research_item_duration.verify(server_bytes)`，T252的32窗口/3247B full-source PASS；它仅验证原静态字节，不代表本样本passed。本文新增窗口从固定ELF通过既有virtual_read按VA读取，半开区间/raw/hash见下。六条MYD行可按offset依次读50个长度前缀字符串并复核行hash。未新增执行工具/测试文件，未运行产品测试或实服验证。 成文后再次核验9窗口/956B的区间、SHA及原ELF逐字节一致；用既有 `gameplay.inventory_entry` 解两次原68，与 `cast_result/recovered` 各20背包/11装备的待比较快照完整相等。原报告仍failed。

<!-- T718-ARCHIVE -->
```json
{
  "server_sha256": "5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb",
  "server_item_rows": [
    {
      "offset": 120523,
      "length": 140,
      "sha256": "f9e98203bf1bc21c54a8e880a08db50413d0d2df9763ff90ed1125bb9951800f",
      "fields": {
        "idx": "940",
        "type": "5",
        "maxCnt": "0",
        "duration": "43200",
        "duration_type": "2"
      }
    },
    {
      "offset": 178302,
      "length": 126,
      "sha256": "e9d92b7e8d827736d45a9f0a19de6df9b0d3ed9812643c325e3b204171cde24a",
      "fields": {
        "idx": "1411",
        "type": "5",
        "maxCnt": "0",
        "duration": "21600",
        "duration_type": "2"
      }
    },
    {
      "offset": 178439,
      "length": 124,
      "sha256": "1c2ec7cfa1bc42a0a8ec032fcf6edc70f04aad1bcb9118705bb339f8d0f8593a",
      "fields": {
        "idx": "1412",
        "type": "5",
        "maxCnt": "0",
        "duration": "21600",
        "duration_type": "2"
      }
    },
    {
      "offset": 135155,
      "length": 120,
      "sha256": "64acf46fb0455a2409b4270616a8469a20d83f668ddf4f069c562c4d73865b27",
      "fields": {
        "idx": "1050",
        "type": "5",
        "maxCnt": "0",
        "duration": "120",
        "duration_type": "2"
      }
    },
    {
      "offset": 212171,
      "length": 123,
      "sha256": "bb734bf6b431d7df51cfe3d1400280c549b3c4c1baa6eac855280858b1408479",
      "fields": {
        "idx": "4225",
        "type": "5",
        "maxCnt": "0",
        "duration": "20160",
        "duration_type": "2"
      }
    },
    {
      "offset": 135287,
      "length": 128,
      "sha256": "7467257f8dde2345deb7ca05ded43cd4cedd02b34144c1d7b1f73132f0aa2ffe",
      "fields": {
        "idx": "1051",
        "type": "5",
        "maxCnt": "0",
        "duration": "120",
        "duration_type": "2"
      }
    }
  ],
  "windows": [
    {
      "label": "save_equipment",
      "start": "0x8057b78",
      "end": "0x8057c3d",
      "sha256": "5d5cfd56630a2a5be68e14251e26229047e25af738d6c2ce04cecb60b86063d3",
      "hex": "8b750c6631ff89f381c310a10100eb1283c70183c32883c62883ff0f0f84a300000080be10a101000074e56683be24a101000074db8b9570ffffff83c628891c2489542404e8eed600008b4d080fb781226b00008d5001c1e0058d8408f00d0000668991226b00008d480cc6400c0289f883c7018841018b430c8b53108941048b430489510889410c0fb74314668941100fb643168841120fb643178841138b43208941148b43248941180fb6431888411c0fb6431983c32883ff0f88411d0f855dffffff"
    },
    {
      "label": "fixed_type2",
      "start": "0x8064760",
      "end": "0x806481c",
      "sha256": "ed67664718e3b195986b5e93a26213be922b9e783c5dd7b14eb07df9730c36c8",
      "hex": "5589e583ec38895df88b5d088975fc8b750cc744240400000000891c24e89efeffff84c07410694304b800000080b802d03c0802740a8b5df88b75fc89ec5dc38b432489342489442404e84989feffd9eedde1dfe09e7760ddd8dd5dd8e88eb301008b4b2031d25251df2c2483c408dd45d8dde1dfe0ddd99e761dddd8c743200000000089731c8973248b5df88b75fc89ec5de958b30100d97df60fb745f6b40c668945f4d96df4df7de8d96df68b45e829c1894b20ebccddd9eb9e"
    },
    {
      "label": "duration_type2",
      "start": "0x806533e",
      "end": "0x80653e8",
      "sha256": "5269cc6fceb9a2369a808273dc735a774d8a726263f5b3e8acf329052718875a",
      "hex": "c744240400000000891c24e8d2f2ffff84c074a1694304b800000080b802d03c080275918b432489342489442404e8877dfeffd9eedde1dfe09e776addd8dd5dd8e8cca701008b4b2031d25251df2c2483c408dd45d8dde1dfe0ddd99e7627ddd8c743200000000089731c8973248b5df88b75fc89ec5de996a7010029d0894320e96affffffd97df60fb745f6b40c668945f4d96df4df7de8d96df68b45e829c1894b20ebc2ddd9eb94"
    },
    {
      "label": "load_local_time",
      "start": "0x8060654",
      "end": "0x806066e",
      "sha256": "da857e9a6ed12c9d17dd26b0e177fba2a9daf321ffe7d30c18934ae355f385b3",
      "hex": "8d45c8890424e8913e0000c7042400000000e83dc6feff8945a8"
    },
    {
      "label": "load_equip_dispatch",
      "start": "0x8060915",
      "end": "0x8060956",
      "sha256": "7c898a291f05d98b89e518ff48f10ff220447a90db38b3cea696b2f38905992a",
      "hex": "89f184c9753b807da6000f84ec0000000fb655a78b4d088d04928d04c180b8a4a00100000f853b01000089c88d4dc8894c240889542404890424e84c350400eb58"
    },
    {
      "label": "load_type2_rebase",
      "start": "0x80609d0",
      "end": "0x8060a11",
      "sha256": "050b5eec1d26441b9f9f58c94d7200eb7b01bf33a5e2bbfb5603551757a5dc40",
      "hex": "66c745dc010080b802d03c08020f8532ffffff8b45b02b45ec85c07e088b4da829c1894dece856f101008b45a88d55c889142489442404e8a4480000e904ffffff"
    },
    {
      "label": "equip_copy",
      "start": "0x80a3eed",
      "end": "0x80a3f03",
      "sha256": "c325daae02407fa87cbe7dd7122066e06e04840bf578455ac72e0e136203f57a",
      "hex": "8b4510894424048d8432a4a00100890424e8cd10fcff"
    },
    {
      "label": "equip_duration_register",
      "start": "0x80a3fa0",
      "end": "0x80a3fdf",
      "sha256": "7af58252b77604381472e64210713dd6430a06c96743bec858402033071136d8",
      "hex": "8d049b8b94c6a8a0010069c2b80000000fb68002d03c0883e8013c010f87fdfeffff8954240c895c2408c744240402000000893424e8d6fcffffe9e0feffff"
    },
    {
      "label": "send68_equipment",
      "start": "0x809f875",
      "end": "0x809f915",
      "sha256": "8d6ba615beb069003c2a58ef50c214eefbfab646bf4fd920af444d6444fe9bf1",
      "hex": "8b55086631ff0fb682a0a00100c70424c009250889442404e83ecf02008b5d088db3a0a00100eb118d760083c70183c62883c32883ff0f746780bba4a001000074e9897c240483c328c70424c0092508e806cf02008b55088d45e8894424088d460483c628897c241083c70189442404891424c744240c02000000e8abfdffff8d45e8c74424080c00000089442404c70424c0092508e8a0da020083ff0f7599"
    }
  ]
}
```
