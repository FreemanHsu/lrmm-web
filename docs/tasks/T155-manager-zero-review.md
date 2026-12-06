# T155 · Manager 结果 0 有限复核

2026-12-07；比较 `551e7ee..7e50d57`。本轮只新增本任务单，不改生产代码、测试期望或失败报告，不提交。未联网、登录、查询 SQL、检查进程或读取配置、原始认证捕获、账户目录、`system.dat`。未读取 `var/standalone-events.ndjson`；该文件最后登录链的 `manager_auth 0 → 1` 来自主审已完成的白名单投影，以下明确区分其与本轮直接读取的证据。

## 结论

T154 首轮仍为 **FAIL**：普通登录第一次 Manager 认证结果为 0，旧有有限恢复随后得到 1 并上线，但已发生额外尝试。不能把重试后上线写成首轮通过，也不能仅凭这次失败认定 `7e50d57` 引入新回归。

静态比较未发现共享认证提取改变认证字段、编码、包络、发送/关闭的应用层顺序或结果 0 的处理。可以确认结果 0 到达现有拒绝分支；不能从单个 0 确定是键尚未安装、已消费/被替换，还是其他服务端 billing 路径。现有材料支持“存在可成立的异步窗口”，不支持“已经证明此次竞态根因”。

## T154 实际 Chrome 首轮检查

直接读取 `var/t154-normal-login-live-01/report.json` 的状态摘要；未展开宠物、背包等内容。报告内部工具名仍为 T142，运行目录为本轮 T154 归档。

| 项目 | 证据 |
| --- | --- |
| 运行版本 | 开始/结束均为 `7e50d572351245d1f579a64111d839c9b30687bf`；`source_hashes_stable=true` |
| 执行环境 | actual game server，非 synthetic；实际 Chrome executable `159.0.8154.58` |
| 初态 | `offline_before`: offline / epoch 0 / retry 0 |
| 首个就绪观察 | `first_live`: online / epoch 2 / retry 1 / ready=true / connected=true |
| 失败 | `failed_stage=login_first`；`HarnessFailure: Unexpected session/epoch` |
| 清理 | `failure_after_cleanup`: offline / epoch 3 / ready=false / connected=false；`ended_offline=true` |
| Manager 结果链 | 主审在最后登录链的白名单事件已观察 `shape=valid,result=0 → result=1`；本轮不另读整个日志 |

`tests/browser/test_owner_pet_live.py:317–318` 将期望设为初态 retry 不变、epoch 仅加 1；`:257–259` 先验证 epoch，再验证 retry。因此本次报错文本首先体现 epoch 2 不符期望 1，且 retry 1 也不符初态 0。工具正确拒绝把恢复后上线算作零重试通过；没有必要或依据放宽断言。

这份首轮报告不构成完整正常登录回归通过，也不构成宠物功能验收。

## T154 第二独立普通登录检查

主审完成第二独立运行后，本轮仅审阅 `var/t154-normal-login-live-02/report.json` 的白名单状态字段：**PASS**，实际服务器、非 synthetic，开始/结束仍为同一 `7e50d57`，源码指纹稳定，errors 数量为 0，最终 offline。

| 检查点 | phase / epoch / retry |
| --- | --- |
| 初态 | offline / 3 / 1 |
| 第一次正常登录及刷新 | online / 4 / 1 |
| 第一次主动下线 | offline / 5 / 1 |
| 第二次正常登录 | online / 6 / 1 |
| 最终主动下线 | offline / 7 / 1 |

这里 retry 1 是首轮留下的累计值；第二轮全程没有新增 retry，符合工具“相对初态不增加”的原断言，不能误写成累计 retry 为 0。主审另报告已目视宠物面板，资产摘要一致，Zone 发送仅 0x64/0x69；本轮没有自行操作浏览器或重验宠物细节。

两轮共同支持“同版普通登录可直接成功，首轮确有一次 Manager 拒绝并恢复”的有限结论。第二轮 PASS 不覆盖首轮 FAIL，不证明结果 0 根因消失，不证明首轮由此次提取引入，也不提供前一次服务端键表/billing 分支的动态证据。

## `551e7ee → 7e50d57` 共享认证检查

证据为 `git diff 551e7ee 7e50d57 -- gateway/client.py` 与旧版本原文件；当前对应 `gateway/client.py:76–114`。下列为静态构造形式，不含实际账号、身份、键或认证报文。

| 链路项 | 比较结果 |
| --- | --- |
| Login 连接 | 端口映射、cipher index 100、`Connection.open/send/recv` 实现未变 |
| 版本及账号请求 | 版本仍为 opcode 0x0a + `<f`；账号字段填充宽度仍为 21/33；未增加发送或重发 |
| 区服选择 | 仍取首个 enabled server，发 0x1b；仍严格要求 9 字节 0x1c，取后 8 字节 identity |
| Login→Manager 顺序 | 仍先 `await login.close()`，再 phase characters、连接 Manager、设置 envelope、发送认证；没有新增 sleep 或远端确认屏障 |
| Manager 请求 | cipher index 29、envelope 为 uid + slot 0；opcode 0 + 原常量 `<I` + 8 字节 identity + 32 字节填充用户名的形式未变 |
| Manager 回应 | opcode 0 严格要求长度 2；白名单数值/unknown 投影和公开回调未变 |
| 结果 0 | 两版本都在 `code not in (1,2)` 时抛 `LoginRejected`，不发送角色列表请求 |
| 结果 1/2 | 两版本都发送一次 0x02 角色列表请求；新版本多设本地 `authenticated=True` |
| 正常选角 | `_connect()` 调共享 helper 返回 manager/uid/user 后，沿原角色选择与 Zone 进入流程继续；普通登录不调用 `creation_templates()` 的 0x03 请求 |

`gateway/protocol.py`、`gateway/settings.py`、`gateway/entry.py` 在该比较范围没有 diff；未打开账号配置。

实际变化及边界：

- 原局部 `open()` 提取为 `_open()`，新增打开前后 `_closed` 检查；它不修改报文。在取消/关闭竞争时会拒绝继续，而不是生成 Manager 结果 0。
- 新增“角色列表必须晚于认证成功”的本地检查。结果 0 会先在 opcode 0 分支抛出；这次并非该新增角色列表检查触发。
- `GameClient.close()` 改为先关闭全部 writer，再并行等待，增加 2 秒超时及不完整关闭标记。Login→Manager 的中间关闭仍调用未改变的 `Connection.close()`，不是这个最终清理方法。最终清理可能影响失败后或前次连接关闭的本地时序，不能据静态比较承诺所有运行调度均相同，也不能以本地 close 完成证明远端状态已清理。
- 共享 helper 引入函数调用及返回，代码提取无法保证逐纳秒时序不变；本轮结论仅是字段、应用层顺序和拒绝规则未改变，不是对任意竞态的排除证明。

`gateway/standalone.py` 在两版本之间无 diff。`:87–121` 的已有循环每次新建 `GameClient`，认证失败累计 retry、finally 关闭自有连接，最多连续失败 6 次，退避上限 8 秒；下一次重新走 Login 取身份，而不是重放失败的 Manager 键。因此 T154 的一次恢复符合既有机制，并非共享 helper 新增重试。

## 结果 0 的静态分支与运行证据边界

来源为 `docs/research/login-manager-rejection.md`、`tools/research_login_manager_rejection.py` 中已归档机器码窗口；没有把带符号 ELF 反汇编称为 C/C++ 源码。

1. `HC_Login@080833f0` 读取版本、两个 dword 与用户名。`CheckLoginKey@08089150` 未匹配时返回 false，`080835c4` 向 `SendGCLogin` 传 0 并安排断开。匹配成功会将键表条目的 ID 清零，属于一次性消费；不得重放同一身份/键去试探。
2. 结果 0 不唯一对应这条键检查分支。既有研究还定位 billing 结果映射/调用可产生 0；白名单公开结果没有服务端调用点标记，无法由 0 反推出唯一分支。版本不符的已确认路径发送 3，不能把 0 直接解释成版本或密码错误。
3. `SendGCLogin@08083b10` 构造 opcode 0 + result，正常形状为 2 字节。T154 主审的 valid/0 使定位强于历史仅有 characters 阶段的记录，但仍不足以区分服务端多个 0 来源。
4. LoginServer `SelectGMSServer` 先排队内部 0x34 键通知，再排队客户端 0x1c；Manager 通过自己的接收队列消费 0x34 并写键表，客户端认证走另一接收队列。因此收到 0x1c 不证明 Manager 已安装键。存在异步窗口不等于 T154 已落入该窗口。
5. 原客户端也在收到 0x1c 后关闭 Login socket、连接 Manager、发送认证，没有已确认的应用层 sleep/barrier。LoginServer 的选区完成标记会跳过相应 disconnect logout 路径；“关闭 Login 必然使身份失效”与这份静态版本不符。
6. 结果 1/2 的服务端成功确认与会话记录建立/替换路径已由 T076 连接；T154 后一次 1 只证明后一次认证成功，不能证明前一次一定是键未到，也不能把前一次 0 归因为旧会话被替换（对应的明确成功结果为 2）。

`docs/tasks/T081-login-current-context.md` 与 `docs/evidence/t081-login-context.json` 补充了 T076 当时尚缺的运行映像关联：2026-12-06 17:02:35 UTC，运行中的 LoginServer/GameManagerServer exe SHA 均匹配 T076 白名单 ELF，`matches_research=true`，控制台退出。该证据缩小了“离线 ELF 是否对应当时运行程序”的不确定性；它不是 T154 时刻的新指纹，也未读取进程内存、键表、billing 状态或队列先后，不能替代本次服务端动态因果证据。

## 本轮离线验证

执行 `PYTHONDONTWRITEBYTECODE=1 python3 tools/research_login_manager_rejection.py`：PASS，archive-only，260 个合成投影用例通过，`source_anchors_checked=0`，`runtime_auth_data_read=false`。它确认归档结果分发表及脱敏投影，不等于重新校验全部原二进制或证明 T154 线上根因。

本轮未运行 `--full-source`，未打开离线 raw 镜像、原客户端或额外资源；现有归档、版本 diff 与历史指纹足以完成这次有限判断。没有新增测试或执行任何真实登录。

## 后续最小诊断建议

1. 保留首轮 FAIL 与第二独立轮 PASS，各自保留原目录/报告和零额外 retry、单次 epoch 断言。第二轮已经完成，无需为本复核追加登录；它不能抹去首轮间歇失败。
2. 若需要缩小时间窗口，可另审一个小范围诊断补丁：在已有白名单 `login_status` 事件加入从“接收 0x1c”到“发送 Manager 认证”及“收到 Manager 认证结果”的单调耗时，并绑定 attempt/epoch；只加固定阶段与时长，保持严格长度检查。不要输出包、uid、账号、键、ticket、认证哈希或异常 repr。本轮不实施此改动。
3. 客户端耗时最多提供时序相关性。要严格区分键检查失败与 billing 结果 0，仍需另行授权、独立评审的服务端固定原因枚举/计数证据，例如 `key_check_miss` 与 `billing_zero`，且不含任何身份或键值；本轮没有这类数据。不能因为客户端新增了耗时便宣布根因闭环。
4. 不接受结果 0，不放宽到 4，不固定加 sleep 当修复，不增加重试次数，不重放一次性键，不通过改测试或默认容忍恢复把失败改成 PASS。当前证据不足以支持任何生产认证语义变更。
