# T251 — 首次奖励异常后的仅观察重登工具

2026-12-07。公共冻结基线 `4828d76`；本任务仅新增 `tests/browser/test_starter_reward_observe_live.py`、`tests/unit/test_starter_reward_observe_harness.py` 和本文。状态：工具与离线 mock 准备，待 root 审阅冻结，**没有实际运行**。

已读 README、CURRENT、CONTRACTS、T241/T243/T248/T249 与 T212/T193 helper。未改公共生产、既有工具或测试；未执行真实 main、网络、Chrome、SQL、进程/服务操作、配置、真实 var 读取或 Git。下面的奖励物品、宠物、报告、收据和截图全部来自内存合成 fixture 或 resolve 后的临时目录，不是实际奖励样本。

## 固定权限与前置证明

仅固定已有 slot1/name1707120701/type0/level1。root 明确给出独占操作权、被动观察许可、当前冻结完整 commit/源摘要、预期 offline epoch、原 reward request_id、T248 失败报告及其 SHA256、新输出目录。历史 `may_have_sent` 永久阻止再次首次领取；工具不能调用 T248 main、领取/NPC 路由、移动、战斗、拾取、背包、商店、施法、召唤、复活或 SQL，也不能修改、删除、重建 journal。

当前代码沿用 T248/T212 的完整 source/resource 指纹链，额外纳入本工具与测试；正常 POST 前及退出后重验。实际加载进程来源仍须 root 独立核实，磁盘摘要不冒充进程证明。工具不会发现或重启进程。

T248 在唯一奖励 POST 后、尚未保存 destination_receipt 前也可能失败，因此不能要求失败报告先有成功收据。按 root 更新的只读约定：

1. SHA 固定报告须为真实、非 synthetic 的 T248 failed、专用角色首次领取，并含固定完整 reward_intent 与恰好一次 submit/cycle0 奖励 POST。报告中若已有 receipt，必须为 may_have_sent、同意图/身份、无 storage_fault；prepared/not_sent 不能作为证明。
2. 第一个网络请求只 GET state，要求 root 预期 standalone/offline/retry0/connectedfalse/readyfalse，且上一 epoch 的 login/manager/zone 三连接完整正常关闭。已有会话、无完整 close 或新启动 null-close 分支均不读 journal、不启动 Chrome、不取得清理权。
3. **此前实际会话已经正常关闭**才只读固定 `var/starter-reward-journal.json`，使用纯 `_validate` 全量重推，要求永久 tombstone、唯一 may_have_sent 操作和完整原意图一致。无该有效记录、prepared、not_sent、损坏、身份不符均在 login 前拒绝。报告 intent/HTTP 本身从不当作已发证明。
4. 不构造 StarterRewardJournal/AtomicJSONStore，不建锁、不写 journal。首读 SHA 记为 prior_journal_sha256；初始 operation 仅留内存，用于结束时不变性核对。

## 唯一正常流程与失败清理

正常页面 manualLogin → 实际02、旧 slot0 完整公开行 SHA 保护 → 手动勾选固定 slot1、唯一06 → 被动等待完整当前本人入图与原请求收据 → 仅截图 `#starter-reward-panel` → 正常 logout。只有 login/select/logout 三个 POST，login/select 各一次、logout/cancel 共用一次预算，派发前消耗。没有 NPC open/reward、额外 action 或自动重发。

GET 只允许固定同源静态资源与 state/config/events；禁止外域、换端口、query/fragment、其它方法、WebSocket、其它 API。必须观察实际浏览器 SSE GET/200。收据已有 post 不会跳过 ready/online 与三完整标志；截图前严格等待 UI 当前 epoch/map、world 绑定和完整同请求收据相等，历史 reentry 的旧 epoch 不能冒充当前 UI epoch。Manager00/02/06/07 与被动 Zone64/69 使用 T212 包审计，A6 及所有游戏动作发包拒绝；没有自然奖励交接 epoch 放宽。当前选角再次核完整旧02摘要，不依赖只核姓名/槽号。

失败只使用既有 `cleanup_owned`：内存取得 Bridge token，派发前重核 owner epoch/retry，waiting 选角用同 selection_id guarded cancel，其余自身会话正常 logout。owner 丢失或 token 读取后 owner 改变则停止并标 root_action_required；已消费 close 预算不重发。失败清理后不读取第二次 journal，不产出已完成观察的对账结果。令牌、原始 config/state、其他玩家和异常原文不写报告。

## 后态与报告契约

正常三连接关闭后，再只读同一个固定 journal，记录 journal_sha256；纯验证完整原 operation、原请求/baseline/manifest/delivery/source/persistence 不变，destination 原样保留；精确核当前公开 receipt 的 intent、身份、revision、source、delivery、全部 postcondition 及 action gate。正常退出会推进 journal 高水位/revision，因此在线 receipt 的 journal_revision 允许处于 operation_revision 与最终 revision 之间。

两分支都允许 destination 缺失或 mismatch，不能为观察先要求成功 destination：

- 初始 journal 无 reentry：要求此次实际完整 reentry 已由生产记录，epoch 等于本次。其规范快照与当前本人公开字段逐值一致，结果可以 match 或 mismatch。工具不制造 barriers。
- 初始已有 reentry：原 snapshot、epoch、entry_generation、barriers、owner 和结果永久保持。工具只把本次 `current_public` 与历史规范 world 字段逐值比较；不会把旧完整证据重命名为本次新的 journal stage。差异保留给 root，不覆盖历史，也不因为差异补领奖励。规范 player 字段按已存 snapshot 的字段集合比较；其余 inventory/pets/skills/skill_points/quests/完整标志全部比较。

输出关键字段：

| 字段 | 含义 |
|---|---|
| status=`observed` | 工具按权限完成观察与正常关闭，不等于奖励成功；新/旧可见 mismatch 均可完成观察 |
| request_id、prior_report_sha256 | root 固定原请求和失败报告 |
| prior_journal_sha256、journal_sha256 | 两次仅在完整关闭状态下读取的字节 SHA |
| journal_evidence | 完整已验证 operation，含原 baseline、manifest、源观察、destination/reentry 完整 snapshots，供 T247/T250 后置核对 |
| observed_receipt、reentry_receipt | 本次 API 实际返回的同请求收据；可能引用历史 reentry |
| current_public | 本次 epoch 的本人公开 world 字段，排除 entities/其它玩家和认证信息 |
| current_public_comparison.kind | new_reentry 或 historical_public_comparison |
| current_public_comparison.stored_snapshot_epoch / current_epoch | 明确历史与当前 epoch，不改写其一 |
| current_public_matches_stored_snapshot | 同时存于顶层与 comparison；严格按规范字段相等，差异键保留于 differences |
| current_public_comparison.current_barriers_inferred=false | 当前 public 等价没有推导或伪造屏障 |
| stored_reentry_state | 原完整比较的实际 match/mismatch，不能当作数据库保存结果 |

delivery 仍 may_have_sent，persistence 仍 unverified，revive 仍 unknown。SQL 如要采用历史完整证据，须明确历史证据与当前 public 等价的边界；T251 本身不证明数据库、复活点、随机分布或物品时效。

## 后续显式执行接口（本任务未运行）

```sh
python3 -B tests/browser/test_starter_reward_observe_live.py --print-source-digest
python3 -B tests/browser/test_starter_reward_observe_live.py \
  --exclusive-root-lease --allow-passive-observation \
  --source-commit <root冻结的完整40位commit> \
  --loaded-source-digest <源摘要且root已核加载> \
  --expected-offline-epoch <root实际核实值> \
  --request-id <原T248唯一request_id> \
  --prior-report <原失败report.json路径> \
  --prior-report-sha256 <root固定的64位SHA256> \
  --output var/t251-starter-reward-observe-01
```

输出必须全新仓库 var 子目录，拒绝已有目录、越界和符号链接。digest-only 不运行 Git、HTTP 或构造 driver；import/help 不运行任何 live 操作。正常执行前仍需 root 审阅冻结与操作权核实，本任务不提供实际操作授权。

## 已执行的离线验证

`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_observe_harness.py -v`

20 项离线测试通过：缺 opt-in/import/digest 惰性、报告 SHA/固定 intent/唯一 attempted POST、无 destination/无 prior receipt 但真实结构 marked journal、prepared/not_sent/错 tombstone/意图拒绝、destination 缺失/mismatch/match、历史 reentry 相等/不同且不可覆盖、完整收据字段 tamper、重启 source 投影、排除他人与认证、三 POST 和发送前预算、已有 post 仍等待当前 ready/完整屏障、当前 UI epoch/map 与历史 receipt epoch 分离、包白名单、现有会话/不完整 close 零 journal/Chrome/POST、未发记录零 login、截图失败认证 logout、lobby 失败 guarded cancel、旧slot0完整02变化拒绝选角、owner/token 后竞态不关替代会话、缺当前收据只清理。测试运行实际 driver 方法但所有 HTTP/Chrome 都是内存替身，journal读取都是 mock 字节，临时截图不是图像验收。

待 root 独立审阅；未实际执行首次奖励或观察重登。
