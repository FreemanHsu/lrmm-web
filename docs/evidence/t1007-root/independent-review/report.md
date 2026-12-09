# T1009 固定提交有限独立审查

审查基线：`a68ddf2b`，从主库 `git archive` 固定至本独占目录。没有修改主库，没有网络、SQL、凭据、实服、浏览器、服务进程或子代理操作。所有测试产物与临时运行文件均在 `/private/tmp/t1009-exclusive/`。可重复运行：`PYTHONDONTWRITEBYTECODE=1 python3 probe.py`、`node results/probe-ui.js`。

已读 T1007/T1005/T1004、T999 report 与 source.json 的原协议/表字段/编号纠正、CURRENT/CONTRACTS 当前上下文；未发现适用 AGENTS.md。CURRENT/CONTRACTS 的“尚未公共实施”等描述在该开发快照落后于代码，本报告不将其当作已完成实服验收。源哈希在 `source-hashes`。

## 确认发现：P1 预约与最终写入的 started_ms 不一致导致 UI 永久等待

`gateway/owner_cleanse_session.py` 在建立预约时设置并发布 `op.started_ms=now()`；最终 socket write guard 再把 `op.started_ms` 与 `skill_started_ms` 改为另一次 `now()` 并发布。同一请求于是存在不同 `started_ms`。`web/owner-cleanse-ui.js` 的 `progresses()` 要求 started_ms 完全相同，`applyOperation()` 对其不一致直接拒绝。

独立复现使用真实 `StandaloneBridge`（不是独立子任务的 CleanseBridge），生产 profile provider、公共 API/真实 Connection 锁、合成身份和 MP/99 原包。锁等待阶段时钟 1000，释放最终写锁时钟 2000：

| 后端顺序 | 后端状态 | 后端 started_ms | UI 接受后状态 |
|---|---|---:|---|
| 预约 | pending | 1000 | pending@1000 |
| 实际 write guard | pending | 2000 | pending@1000 |
| MP 扣费 | pending | 2000 | pending@1000 |
| 匹配 99(1) | confirmed | 2000 | pending@1000 |

只写了一帧；后端已 confirmed，UI 仍 busy=true。将最新 confirmed 放入同 epoch/map/owner 的全量 sync 后，UI 仍 pending/busy。因此不是只延迟一个 SSE；正常收到第一条预约 SSE 的客户端将无法由该请求的后续证据解除锁定。

证据：`results/timing-receipts.json` 原 public 收据；`results/python.json` 的 public_timing_receipts；`results/ui.json` 的 real_public_receipts_to_UI；Node 重现脚本 `results/probe-ui.js`。

建议保持对外 started_ms 为一次确定的预约时间；另设内部 write_started_ms 记录真实最终写入时刻，skill_started_ms 与共享 CD 起算使用该写入时间。不要为修复此问题放宽 confirmed 的不可变证据或降低 UI 倒退检查。root 已收到完整复现及此建议；本报告只评价原固定提交，不宣称补丁已验证。

## 其余有限组合

共 9 个审查组合：7 个新写 Python 场景、1 个真实 public 收据到 UI 的跨层复现场景、1 个生产 quickbar/shared gate 场景。没有复制运行原39项测试，也不把内部变体当独立总数。

- 本人原45在权威 reducer 后独立归属：写后8结束、99、MP、confirmed后15/10结束；收据/cache/history/last一致，9仍保留；25:10不计毒，causality=false。
- 自宠 BC/BD：目标完整BC的自然HP/MP与非目标BD MP更新获逐包验证，宠MP不能确认主人消费；MP+99后自然毒性HP下降仍允许追加原45，始终 partial、无已知毒前像、不宣称全清。
- 新的25请求从公共 API 建立后，旧 confirmed 收据不再追加；新的原45仅进当前观察对象，causality=false。45无请求ID，不能证明实际因果，这一点没有被测试抹平。
- Connection最终write锁等待后更换合成私有身份：零帧写入，unconfirmed。
- 清毒历史编号保留且last已变时，11个既有owner技能入口均拒绝该编号；零写。
- confirmed自宠死亡后，旧施放成功保留，延后45不归属。
- 生产 quickbar 对25复用同一UI选择预览；预览不会自己锁住确认；其它宠技/fireball busy 阻止普通模块及快捷入口。完整主人effect门用于全部目标，owner10只阻本人；fresh slot0无motion_revision可用，宠motion_revision仍要求。

这些组合除上述已确证跨层 started_ms 问题外没有发现其它阻塞。公共 MRO 已包含 OwnerCleanseSession；standalone 的45在 owner reducer之后仍传原包，因此自宠不会因owner reducer返回None而漏观察；每包后 continuity、MP/99接口及HTTP固定路由已接线。私有身份仍只由socket sender构造。

## 可推进结论及边界

修复并定向重验 started_ms 跨层一致性之后，可继续root计划的正常Chrome I/F1验收及后续获授权真实样本；当前 `a68ddf2b` 不宜据此直接宣布正常UI成功闭环。

本审查未执行真正键盘I/F1、浏览器渲染/缓存、实服施放、完整自宠效果恢复、HP/MP持久化或原表现验收。历史entry fixture只提供离线结构，25 fresh已学为合成4A；不代表真实角色学会25。T999的原静态证据及固定配置候选不被当作当前内存/实服授权。
