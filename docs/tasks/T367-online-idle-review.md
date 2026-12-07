# T367 — T364在线静默恢复边界增量审查

2026-12-07。仅新增本文，未改代码/测试或提交，未访问网络、实服、凭据、进程、SQL或共享缓存。按root要求只审T364 `gateway/client.py`差异、20项离线测试及共享fixture一行接口兼容；复用T362原协议证据，不重做原版研究。**所列字节未发现P1/P2阻断，可交root继续集成及真实观察。**

## 所核四项恢复边界

1. **仅成功69后允许静默。** `_idle_ready_zone`在connect开始/结束、enter_zone、B1及close清空；`send_guarded`成功await精确69发送后，再验未closed且zone对象仍相同才标记。失败/取消/写后换zone或close不放开。初始65握手仍默认15秒，69前初始化仍90秒；root已核正常on_packet内await69路径，本次不重复其调用链验证。
2. **半帧不无限等待。** idle只放开第一个字节前的静默；首字节后，其余两字节头和body被同一个`wait_for(...,timeout)`覆盖，MAX_FRAME/EOF及解码保持。半头/半体超时向外传播，不捕获后重读一个新头，因此不会吞掉已消费的部分帧后继续解析。
3. **固定zone的心跳受监督。** heartbeat捕获参数zone，30秒单向空帧；一次send包含锁等待及write/drain，共用3秒期限。写前guard在Connection.send锁内核未closed且zone仍当前，旧zone不继续发送。主循环FIRST_COMPLETED同时观察唯一receive和heartbeat；heartbeat错误及时传播，意外正常结束为ProtocolError，静默reader不会把失败永久藏住。
4. **交接和结束取消并await。** 每轮只建一个receive；取到包后置None。B1交接先取消/await旧receive与heartbeat，再关旧socket和握手新zone；新zone重新经过69门禁。finally同样调用stop_io取消并await两任务，connect finally清ready标记。没有新增游戏动作、凭据输出或经济结果重发路径。

## 验证证据与范围

完整阅读新增20项memory-stream测试，其直接使用真实asyncio StreamReader、Connection帧解析和GameClient控制流；覆盖静默/半帧总期限、EOF/超大帧、心跳send/drain/lock失败、意外返回、handoff、取消、close及69异常门禁。共享`test_client_selfheal.ScriptedConnection.recv`只多接受`idle=False`，队列语义未改。作者已运行20项及54项既有client回归，root默认全量正在运行，本审查不再重复测试。

正常drain只证明本地发送未阻塞，没有凭空增加pong或远端活性确认。完全黑洞且TCP缓冲未满仍可能长期静默，不能把该修复宣传为任意死亡连接都能在90秒识别。真实超过90秒是否保持同epoch/retry、是否收到消息以及最终完整关闭仍需root新loaded进程和独立T366观察，本文不替代实测。

## 停写后冻结字节

| 文件 | SHA256 |
|---|---|
| gateway/client.py | bc8dea98254c13693cb2c2c6ccf2b881019b1fba03928323f53be9ff1dc257e8 |
| tests/unit/test_idle_connection.py | 26d07c59c0d9ba1085b87ce7c6b446a45f23b3372394657275cf991982fb5d50 |
| tests/unit/test_client_selfheal.py | 3a6bcb05c47c9d3fae574ec8148c06c45f6e91a24b2b5ab4ba6a24a120a5226f |
| docs/tasks/T364-online-idle-recovery.md | a047a1de4f48c6d9466a68acf3a3a8582340f4b3c349c9c743d22c01fb2ca78a |

复用已有单次8115结果、召唤/收回准备及资产证据；不为恢复验证重新消费卷轴、重跑奖励或交换。
