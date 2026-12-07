# T262 — 奖励存档 metadata 固定分组

2026-12-07。分派基线为 root 声明的 `0d192f0`。本任务仅离线修改奖励存档 driver、纯模型及两份既有 unit tests，新增本文；没有连接网络、console、SQL，没有读取秘密、运行 journal 或进程，没有提交或更新历史失败报告。

## 证据边界

root 交接的 T250-03 已越过长输入问题：前10次查询正常退出，第11次 `data_u_hero_quest` 的 SQL marker 为 code0，但 logout 等待超时；stage=logout、query_done=true、echo_restored=true、last_prompt=other。T259-03 只发空行后得到 unknown/1字节。之后 root 告知 T259-04 仅发空行已自然恢复 login（92字节），没有发送 exit、信号或执行服务操作。本 agent 未独立访问这些运行报告。

T190/T195 也曾在第11次登录附近丢失 prompt；T195 将固定查询从11次降至7次，root 交接称 T200 实测通过。getty respawn 节流仍只是候选原因。这里复用减少会话数的合理方案，不声称根因已证或本次实服成功。

## 九条固定查询

执行顺序是 tables、schemas、counts_before、五张表的 data、counts_after；13次降至9次。除了合并原5条 metadata，其他8条 SQL 字节保持不变。原 `METADATA_QUERIES` API 保留作原始谓词依据，执行白名单只允许新9条。

`METADATA_GROUP_QUERY` 是一个只读 SELECT：只访问 information_schema.COLUMNS，五个 OR 分支分别保留原 BINARY TABLE_SCHEMA、TABLE_NAME、COLUMN_NAME 谓词。每行仍是 ORDINAL_POSITION 与 NPC_COL_ 编码串，增加 CASE BINARY TABLE_NAME 生成的固定2620–2624 tag，再带原 table__column__type__unsigned__nullable。合计65个指定字段，LIMIT66，能发现多行而不是静默裁剪为预期数量。无 JOIN、UNION、额外语句或任意查询参数。

`split_metadata_group` 要求恰65行、精确 dict 键、严格字符串 tag；分组后交原 `validate_metadata` 校验，tag与内部table必须一致。缺表/缺列/重复/未知表或列/大小写/错误类型/非法unsigned或nullable编码/同表重复ordinal均拒绝，不补0。合法的signed与nullable位仍按原模型记录；并不把nullable列误当已出现NULL的数据。数据读取时原行数、整数范围、NULL丢行、所有字段比较及64位十进制字符串规则不变。

每条查询仍正常登录、短命令分片、握手、只发一次、正常logout后才继续。新 schemas 长1668 ASCII字节，需更多准备片段；每命令192字节、每片48字符、共享8秒准备deadline、READY/SET各8秒、query15秒、SSH50秒、全局180秒和2MiB接收上限全部不变。更多准备片段能否在真实环境及时完成仍需 root 实测，不因合并放宽超时。

每次查询前后各一次 offline/source/report 核验，加首尾共20次offline、20次report guard、40次source指纹检查。任意失败阻止后续查询，凭据finally清空，无重试，不发布局部metadata/counts/comparison。source fingerprints加入本文；输出 maximum_queries=9，query_sha256按下表自动产生。T251原30分钟freshness、来源分离、只读与root独占规则不变。

|查询|ASCII字节|SHA256|
|---|---:|---|
|tables|230|715f6ef3a63b55d42fb1d9958bcb9ab7569eab4bbcb9eeac20f3e73ffe1d9ae1|
|schemas|1668|44c7368e93424b0999fd9a83affe924c1fe7f54eafea1035f9802e54ab0a9b13|
|counts_before|430|21436b11659e066ef73825d5fadbfe445ba507cd2f5112234203bdb49e72f666|
|data_u_hero|267|7ef79a738626253864d6d8b31ebed547481979a31e642a4956b044a307342a0b|
|data_u_item|245|12633956254dddc16d06bc736b5ccffca68aa421e38b7ade3eb1e0b66d5e3679|
|data_u_hench_1|487|ec8631d1578a3afa9ee0dd986369a3991abd078cee1f153cfede15e96677aefe|
|data_u_hero_quest|159|067a8430e21f7bc202f35c653206c373f716c342866dd88c4559aa9e7a053c05|
|data_u_HeroSkill|172|80bce6f020671a259373a0c6590619c1d75ed0cc15d07d79d05d7468f026a296|
|counts_after|430|21436b11659e066ef73825d5fadbfe445ba507cd2f5112234203bdb49e72f666|

## 离线验证

运行 `python3 -B -m unittest discover -s tests/unit -p 'test_starter_reward_save*.py' -q`。覆盖固定完整SQL/所有谓词/LIMIT、tag串表与各类非法编码、原REMOTE parser表达式对合成MySQL文本的真实解析、9查询顺序与20采样、各采样epoch/retry/connected漂移、每个查询异常/非只读/未logout停止且无局部结果、报告9上限/SHA、全部9条短命令逐字重组及原数值/精度/未知项比较。外部过程和socket均mock，journal fixture只使用临时目录。

root 提前运行编辑中的文件曾碰到旧13次断言及旧fixture索引失败，属于更新未完成时的测试结果，不是实服回归证据。最终组合验证：59 tests / OK（7.114s）；`git diff --check` 通过。原T260/T261的13次叙述保留为历史版本，不修改失败报告。

分组不使9次读取成为事务快照，不证明完整存档、保存队列/崩溃恢复、奖励ACK或运行进程加载来源。交付后停写，由root复核、冻结新源码并决定实际有限只读取证。
