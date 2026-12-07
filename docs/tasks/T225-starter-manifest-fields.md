# T225 — NPC383 奖励清单的最小配置字段与原加载映射

2026-12-07；root 分派共同基线 `04e64d8`（本任务未运行 Git）。已读 README、CURRENT、CONTRACTS、T221末尾 expected_manifest 依赖、T201/T199/T211、既有物品/宠物 schema 归档及固定研究工具。仅写本文和 `tools/research_starter_manifest_fields.py`。无生产修改、联网、SQL/console、角色、进程、缓存、磁盘镜像、秘密文件或随机函数操作；未干扰 root 的 T220 操作权。

## 结论与对 T221 的补正

T221 所称 `s_hench` 是待核表名；**本映像中 AddHench 使用的配置实际是 `S_Data.s_monster`，不是已证明存在的 `s_hench`**。`LoadSMonsterData@08081870` 从 `s_monster` 取行，写 `0825cf80 + type*0x98`，与 `Q_AddPocketHench` / `MakeMeCore` 读的表完全相同。持久角色宠物 `gamedata.u_hench_1` 是另一类数据，本次不读取。

物品和宠物的“启用字节”都是加载器先清零、对读到的配置行置1，**不是要猜测或查询名为 enabled/active 的列**。行存在、身份一致是静态加载有效的条件；数据库当前有行并不证明运行内存已装载该行。

最小数值查询集合可以冻结为：物品11行的 `idx,type,maxCnt,duration,duration_type`；宠物4行的 `type,start_base_level,restrict_type,sp,sexratio,duration,duration_type`。表名与列名全部有既有 schema 证据，下文给出固定元数据及行查询计划。本轮没有目标行数值，`expected_manifest.state` **仍为 unverified**，不得报告实际奖励数量、样本等级/属性或完整领取已通过。

## 来源、schema 与归档范围

|来源|本次使用方式与指纹|
|---|---|
|`docs/research/shop66-purchase-candidate.md` T091-ARCHIVE|复用50列 `s_item` 顺序；源 `s_item.frm` SHA256 `33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b`。未重读旧镜像|
|`tools/research_core_save.py` 的 `SOURCES['/var/lib/mysql/S_Data/s_monster.frm']`|复用 offset13657 的连续 FF 分隔31列原字节；源SHA256 `f260585d30d2ddaaf92c3bb94a01938cc3a7468cd61f76d5a9ad979e69391bbc`。仅 AST 读取常量，不运行其 full-source 路径|
|`docs/evidence/t011-hp-item-server-data.json`、`t092-shop806-context.json`|历史只读 SELECT 已使用物品列名；只作 schema 交叉依据，不把3704/806值搬到奖励资源|
|`docs/evidence/t031-core-before-sql.json`、`t031-core-after-sql.json`|历史只读 SELECT 已使用 `s_monster.type/start_base_level`；不把372等旧值搬到四宠|
|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|精确已知ELF，完整SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` 本轮复核|
|同目录 `ZoneServer.asm`|精确已知反汇编，完整SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` 本轮复核；仅加载器、生成函数及指向同一表的精确交叉定位|
|`tests/fixtures/starter-source-evidence.json` / `verify_starter_source_archive.py`|T213已有59窗口10984B、Lua1975B/25调用；本轮 archive-only PASS，未读取外部Lua|

新工具内归档13个ELF窗口/1722B及固定SHA，复验已知 schema 归档和列序号，默认不依赖 `/tmp`。窗口涵盖 item reset/全表清理/SQL构造/身份/type/maxCnt/duration，monster清理/SQL构造/身份/level/sexratio/restrict/sp/duration，以及 AddHench 与简化 MakeMeCore 参数链。完整生成/封包语义继续复用T213，而非复制整份反汇编。归档字节校验不是执行或仿真原程序，也不能证明当前DDL类型、NULL、唯一约束；这些元数据尚待当前 `SHOW COLUMNS`。

## 物品最小字段映射

列号为历史 `SELECT *` 结果的零基序号；用于核对原加载器，不是建议对现服 `SELECT *`。

|最小字段／事实|加载位置与内存|对 manifest 的作用|
|---|---|---|
|`idx`，列0|`08081060..080810ad`：整数乘0xb8索引；+0置1、+4写该整数|要求固定11 ID均各有一行；无独立 enabled 列。全表先 `08080f70..0f8d` 调 Reset，Reset `08065684` 清+0|
|`type`，列5|`08081124..08081138`，写+0x31 u8|`0x3c` 特殊合并拒绝分支的配置来源；不为类型赋未经审核的业务名|
|`maxCnt`，列6|`08081141..08081158`，写+0x32 u16|0=不可堆叠、每次正调用只1；正值=整次请求必须能容纳的栈容量。没有第二个 stack 布尔列|
|`duration`，列43|`08081317..0808132e`，写+0x80 u16|保留时效配置原值；不预测奖励记录中的计时值|
|`duration_type`，列46|`08081380..080813aa`，写+0x82 u8|决定是否涉及时效分支；8423也在查询集合内|

加载器 `08080fbb..08081015` 逐字构造 `select * from s_item ORDER BY 'idx' ASC`；实际行索引来自读到的列0，不靠返回行次序。不要把 SQL 中单引号字面量的 ORDER BY 当成主键/排序证明。下一读明确使用字段名与 `ORDER BY idx`，结果仍须按ID查重与完整集合比较。

数量判据沿T201：空背包、有效配置且一次添加正常返回时，请求q在 `maxCnt=0` 下生成1；`0<maxCnt<q` 整次失败；`maxCnt>=q` 才支持q。此处q为8326的1、8593的99、8115的10；5904..5910每次均1，其中5908/5909各两次，不能去重。两次1在maxCnt≥2时可能合栈，在maxCnt0或1时可能分槽；不以槽数替代总量。12次正调用至多12新槽不等于必定成功。

8423请求-999：完整空前态仍应后态0；有效行且总量0按T201静默返回、无85。若配置行缺失，不能把这个相同0结果解释为验证过负数路径。此次最小查询不含使用效果、价格、用途或价值，不授权使用/出售任何奖励。

## 宠物配置、候选与等级参数

`LoadSMonsterData` 中 `0808197d..080819e1` 构造 `select * from s_monster ORDER BY 'type' ASC`。行表基址 `0825cf80`、步长0x98；`08081a43..08081a78` 读列0、取低u16作索引、将+0置1、+2写同一低u16。四个请求ID均在0..2047内；下一读须检查原数值不依赖截断，不用显示名作为身份。

|最小字段／派生项|加载位置、偏移与语义|
|---|---|
|`type`，列0|上述同一来源同时决定行索引和+2资源ID；MakeMeCore `08099e49..4d` 将+2写H+0xe，T213封包到record2。无额外“实际宠物resource”列|
|`start_base_level`，列3|`08081ac9..08081af6`：B低u16写+0x1e；B+25低u16写+0x20；另B+105低u16与200比较后写+0x7a，后者不是这里的MakeMeCore两参数|
|`restrict_type`，列20|`08081d18..08081d3d`：低u8写+0x7c；bit0x10置位则将+0x1e复制到+0x20。因此+0x20通常B+25，或该位成立时B（按原16位运算）|
|`sp`，列21|`08081d47..08081e11`：先清+0x83数量及+0x7d候选数组，再按低u8的0x02/04/08/10/20位依次追加1/2/3/4/5。候选数是这些位的置位数，不是sp数值本身；没有独立candidate_count/list列|
|`sexratio`，列5|`08081b31..08081b45`：低u8写+0x28；生成时GetRandom(100)+1与其比较，H+0x29最终0/1。仅说明字段来源，不预测六宠各自取值或采样概率|
|`duration`，列29|`08081ee9..08081f00`：低u16写+0x94|
|`duration_type`，列30|`08081f07..08081f24`：低u8写+0x92；T213 MakeMeCore `0809a00b..a01a` 与 `0809a16c..a179` 对1/2类别使用duration×60，保存实际记录另核|

初始全表清理 `0808188b` 将+0置0，默认候选1..5的初始化在 `080818ea..0808192f`。**读到的有效行随后会用sp重新清空并重建候选**，不能在sp没有上述位时保留默认1..5。当前四行sp未知；若候选数0，不能声称配置有效或擅自补一个候选，精确随机函数零参数行为与非法配置结果不在此任务验证。

`Q_AddPocketHench@080b7789..080b77b5` 用+0x83随机选索引、再从+0x7d读候选；`080b77cc` 调简化 `MakeMeCore@0809a1e0`。简化重载 `0809a252` **明确传false**，`0809a25e..0809a278` 将+0x20与+0x1e分别传完整重载。完整重载 `08099e0f` 写H+0x30，`08099e1e` 写H+0x2e；T213分别对应record33（封包上限200）与record35。

因此这两个配置参数是**初始当前等级参数／最大等级参数，不是从[B,B+25]随机抽当前等级**，Lua第三参数1也不是等级。`GetRandom(4)`等后续随机调用参与内部统计计算；不能将它们误标为此处等级区间采样。本报告仅证明代码输入关系，没有实际四行B、运行Refresh后状态和六份67，仍不承诺样本等级一致、属性一致或随机结果。候选1..5不赋未经审核的名称。

## 精确下一读计划（仅供 root 审核执行，本任务零 SQL）

只允许下面两张已证表。现有历史schema够用来确定列名；但原加载器按列序取值，当前顺序和类型还需核对。`s_hench` 不在本计划内，也不以 `SHOW TABLES` 或遍历 schema 发现新表。

第一轮固定元数据：

```sql
SHOW COLUMNS FROM S_Data.s_item;
SHOW COLUMNS FROM S_Data.s_monster;
```

元数据须保留原顺序、字段名、类型/NULL/Key；逐项对照既有50列/31列归档。缺表、少列、列序改变、必需列改名均停止，不猜新名，不追加广搜。现有归档只证明列名和顺序，没有证明当前DDL类型/NULL/唯一键，不能预填，也不能把 varchar/text 或允许NULL本身判为加载不兼容；实际目标行NULL仍按下文拒绝。列序不符合既有加载映射时须另审兼容性，不能仅凭显式SELECT成功继续。

root审查后的精确补核：原 `CMySQLRes::GetFieldIntData@0805a800..0805a84a` 从 MYSQL 结果取字段字符串，`0805a820..0805a844` 传 `endptr=NULL, base=10, group=0` 调 `__strtol_internal@0804c798`；没有先检查SQL列必须为整数类型。此调用原字节为 `e84f1fffff`，固定ELF/asm完整SHA已再次核对；这个补充定位未加入新工具原有13窗口。故“数值”要求是返回字段内容能严格解析成有范围约束的十进制整数，不能用非numeric DDL直接拒绝合法数字字符串。原加载器的宽松字符串转换不等于本调查可接受尾缀、空白歧义、溢出或NULL；不充分解析的值须停下核对，不沿用其隐式容错推定manifest有效。

列名/顺序与加载映射确认后第二轮固定数据，仅以下11+4 ID：

```sql
SELECT idx,type,maxCnt,duration,duration_type
FROM S_Data.s_item
WHERE idx IN (5904,5905,5906,5907,5908,5909,5910,8115,8326,8423,8593)
ORDER BY idx;

SELECT type,start_base_level,restrict_type,sp,sexratio,duration,duration_type
FROM S_Data.s_monster
WHERE type IN (208,278,327,341)
ORDER BY type;
```

结果须分别恰好11/4行、ID集合完整无重复、全字段非NULL且内容经严格十进制整数解析；保留原返回文本，并检查解析结果及加载后的u8/u16范围，异常截断/越界不得静默正规化成“支持”。不假定 `ORDER BY idx/type` 给出数值升序：字符串列可能按字典序返回，需先按严格解析后的ID核唯一性/集合，再在本地按数值排序供归档比较；返回顺序不同本身不是配置失败。sp候选列表/数量可从已核位规则确定性展开，不能执行GetRandom。等级参数按16位语义计算并保留原值，异常值列未知；不新增游戏规则，不根据结果反改目标。`maxCnt`先确定各次调用的配置可支持数量，再冻结manifest与证据SHA；保留5908/5909两个调用实例和六宠重复208。任何当前目标值仍需真实后态观察，SQL不替代完整67/68/43/66。

root需另立只读操作权并按既有规范核离线状态、部署映像、两端同一性、正常console logout及工具/证据指纹。这里仅给最小查询内容，不提供控制台执行器、不占T220租约。文件/SQL证明不是Lua VM或已加载内存证明；若使用已有T211部署证据须保留其时点和该限制。无需读账户表、怪物出生s_mob、掉率/倍率、技能、价格、客户端配置或角色存档来完成本轮最小字段调查。

## 复验结果及剩余未知

实际通过：`python3 -B tools/verify_starter_source_archive.py`；新工具默认 archive-only 与 `--full-source` 均PASS（13窗口1722B、50/31列；full-source仅重新认证固定ELF和asm两个文件）。未执行Lua/随机函数，无数据写入或外部SQL。工具默认只读仓库归档，不读取tmp、旧原目录、配置或镜像；显式full-source缺文件或SHA变化直接失败，无替代源搜索。

未决：当前schema/15目标行；运行表是否对应磁盘数据库和已核映像；真正六宠记录与计时/属性；整个复合调用真实部分失败；MoveZone后revive持久化顺序。新工具校验归档与字段映射，不自动把expected_manifest设verified，不测原游戏生成函数。T225有限静态交付完成，停止写入，待root验收。
