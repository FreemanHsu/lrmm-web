# T117 · 普通3704拆合实机证据独立有限审查

2026-12-07。结论：**本次固定普通3704、18→79拆1再79→18合1的正常路径，记录内证据一致，有限范围通过。** 审查时 HEAD 为 `5577962d24559b9e23dc9c3a332fbbc8e80adf73`。不推广至其它物品、异常恢复或Windows原客户端。

本审查只读源码、已完成JSON及文件哈希；未访问实时API、18800、网络、SQL、游戏或凭据，未执行实服脚本，未修改源码/测试/原始报告，未提交。唯一新增文件为本任务单。真实运行、进程加载版本证明和截图视觉检查由root负责；本审查没有重新观察游戏，也未视觉检查截图。

## 输入与确切证据关联

阅读 `docs/CONTRACTS.md` 数量transfer节、`docs/tasks/T113-transfer-live.md`、`tests/browser/test_inventory_transfer_live.py`、`gateway/inventory_transfer.py`、`gateway/inventory_transfer_session.py`。以独立内存Python断言重算下列文件的事件、请求、快照、SQL行及SHA256，未导入实服脚本或使用其校验函数。

| 文件 | SHA256 |
| --- | --- |
| `var/t113-inventory-transfer-live/report.json` | `4e8c7b6d67899f84bfd8dcb954d9ebc20bfdd248f47c55b90514f6ef30a57322` |
| `var/t113-inventory-transfer-save.json` | `0157b313ed2ad7b5e72c22be75479cc3bb3c5c7976d54c6d373c1fc5deb9b34d` |
| `docs/evidence/t099-shop-purchase-live.json` | `efefe7695fb106c7324dfb6abd4548e4260e44da7f62ed6c99be04326ce98fd2` |
| `docs/evidence/t098-shop-purchase-before.json` | `fcf372339ef7802b2bf3a30455e786ec35443485ad74d6574ace726f477065d0` |
| `docs/evidence/t098-shop-purchase-after.json` | `b5d91df80f41d5af8ec5420572ca3456a266ef7fc8b2e8efb07c0d17c3147438` |

本次live时间为UTC 2026-12-06 18:30:42.346822–18:30:47.686123；新SQL只读观测为18:31:02.761903–18:31:06.684528，发生在本次最终下线之后。新SQL的 `source_sha256_start/end['var/t113-inventory-transfer-live/report.json']` 均等于上表**新报告**实际哈希。旧SQLafter只作为购买后31物品的基线；其记录的T099源哈希亦与归档T099文件实际字节一致。

## 两次83与两槽85事件序

| 操作 | 会话与请求ID | 严格递增事件ID及内容 |
| --- | --- | --- |
| split1 | epoch10；`113babee-25fb-475d-873d-9429913c431c` | 256 pending → 257 槽18 986→985 → 258 槽79 空→1 → 259 confirmed |
| merge1 | epoch12；`716e659c-db17-409b-9f2b-2ecb9ed7ff43` | 311 pending → 312 槽79 1→空 → 313 槽18 985→986 → 314 confirmed |

每个request_id恰有pending和confirmed两条操作事件，无其它终态；对应epoch恰有两条inventory_delta，完整before/item字段与请求前置及确认后快照吻合。selected记录均为item3704，option/option_level/duration/synergy/synergy_level全0。未用68或重登快照冒充操作ACK。

独立从每阶段packet_counts核得：两次确认各自会话 `zone:send:131`（0x83）由0→1，`zone:receive:133`（0x85）由0→2。退出三个会话的83计数为 `[1,1,0]`，合计2，与报告审计汇总相同。所有完整online快照的zone发送非零项仅在heartbeat、0x64、0x69、0x83白名单中。

17个完整资产观测的3704总量均为986，拆后为985+1，合后为986+0。两条85是逐条到达的，中间投影可暂时仅有985；守恒结论针对双85完成的稳定状态和重登快照，不能将单条delta之间的瞬间宣称为原子更新或已确认。

## 同ID、旧epoch与本地取消

12条记录的HTTP写请求恰为3 login、3 logout、6 transfer；6 transfer为2个新意图、2个相同ID/完全相同body缓存探针及2个只将epoch减1的旧epoch探针。split旧epoch=9，merge旧epoch=11；其它字段与原请求逐字段相同。

两次本地cancel均在该会话83=0时完成，无cancel阶段HTTP请求。每次confirmed、cache、old_epoch、refresh四个快照中83均保持1，85均保持2；操作仍confirmed、资产不再变化。源码在缓存命中前检查epoch，因此旧epoch不会通过缓存绕过会话检查。

报告没有单独保存每个HTTP响应状态或缓存响应正文。HTTP409及缓存返回与receipt完全一致，依据已核哈希脚本的强制断言和最终passed；可以独立重算请求体与无83增加，不能把未落盘的响应内容称为本审查直接读取的独立证据。旧epoch409是网关拒绝，**不是游戏服务端真实经济拒绝**。

## 三次正常入图及持久结果

phase序列有且只有epoch10、12、14三次online，均retry0；没有reconnecting/failed/transitioning。正常logout分别落在epoch11、13、15。初始epoch9及最终epoch15均offline、connected=false、ready=false；离线记录明确assets_available=false，不作为资产快照。

中途 `login_split_persisted_no83`（epoch12）为槽18×985、槽79×1，新会话83=0；最终 `login_merged_persisted_no83`（epoch14）恢复槽18×986、槽79空，新会话83=0。17个完整online观测均map111、cell[176,116]、ready/connected=true。中途拆后重登与最终合后重登都实录存在，不能仅以最终复原代替中途持久性。

## 31物品、8宠、新806与金币保护

首次live完整inventory逐稳定字段匹配T099最终购买后观测；17个完整快照除两选定槽位数量/占用按计划变化外，全部物品的slot/item/count/option/option_level/synergy/synergy_level保持。原31物品的保护含11装备；拆后口袋由20槽变21槽（32条物品记录），合后恢复20口袋+11装备=31条。

8宠的storage/slot/resource/name/budget/sex/variant/record91及stats除当前HP/MP索引10、11外均与首次live及T099基线相同；实际HP/MP仍保存在报告中。宠物槽位/种类投影亦一致。其它旧物品duration按契约允许自然倒计时：首次与最终live共有9条duration变化（6口袋各减3、3装备各减1），未将这些动态值声称为完全不变。

购买后新增普通806始终在槽17×1，其全部可见字段含duration=0逐字段一致；所有完整快照金币均4172224835。没有新购买、消耗或金额扣除证据。

## 新SQL最终存档与全部serial

新SQL报告status=passed、mode=after、read_only=true、console_logged_out=true；offline_before、offline_before_assets、offline_after均为epoch15离线且未连接/未ready。它记录31物品、8宠、金币4172224835；物品投影与最终重登全部稳定可见字段一致，槽17和槽18含duration的完整投影也一致，槽79无记录。

独立按(socket_type,socket_num)比较全部31条SQL物品：除旧duration外，**含serial、owner、item、数量、位置、属性的所有字段**与旧T098购买后SQL完全相同；原30条同样与T098购买前SQL一致。新增806完整SQL行与购买后完全相同，serial为`7716259040861298689`；槽18普通3704 serial仍为`0`。8宠全部SQL行（含owner、位置、类型、serial）在购买前、购买后、本次最终三个报告中完全相同。

旧SQLafter至本次SQL有9条duration自然变化（6口袋各减286、3装备各减1）。因此“存档保持”指全部serial和其它稳定字段保持，不能宣称全部原始行含duration逐字节相同。普通stack serial可0/重复；比较按槽位与完整字段进行，未套用806新增唯一serial规则，也未凭网页68/85声称能读serial。

SQL工具名仍为`T098/check_shop_purchase_save.py`，其verification里的gold_before=4172224935、gold_spent=100及new_item来自历史购买前基线与最终31物品形状的复用。**这不是本次新购买或拆合扣100金币**：本次起点、终点及旧购买后SQL金币均4172224835，新增806为先前购买的同一serial。旧SQL不承担本次拆合证明；本次最终存档结论来自上述时间更晚且哈希关联新report的SQL报告。此SQL只验证最终存档，没有单独SQL观测拆分中间态。

## 源码稳定性与证据边界

独立核得live的55项source_sha256与source_sha256_end及审查时磁盘字节完全一致；JSON规范序列化重算source_digest为`0055f68b150da9df6515ba30c02562f766183ca87eba5659012a9b65cb920db2`。SQL6项source_sha256_start/end亦与磁盘完全一致。报告commit与审查HEAD一致。磁盘哈希不能独自证明运行进程已加载版本；`loaded_source_attested_by_root=true`仍依赖root的外部核实。

独立离线断言全部通过，未发现本次固定正常路径的证据矛盾。保留以下未验范围：partial/fault/超时/断线/取消发送恢复、服务端真实拒绝、其它物品或属性、其它数量/满堆/交换、Windows原客户端表现，以及中间拆分态SQL落盘。报告登记7张Chrome159截图，本审查只核对其清单，不替代root实际视觉检查。CONTRACTS和T113准备单中的“未实服”是运行前记录，是否更新验收状态由root整合本次新证据后决定。
