# T098 · 单件806购买前后只读存档核验准备

2026-12-07，基线 `dc79bc5` + 当前T093/T094/T095工作树。本子任务仅写 `tools/check_shop_purchase_save.py` 与本任务单；静态研究、`py_compile`、`--help` 和内存合成自检已完成，待root复查/独占租约执行。未连接网络、控制台、18800、SQL或游戏；未读取账号MYD、凭据、运行磁盘或原文件写入，没有提交。

## 已知原始schema及来源

只读原离线分区 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 的两个 `.frm` 元数据成员，不扫描任何 `.MYD` 用户记录；使用现有只读RawExt的目录/inode/block读取，两个明确路径 `/var/lib/mysql/gamedata/u_item.frm`、`u_hero.frm`。交叉 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` 中的既有加载/保存SQL字符串。schema列名不是猜测：

| 来源 | SHA256 / 精确位置 | 结论 |
| --- | --- | --- |
| `u_item.frm`，9038字节 | `d25887b31259cf221e8bc2ef2762780fba4d766476b53947f55f8f53b3e155fb`；列名偏移8913 | `id_idx,hero_order,serial,item_idx,socket_type,socket_num,count,opt,opt_level,duration,last_check_time,synergy,synergy_level` |
| `u_hero.frm`，10506字节 | `5e3cd6b59ecb5bf5af263c7bf335551181050590984445499f85d9ea31f92b48`；列名偏移10065 | 存在 `id_idx,hero_order,gold`；其余姓名/账号内容不读取/输出 |
| 原ZoneServer ELF | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` | file `0xe139c` 加载 `u_item` 的serial及完整物品数值字段；file `0xe1ea8` 加载 `u_hero.gold`；file `0xe258c` item保存serial `%llu`，file `0xe2830` hero保存gold `%u` |
| T036历史现服证据 | `docs/evidence/t036-core-partial-sql.json`、`t036-core-partial-inventory-sql.json` | 8个宠物serial/位置/种类，以及30旧物品槽位/种类/数量已知；旧证据没有物品serial或gold查询，因此必须新增before快照 |

未静态完整解码 `.frm` 类型/nullable/索引；当前部署schema、实际新增serial、落盘金币仍未查询验证。原64位保存格式与原u32金币不是现服schema的替代证据。

## 固定只读工具

`tools/check_shop_purchase_save.py` 不提供任意SQL/owner/table选项：固定自有 `id_idx=1, hero_order=0`；固定 `u_item`、`u_hench_1`、`u_hero`。使用既有 `check_inventory_save.load_credentials/run_console`，凭据仅内存、无argv/报告/raw console；每次强制正常退出console。需要root持游戏与console独占租约，先正常logout；HTTP仅固定GET `127.0.0.1:18800/api/state`，不用token、不login、不写游戏状态；查询前后要求phase offline、connected false、ready false。子任务没有运行这个路径。

所有模式先校验 `--report` 为passed、ended_offline、actual_game_server true、synthetic_events false，并从末个非空 `steps[].assets.items/pets` 与 `gold` 读取数值对照；格式兼容T090报告。读取报告时不会输出认证字段。输出必须是仓库 `var/` 下不存在的新 `.json`，防止覆盖历史证据。

1. 每次首先执行固定 `information_schema.COLUMNS` SELECT，仅gamedata/u_item与u_hero、固定已知所需列名、LIMIT64。返回数值table/column/type编号，由本地封闭映射还原；不读用户表数据。需所有必需字段为整数，item serial为bigint，否则停止。保存列类型/unsigned/nullable/顺序、元数据规范JSON的SHA256，标识本次实际schema。`--schema-only` 到此结束（仍有前后offline检查），未知/缺列会保存数值结果并失败，绝不猜列执行。
2. before模式：读取u_item明确12个数值字段（不读last_check_time）、u_hench_1明确6个身份数值字段、u_hero三字段id_idx/hero_order/gold。分别LIMIT101/24/2，拒绝异常资产数量、多owner/槽重复。serial在Python整数准确解析后转十进制字符串，无JS53bit丢精度。要求与报告最后live资产/金币一致，8宠serial等于T036，30旧物品位置/种类/数量等于T036，金币4172224935，记录即时30物品serial与全部已查询数值字段为购买前基线。
3. `--baseline before.json`：必须是本工具passed/before/read_only/console退出证据，保留8宠即时serial/位置/种类和30旧物品serial/slot/item/count/options/synergy等稳定字段；旧duration只记录，允许自然时间变化。严格只多一个原空pocket槽的806×1、opt/opt_level/duration/synergy/synergy_level全0，serial正数且不在旧30物品serial集合；金币精确比before少100。当前SQL同时必须匹配after报告最后live资产。记录新增槽/serial与前后金币。

数据查询是固定SELECT，无UPDATE/INSERT/DELETE/LOCK/游戏包。LIMIT不意味着忽略异常：计数要求30→31、8宠、1hero，任何截断上限/额外资产均失败。当前版本只接受原30→31、一次806/100GP；不是多购买或二次partial实验的通用验证器。若未来要第二件，需root另行明确更改验证范围。

## root后续运行入口

`SETUP_DOC`由root使用既有私有本地路径，不在任务单填写。先确保正常logout及独占租约；以下命令本子任务均未执行（只有help/compile）。

```sh
python3 -B tools/check_shop_purchase_save.py --setup-doc "$SETUP_DOC" --report var/t090-shop-catalog-live/report.json --output var/t098-shop-schema.json --schema-only
python3 -B tools/check_shop_purchase_save.py --setup-doc "$SETUP_DOC" --report var/t090-shop-catalog-live/report.json --output var/t098-shop-before.json
# root实际购买、正常重登核对、正常logout，并生成兼容上述assets/gold的真实passed报告后：
python3 -B tools/check_shop_purchase_save.py --setup-doc "$SETUP_DOC" --report var/ROOT_LIVE_PURCHASE/report.json --baseline var/t098-shop-before.json --output var/t098-shop-after.json
```

工具记录UTC起止时间、源码/历史/输入报告起止SHA256、实际schema SHA256、offline前后状态白名单、固定查询、脱敏数值资产与结论；报告/源码中途变化失败。失败报告保留取得的脱敏结果与异常类别，不包含raw console或凭据。

## 已执行验证及边界

- `python3 -B -m py_compile tools/check_shop_purchase_save.py` PASS；`python3 -B tools/check_shop_purchase_save.py --help` PASS，均无联网执行。
- 纯内存合成测试：before与一次806after通过，最大u64 `18446744073709551615` 保持完整字符串，旧duration自然变化允许；8个拒绝用例通过（旧serial变化、旧option变化、新错物品、新count2、新serial复用、错扣款、宠物serial变化、必需schema列缺失）。合成metadata的数值编号正确还原15个必需字段。没有为测试加载凭据、查询state或调用console。
- 只验证查询范围内的持久身份/数量/字段与GP；不声明宠物所有成长/生命字段不变，不证明9D事务ID或真实ACK，不将SQL后置条件倒填旧unconfirmed事件。现服schema/购买前baseline/新增serial/购买后金币仍由root实际执行后验收。交付后文件所有权释放给root，不自行改已交付工具。

## root现服追加
首次902字节结构查询未返回可解析结果，保留t098-shop-purchase-before-failed.json；随后短SELECT常量第一次报1045、退出后第二次成功并正常退出，说明不能据第一次失败断定凭据失效。helper增加白名单timeout阶段诊断，未输出raw console/凭据。根因未完全证明，长命令/控制台输入时序为候选。改用固定短schema名称/类型编码查询（仅两张表metadata，LIMIT128），在本地映射为原数值结构；15字段和缺列拒绝合成复验通过。
现服短查询before PASS：schema校验、8宠serial与T036一致，30原物品槽/种/数量与T090/T036一致，新取得30物品serial基线；4172224935 GP与实服一致。console已正常退出，HTTP96304保持offline epoch0。证据docs/evidence/t098-shop-purchase-before.json；无购买/使用/数据库写入。SQL租约释放。

T099获用户单件许可并实服成交后，root执行after：PASS，固定schema相同，原8pet serial/位置及30item serial/稳定字段完整，新806slot17×1、serial7716259040861298689普通零属性，金币4172224835，扣款恰100GP。正常下线与SQL一致、console已退出，SQL租约释放。证据docs/evidence/t098-shop-purchase-after.json。
