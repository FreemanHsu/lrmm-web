# T173 · 创建槽位元数据读取拆分

2026-12-07；分派基线 `6ba1487` 加 root 当前 T167 未提交工作树。**仅离线诊断、实现及 mock 验证，待 root 审查；没有执行 HTTP、SSH、SQL、console、游戏或数据库写入。不能据此判定当前空槽，也不授权创建。** 本任务只修改 `tools/check_creation_slot.py`、`tests/unit/test_creation_slot_check.py` 并新增本任务单；未修改共享 helper、恢复工具、production、CURRENT 或 Git。

## 已知事实与未证根因

已读 T167 检查器、inventory console helper、恢复工具、原测试与任务单，以及 `var/t167-creation-slot-readonly-01/02/03.json` 和 `var/t167-console-recovery-01/02.json` 的脱敏记录。三次真实尝试均未取得计数；第三次固定 `inspection_stage=schema_read`、`console_failure_stage=query`，SQL 错误码与分类为 `unknown`。这些记录没有证明 SQL 已开始执行，也没有证明数据库 JOIN 执行慢。

root 另告知 SSH `true` 通过，已取消自己提交的前台 query/line。recovery01 未确认 logout，recovery02 已确认 `prompt_after_cancel=login`、`console_logged_out=true`。此处只引用现有记录，未重复连接。旧 VM 的 metadata JOIN/BINARY 成本和 serial 长命令输入仍是候选原因；没有执行计划、数据库耗时或 serial 完整输入证据，根因未确定。

## 固定查询和严格验证

原来一次 `COLUMNS JOIN TABLES` 改为两条独立、固定 SELECT。查询仅由源码内固定六表与列名构成，不接受用户 SQL，不引入动态目标参数。六条 `uid=1 / slot=1` COUNT 文本、标记 701–706 及结果验证完全不变。

表证明：

```sql
SELECT BINARY TABLE_TYPE='BASE TABLE',CONCAT('NPC_COL_',TABLE_NAME) FROM information_schema.TABLES WHERE BINARY TABLE_SCHEMA='gamedata' AND BINARY TABLE_NAME IN ('u_hero','u_guildmember','u_item','u_hench_1','u_hero_quest','u_HeroSkill') LIMIT 7;
```

既有 helper 的 `npc_columns` 正则为 `^([0-9]+)\tNPC_COL_([A-Za-z0-9_]+)\s*$`。第一列布尔值进入 `ordinal`，第二列进入 `name`；不新增原始 console 输出渠道。`validate_tables` 要求恰六条、字段精确、`ordinal` 严格整数 1、名称与六表集合大小写完全一致且唯一。视图输出 0 必须拒绝；缺表、额外行、未知表、重复及类型不符也必须拒绝。只查询固定名单内的表名，不遍历其他表。

列读取：

```sql
SELECT ORDINAL_POSITION,CONCAT('NPC_COL_',TABLE_NAME,'__',COLUMN_NAME,'__',DATA_TYPE) FROM information_schema.COLUMNS WHERE BINARY TABLE_SCHEMA='gamedata' AND ((BINARY TABLE_NAME='u_hero' AND BINARY COLUMN_NAME IN ('id_idx','hero_order')) OR (BINARY TABLE_NAME='u_guildmember' AND BINARY COLUMN_NAME IN ('HeroIdx','HeroOrder')) OR (BINARY TABLE_NAME='u_item' AND BINARY COLUMN_NAME IN ('id_idx','hero_order')) OR (BINARY TABLE_NAME='u_hench_1' AND BINARY COLUMN_NAME IN ('id_idx','hero_order')) OR (BINARY TABLE_NAME='u_hero_quest' AND BINARY COLUMN_NAME IN ('id_idx','hero_order')) OR (BINARY TABLE_NAME='u_HeroSkill' AND BINARY COLUMN_NAME IN ('heroIndex','heroSocketNum'))) LIMIT 13;
```

`validate_schema` 原样保留：必须恰十二个精确表列身份、无重复列及同表 ordinal、ordinal 为正 uint32、类型限定五种整数。查询不读取资产内容，不把缺表、view 或缺列视为零行资产。移除 SQL 排序：本地验证不依赖结果顺序，仍输出排序后的已验证 schema。

新报告记录 `table_query` 和 `base_tables`，原 `schema_query` 记录独立列查询。两个读取步骤仍使用 `inspection_stage=schema_read`，验证时为 `schema_validate`，从而保留现有恢复工具的阶段兼容性；新增固定 `schema_step=base_tables/owner_columns` 用于区分失败点。原固定错误分类、SQL 数字错误码白名单及原始异常抑制均保留。

## 门禁与成本

流程为 offline → 内存凭据 → 表证明/验证 → offline → 列读取/验证 → offline → 六条 COUNT → offline。四次 state 必须完全一致并符合严格 standalone offline。每次外部步骤前及结束均检查磁盘 source 指纹；新增表查询期间或其后 state 期间的漂移会阻止列读取。每次 console 调用前清除旧的 logout 证明，返回必须严格 `read_only=true`、`console_logged_out=true`，失败不沿用上一连接的 logout 结论。凭据获取成功后的所有路径仍通过 finally 清空。

成功路径增加一次 console/SSH/mysql 调用与一次 HTTP state 采样：console 总次数从 2 增至 3，state 从 3 增至 4。多一步登陆退出及校验有额外耗时，并且表证明、列证明、COUNT 之间仍不是原子快照；offline 采样和 lease 声明不证明独占，也不排除 DDL/数据竞态。

下表长度由本地 `len(query)`、`len(shlex.quote(query))` 计算；SQL 均为 ASCII，因此也等于相应字节数。引号长度只计算 SQL 参数，不包含 helper 的 shell 包装、账户参数和完成标记，不能解释为完整 serial 命令长度。

|查询|SQL 长度|shell quoting 后 SQL 参数长度|
|---|---:|---:|
|旧 metadata JOIN|1043|1229|
|新 BASE TABLE 证明|246|320|
|新十二列读取|686|864|
|原六条 COUNT 合并|470|472|

未进一步拆为按表读取，以限制连接次数；是否仍触发旧环境性能或输入问题，必须由 root 审查后另行验证。没有提高 timeout、自动重试、自动恢复或放宽失败门禁。

## 离线验证与交接

执行 `python3 -B -m unittest discover -s tests/unit -p 'test_creation_slot_check.py' -v`：**30 项通过**。所有 state、credentials、console 调用均 mock；唯一既有 helper 解析兼容测试从 REMOTE AST 抽取纯 `npc_columns` 解析表达式，用合成文本验证，不执行 REMOTE 脚本或连接。

覆盖新增表阶段的视图/缺表/错误大小写/重复/类型拒绝；十二列原验证；三个 console 阶段异常与严格退出证明；每个外部阶段后的 source 漂移阻断后续 I/O；新增及原 state 采样 epoch/online/异常拒绝；两个元数据阶段保持恢复阶段标记；main 仅在临时目录与 mock 下验证脱敏错误字段、失败不报空槽及不可覆盖输出。新增 source 漂移测试首次错误要求“凭据尚未读取时也清空 mock 凭据”，已修正为仅对已读取凭据检查清空；生产门禁未放宽。

旧三份失败报告及两份恢复报告保持原样。新实现尚无真实 SQL 执行结果；root 后续审查须刷新 source digest，使用新的报告路径，并继续独占真实 console/SQL 操作。原 T167 任务单中的 JOIN 和三次 state 描述是旧实现记录，以本任务单说明本次变化。

## root真实核验
root主审两条无JOIN固定SELECT、严格BASE/列验证和30mock后，用新source_digest f9f9bd29e7557ca696838fb9d1bf0ecea43efcd288aa13b0483d770af2a31c2f独占执行第四轮。报告docs/evidence/t167-creation-slot-readonly-04.json：slot_empty；六精确BASE TABLE、12owner整数列匹配，uid1/slot1六COUNT全0；每段console_logged_out确认，四次HTTP均standalone/offline4、readyfalse/connectedfalse；起止全部源SHA一致，root重算匹配。未游戏登录/DB写入/创建/资产消费。
本次说明拆分短查询在当前环境可用，不证明旧JOIN超时根因或排除输入传输因素。前三失败与两次恢复报告保留，不把成功倒写旧版本。空槽是当前有限取样，不能代替临发送时同账号/槽/会话核验或创建后持久化。root本轮SQL操作权已释放。
