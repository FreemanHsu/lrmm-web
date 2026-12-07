# T261 — 固定只读 SQL 的有界 console 输入

本任务只修改 driver、既有 unit tests 和本文；没有访问实服、SQL、console、网络、凭据或运行 journal，没有提交。root 提供的两次 T250 观察均为前3条查询成功，第4条 `schema_u_hench_1` 超时；第二次诊断为 query 阶段、1429字节、last_prompt=other、query_done=false、sql_error_code=null。该 SQL 有687字符，其它元数据 SQL 最长452字符。这支持排查长命令输入链路，但不能证明 SQL 错误、数据库资产差异，亦不能证明本修改已修复实服。

## 传输协议

13条固定 SELECT 的内容、顺序和查询预算均不变。仍只在看到 login 后自行认证并确认新 shell；遇到已有 shell 拒绝操作。只在本次自有 shell 的变量中组装 SQL 和数据库用户名，不创建文件，不使用 xxd/base64。

每个片段最多48个原字符，通过 shlex.quote 编码后赋值或追加。若引号扩展或 UTF-8 字节令命令过长，缩短当前片段，保证每条 shell 命令（含换行）最多192字节。赋值成功后才打印独立、递增编号的 SETUP marker；收到正确 marker 及完整 shell prompt 后才发送下一片。命令回显不满足独立 marker 格式。每片只发送一次，任何缺失、错序、模糊提示或超时均停止，不重发。

准备完成后保存原始 stty 状态，确认独立 TTY_SAVED marker 和 prompt。接着成功关闭 echo 才打印独立 CREDENTIAL_READY marker 并进入密码读取。收到该 marker 前绝不发送数据库密码；读取成功、export 成功且恢复原始 TTY 状态成功后，才打印 CREDENTIAL_SET marker。收到 SET 和 shell prompt 后才允许发送最终 mysql 命令。最终命令只引用已组装变量，不含完整 SQL 原文。正常查询返回后清除 MYSQL_PWD，确认查询结束 marker 和 prompt，发送一次 exit 并确认 login；其余 shell 变量随本次 shell 正常退出消失。SQL 非零退出也走该正常退出流程后报告失败。

无固定 sleep，每段以响应驱动推进。SQL/用户名分片与 TTY 保存共享8秒准备 deadline；READY 和 SET 各最多8秒。原15秒查询等待、50秒 SSH timeout、180秒全局 deadline 和2MiB累计 console 接收上限保持。这些都是上限，不将各阶段累加成放宽后的总预算；最外层上限仍可先行中断。凭据本身保持既有长度/字符校验，经原私有 transport 发送；192字节上限针对 shell 命令，原始凭据输入不伪装为 shell 命令。

## 诊断与一次性预算

T260 的严格键集合、类型、枚举和数值白名单保留，并新增 stage 枚举 `sql_setup`、`credential_ready` 与三个严格布尔字段：

- `console_echo_disabled`：已收到关闭 echo 后的 READY marker。false 只表示未确认，不能证明 echo 未改变。
- `console_echo_restored`：已收到恢复原始 TTY 后的 SET 和 prompt；true 必须同时有 echo_disabled=true。
- `query_command_sent`：最终命令发送前即置true，发送异常仍保持true，因为可能已发送部分或全部字节。远端明确的准备阶段失败为false；本地 SSH 超时、失败或无效响应均保守置true，因为没有足够远端证据证明未发送。true 不代表 SQL 成功或已完成。

`query_done=true` 必须同时有 query_command_sent=true。`queries_dispatched` 继续表示已消耗的固定查询意图预算，包括准备失败；分片是同一查询的输入准备，绝不构成 SQL 重试，也不补发查询。任何未知状态只关闭本次 socket，不猜测恢复、不盲发 exit。凭据、命令、片段、原终端输出、错误正文不进入报告。新增诊断字段不能用于推断未确认的终端状态。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_save_driver.py -q`：36项通过。所有 socket、SSH 和相关外部过程均 mock；未运行真实 shell、mysql 或 console。既有 journal fixture 只使用测试临时目录。

新增测试覆盖全部13条固定查询逐字重组、最长元数据查询、每片字符上限、所有 shell 命令字节上限、引号/元字符/Unicode 扩展、逐字节接收、全部 marker 顺序、缺失/错误 marker、仅命令回显、未知/附加 prompt、准备失败0 SQL、READY 前0密码、TTY保存/恢复失败0 SQL、每片只发一次、发送异常预算已消耗且不重试。既有成功与 SQL 错误正常 exit、超时/超限不盲 exit、诊断白名单和 redaction、13查询预算与来源冻结测试继续通过。

本文纳入当前 driver source fingerprints。待 root 审查冻结并独占进行一次有界只读验证；这里没有新的实服观察结论。
