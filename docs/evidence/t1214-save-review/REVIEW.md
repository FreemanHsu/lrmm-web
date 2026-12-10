# T1214 · 877 所选保存候选的有限独立审查

结论：本次限定范围未发现阻断。审查对象是 T1207 新 `evasion_*` 分支，不是一次 SQL 保存验收；未执行 main、evasion_expectation、HTTP、凭据加载、SSH/console 或数据库查询。没有修改作者树、公共代码或已完成实服证据。

最终单提交 `86f845766a5306bd3b7942f9c8e30549f4a5f874` 已核，tracked tree clean，提交后工具 SHA 不变。

## 固定版本与产物

- 首次保存候选 `candidate-before.py`：`9100951a6ba9f4af67974f1cb89b593524322b6d80bb9d0c43a2ee6ac3f56610`。
- 最终候选 `candidate-after-read.py`：`b4715cc0a24383cda04216ba1e4ec59fd89899568f37e4148ceea4f66068fe4b`。
- 两版仅 `EVASION_EVIDENCE_PINS` 键顺序不同；22 项路径→SHA 映射全等，所有函数 AST 相同。兼容旧 Namespace 的 getattr 已在首次固定版中。
- `matcher_probe.py` 只 AST 提取实际 `evasion_matching_rows` 和 main 的 argparse 构建语句，在 parse_args 之前截断；不导入模块、执行 main 或替换离线审计。两次结果分别为 `probe-before.json`、`probe-final.json`，437 个窄断言均通过。大多数断言是 4×19 字段的类型/值拒绝组合，不将其数量当作整链测试覆盖。
- `before-source.json` 保存合同、T1203 SQL/列设计、旧主库工具和原传输 SHA；`candidate-delta.json` 保存增量核验。`actual-expectation-binding.json` 将合成 matcher 的预期与真实 prepared 最后在线公开行、T1188 原 SQL 的旧 serial 对齐；合成新 serial 只用于测试，不是实际观测。

## 固定 SQL、匹配和旧路径

最终 `EVASION_QUERY` 与 T1203 `selected877-query.sql` 去末尾换行逐字节相同，1209 UTF-8 字节；十九列顺序与 `columns.json` 相同。只有自有 id1/order0/type0/BINARY arlen1707，选 201/876/877/8593 明细，不按附加属性过滤；统计覆盖这些物品全部容器。每条返回同时要求 hero_count=1、selected_rows=4、877 行数/总数=0、该 socket 的全部物品行数=1。LIMIT 5 配合 matcher 恰四行，拒绝额外所选行；socket_rows 拒绝不在四类中但与目标重叠的未知物品。

实际 matcher 必须接收 list[4]，每行为 list[19] 且每格 type(value) is int。bool、float（含旧大 serial 的有损浮点）、字符串、None 全拒；旧 serial 精确 7717507879908483079，堆叠来源 serial=0；新目标 serial 必须正且不同旧 serial。按完整 socket 映射核七个公开物品数值及 serial，不靠 SQL 行顺序。旧 serial ±1、重复槽、三行/五行、错误容器、所有既定字段改值、未知/重复计数均有拒绝反例。这里没有增加新 serial 的网络前像、全库唯一或 SQLite/JS number 推断。

五条旧 SQL 的 AST 完全相同（其字符串常量/拼接表达式未变），32 个旧非 main 函数 AST 完全相同。删去新增 `--material877` flag 与 877 分派后，完整旧 main AST 相同；新 flag 与既有四个显式模式互斥，默认 false。新分派使用 getattr，兼容原测试 Namespace。

## 本地审计与运行边界的静态核验

`evasion_main` 第一项实际工作是 `evasion_expectation(src)`，其次才计算源码 SHA、核 fresh offline；凭据仅作为唯一 `run_fixed_query` 的参数加载。没有跳过 expectation 的新 CLI 开关，也无任意 SQL/角色/物品参数。固定 evidence pins、报告与原包 SHA、582/585 源 tar、runtime/lease/正常关闭、配置/部署、原模型重放与 CROSS 映射均在纯本地 expectation 链上；源码 tar 只逐成员读和核 SHA，不解包运行。已静态追读这些调用，未把 stub/mock expectation 作为整链通过。

查询沿原 `owned_console_query.run_fixed_query`，只允许 `(EVASION_QUERY,)`。本次代码没有重试或第二次查询。外层 finally 核同一 offline epoch/last_close，即使凭据/传输失败也走该检查；随后复核 source/evidence 全部 SHA。不稳定或任何异常均不能 complete=true。

原 transport 在正常查询之后发送一次 exit 并确见 login 提示才 console_logged_out=true；异常/未知提示只在 finally 关闭本次 transport，不盲目 exit，也不保证每个异常都正常退出。新结果必须 console_logged_out is True、matcher 成功、源码/证据稳定才 complete。该既有限制被如实保留，不可把失败结果当作 released/已退出的证明。

新分支仅输出异常类名，不输出异常正文、REMOTE 脚本、控制台输出或 credentials。底层非零/过大 stdout 报错固定 suppressed；正常 tabular_rows 由原传输转为 Python 整数。旧 transport 与凭据模块未改。

## 验收边界

本报告支持 root 接纳这一固定查询/匹配器/调度顺序候选。作者的完整真实归档离线审计和原 44 项测试另由作者/root 留证，本报告不冒领执行。未来实际 SELECT 的 serial、console 正常退出、前后 fresh offline、源/证据稳定仍须由 root 本次运行原件证明。未证明 bank、全库、异常崩溃持久性、属性实效或活动宠 HP/MP 保存回退已修复。
