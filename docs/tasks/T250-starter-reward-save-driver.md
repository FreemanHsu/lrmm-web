# T250 — 固定奖励存档只读 driver（尚未连接）

共同冻结基线 `4828d76`。本任务只新增 driver、对应 unit tests 和本文。没有真实 T248 成功报告、奖励 SQL 样本或保存结论；测试报告与宠物/SQL 行均为合成临时数据，不能归档成实服证据。

`tools/check_starter_reward_save.py` 将 T247 的五张固定表及固定 uid1/slot1/serial7716319698333339649 查询组装成 13 次 SELECT：表类型、5 次 metadata、读前 count、5 次数据、读后 count。所有 SQL 来自内部模型常量，不接受 SQL、表名、owner、SSH 主机或 HTTP 目标参数。schema/count 未过便停止；数据完整行数、数字宽度、容量、身份与精确比较仍由 T247 校验。不自动重试。

import/help/`--print-source-digest` 不读取凭据、真实 journal 或发起连接。实际执行需同时显式给出 `--exclusive-root-lease --loaded-source-attested --read-only`、`--source-digest`、完整40位 `--source-commit`、`--expected-offline-epoch`、`--expected-close-epoch`、`--reward-report`、`--reward-report-sha256`、`--setup-doc`、新 `--output`。这里不提供可直接运行的真实参数。root 必须先审核冻结来源和报告 SHA，核实当前进程/加载来源及独占操作权；工具不发现进程、不调用 Git、不重新登录游戏。

报告只允许仓库 `var` 或 `docs/evidence` 下非 symlink JSON，4MiB 上限，精确 SHA、拒重复键。要求实际 T248 passed/first_grant、两次正常关闭、retry0、最后 close/epoch 对应 root 指定 offline 身份、源与加载资源未变、40位 commit 一致、完成时间距检查不超过30分钟。公开 destination/reentry、提交意图、两个 API receipt 与 `journal_evidence` 通过 T248 纯验证再次逐字段交叉核对。只从最后 reentry 的完整规范快照取 T247 六输入键。

T248 报告仅导出一个 operation 及原 journal SHA。driver 为复用纯校验构造**仅内存验证 envelope**，不宣称这是原 journal envelope，也不对它产生原文件 SHA；原 journal SHA 的来源是 root 已钉住的 T248 报告。driver 从不打开实时 journal、不构造 store、不写 journal。JSON 和源码 SHA 不是操作权或进程身份认证。

每次 SELECT 前后重新核同一 offline/完整 login+manager+zone close/retry0、固定来源摘要和报告原 bytes SHA；失败尝试后也做一次只读状态复核。全部流程沿旧 helper 的180秒总 deadline；每次 SSH 最多50秒，远端查询等待15秒，最多13次，单 console 累计接收2MiB。结果再核表/metadata/数字行容量与精确 count，NULL 或解析丢行不能当空资产。成功比较输出保留 T247 全部实际数值、宠物120B原文/hash、时效原值、64位十进制字符串及 unknown。

旧 helper 的 console 复用/退出行为和无界接收不适合此任务，root 已确认使用 driver 内独立固定 transport。只接受 login 初态；发现已有 root shell 立即拒绝，不执行查询、不 exit、不接管。凭据仅沿现有 `load_credentials` 内存提取，经 SSH stdin 传输，argv/stdout/报告没有凭据或原 console 输出。成功登录后查询完成且再次看见 shell prompt，才正常 exit 并确认 login prompt。超限/超时/模糊提示只关自有 transport，不盲发 exit；报告失败且要求 root 查明可能残留登录，绝不自动恢复/重试。没有修改旧 helper。

报告只有 `selected_fields_observed`、`selected_fields_match` 和模型 `compared_fields_match/mismatch/incomplete`，`persistence` 恒为 `partial_field_observation`。SELECT 非原子快照、非保存队列屏障；时效单位、宠物未映射字段、永久身份及崩溃耐久等 unknown 必须一起保留。不能报 persistence verified、25调用整体ACK或完整存档验证完成。单纯 mismatch 保留实际观察并非成功退出码；验证/查询失败不发布部分匹配结论。

离线验证命令：`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_save_driver.py -v`。18项覆盖合成真实形状报告双stage交叉核对、陈旧/失败/合成/源漂移/关闭缺失拒绝、13条固定查询及前后门禁、schema/count/NULL/容量失败、精确64位与 unknown、凭据隔离、已有console零query零exit、正常退出、SQL错误后正常退出、超限/超时只关transport、脱敏失败报告及禁止覆盖、inert import/help/digest。所有网络/进程/凭据依赖均 mock，journal 仅在 resolve 后的临时目录生成合成测试输入。尚未执行 CLI 实际模式或 HTTP/SSH/SQL/浏览器。

Root T253补充：driver已在证明正常首次领取8POST且无物品操作后显式启用untouched_starter_reward；T252已确认8326/type1未改变背包的public/SQL均应10800秒量纲，分别比较，不解释成自然流逝。模型其余物品/宠物时效仍unknown；源码摘要增加T252工具。对应成功合成夹具改为有原字节依据的10800，root63组合tests通过。
