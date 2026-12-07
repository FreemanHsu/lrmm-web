# T279 — 自有网关更新后的只读服务验收入口

2026-12-07，root实现，准备态。T275/T270修改了gateway磁盘源码，运行PID54500仍加载3041；不能对新源码声称旧进程已加载。正常更新自有离线进程后，Standalone初始化取持久奖励journal epoch_high_water，保留创建历史，但无last_close/包计数/世界；此状态不能伪造为旧会话已关闭，也不该额外登录一次来凑关闭记录。

T266工具新增显式`--fresh-start`。该模式要求指定正offline epoch、expected-zone-connections=0、完全不提供expected-close-epoch；普通有关闭记录模式保持原T255语义。工具检查严格standalone/offline/readyfalse/connectedfalse/retry0、固定T186历史创建结果、完整空transport、空world/map/characters/selection/pending/transitions/dialog/packet_counts/latest等。单独pure验证当前实际journal watermark等于offline epoch、永久tombstone和唯一历史operation，登录转发前重核完整operation一致。报告prior_close=null及prior_close_observed=false，绝不构造关闭成功。epoch不是固定10，也不按时间推断；root先查实际新进程及状态再传入。

只有入口分支变化；当前角色、完整自身资产、当前NPC、有限正常UI移动、仅一9B/9C、无9F、关闭与失败清理仍原严格边界。角色连接开始后必须捕获当前完整close identity，不能用fresh-start放宽结束核验。

新增3项参数化mock覆盖空字段/类型/连接证据拒绝、当前journal与operation改变、混合fresh/closed CLI拒绝；T266共51 tests通过。没有因此执行新的实服会话；实际启动/进程/epoch将在CURRENT及新报告另记。

同期T276已主审单行有效update通知，原epoch/generation/revision门禁不变；新增tests/js/test_move_ui_notification.js纳入默认测试，正常页面离线tests/browser/test_move_ui_notification_offline.py已实际Chrome159通过，53 HTTP静态文件SHA由root逐项核验，归档evidence/t276-root-browser-01.json。两份agent前后原报告保留evidence/t276-binding-results.json及t276-binding-candidate-results.json。它们是明确合成离线数据，不回写实际T266-02根因。T266加ui_bind_wait/ui_select阶段、有限UI诊断和排除venv的调用点，仍无自动选择/查询重试。
