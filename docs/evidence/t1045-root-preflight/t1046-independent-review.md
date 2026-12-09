# T1046 独立有限审查

审查提交 `b44f86bc6ed6fec69862c782eba4a45198c5aed9`，树 `/Users/jun/.codex/worktrees/t1046/lrmm-web`。依据 T1046 交付合同与 T1041 隐藏值/唯一请求边界，核读四个新增文件及实际复用的 T610 executor、受控 console runner、严格帧/metadata/身份/offline/registry 实现。未扩审 root flow 或执行壳；未读取实际 runtime、凭据或真实 preflight 输入，未执行 HTTP/SSH/SQL。工作树检查为空。

结论：本次范围未发现阻断或其它实质缺口，可作为受 root 核验约束的五 SELECT 观察工具集成。下面列明核验及保留的证据边界；这不是实际观察或保存通过报告。

## 固定 SQL 与逐派发边界

`tools/tree_handoff_save_model.py:15` 的 QUERY_PLAN 固定为 identity_before、12 列既有 quest_schema、task1/2 log、switch9/10/61/1001、identity_after。SELECT 内容全为源码常量，无 CLI SQL、表名、owner 或角色插值。任务和 hidden 查询用固定 `id_idx=1 AND hero_order=2`；首尾身份查询实际返回 owner/slot/serial/type/name_matches，并严格要求 `[1,2,7716523971272904706,0,1]`。LIMIT 多取一行用于重复拒绝，不能用历史身份值代替首尾查询。

FunctionType 复用 T610 inspect_save/verify_source_commit 的原 code object，仅将 globals 绑定到本工具；没有篡改 T610/T626 模块。执行器传入本次五条 QUERY_PLAN，REMOTE 同样嵌入该 plan。每一条实际 SQL 前先等待 ready，再重核源码提交/所有 pin 输入/fresh lease/registry，落盘 dispatch 保留后才 CONTINUE；接受 rows 帧的第二次 CONTINUE 不会执行第二条 SQL。完整合法当前帧才能推进下一查询。

strict cell 只把字面 `NULL` 解析为 None，合法十进制解析为 int，其它文本拒绝；NULL 不会归零。schema 核固定 12 个 tag、类型、唯一 ordinal、nullable 与值的 schema/wire 范围。task1/2 各唯一且 state2；其余 start/end/count 原值保留，不套旧 T626 数值。switch 缺行、count0、SQL NULL 分别保留。

## before / after 来源与增量含义

before 报告必须 inspection_complete、正常 console 退出、无 provisional、源码稳定、恰好五条固定查询且零 retry。after 重新读取 SHA 绑定的 before 报告，逐一重放全部帧、两次身份、schema 和 selected image，并要求 comparison 与帧重建结果完全一致；不能只信 before 内的汇总差值。

after 同时校验实际六字段 body、唯一 HTTP/A6 预算、固定身份/map、规范 UUID 和当前 NPC 范围。TreeHandoffIntent 从原 initial/write/observed 水位重建原 A7 receipt；不能拿 prior_session 历史冒充原结果。无 raw A7 只允许 observed=None 的 unconfirmed；其它合法 A7 可为 unexpected_reply，均不能虚造精确成功。

before 完成 UTC < 实际 write UTC ≤ result UTC ≤ 本次 offline 检查 UTC；epoch 必须 before < action < after。execution_report_sha256/time_source_sha256 与 root proof 相互绑定，但工具**不读取这两份原证据的内容，也不独立证明 UTC 映射/连接/区间独占**。这是交付合同明确留给 root 的来源核验责任；root 必须实际核原件并保留它们，不能把旗标或合成测试当来源证明。

16 位 switch10 计算正确区分缺行→1、0→1、已有值+1、65535→0；SQL NULL 无可算增量，缺行不假装数值0。两边存在整数时才提供 modular_delta。逐字段 differences 保留所有选中公开日志/hidden 字段变化，未静默归一化 time。相容性仅是两次数据库观察和 addw 模运算相容，不能证明 DB before 等于 VM before、Lua 写函数返回真、无旧延迟写或本动作唯一归因。hidden_count、hidden_delta_verified、hidden_write_verified、persistence_verified 始终保持未知/false，未扩写正常 UI 或 journal 收据。

## stopgate、lease、registry 与未知退出

CLI 要求显式 read-only/exclusive-root-lease/gateway-stopped 与新 `var/t1046/*.json` 输出；只读 preflight 分支不加载凭据、不访问 registry、不创建输出、不执行 console。源码 inventory 和各输入 SHA 在首次及每次派发前、finally 中再次核验。lease 精确绑定 offline epoch/retry、各 SHA、角色、模式及 source commits，显式 UTC 有效期不超过 900 秒；proof 检查时间同 lease。原 registry 要求 ready 且 high_water 匹配，后续采样比较含 SHA 的完整 registry 结果。

gateway_stopped 和独占仍是 root 的事实声明，不是本工具检查 PID 或取得进程锁；直接调用 inspect_save 也必须先完成文档列出的 CLI 等价前件。这两个边界在文档中写明，不能把工具 PASS 当作停机事实证明。

远端每 SELECT 只发送一次，停止只在受控握手处生效。host/帧/校验失败后发 STOP，不授权下一查询；无法确认正常 logout 时 root_action_required=True、console_logged_out=False，观察仍 provisional。最终本地复核失败也不能 inspection_complete；没有自动重试、新 console 或自动换输出路径重跑。原完整五帧、正常 console 退出和最终核验全部通过才完成观察。

## 离线验证

运行：`PYTHONDONTWRITEBYTECODE=1 python3 -B -W error -m unittest discover -s tests/unit -p test_tree_handoff_save.py -v`。

结果：11 项通过，0.179 秒，无 skip。日志 `/private/tmp/t1046-independent-tests.log`。这些测试使用合成输入、mock console/credential/registry，并验证每步失败停止、未知退出、最终输入/源码漂移、原 A7 与收据绑定、固定五查询、严格 NULL、增量 wrap、模块 globals 不变以及合成 offline 模式零敏感副作用；未运行 actual 或真实 preflight。

本次没有代码修改或修复建议。准入仅限该静态工具及已测边界；独立 SELECT 仍不提供事务原子性、保存屏障、崩溃耐久、完整资产保存或隐藏写入成功声明。
