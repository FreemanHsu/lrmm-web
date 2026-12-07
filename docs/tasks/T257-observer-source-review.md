# T257 — T251 观察器来源与竞态独立复核

2026-12-07；基线 HEAD 3041bb8 加 root 当前未提交修复。状态：独立离线复核已交付，待 root 集成验收。只新增本文及 `tests/unit/test_starter_reward_observe_review.py`，没有编辑公共文件、提交、联网、SQL、进程操作或读取真实 journal。

已读 CURRENT、CONTRACTS、T251 任务记录、观察器及其单测，并只读所依赖的来源/关闭/包审计 helper。实际 `var/t248-starter-reward-live-01/report.json` 仅提取非秘密既有字段：T248 failed/logout、工具提交 3041bb8、唯一奖励 POST 和一次 logout。该原报告失败不表示奖励未发，永久禁止重跑领取。实际 connection 2 → destination 3 → offline 4、close 2/two zones 由 root 当前事实提供，本审查没有重新查询在线状态。

## 确定缺陷与修复回归

1. **截图后新增禁发包可被报告为 observed。** 修复前最后一次 `audit_packets` 位于截图之前，logout guard 和关闭后只核 owner/close。独立 mock 在 stage=logout 的 state 注入 `zone:send:166=1`，实际 driver 返回 code 0/status observed，三 POST 仍是 login/select/logout。它是工具审计遗漏，不是已证实生产发送了额外 A6，更不表示路由白名单可发送领奖请求。root 已在 logout guard 以及正常关闭后的 retained counters 增加审计；关闭证明成功即释放 owned，再检查尾部包，避免审计失败触发重复 close。

2. **保存 journal metadata 但未绑定读取时刻的 offline epoch。** 修复前纯 `journal_evidence` 对 historical reentry 12、current public 14、final high_water 13 仍返回 historical_public_comparison；结构验证只要求历史 snapshot 不超过 high_water，不会证明刚结束的 offline 15。normal 原来也没有补此关联。root 已要求初始 high_water=before.epoch，最终 high_water=ended.epoch 且 final revision>initial revision。历史证据仍保持历史，不把它重新命名为本次屏障。

独立文件覆盖五个 driver 级反例：截图后、logout 前才可见禁发包；关闭后才可见禁发包；初始 future high_water；历史 reentry 对应 stale final high_water；epoch 匹配但 revision 未推进。全部网络、浏览器、journal 数据由既有内存替身提供。只允许实际 driver 的合法三 POST，失败不得获得 journal_evidence；初始证据错代必须在浏览器/login 前退出，正常关闭后的异常不得重复关闭。

root 同步修正原 harness 的正常关闭 fixture：旧 mock 调用 `entry_vectors.offline()` 清空 packet_counts，生产实际保留本轮计数；新增结束审计暴露了该 fixture 不实。修复保留当前 counters，而非移除审计或放宽期望。独立测试在该 fixture 上注入禁发包，验证检查确实拒绝。

## 已审查的安全边界

- 被动白名单只允许 login/select/logout（失败选角 cancel 共用 close 预算），明确拒绝奖励/NPC/移动等游戏路由，预算在派发前消耗。未发现再次领取的确定路径。
- 首次 GET、严格 prior close、永久 tombstone、唯一 may_have_sent 与原完整意图联合约束；未发状态不能使浏览器启动。T255 的跨 Zone close helper 在本任务范围只读。
- 新 `loaded_gateway_commit`/逐源 SHA 与当前工具 commit/source 分开保存；Git 字节相等并不证明进程加载来源，仍需要 root 的独立实际进程证明。这是明确证据边界，不是本次已证明的来源伪造。
- 既有历史 reentry 不覆盖、new reentry 对应当前 epoch、完整 receipt 对比和本人 public 白名单均保留；observed 可以含 mismatch，不能解读为 SQL 持久化或奖励 ACK。
- HTTP 检查后到真正派发之间仍不能构成跨进程原子租约；目前依赖 root 独占操作约束。未证明该窗口发生了 owner 变化，也不将理论窗口宣称生产缺陷。

## 离线验证

`python3 -B -m unittest discover -s tests/unit -p 'test_starter_reward_observe_review.py' -v`

五项独立回归通过（另由 root 集成运行原 harness）。新增测试文件应由 root 加入 T251 hashes，冻结后才可作为后续实际观察工具的来源链。没有执行实际观察、领奖、SQL、读取真实 journal 或修改原失败证据。本报告不是实服验收。
