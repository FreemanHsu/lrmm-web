# T185 · 固定 s_hero 元数据探针准备

2026-12-07；分派基线 `e545201` 加当前工作树。仅新增工具、纯 mock 测试和本任务单，等待 root 审查；**未取得任何真实 schema 或初始值，未执行联网探针。** 本任务没有 HTTP18800、配置、凭据、SSH、SQL、原资源、服务进程、Git 或浏览器实跑，也没有游戏操作权。

## 目的与证据边界

T184 已报告固定 Manager 的 `LoadDefaultSData@0807c150` 经 `GameDBSQL` 执行 `select * from s_hero order by type`，`SHeroData` 步长 `0x70`；出生地图/层对应结果零基列 3/4，三个初始物品对应列 25/26/27。此处仅引用 root 分派的静态结论，没有重读二进制。实际 SQL 数据库名、字段名和当前值尚未取证。

本探针将 `gamedata` 当作**固定、有界的假设**。无匹配表仅报告 `not_found`，含义仅为该次在 `gamedata` 未找到精确 `s_hero`，不能称配置不可用，不能遍历其他库。表存在时只收集 metadata，不读 `s_hero` 数据行，更不读账号、角色、资产行。所得名字不能直接用于未经另审的数据 SQL。

## 固定查询

经 root 审查追加独立完整计数：三个短 SELECT 分别调用原 helper，不 JOIN、不拼接 metadata、不合并长 query；避免重现 T167 旧查询等待问题。先检查表，再检查列数，最后检查列；表不存在或不是 exact BASE TABLE 就不执行列查询。计数不合格时不执行列列表查询。

```sql
SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_SCHEMA,'__',TABLE_NAME) FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='s_hero' LIMIT 2;
SELECT 185,COUNT(*) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='s_hero';
SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',COLUMN_NAME,'__',DATA_TYPE) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME='s_hero' ORDER BY ORDINAL_POSITION LIMIT 65;
```

第一条只接受唯一 `ordinal=1`、`name=gamedata__s_hero`；布尔、字符串序号、视图、大小写不同、异库身份、多行均拒绝。零行独立标 `not_found`。第二条要求 helper 的 tabular_rows 恰好一行两个严格整数，marker 必须为 185，count 必须为 0–64。第三条仅接受 1–64 列，第 65 行是溢出拒绝哨兵，报告永不接受超过 64 列。解析后列数必须等于独立 count，序号必须整数、唯一、完整连续 1..count；列名唯一，列名和类型各为 1–64 个 ASCII 字母、数字、下划线。编码按最右 `__` 分隔，以支持列名本身含 `__`。存在表却 count=0 最终拒绝，不称 schema 完整。

原 `check_inventory_save.py` 的 `NPC_COL_` parser 会静默过滤非白名单 token；独立 metadata COUNT 与解析结果严格对齐，任何截断、非 ASCII 或末尾遗漏都会导致数量不一致而失败。三个查询没有事务，不能证明期间 schema 原子不变。即使 schema_observed，也不得据此推导零基列 3/4/25/26/27 的当前数值或生成动态数据查询。

## 执行门禁与停止条件

- CLI 仅固定目标；无 schema/table/query/host/uid 选项，禁缩写，参数错误统一脱敏。
- 实际执行同时要求 `--exclusive-root-lease`、`--read-only`、`--setup-doc`、`--source-digest`、`--source-commit`、`--output`。这些是已持有唯一 root lease 的声明，不获取锁、不授予操作权或创建许可。commit 只接受 7–40 位小写十六进制，由操作者声明，工具不运行 Git 验证。
- `--print-source-digest` 是独立离线模式，不可与执行参数混用。摘要覆盖本工具、原 helper、gateway 顶层 Python、web 顶层 JS 和 index.html；读盘摘要不证明网关已加载这些代码。
- 每个外部阶段前后比较源摘要；HTTP 固定 GET `http://127.0.0.1:18800/api/state`，禁代理/重定向，5 秒请求限制、4 MiB 响应限制。要求 `standalone/offline`、严格 `connected=false/ready=false`、有效 epoch/retry、`transport.last_close.complete=true`，每个查询之间及前/后 epoch、retry 和这些状态不变。存在表时四次取样，不存在表时只前/后两次取样。
- 仅复用原 `load_credentials` 与 `run_console`，凭据驻内存、最终清空；每个查询强制 `logout_existing=True`，必须返回严格 `read_only=True`、`console_logged_out=True`。不保存 helper 原结果、原 console、异常文本、setup 路径或凭据。
- 实际检查受 180 秒整体 Unix 主线程计时器限制；拒绝覆盖其他活动计时器，结束恢复原 handler。原 helper 仍有每次 SSH 50 秒和 query 等待 15 秒限制。超时/异常立即失败，不自动重试、不自动恢复 console，不把缺失 logout 证明当成功。
- 输出只新建本仓库 `var/` 下 JSON，拒绝已有文件和符号链接。保存脱敏列、三条固定 metadata SQL 及其 SHA-256、起止源指纹、source digest/operator-attested commit、脱敏 HTTP 状态、完成/失败阶段及固定错误类别；RuntimeError 最多提取固定 console stage 枚举。

成功状态仅为 `schema_observed` 或 `not_found`；两者均不构成创建授权、不证明数据行存在或参数有效。失败报告保留 `failed`，最终 `console_logged_out=false` 时必须由 root 另行核查，工具不恢复、不重试。

## 纯 mock 验证

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_creation_profile_schema.py'
```

实际结果：**26 tests / OK**。外部 HTTP、load_credentials、console 和源摘要均 mock；HTTP 传输测试只使用伪 opener/response；helper parser 测试仅抽取 AST 中纯表达式，未执行 REMOTE。总时限测试 mock signal API，不等待、不触达真实服务。临时输出仅写测试临时目录。

覆盖：三条 SQL 逐字精确、无 SELECT * 或数据查询；授权/摘要/commit 门禁；digest 离线；not_found 不扩范围；视图/异库/大小写拒绝；列上限/重复序号/缺口/重复名字/非法字符；count marker/数量范围/缺失/重复拒绝、末尾非 ASCII 被过滤和截断后数量不一致拒绝；standalone/offline/完整关闭；epoch/retry 改变；console 错误/未确认退出；各外部阶段源码漂移；凭据清空和异常脱敏；新 var JSON/防覆盖/符号链接拒绝；固定无代理 HTTP/重定向拒绝；总界限与计时器恢复。

交付文件：`tools/check_creation_profile_schema.py`、`tests/unit/test_creation_profile_schema.py`、本任务单。完成后停止写入，交 root 审查和另行授权执行。

Root实际01：固定gamedata.s_hero未找到，完整console退出、offline4/retry0不变、源hash起止一致；不是环境不支持创建。现有已归档hp-item/core/shop资料及工具明确使用S_Data配置库，因此下一次另冻结为精确S_Data.s_hero假设查询；不自动遍历其他数据库。01报告保留docs/evidence/t185-creation-profile-schema-01.json。

第二固定目标：依据docs/research/hp-item-use.md、core-save-and-rates.md和已执行过的tools/check_hp_item_data.py中的明确S_Data配置库，将工具固定限定改为S_Data.s_hero。无schema参数或自动遍历；守卫/COUNT/完整列校验不变，原gamedata版本已冻结4d72ed7并保留not_found。新测试继续检验固定目标和异库拒绝。
