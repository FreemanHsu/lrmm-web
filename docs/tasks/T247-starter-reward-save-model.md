# T247 — 首次奖励后置存档固定查询与纯比较

2026-12-07，分派基线 `a2f5466`。只新增 `tools/starter_reward_save_model.py`、对应 unit tests 和本文；没有改生产、公共文档、Git、凭据、配置、历史证据或 journal，没有任何实际连接。没有 choice2 实样；测试 SQL 行和六宠全部明确为合成向量。

## 结论与接口

固定目标仍为 uid1 / slot1 / name1707120701 / type0 / serial7716319698333339649。模型给出有限只读查询、当前选定列 schema 门禁、严格数值行检查及 `compare_save`。它不会执行 SQL、读取文件、发 HTTP/SSH、读取凭据、构造 store 或写 journal；也没有 CLI。

```python
compare_save(
    raw_t233_snapshot,
    table_rows=table_query_npc_columns,
    metadata={table: metadata_query_npc_columns for table in TABLES},
    rows={table: data_query_tabular_rows for table in TABLES},
    counts_before=before_count_query_tabular_rows,
    counts_after=after_count_query_tabular_rows,
)
```

`raw_t233_snapshot` 必须为真实已封存快照的六输入键 `epoch,entry_generation,identity,world,barriers,owner`。直接重用 T233 `normalize_snapshot`，包括完整67原文/hash、owner地址与各当前屏障检查。不能从“字典存在”“ready”或曾见过43伪造 complete。T248可从正常退出后只读、纯验证的固定 journal 中选定唯一操作的 destination/reentry snapshot 提取这六键；driver仍须比对对应公开快照、收据摘要、唯一request_id及固定角色身份。模型本身不读 journal，不认证输入来源。

比较结果只有 `incomplete / mismatch / compared_fields_match`；`persistence` 恒为 `partial_field_observation`。后者的精确定义是已列明的公开字段与本次SQL选定字段相符，不是全存档完成或25调用ACK。`reward_target_evaluation=external_T233_manifest_comparison` 提醒调用方仍须并列检查 T233 的完整 manifest 目标；这个模型不重新推导12次物品调用的配置期望。

所有 SQL 都是 module 的固定常量；表名、列名、owner、slot、marker、LIMIT只从内部固定tuple生成，没有任意SQL、用户字符串或路径参数。完整查询分别在 `TABLE_QUERY`、`METADATA_QUERIES`、`COUNT_QUERY`、`DATA_QUERIES` 中。root可审核这些常量后组装独立执行driver，不需要替换模板值。

## 原始源与有限归档

定向只读已知 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，全文件 SHA256 再验为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，与T029/T098/T200相同。辅助读已知 `.asm` 的指定函数；没有搜索账户配置、system.dat、凭据文档或数据库用户记录。

模型永久保留13个有限原始字节窗口：以下10个 NUL 结尾SQL字符串，以及3段宠物字段搬运机器码。`validate_static_evidence()` 只核归档完整性；显式传入原始ELF bytes会核全文件SHA及每个窗口。它自己不找/读文件。此次 archive-only 与 full-source 均通过；这不证明目前运行映像或运行内存表。

|ELF文件偏移|原文证据|
|---|---|
|`0xe121c`|任务load：`switch_number, success_count, UNIX_TIMESTAMP(success_time)`，owner `id_idx/hero_order`|
|`0xe139c`|item load含12个既有数值字段、last_check_time及NOW；与T098精确列名一致|
|`0xe1660`|skill load：`skillIndex, skillLevel, skillPoint, UNIX_TIMESTAMP(learningDate)`，owner `heroIndex/heroSocketNum`|
|`0xe1bfc`|pet load 48列，表名 `u_hench_%d`；已有T029归档精确 `.frm` 列名交叉对应|
|`0xe1ea8`|hero load含 `nickname,now_zone_idx,now_zone_x,now_zone_y,revive_zone_idx,gold,skill_point`|
|`0xe24f0`|skill insert：位置values；不把它单独当列顺序证明|
|`0xe258c`|item insert：位置values；采用既有T098 schema/loader对应|
|`0xe2788`|quest insert：位置values；采用loader列名及T167 owner证据|
|`0xe2830`|hero update明确写 nickname、revive、地图坐标、gold、skill_point|
|`0xe2a04`|MakeUHenchQuery insert明确列名，保存核心base字段及装备serial/duration|

机器码窗口VA为 `0x8056885..0x8056940`、`0x806a51b..0x806a68a`、`0x8095261..0x809531b`（右端不含）。本映像file offset = VA−0x8048000。它们把原内部H、DB保存结构D、SQL varargs和67 record闭合；没有仅凭相同英文名称猜测字段。

static INSERT不等于现服DDL。当前 `nickname`、宠物新增数值字段、任务、技能细列metadata尚未实际读取。模型要求root未来先通过下面metadata门禁；任一列缺失/不支持均停止，不能退回猜测或扫描整库。

## 固定查询计划与类型门禁

仅五张 `gamedata` 表：`u_hero/u_item/u_hench_1/u_hero_quest/u_HeroSkill`。T167已证实各owner列及BASE TABLE；本次仍重新查询表类型。宠物分片是uid%10，uid1固定 `_1`，没有动态分片选择。不会查询旧slot0、账号行、仓库表或其他owner。

1. `TABLE_QUERY`：限定五个精确大小写表名，LIMIT6；严格五个不同 BASE TABLE。
2. 每表一条 `METADATA_QUERIES[table]`：仅所需数值列；hero另外读name列类型。helper `npc_columns` 为 `{ordinal,name:'table__column__type__unsigned__nullable'}`；精确数量、唯一ordinal、无额外/缺失列。仅支持五种整数类型；serial/exp要求bigint，hero.name支持char/varchar/binary/varbinary。未知nullable不会被臆断为非空，实际数值行的NULL仍不能通过。
3. `COUNT_QUERY`：固定五个marker2480..2484和五表owner COUNT，读前一组、读后一组。
4. 五条 `DATA_QUERIES[table]`：marker2470..2474，hero另外只返回名字精确相等flag，不返回名字文本；固定uid1/slot1，全列明确，分别LIMIT2/96/24/1866/33。没有position/socket_type过滤，不把异常保存行藏起来。

`validate_rows`先验证metadata、两组计数，再验证每张表返回行数精确等于计数且不超容量。helper会忽略非全数字行，故计数与行数不符必须整体拒绝，不能把NULL或解析丢行误判为空资产。每个值严格原生int，拒bool/float/字符串/负数，既服从协议/保存结构支持位宽，也服从当前观察到的SQL类型signed/unsigned范围。错marker、name flag0、其他owner/slot/type/serial、重复地址/任务ID/技能ID及越界槽均拒绝。

宠物serial要求正值且在该次23槽范围唯一；**物品serial允许0和重复**，T113已证实堆叠不能套用806唯一serial规则。输出serial和exp统一十进制字符串，其他超JS安全整数的观察值也转字符串，避免64位精度丢失。输入仍必须精确Python整数，禁止由JS浮点转回后冒充精确数值。

SQL前后计数一致只提供有限防丢行证据，不是原子快照或保存队列完成屏障。driver应在正常退出且所有login/manager/zone完全关闭后、持有root实服/console操作权时才读；每个查询前后重核offline/epoch/retry/close与源码摘要，要求helper明确read_only和console_logged_out。这些操作权、加载源码及console语义不是本模型凭JSON能证明的事实。

## 比较字段及随机字段边界

hero：固定SQL serial绑定到外部证据；公开wire没有serial，不能称其为实时wire认证。nickname、地图、实际坐标、gold、skill_point与最后完整公开快照逐值比较；另核奖励目标nickname1/map57/revive57/gold0/skillpoint0。复活点仅来自本次SQL，仍不产生游戏ACK。

item：按实际 `(socket_type,socket_num)` 地址与公开pocket/equipment精确比较集合，逐槽核 item_idx/count/opt/opt_level/synergy/synergy_level。12次正调用不是12槽断言；重复物品不去重，各实际槽保留。SQL serial记录但不伪造其wire对应。duration两侧原始u32及raw_equal均归档，暂不把差异解释成过期或失败；T228的8326配置180/type1不能直接换算成实际秒数或到期时间。没有last_check_time/NOW证据和时效转换证明，`duration_units_and_elapsed_time`始终unknown。

pet：先按实际storage/slot集合比较，再核资源计数208×3、341/327/278各1，口袋position1/state1；不复制任何“标准随机宠物”。每只保留收到的120B/hash、各自SQL serial、实际统计和独立时效观察。相同resource的三只208仍为三行；地址或hash不是跨重登永久身份。

|SQL保存列|原始字段证据|比较方式|
|---|---|---|
|sex/state|H+29/2a→D+2e/2f→SQL；67 record29/30|当前public sex/variant|
|mixnum|H+2c→D+30→SQL；67 record31:u16|实际origin原文|
|baselevel|H+2e→D+32→SQL；67 record35:u16（T223）|实际public level；不要求配置初始参数值|
|exp|H+34/+38→D+38/+3c→SQL `%llu`；67 record37:u64|实际origin原文，十进制字符串|
|hp/mp|H+72/74→D+50/52→SQL；67 stats为H+5e，索引10/11对应72/74|当前public stats10/11|
|growthtype/enchant_grade|H+a8/+52→D+54/+58→SQL；67 record90/91|实际origin原文，record91不是synergy|
|item_slot_total、三装备item_idx|T029/T103/T213已有保存/record101/102/108/114映射|public equipment_slots/items|
|str/dex/aim/luck|保存H+7c/7e/80/82，**不是**67显示stats起点H+5e|只保留SQL base_stats，不误比较显示stats0..3|
|max_baselevel|保存H+30低8位，67相邻record33另有上限200|只归档，未把两种变换当恒等|
|race_val|保存H+8c→D+56|只归档，未建立public直接映射|
|pet.duration/装备duration|实际SQL原值、origin record92/96、当前三个装备原值|独立归档；未知单位/随时间变换，不预造时效|

宠物name原编码、完整base属性与显示计算关系、maxlevel规则、race_val公开对应和永久serial对应仍未核完。SQL load中有maxhp/maxmp/ap/dp/hc/hd/speed等列，但当前MakeUHenchQuery不保存这些列，不能读旧派生列就宣称随机统计落盘全量匹配；模型故意不将它们混入可比较集。

quest/skill：精确已知列可以读到实际数值，但首版只接受完整公开空表与SQL零行。任何非空记录原样保留并列mismatch，不猜success_count与43 state等价，不静默丢弃未知任务/技能。将来非空基线须另有语义研究。

`duration_observations`变化不会伪造成完整保存通过；调用方必须同时呈现unknown和 `partial_field_observation`，不得仅摘 `compared_fields_match` 写“保存验证完成”。若要完整奖励时效/随机成长验收，还需要实际样本与上述映射的进一步闭合。

## root后置核对规范

冻结本工具及相关源码摘要；T248正常UI首次领取后同时保存destination、重登public与journal的实际完整快照。最终正常退出后仅选定最后完整无额外动作的快照与SQL对应；早先destination不能冒充SQL读取时的当前状态。公开与journal逐字段相符、请求唯一、原意图may_have_sent、manifest与可见目标比较仍独立核验。

读取固定表/metadata并通过纯validator后才进入业务行读取，前后计数、每步offline与console退出全部通过后再发布比较结论。不同查询并非事务；遇到不完整/差异/NULL/超界直接保存有限失败诊断并停止，无自动重试、无补发choice2、无任何修库或清journal行为。恢复、后续只读再核或人工解释由root单独调度。

只需有限固定五表，不扩建ORM或整库schema系统。当前没有实际奖励SQL证据，也没有driver；root独占后续实服/SQL。

## 离线检查

`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_save_model.py -v`：17项通过，含27个hero/item/pet逐字段差异子向量、五类metadata/类型/计数/地址/来源拒绝、实际槽布局而非12槽假设、stack serial0/重复、时效未决、base/display属性区别、六宠资源与67原文完整性、不完整屏障、64位无精度丢失与输出隔离。所有新SQL/宠物行均合成。

另执行 `validate_static_evidence`，本机固定ELF full-source通过13窗口。仅离线源检查与纯测试，没有浏览器、HTTP、SSH、SQL、游戏包、配置或凭据读取。
