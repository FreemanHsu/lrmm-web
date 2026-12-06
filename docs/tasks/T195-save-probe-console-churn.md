# T195 · 保存探针固定计数分组，减少 console 登录次数

2026-12-07；分派基线为 root 声明的 `ea2739a`，本任务没有运行 Git 独立确认。只修改 `tools/check_created_character_save.py`、`tests/unit/test_created_character_save.py`，新增本任务单。已读 T190、T173、T167、T187 任务记录、T190/T167 工具和既有 inventory console helper。**本轮仅离线实现及 mock 验证，没有读取真实凭据、配置、原 console 或日志，没有执行 HTTP、SSH、SQL、console、浏览器、进程或游戏操作。共享 helper 未改。**

## 现象与证据边界

root 提供的有限事实：`var/t190-created-character-save-01.json` 在原 11 次查询的最后一步 `hero_count_after`、`login_or_shell` 阶段失败；之前 10 次都取得完整验证且正常退出，最终没有发布局部结果。root 的 `inspect_creation_console01` 仅发换行仍无法识别 prompt；`recover_creation_console01` 仅取消自己提交的前台行并条件退出仍未识别，未做服务操作。本任务未重复连接或读取原始输出，以上为 root 交接事实，不是本 agent 的独立实服测量。

频繁登录/退出触发 getty respawn 节流只是候选解释。既有记录没有证明 getty 状态、节流原因或最后 SQL 已开始执行；不能把减少登录次数称为根因修复。T173 也曾在保留短语句的同时指出连接次数增加的代价；T187 使用有界分组降低单行长度。本补丁只减少固定检查的 console 会话数，不增加 sleep、重试、恢复步骤或 timeout，也不修改 helper 的登录/退出协议。

## 固定七次查询

1. 原六表 BASE TABLE 元数据，严格验证后才能继续。
2. 原十二个 owner 列元数据，严格验证后才能继续。
3. 原十六个 hero 必需列元数据，严格验证后才能继续。
4. 第一组 `UNION ALL`：marker 1901/1902/1903，分别为 `u_hero/u_guildmember/u_item` 的固定 uid1/slot1 COUNT。完整组通过后，u_hero 必须恰1，否则不能发送第二组或 hero 行查询。
5. 第二组 `UNION ALL`：marker 1904/1905/1906，分别为 `u_hench_1/u_hero_quest/u_HeroSkill` 的固定 uid1/slot1 COUNT。
6. 原固定 hero 数值行和 name 相等 flag 查询，LIMIT2及完整行验证不变。
7. 原末次 u_hero COUNT，marker1901 且计数必须1；最终 offline/source 验证后才发布全部结果。

每组是一个有且仅有一个终止分号的 SELECT 语句，恰三个固定聚合分支；不拼接多语句、JOIN或任意 SQL 参数。表/owner列大小写和谓词完全不变。选择两组三条而不是一个更长组合，保留短输入界限，同时从11次降到7次 console/SSH/mysql 调用，减少4次（约36%）。

`validate_count_group` 每次只允许预定三 marker 集合，严格要求恰三行、每行恰两列、非 bool 的 Python int、marker 唯一且全部出现、count在0..2^64-1内。顺序任意但不能串组；缺行、重复、额外行、NULL被helper丢弃、错误marker或类型均失败，不补0。`UNION ALL` 不会隐藏重复结果；独立校验仍拒绝重复。第一组或第二组失败时局部 counts 仅留局部变量，不写入报告。其他五表计数可以非零，仅观察，不读取资产内容。

|查询|SQL ASCII 字节|shlex.quote 后 SQL 参数字节|
|---|---:|---:|
|tables|246|320|
|owners|686|864|
|hero_schema|385|547|
|count_group_1|249|251|
|count_group_2|262|264|
|hero|288|298|
|hero_count_after|74|76|

两组均远小于600字节，所有 SQL 引用参数仍小于1000字节。此长度不包含 helper shell 包装、账户参数和完成标记，不能当作完整 serial 命令长度。最长语句仍为未改的 owner 元数据。SQL SHA 列表自动反映新的七条查询。

## 保留的门禁与限制

每次实际查询仍有独立 before/after offline 样本和 source 检查，另有首尾样本，共16次状态采样。固定 standalone/offline、epoch4/retry0、ready=false/connected=false，以及完整 last_close 的严格相等要求不变。每次调用仍 `logout_existing=True`，必须确认严格 `read_only=True` 和 `console_logged_out=True`；发起下一次前清除旧退出证明。失败不重试，凭据 finally 清空；无新网络入口、参数或恢复能力。

原 root lease、loaded-source attestation、read-only、固定证据哈希、source digest/commit、新 var JSON、拒绝覆盖和符号链接、固定错误分类及180秒总 deadline 全部保留。helper 原 SSH50秒/query15秒界限未改。执行者仍须重新审核本次源码并刷新摘要、使用新报告路径；本补丁不授权 agent 取得 console 操作权。T190任务单的11次查询/24次状态描述为原版本记录，本单记录替代实现。

只有七条查询及全部最终检查通过，才一次写入 hero/counts/schema/source_end，任何失败都不发布局部观测。分组并不证明跨表原子一致；七次读取仍非事务快照，也不证明 Manager 的加载配置、事务提交/崩溃恢复、完整资产、首次Zone入图或项目完成。不能据失败重发创建、删除角色、补偿写库、改journal、重启服务或自动恢复console。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_created_character_save.py' -v
```

实际结果：**29 tests / OK**。HTTP、凭据加载和 console 调用均 mock。helper兼容测试只从 REMOTE AST 抽取纯数字解析表达式，用合成结果验证分组顺序、NULL丢行和重复marker，没有执行 REMOTE 或真实 MySQL。因此真实旧 MySQL 环境的 UNION ALL 行为及本次会话稳定性仍未实测。

新增或更新证明包括：独立硬编码六表/owner及两组完整SQL、7次固定调用及短输入界限；三 metadata 门禁任一缺失/重复/错误类型即阻止业务读取；三唯一marker/串组/行列数/类型/uint64；第一组u_hero不为1阻止第二组；其他表非零保留；两组任一失败不发下一条；7阶段console异常、严格read-only/logout、source漂移；16个状态采样每处epoch/retry/online变化均在精确预期调用数停止；最终source失败、末次login_or_shell失败时输出无任何局部hero/counts/schema、错误脱敏且凭据清空。原固定创建字段/宽度/名字flag、证据哈希、CLI门禁、输出新建、HTTP边界和deadline恢复继续覆盖。

交付后停写，由 root 独立复核与决定后续有限只读取证；此任务不继续监控、连接或恢复。
