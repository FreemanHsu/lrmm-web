# T280 — 复活只读服务 harness 有限独立审查

2026-12-07。审查冻结标识为 root 提供的 `76043f3c5ade4f2ee1ada166c4ee9d3e54e0f3aa`；本轮未执行 Git，未独立认证提交身份。读取主库 T279、T276、CURRENT/CONTRACTS 的复活与关闭约定、实际 T266 harness 与其 unit tests，以及所需入口、身份、包预算、journal pure validator、关闭和前端事件 helper。唯一交付为本文件；未改代码或公共状态文档。

## 结论

**有限通过，未发现本次 fresh-start 或有效 update 通知引入的阻断缺陷。** 结论仅覆盖源码与合成离线回归，不是更新后实服验收。root 的实际操作仍使用本轮真实 epoch、已加载来源与正常 UI 观察，不能从本记录或旧 offline10/close9 推断新进程状态。

## fresh-start 与奖励记录

- `fresh_start_preflight` 要求 standalone/offline、connected/ready 为 false、正整数精确 epoch、整数 retry0；固定 T186 创建历史逐字段含类型相等。transport 必须精确为空启动形状，含 last_close=null、zone_connections=0、handoffs=[]，并核对空 world/map/characters/selection/creation operation/previous/packet counts/latest/pending/transitions/dialog 等字段。不是仅凭 offline 或 epoch 接受重启。
- CLI 要求显式 `--fresh-start`、zone_connections=0 且完全不提供 close epoch；普通分支仍调用 `validate_closed`。fresh 分支返回 `prior_close=null` 和 `prior_close_observed=false`，没有伪造旧会话关闭；代码不固定启动 epoch 为10。
- journal 仍通过生产 `_validate` 纯校验，核 schema、类型、历史后置条件的重新计算、唯一 may_have_sent operation 和永久 tombstone；harness 进一步核 watermark 等于当次公开 epoch、固定 request/角色、destination_entry 与 reentry 均为历史 visible_targets_match。没有实例化可写 store。
- fresh 入口先读实际 journal；保存 initial_operation 后，登录请求的 route guard 再做完整 fresh preflight 并核 canonical operation digest 相等，改变则在转发及消耗登录预算前拒绝。正常退出及失败后已确认关闭路径继续核当前 watermark 和原完整 operation；允许 envelope revision/epoch 正常推进，不允许改写 operation。在线 receipt 只排除 envelope journal_revision 后比较；未选角的公开 operations 必须为空。

## 角色、状态与只读预算

- 使用既有正常 login/select 路径；当前选择必须固定 slot1/name1707120701，旧 slot0 完整公开记录仍以固定摘要保护。当前 epoch/retry0、map057、角色 type0、完整自身资产屏障、gold0/12物品/6只 storage1 variant1 宠物仍受检查；移动只豁免资产比较中的 player.cell/direction。
- 历史坐标仅是有限导航 hint；服务必须绑定当次唯一 resource28、规范 kind5/id/key/cell 与当前 capability。open/close 前重验身份、范围、idle 与共锁。单次运行最多12条仅主人移动；open、close 各一个意图，预算在实际转发前消耗，未知结果不重发。
- HTTP allowlist 没有奖励、召唤、消费或9F入口。包审计只从原 passive 审计中额外放行受预算约束的0x72与0x9B；0x9F及其它 Zone send 仍被拒绝，0x9C最多一条。成功服务要求恰好一次实际9B/9C、当前 request/NPC/resource/mode0 与整数 tax 原值；不产生费用或复活结论。

## 结束关闭

fresh-start 仅改变进入前核验；本轮进入 lobby、online 和 logout 前仍捕获 `connection_epoch/last_public_epoch/zone_connections`。正常结束要求 offline=last_public+1、world=null、retry0、last_close 精确本轮 connection_epoch、complete=true 及完整有序 login/manager/zone roles。失败清理复用 T255：只关闭匹配的自有上下文，认证前后重验，logout/cancel 共用一次预算，已完整关闭则不再 POST；身份丢失或关闭结果不明保留失败/root_action_required，不把 fresh 的空 transport 当作结束证明。

## T276 update 通知与有限诊断

`LiveConnection.event` 的新增 `onEvent(e)` 位于原有效 update 分支最后，在 motion/targets、onUpdate、pending 删除和 received 更新之后；原 stream generation、valid、事件游标、旧 epoch、当前 actor generation/motion_revision、ready 门禁没有移动或删除。当前生产 motion 有 generation；legacy fixture 的兼容分支也未被改写。本轮未发现通知使旧 epoch 更新进入业务 UI 的回归。

沿 world-player 分派检查 StarterRewardUI、GameplayUI、InventoryTransferUI、NPC/Shop/PetRevive/Pet UI：update 只引发重画，InventoryTransferUI 还推进正常事件游标；它不匹配资产/服务操作分支，不清除 HTTP flight、未明服务或业务 pending，不发请求或自动选择。复活列表在清除移动 pending 后重算 externalBusy，是所需行为。业务 UI 的其它共享锁仍保留。额外重画的性能与所有可能时序不由这些有限检查穷尽。

`ui_bind_wait`/`ui_select` 分离失败阶段且不重试。诊断仅输出布尔/受限数值、固定目标 entity 数值与规范5:0..63选项值（最多65项）；没有标签、任意文本、其它实体列表、凭据或 world 副本。异常只记类型/白名单 code/仓库 tests或tools 调用点，不写异常正文、HTTP headers/config/auth；`.venv` 调用点不覆盖仓库定位。既有服务截图仅限服务 panel，不增加世界截图。

## 本轮复验

- `.venv/bin/python -B -m unittest discover -s tests/unit -p test_pet_revive_read_live_harness.py`：51 tests，全部通过。
- `node tests/js/test_move_ui_notification.js`：pending 删除后通知；旧 epoch、错 generation、旧 revision、关闭连接均不通知，通过。
- `node tests/js/test_live_connection.js`：owner roster、旧代/旧 revision、取消、重连、hydration race 与 legacy 回归通过。
- `node tests/js/test_pet_revive_ui.js`：10组通过；`test_inventory_transfer_ui.js`：37组通过；`test_starter_reward_ui.js`：19组通过。全为合成 DOM/transport。
- 额外 stdin mock 检查直接调用 fresh-start 登录 route guard：operation 未变时仅转发一次且不构造 prior close；operation 改变时 abort，未消耗登录预算、未取得 owned 状态。复用了 unit fixture 的禁止真实 socket/subprocess/runtime 读取保护，未新增测试文件。
- 只读核查 root 已归档 `docs/evidence/t276-root-browser-01.json`：明确 synthetic=true、actual_game_server=false、actual_network=false，53个静态摘要，blocked/page_errors 为空，pending 时列表 disabled、ACK后 pending0/disabled=false。Chrome和53项摘要逐项认证由 root 完成；本轮没有重跑 Chrome，也不将归档合成结果追认为 T266-02 的真实根因。

## 剩余边界与停止点

本轮未访问18800、网络、游戏、Chrome、SQL、console、进程、秘密、运行 journal 或缓存。没有更新后实服登录、移动、9B/9C、费率、关闭或资产/journal 前后实际证明；已加载进程身份仍由 root 的独立现场证据承担。本记录不声称精确费用、9F消费、复活成功、持久化、同NPC迟包归属或真实异常时序已验。T266-02 仍只是前端准备阶段失败，不能凭离线 ACK 修复确认其唯一根因。

审查交付后停止写入，由 root 审阅本结论后继续其已授权范围。
