# T1045 新增 main / TimedOwned 独立只读审查

结论：本次有限静态与合成检查未留下阻断问题。两项发现已由 root 修正并复验。该结论不代表实服执行成功或 runtime/lease 的真实有效性。

最终审查脚本 SHA256：`0281157776c797f659133feefe58821dab82eba7b38148280913491b40433e37`。

## 入口、源码与租约绑定

静态确认执行模式互斥且必选；runtime/lease 文件先核 SHA，再核固定角色/slot、root active lease、purpose、次数/步数/时限、script/runtime SHA；当前 HEAD 同时匹配 runtime source/startup commit 与 lease source commit。归档 auth/filter 固定 SHA，当前 driver 完整 source map 匹配 runtime；backend、manifest/cache、HTTP 源码、fresh offline predecessor、gateway PID/cwd/loopback 监听核验均在创建浏览器和登录前。初始 RX offset 使用已审 complete_offset。preflight-only 仍包含只读 HTTP 与进程归属检查，本审查未执行它。

执行顺序为页面初始化 → 精确 slot/name 选择 → complete → flow.run；异常只记录当前状态，finally 仅调用一次 close，没有自动重放 flow 或业务。既有 RootOwned 包络未在本轮更改；之前双重 prewrite/dispatch、公开 epoch 与 attempt_epoch、多 Zone close、resync 前后绑定的检查结论见 review.md。flow 内部与 SQL 另由独立审查负责。

## 收尾故障保全

原问题：close 后的归档/source 异常可能绕过报告持久化和 browser.close，令 cleanup_error/root_action_required 丢失。

修正：close 后先记录 root_action_required、observed_end_utc 并 save；RX 归档要求未截断且增量不超过 32 MiB；archive/source audit 各自捕获异常；browser.close 在外层 finally。AST 提取真实 finally 的探针确认：close、archive 和 source audit 同时失败时，首份 save 已保留 close 失败与 root_action_required=true，末份保留全部故障；close 只调用一次。save 本身失败仍执行 browser.close，OSError 传播，不伪称报告已持久化。

## UTC 边界记录

原问题：TimedOwned.guard 使用 http_dispatch_windows[-1] 更新结束时间；POST 回调重入使外层结束信息写入内层，外层缺 ended_utc。

修正：每次 guard 持有局部 window 引用。AST 提取真实 TimedOwned 后以合成嵌套 POST 复验，两个窗口均独立闭合且请求计数正确。首次失败留在 probe-main-first.log 与 probe-main-results-initial.json；修后在 probe-main-after-fix.log / probe-main-results.json。

这些 UTC 字段标记拦截器调用及 snapshot 记录边界，不等同服务端 ACK；supplied_state=true 时不是该 state 最初采集时刻。底层 bridge_ms/last_event_id 与明确的 supplied_state 字段仍保留。

## 验证范围及材料

- probe-main.py：只编译并运行从 AST 提取的 TimedOwned 与 main finally；所有 RootOwned、route、raw、source、browser 均为合成替身。
- 三组复验：嵌套 POST 时间窗、close+archive+source 故障、save 故障。
- 完整脚本 AST 解析及 compile 通过；未导入/执行 main 或 preflight。
- runner-main-after-fix.py 保存本次审查文本；runner-initial.py / runner-after-fix.py 和 review.md 保留此前包络审查证据。
- 无 HTTP、浏览器启动、进程操作、实服、数据库、凭据访问；未修改主库文件，仅写独占 /private/tmp 审查材料。
