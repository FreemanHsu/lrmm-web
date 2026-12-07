# T512 仓库金币玩家入口

2026-12-08；基线 `a9b1cd2`；分支 `codex/t512-storage-gold-ui`。仅修改 `web/storage-ui.js`、`web/live-connection.js`，新增模拟测试 `tests/js/test_storage_gold_ui.js` 与本文件。复用 T509 原输入、MAX、拒绝与 T511 冻结接口；不改 HTML、world-player、网关、公共协议或总记录，不访问实服/SQL/账号/原件/缓存，不操作进程。

## 玩家操作与权威显示

沿现有地图 NPC 与仓库目录，在 `storage-content` 内动态创建携带/仓库金币显示与“存入金币”“取回金币”。沿现有确认/取消按钮动态创建金额输入与“最大”；正常 DOM 控件可操作，不增加独立模拟入口。两个金额只读 `world.player.gold` 和完整目录 `state.catalog.stored_gold`，不根据提交或 receipt 预扣、退款或生成余额。

入口必须由 root 启用 `storage_capabilities[resource].gold === true`、`max_gold === 4200000000`，同时保持现有 map/open 配置。开始要求 ready、已购完整目录、绑定 NPC/资源匹配、完整背包/装备以及 pets/skills snapshot 标记。没有能力声明保持禁用；本任务不提前启用生产 capability。

输入初始空；最大填整个源余额，源为零则填零并保持不可确认。只接受 1..4200000000、最长10字符的十进制整数字符串。源不足或目的余额上限不足只显示说明，有效金额仍可确认取得原服务器拒绝，不自动改小金额。编辑/MAX/取消零 POST/零 UUID；确认时才生成一次 UUID，并严格发送冻结字段：epoch/request_id/session_id/generation/revision/direction/amount/expected_gold/expected_stored_gold，路径 `/api/storage/gold`。

金额编辑与确认冻结 epoch、连接 generation、地图、绑定 NPC、session_id、仓库 generation/closed/uncertain/pending/state（含 revision、目录、库金及详情）、能力声明，以及角色 entity_id/gold/level、背包/装备、skills/quests、宠物完整性。口袋宠物冻结完整记录；出战宠物只冻结 storage/slot/generation/variant/resource/name/level/equipment_slots，避免自然 HP/MP 或 stats 通知撤销正常选择。任一冻结项变化撤销未发选择；现有 shared gate 在确认时再次检查。服务端仍负责完整资产连续性和权威经济锁，UI 冻结不是服务端验证替代品。

## 回执、恢复与反馈

LiveConnection 新增 `storage_gold_operation` 当前 epoch/ready 过滤与事件分发。StorageUI 同步单项与历史数组，复用全局资产入口已经消费的 `storageUI.busy`：选择、发出、pending/unconfirmed/conflict 均阻止后续资产操作。刷新仅读取，不重发业务；旧 prior_session 记录显示“上次操作记录”，unconfirmed 不因新余额或迟到 confirmed 自动升级。

金币回执核对 epoch/request_id/kind、当前与冻结 session_id/generation、方向/金额/双 before；confirmed 还要求 gold_observed/stored_gold_observed/transfer_possible 均为 true。root 已确认模型字段为 bool。旧 epoch、旧仓库代际、旧 revision、异意图、单域伪 confirmed、重复终态均不能改写当前意图；关闭后的 confirmed 不接受。旧 HTTP 因 epoch/连接 generation/flight 标识失效而忽略；HTTP 成功正文不代替 SSE/快照证明，SSE 终态先到时迟到 HTTP 错误不触发重发。

raw_result 原样保留在 operation：3显示“仓库已经满了，不能再存放更多的物品”并说明仓库金币上限；4显示“物品栏已满，不能再携带更多物品”并说明携带金币上限；9显示“游戏币不足，请携带足够的游戏币”并按方向说明源金币不足。**有意可理解性差异**：原结果2静默，网页显示“服务器拒绝本次操作：仓库尚未开通”，不伪造原客户端提示。未知拒绝保留码并使用通用拒绝文字。

## 验证与边界

通过：

- `node tests/js/test_storage_gold_ui.js`：合成 UI/transport fixture，两方向空输入/MAX、合法上限/非法数值、两种服务器拒绝条件仍可提交、取消零请求、一次 UUID/POST、无本地余额变更、冻结上下文撤销、自然出战 HPMP 不撤销、单域/错会话/错请求拒收、旧 HTTP/SSE、新代际/关闭保护、unconfirmed/prior_session 刷新不补证不重发、真实 LiveConnection 代码事件路由。
- `node tests/js/test_storage_ui.js`：原物品数量与扩容交互回归。
- `node tests/js/test_live_connection.js`：现有连接与事件隔离回归。
- `node tests/js/test_play_shell.js`：正常面板与原按钮接线回归。
- `git diff --check`。

以上只有离线合成模拟，不是实服/真实资产/真实网络/浏览器点击/Windows视觉/持久化验收。不把 receipt 布尔验证当作 UI 自行证明真实双包。root 将统一接入 T513 会话与 capability，并在现有地图完成必要正常存取、原拒绝、移动/断线恢复及保存验收；不重启已完成的物品数量研究或全量回归。

交付提交后停写。所有必要实现、模拟和说明均为跟踪文件；没有只留 `var` 或 `/tmp` 的独有必要产物。按里程碑清理规则，由 root 验收集成、核对实际补丁等价与无未保存成果后清理任务树/分支；保留活跃/待验、用户、主集成与 main，不推送或重写历史。

## Root 审查后的有限修正

本地没有发送中请求且现有记录已 confirmed/rejected 或属于 prior_session 时，接受当前 epoch/session/generation 的新 canonical pending，覆盖旧展示记录并立即进入 busy；这覆盖另一个自有标签触发操作的情况。已有当前 pending/unconfirmed/conflict 收到不同 request_id 的 pending 时保留现有记录、阻止操作并只触发一次读取恢复，不覆盖成另一交易或发送业务。旧 session 和迟到旧 terminal 继续忽略。模拟新增第二标签 pending→本地禁用→同请求 terminal 解锁、历史记录替换、竞争 pending 保守恢复。

玩家成功提示简化为“金币存取已确认。”；预览风险只说明对应携带/仓库金币不足或 4200000000 GP 上限，不展示底层通知术语。金额与 MAX、可提交规则不变。追加修正通过金币 UI 与原仓库 UI 专项、`git diff --check`，无新增实服或浏览器验收声明。

## T515 独审后的快照衔接修正

完整快照可同时含本窗口发送中 A 的 confirmed 历史与另一标签当前 B pending。`sync` 在消费 A 历史并结束本地 flight 后，继续将 canonical `storage_gold_operation` 的 pending 送入同一 receipt 校验路径；保留 A 原历史终态，验证 B 当前 epoch/session/generation 且非 prior_session，恢复 B 的真实未决展示与操作锁。未结束的 A 不让位，既有不同未决身份仍采用保守读取恢复；旧 session/旧终态和晚 HTTP 防护不变。

新增一条完整模拟：A confirmed + B pending 快照→B busy/按钮禁用/无新业务请求→A 晚 HTTP 与迟到 terminal 不覆盖→B confirmed 正常解锁，并断言输入历史 A 未被改写。仅运行 `test_storage_gold_ui.js`、`test_storage_ui.js` 与 diff 检查，均通过；不重复 root 正在运行的大套件，不新增实服/浏览器声明。完成追加提交后停写，仍无未跟踪必要产物。
