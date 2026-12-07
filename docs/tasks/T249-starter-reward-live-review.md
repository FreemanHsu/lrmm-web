# T249 — 首次真实领取工具离线独审

2026-12-07。root 分派基线 a2f5466 加正在准备的 T248 工具与 guard 测试；工具未冻结、未执行。范围仅 `test_starter_reward_live.py` 的授权、一次请求预算、浏览器 request_id、自然交接与退出所有权、收据与 journal/public 对账、被动第二次登录、失败清理及来源绑定。已读 CURRENT、CONTRACTS、T241/T243 和依赖 T216/T212/T193 的相关 helper。

本任务只新增本记录及 `tests/unit/test_starter_reward_live_review.py`。未修改生产、root 工具或旧测试；未运行工具 main、实服、浏览器、任何网络、SQL、配置、真实 var、Git 或进程管理操作。测试只用内存 HTTP/route 替身；journal 合成 fixture 复用已 resolve 的 TemporaryDirectory，未构造实际存档 store。共享传送按钮生产修复不在本审查范围。

## 确定问题一：失败清理缺少认证

初始工具 `Run.execute` 失败分支直接构造 `/api/logout` 请求，仅传 Content-Type，未传 X-Bridge-Token。当前 `gateway/bridge.py` 的 POST 入口会先因 token 不符返回403。因此一旦登录后流程失败，清理请求不能释放本轮会话，工具只能留下 root_action_required。初始代码静态证据已发 root；没有实际在线会话遗留。

root 已改为调用既有 `reentry.cleanup_owned`，用当前 cycle 的 Budget 适配器与白名单记录回调。该 helper 内存读取 token，再核固定 epoch/retry；waiting 选角采用同 selection_id 的 cancel，其余自身会话 logout。正常退出已消费 close 预算时不补发。

独立回归 `test_failure_cleanup_authenticates_before_its_only_close` 的内存 opener 仿照 Bridge 拒绝缺认证的 POST，检查唯一关闭请求的 token header、完整退出及报告不包含 token。第一次实际运行该测试时 root 修复已经同步，结果通过；不声称运行过修复前失败测试。

## 确定问题二：摘要相同掩盖 API 收据身份不一致

初始 `journal_evidence` 只比较两个 postcondition 的 digest 与 reentry public。有效合成 journal/API/public 中只将 API `intent.npc_key` 从 `5:7` 改成 `5:8`、保持全部后态 digest，不会被拒绝。这不能证明真实生产必然生成错误收据，但说明工具的“API 与 journal 核对”对意图身份不成立。

最小回归 `test_journal_reconciliation_rejects_api_intent_not_in_saved_operation` 已实际失败：`AssertionError: Exception not raised`。建议将落盘 request/baseline 派生的 intent、original_epoch/identity、delivery/source 和 postcondition 公开投影逐值对照 API，并核实际提交 intent；destination 与 reentry 分别和当时 public 核对，避免仅对账最后一态。

root 随后保持四参数纯函数兼容，追加 `intent`、`destination_receipt`、`destination_public` 关键字，并在正常流程必传全部。修复从已验证 operation 重构 intent、身份、delivery/stored_delivery、source/观察数、manifest、持久化/锁状态及两个后态完整公开投影；分别核对应 public。独审重新阅读修复后，原最小反例已正确拒绝；未修改期望规避问题。

## 已检查边界

- 必须具备 root lease、first grant、冻结 commit/digest、预期 offline epoch 和 fresh output；digest-only 不执行。第一网络动作设计为只读 state，已有会话不启动 Chrome、不取得清理权。
- 正常流程严格8个 POST：login/select/open/reward/logout/login/select/logout。reward/open 只允许 cycle0；每轮 logout/cancel 共用一次预算，转发前消费，不因不确定结果重发。
- 独立 `test_guard_binds_browser_uuid_and_consumes_reward_before_forwarding` 使用实际 guard 与内存 route，验证浏览器 ID 原样绑定当前完整候选、转发时预算已经消费、同请求第二次被阻断且只记录一次 POST。未替换浏览器确认逻辑。
- 自然交接仅在首次 reward 已消费预算后允许 source_epoch+1；第二轮不放宽。固定姓名和 retry0 继续核验；正常关闭检查当前 epoch 的完整 login/manager/zone，之后才开始第二轮。
- 二轮 lobby 仍保护旧 slot0 全公开行 hash，只选择固定 slot1/name/type/level；奖励不依赖选择任意资产。额外动作路径和 Zone动作未开放。
- journal 固定文件读取设计上位于两轮正常关闭后；纯 `_validate` 不构造 store。原9项 guard 已覆盖落盘损坏和 reentry public 资产差异。
- source 链涵盖当前 gateway/web、旧 helper、T213菜单归档与新工具/guard 测试。T228/T229配置由冻结生产 loader 内的固定 SHA 绑定，不把已加载配置等同运行服务内存配置；实际加载进程和操作权仍由 root 独立证明。

## 验证状态

命令：`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_live_review.py -v`。

最终独立复跑3项全部通过（0.061秒）：认证清理、UUID/转发前预算、收据意图不一致拒绝。root 另行运行原9项与本3项组合并补双阶段反例，不计作本独审新增或独立执行。两项确定工具问题均已由 root 修复；有限审查没有剩余确定缺陷。不增加审计范围或继续增量测试。没有实际首次领取、持久存档、随机结果或复活点结论，最终冻结与真实操作仍仅由 root 完成。
