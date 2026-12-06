# T184 · 创建初始配置读取来源与字段

2026-12-07；有限静态研究完成。分派背景为 e545201 后的创建接线；本任务没有运行 Git，不独立确认 HEAD。只新增本报告、[复验器](../../tools/research_creation_initial_profile.py)及任务单。实际创建、重登、入图与只读存档核对归 root，本报告不是创建成功或资产可消费证明。

**出生地图和三个初始物品来自 Manager 启动加载的 `s_hero` 行，不是客户端四角色名称表，也不是本轮已读到的独立配置文件。** Manager 使用 `select *` 按列序号取值；在未读表结构与数据的范围内，不能给出 type0 的实际出生地图、物品 ID、金币或技能值。已将此限制交给 root，后续实际值由其固定只读取证，不扩大镜像读取。

## 来源与复验边界

本轮唯一实际读取的原资料是离线镜像 `/Users/jun/Documents/lrmm/server-test/run/root-read.raw` 中固定成员 `/root/mm2/server/gms/GameManagerServer`，SHA-256：

`74c0984ce25221bf8840d5dfc6aaebfdb68e635e3fec714ad9ad5fecfd3babc8`

沿既有 Ext3Snapshot 仅读该成员及路径目录元数据，不哈希整个镜像、不挂载/运行镜像、不读任何其他成员。分析用该成员的临时副本 `/private/tmp/t184-GameManagerServer`，并用系统 objdump 对固定函数窗反汇编；没有执行该 ELF。新复验器只读同一成员，不调用 objdump、不创建临时副本。

已读 CURRENT、T143、T147及其研究、research_character_creation.py、research_creation_width.py；客户端名称映射沿用 T147 既有证据：0迪特、1简、2芬莉、3波伊。本轮未重读 MixMaster.exe、client-disassembly.txt 或 SCT，也未把客户端四选项当作当前服务器四行实际值。

全部地址为 Manager ELF 虚拟地址。复验器包含9个固定代码/数据窗，共享源 SHA、窗口 archive SHA 以及关键指令/调用/SQL列断言。完整成员 SHA 核验后逐字节比较所有窗；默认 archive-only 不读原资料，不能称作源重验。代码窗覆盖：

|起点–终点（终点不含）|用途|
|---|---|
|08077d50–08077dd3|ConnectToGameDB，连接所用逻辑数据库名指针|
|08077fb0–08078097|GameDBSQL，重连与 mysql_real_query 同一连接|
|08078246–080782e3|MySQL结果复制为每列129字节、每行0x2040字节|
|0807c150–0807c678|LoadDefaultSData 中完整 s_hero 加载段|
|08080f00–08081e75|完整 DB_Handle_Make_Hero，包括物品、技能、退出/异常清理|
|08082c50–08082d4b|03模板读同一 SHeroData|
|080c15f4 / 080c1784 / 080c17cc|三个NUL结尾建角/物品/技能SQL模板|

## 逻辑数据库与配置来源

`LoadDefaultSData@0807c150` 在 `0807c16c–0807c1bc` 用九个立即数写出以下查询，再于 `0807c1cd` 调 `GameDBSQL@08077fb0`：

```sql
select * from s_hero order by type
```

这是二进制中查询模板的静态转录，本任务没有执行它。

GameDBSQL 在 `08078087–08078092` 将全局 `GameDB@081cd780` 交给 `mysql_real_query`。`ConnectToGameDB@08077d50` 与该函数重连分支均用 `DBInfo@081cdb40` 的 `+0x10`（`081cdb50`）作为 `mysql_real_connect` 的数据库名参数。这里只记录代码中的地址，不读取 DBInfo 运行值或配置内容。创建 `u_hero` 的 `08081558` 也调用同一个 GameDBSQL。

因此能确认是 **Manager 的 GameDB 连接当前默认数据库中的未限定 `s_hero`**。不能由表名前缀推断实际 schema 一定叫 `S_Data`，也不能从二进制推断它是否为视图、当前连接库名或部署时的表映射。实际 schema 名与对象类型须 root 另查；本轮不读取任何配置、账号数据或 system.dat，不提供猜测的镜像表路径。

`GameDBSQL@08078246–080782e3` 按 MySQL 返回顺序复制列：每列步长 `0x81`（129字节），每行步长 `0x2040`（64×129）。`LoadDefaultSData` 用首列的低8位作 type，乘 `0x70` 索引全局 `SHeroData@0863ad80`；写 `+0=1` 为有效标志、`+1=type`。结果行数低8位写 `TotalSHeroData@0863ad78`。03序列化器遍历16个内存槽，对有效项输出；因此客户端四类型和具体 type0 行存在性仍须当前03/数据库证据。

## s_hero 返回列到内存与创建用途

以下 ordinal 为 **0基**；若与 information_schema 的 `ORDINAL_POSITION` 比对应加1。没有读取 schema，故表中“用途”是代码使用含义，不是假装取得了源表列名或 SQL 类型。数值转换是十进制 `strtol` / `strtoll` 后截取指定低位；u8/u16/u32表示写入位宽，不代表原数据库 unsigned 定义。

|0基列|结果字节偏移|SHeroData偏移/写入|加载写点|03/05使用或明确未知|
|---|---|---|---|---|
|0|0000|+01 u8；同时+00=1|0807c22c / c24b|类型；也是内存索引|
|1|0081|+02 strcpy|0807c255|名称字符串；创建INSERT用请求名字，不用此字符串|
|2|0102|+0f u8|0807c298|本创建链未赋语义|
|3|0183|+10 u16|0807c2c4|now_zone_idx和revive_zone_idx；serial分配另取其低8位|
|4|0204|+12 u8|0807c2de|init_pos_layer；不是x/y坐标|
|5|0285|+13 u8|0807c30d|speed_move|
|6|0306|+14 u16|0807c33c|本创建链未赋语义|
|7|0387|+16 u16|0807c36c|本创建链未赋语义|
|8|0408|+1a u16|0807c39c|03 str下限；05保存玩家分配后的str|
|9|0489|+1c u16|0807c3cc|03 dex下限；05保存分配后的dex|
|10|050a|+1e u16|0807c3fc|03 aim下限；05保存分配后的aim|
|11|058b|+20 u16|0807c42c|03 luck下限；05保存分配后的luck|
|12|060c|+22 u16|0807c45c|创建INSERT ap|
|13|068d|+24 u16|0807c48c|创建INSERT dp|
|14|070e|+26 u16|0807c4bc|创建INSERT hc|
|15|078f|+28 u16|0807c4ec|创建INSERT hd|
|16|0810|+2c u16|0807c51c|本创建链未赋语义|
|17|0891|+2e u16|0807c54c|本创建链未赋语义|
|18–22|0912–0b16|未见本加载段读取/赋值|—|不能据列位置猜作五抗性|
|23|0b97|+54 low32(strtoll)|0807c58f|本创建链未赋语义；不能直接称金币|
|24|0c18|+50 u16|0807c5bb|03可分配点数；05校验总增量|
|25|0c99|+58 low32(strtoll)|0807c5d0|初始物品候选0，非零才插入|
|26|0d1a|+5c low32(strtoll)|0807c5f9|初始物品候选1，非零才插入|
|27|0d9b|+60 low32(strtoll)|0807c622|初始物品候选2，非零才插入|
|28|0e1c|未见本加载段读取/赋值|—|未知|
|29|0e9d|+68 low32(strtoll)|0807c661|本创建链未赋语义；不是+6e|
|30及以后|—|未见本加载段读取/赋值|—|未取得schema，不能断言是否存在|

这张表只描述所见加载函数，不证明所有字段仅有此写入者。特别是 `+36/+38/+3a/+3c/+3e` 被创建INSERT读作五种抗性，但本段未见对应赋值；`+6e` 技能字节亦如此。没有扩展成全程序写入者扫描，不能将未见赋值等同运行值必为0。

## type0 优先验收时能使用的事实

- 出生与复活区：创建 `080813f0–08081413` 取 `profile+10:u16`，在 `080814eb` 再复用到 revive_zone_idx。`080814ef/0808150b` 取 `+12:u8` 为 init_pos_layer。type0 profile 基址为 `0863ad80`；实际数值尚未取得。这里没有解析地图坐标或首入图选出生点的 Zone 逻辑。
- 初始物品：`0808172d/08081742/08081757` 分别检查 `+58/+5c/+60:u32`，为0即跳过；非零分别走 `08081be8/08081ac0/08081994` 插入。每条分配新serial，u_item 的值序列为 `uid, slot, serial, configured_item, 0, candidate_index(0/1/2), 1, 0, 0, 0, NOW(), 0, 0`。SQL没有列名，本轮未读u_item schema；不把三个候选保证成恰好三件已保存装备或猜物品名。数量位置的常数1和位置候选0/1/2均已归档，最终列名映射留给表结构证据。
- 初始技能：`08081779` 测试 `profile+6e:u8`，非零才以该字节插 `u_HeroSkill(heroIndex, heroSocketNum, skillIndex)`。它与 `+68` 不同。本加载段没有明确赋值，不能由29列计算技能ID，也不能保证有或无技能。u_hero的 `skill_point` 则由 `0808141b` 明确传常数0；这是分配点数/已学技能以外的单独列。
- 金币：`080c15f4` 的完整 u_hero INSERT 明确列出29列，**不含 gold**。所以该SQL的金币结果依赖数据库默认/触发器及后续初始化等未读条件；即使初始缓存某字段清零，也不能据此断言存档或首次66金币为0。`s_hero` 第23列被装载到+54，但所见创建处理器没有把它作为金币写入。
- 宠物：完整 `DB_Handle_Make_Hero` 中所见宠物表操作是目标uid/slot的既有清理，未见创建新宠物的INSERT。初始化的角色缓存不提供已验证的宠物存档结论。后续首次选角、入Zone、任务或其他初始化均未研究，不能承诺新角色有可用宠物，也不能声称最终无宠。

03只包含类型、四属性与点数等13字节模板，不能为上述地图/初始物品/技能/金币替代取证。T143的DB错误与非事务边界继续适用：05 00、02内存列表、甚至静态配置值都不能单独证明全部记录已耐久保存。

## 已知与未知及实际检查

已知：唯一Manager来源hash；同一GameDB连接的s_hero加载查询；按type索引的112字节内存结构；出生区/层、三物品的返回列位置和创建读取路径；技能条件字节；skill_point显式0；gold未列入INSERT；本创建handler没有新宠INSERT。

未知：实际数据库名/对象类型/schema列名与默认；0..3各行是否存在及实际数值；当前Manager加载状态；物品名称及实际入袋/穿戴；技能+6e写入来源；金币与宠物首入图结果；05运行兼容与完整耐久存档。没有 HTTP、网络、SQL、实服连接、进程操作、Git、生产写入或任何原角色资产动作。

```sh
.venv/bin/python -B tools/research_creation_initial_profile.py
.venv/bin/python -B tools/research_creation_initial_profile.py --full-source
```

两模式实际PASS；full-source核对唯一Manager完整SHA及全部9窗。另实际执行坏源SHA、未归档地址、零长度读三个负向检查，均拒绝；语法与三交付文件空白检查通过。没有应用代码变化，不运行无关应用/实服回归。后续root应独立取得实际表列与type0值，再将一次05、重登/入图状态及只读新存档分别验收。

## root当前数据库元数据追加
T185真实固定gamedata.s_hero未找到（01），随后依据既有S_Data资料固定查S_Data.s_hero（02）：BASE TABLE、30列全varchar且完整计数/ordinal验证。列1 type、4 birth_zone_idx、5 birth_zone_layernum、9–12 base_str/dex/aim/luck、25 make_freepoint、26–28 make_bonus_item0/1/2，与上表0基位置匹配；29 skill_able、30 equip_able。证据docs/evidence/t185-creation-profile-schema-02.json。尚未读取行值，也不因此证明Manager当前内存配置。root已完整退出SQLconsole。
