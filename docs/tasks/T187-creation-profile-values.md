# T187 · 固定创建配置数值探针准备

2026-12-07；分派基线为 root 声明的 `9fcd79a` 加已归档 T185-02，本任务未运行 Git 独立确认 HEAD。独占新增工具、纯 mock 测试和本任务单；完成后停写，交 root 审查。**本轮没有执行真实 HTTP、配置读取、凭据读取、SSH、SQL、浏览器、原资源、进程操作或游戏动作，没有取得当前配置数值，也没有创建授权。**

## 已有证据与范围

[T185-02](../evidence/t185-creation-profile-schema-02.json) 已由 root 取证为 exact `S_Data.s_hero` BASE TABLE，30 列均为 varchar。探针固定核验该报告完整文件 SHA-256：

`b172a7e204bd498fa4131e1c70c6fa9b05a46d0674411cd1aa2ed240aa78bbd1`

此外逐一核验 1..30 ordinal、字段名、varchar 类型、报告成功状态、表身份及 console 退出证明；不从 metadata 生成查询。报告是历史 schema 证据，不是本轮原子 schema 锁。当前表与数值仍由未来 root 唯一调度的探针观测。

[T184 映射](../research/character-creation-initial-profile.md) 说明 Manager 启动加载 `s_hero` 后写入 SHeroData，创建使用对应内存。这里仅使用归档研究，不重读二进制或其他资源。各固定字段的保守接受上限如下；不复现 loader 截取低位导致的环绕。

|字段|返回 ordinal（1基）|loader 宽度|接受范围|
|---|---|---|---|
|type|1|u8；此探针进一步固定|0、1、2、3|
|birth_zone_idx|4|u16|0..65535|
|birth_zone_layernum|5|u8|0..255|
|speed_move|6|u8|0..255|
|base_str / base_dex / base_aim / base_luck|9 / 10 / 11 / 12|u16|0..65535|
|make_freepoint|25|u16|0..65535|
|make_bonus_item0 / 1 / 2|26 / 27 / 28|u32|0..4294967295|

出生区在 serial 分配处还会取低8位；该使用细节不将配置本身的 u16 改写为 u8。物品0是静态加载/创建链中的跳过候选，不解释为物品名称、实际装备、已保存资产或可消费证明。这里不查 name、sex、其他配置字段、账号或 `u_hero` 等业务行。

## 三条固定短查询

1. 固定 `SELECT 187,COUNT(*) FROM S_Data.s_hero WHERE BINARY type IN ('0','1','2','3');`，结果必须恰为严格整数 `[187,4]`。
2. marker 1871 的组 A：birth_zone_idx、birth_zone_layernum、speed_move、base_str、base_dex、base_aim。
3. marker 1872 的组 B：base_luck、make_freepoint、make_bonus_item0、make_bonus_item1、make_bonus_item2。

两组均先输出固定 marker、`CAST(type AS UNSIGNED)`、原 varchar 数字格式 flag，再输出固定字段的 `CAST(... AS UNSIGNED)`。每组固定 `WHERE BINARY type IN ('0','1','2','3') ORDER BY BINARY type LIMIT 5`；第5行仅为溢出拒绝哨兵。只接受四行、每行固定列数、全部严格 Python int（拒绝 bool/字符串/NULL）、正确 marker、flag 严格等于1、type0..3各唯一一次及所有 loader 位宽范围。COUNT 不合格不读组 A，组 A 不合格不读组 B；不会自动扩展类型或遍历表/库。

格式 flag 使用 `COALESCE(CONCAT(...,'=') REGEXP BINARY '^[0-9]{1,10}(:[0-9]{1,10}){N}=$',0)`：

- CONCAT 使用固定冒号分隔所有原字段；任何 NULL 传播为 NULL，再由 COALESCE 变成 flag0。没有 CONCAT_WS 跳过 NULL 的漏洞。
- N 分别固定为5/4，确保6/5字段完整，每个字段只能是1..10位 ASCII 十进制数字。允许有界前导零；空串、符号、空白、换行、小数、指数、Unicode 数字、额外分隔符、11位串均拒绝。
- 固定尾部 `=` 哨兵防止正则 `$` 对最终换行的宽松匹配。SQL CAST 的输出仅为待验证数值；原串非法即使被 MySQL CAST 成0，也必须因 flag0 拒绝，不能作为真实0写入报告。
- 最多10位十进制有效串远小于 unsigned 64位 CAST 上限；随后仍逐字段检查 u8/u16/u32 上限。超域直接失败，不截断、不环绕、不按默认值修复。
- SQL NULL 导致 helper 的 numeric parser 丢掉整行时，严格四行/唯一类型检查仍拒绝，不将缺失行补0。

完整 SQL 只存在于[工具](../../tools/check_creation_profile_values.py)的字面量常量，测试独立重建逐字核对。SQL 原始字节长为78/468/452，`shlex.quote` 后为112/558/534，均低于1000。三个 SELECT 分别调用既有 helper，不合并长查询、不加入任意参数、JOIN 或 `SELECT *`。独立 COUNT 与两组不是事务，也不证明多查询期间数据库原子不变；其他 type 行不在观察范围。

## 守卫与输出

- 必须显式提供 `--exclusive-root-lease --read-only --setup-doc --source-digest --source-commit --output`，禁止参数缩写，不提供 schema/table/query/type/host/uid 参数。这是已有唯一 root lease 的声明，不创建锁、不授予操作权。commit 接受7..40位小写十六进制，由操作者声明；工具不运行 Git 验证。
- `--print-source-digest` 为独立离线模式，不可与执行参数混用。源指纹覆盖本工具、check_inventory_save.py、固定 T185-02 报告、gateway 顶层 Python、web 顶层 JS 和 index.html。摘要只证明读盘文件，不能证明运行 gateway 或 Manager 已加载对应代码/值。
- preflight 在任何外部 I/O 前检查全套参数、新 var JSON、固定 schema 报告及已审源摘要。每个外部阶段前后比对源指纹；任何漂移立即终止。
- HTTP 只允许无代理、无重定向的 GET `http://127.0.0.1:18800/api/state`，5秒请求限制、4MiB响应限制。要求 standalone/offline、connected与ready严格false、有效 epoch/retry、last_close.complete严格true。四次样本在查询前及全部查询后核验；epoch/retry及整个可接受 last_close 必须不变。
- last_close 仅允许 complete、可选的 u32 epoch、最多3项 login/manager/zone roles，保留并比较全部已出现字段；未知字段拒绝，既不丢弃状态变化也不泄露任意字符串。其余 HTTP 状态不保存。
- 凭据仅通过既有 load_credentials 驻内存，最终 clear。每条查询 `logout_existing=True`，helper 必须返回严格 `read_only=True` 和 `console_logged_out=True`。不保存原 helper 结果、原 console、setup 路径或凭据；RuntimeError 最多提取固定 console stage 枚举，不保存异常文本。
- 整体180秒 Unix 主线程 deadline，拒绝覆盖已有计时器，结束恢复 handler；原 helper 每次 SSH50秒、query等待15秒。失败不重试，不自动清理/恢复 console；未确认退出必须明确保留 console_logged_out=false，交 root 处理。
- 只新建本仓库 var 下 `.json`，拒绝已有文件及符号链接。仅三查询、所有验证、最终状态/源指纹通过后才把11个字段合并成四条 profiles；中途失败不保存半组或转换后的可疑数值。

成功状态只有 `values_observed`。报告包含固定SQL及SHA、schema报告SHA、字段loader位宽、四条数值profiles、起止源指纹、operator-attested commit、脱敏离线状态、时间与限制。失败统一 `failed` / 固定类别，不能称已取得有效值。

**当前 S_Data 数值不证明 Manager 默认连接库或启动时加载内存相同。** 实际03模板、新角色保存及首次入图状态须另外核验；此探针不发送03/05、不创建角色、不验证金币/技能/宠物、不承诺任何资产结果。

## 纯 mock 检查

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_creation_profile_values.py'
```

实际结果：**30 tests / OK**。外部 HTTP、load_credentials、run_console 全部 mock；HTTP 测试使用伪 opener/response；helper parser 测试仅执行 AST 抽出的纯 tabular_rows 表达式，没有运行 REMOTE。读取只限本仓库工具/网关/网页源码和固定脱敏归档报告，用于指纹/语义校验；临时输出写测试临时目录。格式测试为从固定SQL提取正则的 ASCII 模型，不声称已经验证真实 MySQL 引擎兼容。

覆盖：完整固定SQL/字段/范围/shell长度；ASCII格式/NULL/尾换行/固定字段数；严格COUNT；四唯一类型/行列长/marker/flag；逐字段0与上界/超域拒绝；非法CAST零和helper丢NULL行；schema SHA及30列逐项语义；各执行参数/preflight/source digest门禁；每外部阶段源漂移；完整last_close与epoch/retry变化；所有查询阶段的helper失败/logout证明；凭据清空、加载失败/错误报告脱敏、最终状态失败不输出半组；新var防覆盖/符号链接；固定HTTP/无代理/无重定向；180秒计时器与恢复。工具与测试 AST、三文件尾换行及行尾空白检查通过。

交付：[工具](../../tools/check_creation_profile_values.py)、[测试](../../tests/unit/test_creation_profile_values.py)、本任务单。没有运行联网探针；停写后由 root 审查并另行决定实际唯一只读取证。
