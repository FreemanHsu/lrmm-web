# T260 — 只读 SQL 失败诊断与观察来源分离

本任务仅离线修改 driver、既有 unit tests 和本文，未访问实服、SQL、console、网络、凭据或运行 journal，未提交。root 提供的背景是 T251 观察成功后 T250 在第4条 `schema_u_hench_1` 查询失败，原报告只保留 `inspection_failed`、未确认 console 退出及9次 offline 采样；具体 SQL/transport 原因不能从旧报告倒推。root T259 已确认遗留 shell 单次 exit 后回到 login。旧报告保持原样，本修复不补写历史诊断，也不要求重启网关或重新领取。

## 失败诊断边界

REMOTE 在受控失败和未知 Python 异常时输出唯一结构化失败 envelope：`read_only`、`console_logged_out`、`diagnostic`。本地 adapter 再次精确校验键集合、类型、范围和枚举，随后只将诊断白名单归档为 `console_diagnostic`。

| 字段 | 允许值与语义 |
| --- | --- |
| `stage` | connect、initial_prompt、password_prompt、login、query、logout、query_result；本地 transport 失败使用 transport |
| `code` | console_closed、console_limit、console_timeout、existing_console_refused、query_failed、transport_error、internal、ssh_timeout、ssh_failed、invalid_reply |
| `console_logged_in` | 是否曾确认本次认证后的 shell；false 不证明没有残留 shell |
| `console_logged_out` | 是否在本次 exit 后确认 login prompt；只有 true 可免除本次 console 清理要求 |
| `received_bytes` | 累计实际接收字节数；超限最多记录原2MiB上限加最后一次16384B recv；无法收到远端诊断时为 null |
| `last_prompt` | none、login、password、shell、other，只有分类，没有原提示符内容 |
| `query_done` | 是否在 query 阶段接收符合格式的 query-done 数字 marker |
| `query_exit_code` | marker 中0–255整数，否则 null |
| `sql_error_code` | 独立 ERROR 行中的4–5位数字错误码，否则 null；不保留 SQLSTATE、正文、路径或命令 |

远端未知 Python 异常固定 `internal`，不会使用异常 str/repr；SSH stderr/stdout 无效内容、凭据、SQL/command echo、raw console 正文均不进入报告。未退出的超时、超限和模糊提示只关闭本次 transport，不盲发 exit，不重试。SQL 非零退出若已回到 login，仍是失败，但 `console_logged_out=true`、`root_action_required=false`，避免误报需再次清理。诊断在失败后的 offline/source/report 复核之前保存，即使复核另行失败也不会覆盖原 console 原因。

查询 SQL、顺序、13条上限、180秒总 deadline、50秒 SSH timeout、15秒 query 等待、2MiB累计接收限制、逐次前后门禁、凭据清理及输出不覆盖规则均保持。

## 三个来源分别核验

原 T248 仍唯一接受 `3041bb8fa927e84d8a9a4b8fd8fdd681b5a4ab6a` 的已审核 logout 校验失败。T251 使用观察报告自身 `commit_start == commit_end` 的完整40位提交，按该 Git 对象核验报告每个 tracked 源文件；所有当前 observer 源与报告完整 fingerprint map 必须逐项完全相等。生成 web 资源仍须与当前指纹一致。

CLI `--source-commit` 独立冻结当前 driver 全部来源（包含本文），并对当前所有 tracked 来源逐项 Git 比较。因此只修改 driver、driver tests 或本文时，原 `ade53071c847508c14a75339bac6ad1a17cf616b` T251 成功观察可以继续使用，前提是其源字节、报告SHA、资产、时效和所有原有恢复条件仍满足。不会为了 driver commit 变化要求再登录；也不会接受 observer 变化、过期观察或不匹配的 driver freeze。输出增加 `observation_commit`，与 `source_commit_attested`、`original_reward_commit` 和 `loaded_gateway_commit` 分列。

生产加载来源仍必须是原3041提交且逐文件字节一致；资产、请求序列、奖励链、journal 提取证据、精确 offline/close、未触碰背包、30分钟观察 freshness 及 partial-field 限制全部保持。该修改不触生产网关。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_save_driver.py -q`：30项通过。新增重点包括：旧 observation commit/新 driver commit 分离成功及两侧 source drift 拒绝；完整 main 到第4查询的失败报告（SQL正常退出与查询超时两种），均恰好4次dispatch、9次offline采样且无重试；失败后 guard 再失败仍保留诊断；严格诊断白名单与原始文本泄露拒绝；未知远端异常固定internal。既有正常13查询、恢复链篡改、精确数值、console所有权、超限/超时与不覆盖测试继续通过。所有外部过程与连接均 mock，journal fixture 仅测试临时目录。

待 root 审核、冻结新 driver 来源和决定是否进行另一次有界只读核对；本文不是新的 SQL 观察结果或完整保存证明。
