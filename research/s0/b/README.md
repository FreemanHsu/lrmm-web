# S0-B · 1707 存储结构复核

从仓库根运行 `python3 -B research/s0/b/schema.py`。默认只读，重新逐字节比较五张 TSV，明确传 `--write` 才覆盖本目录的生成文件。Python 3 标准库，使用本机 e2fsprogs debugfs 默认只读的 ls 和 cat。SNAP 指 LAB 下 `server-test/run/root-read.raw`，仅取目录、db.opt、FRM 和三个程序的静态内容。未读用户数据行、凭据、数据库日志或现役服务，未启动任何旧程序。快照指纹精确到 [表文件](tables.tsv) 和 [程序](programs.tsv)。

|库|物理表|逻辑表|字段|索引|处理范围|
|---|---:|---:|---:|---:|---|
|S_Data|34|34|497|5|内容、活动和运维配置，另见 C 的实值核对|
|gamedata|49|22|1286|38|角色、共享仓库、计费、社交及进度|
|Member|5|5|96|13|账号、封禁和管理，屏蔽个人资料及秘密|
|LogDB|8|8|72|1|日志头与行为、交易、物件明细，不反推余额|
|Web_Account|3|3|38|9|发货与接收状态、在线统计候选|
|mysql|17|17|147|23|系统库，结构核实后整体排除迁移|
|test|0|0|0|0|空目录|
|合计|116|89|2136|89|主要三库 88 表、1879 列|

**结构层** 116 已核实，部分、未知、排除各 0，含 38 个显式 PRIMARY。七库目录齐全，库根另有日志、索引及 InnoDB 共享文件，未发现对应的额外 FRM 定义，不能据此断言没有历史残留。**程序线索层** 89 逻辑表中，28 张在限定 SQL 格式串中命中，44 张业务表未命中，17 张系统表排除，已核实运行行为 0。未命中也可能使用拼接或不同加载方式，例如 zs1 文件 0xe3ec5 的 S_ITEM 加载提示。表用途与目标、逐表连接候选见 [映射](../../../server/migration/mapping.tsv)，无法据此证明实际加载或数据库外键。关键冲突及验收范围见 [迁移检查](../../../server/migration/README.md)。

## 如何读字典

- [字段](fields.tsv) 用 table 连接 tables.id，ordinal 从 1 开始。FRM 版本 9/10，创建版本号 50095，存储引擎码 9 及 MyISAM 标签双核。表头 64+LE16[4] 取 form 地址，form+258 为列数，form+288 加 LE16[form+260] 为 17 字节描述符起点。frm_offset 指描述符文件偏移，row_offset 是记录缓冲内零基偏移，bytes 由相邻偏移和表头记录长求得，动态 MYD 不能直接按此切片。解析器核对每表列名、空值总数、整数宽度和每个索引列的实际偏移。
- length 是原始长度，整数显示宽度不控制值域。precision 中 u/i 为无符号/有符号加位宽，来自字段类型和 pack flag 低位；float 保存 binary32，不能以展示小数位推断精度。时间精度到秒或日。nullable=1 取自 0x8000，和默认值、缺行、空串、零时间分开。domain 为 ENUM/SET 原序值，以竖线分隔。BLOB 类型码同时涵盖文本，依据排序规则判读，bytes 包括缓冲指针。
- 五个业务库 db.opt 均为 latin1_swedish_ci。按列看 collation，8 latin1_swedish_ci，19 euckr_korean_ci，33 utf8_general_ci，47 latin1_bin，63 binary，83 utf8_bin。非字符列保留原码，不据此转换。声明与载荷可不同，例如 [地图 112 的 UTF-8 字节](../../../docs/research/core-save-and-rates.md)。s_item 的 50 列均是可空 VARCHAR，idx 也无唯一索引，必须解析文本和排重。
- [索引](keys.tsv) 按物理表列出原键名、各列索引字节数和唯一性。索引头位于 LE16[6]，6 字节总头、每键 8 字节、每段 9 字节；原始 flags 低位为 0 表示唯一。无键表在 tables.keys 记 0。
- [SQL 线索](sql.tsv) 130 个表与程序位置组合，按逻辑表匹配 ASCII SQL 起始动词及完整表名或 %d 模板，file_offset 对应 programs.id，field_tokens 仅记录同一串里的列名词项。多表串可能同名，位置 INSERT 未必列名齐全。例 gms 0x783dc 显式连接公会成员与角色，0x79328 对联系人目标，zs1 0xe1188 和 0xe121c 分开加载日志与开关，lgs 0x37ad0 查 Player，zs1 0xe0610 和 0xe044c 查两类发货表，gms 0x76098 查 LogHistory。没有导出 SQL 正文。
- 逻辑层仅折叠 u_hench、u_store_hench、u_BillItem 各十个后缀，物理清单全保留。前两组逐列及键一致。**u_BillItem_0 不同**，nKey 是 i32、TakeType 非空，_1 至 _9 为 u32、TakeType 可空，首列偏移从 0 变为 1。计费表另核了 Z 080613cc–13f4 与 0806a08d–a0e9，分别给查询和插入格式串传递 IdIdx 的模 10 余数。两处均取乘 0xcccccccd 的高 32 位再右移 3，将商乘十后从原数扣除。位置见 [E 的静态调用](../e/calls.tsv)。不能推广到外部结算系统，尤其不能按后缀自动补发。独立复查可查 `rg '^gamedata.u_BillItem_[01]\\s' research/s0/b/fields.tsv`。
