# T058 · GameClient 私有自疗发送

2026-12-07；基线 `0f9a1c6`；有限离线交付，待主审，未提交。

## 范围与实现

仅修改 `gateway/client.py`、`tests/unit/test_client_selfheal.py` 和本任务单。已读 CURRENT、CONTRACTS、T045/T053 研究、固定自疗 codec 和现有协议/入图测试。未操作网络、SQL、实服、网关进程、配置、缓存或角色资产。

新增 `await GameClient.send_self_heal(entity_id)`。它只调用固定 `self_heal_request` codec，发送一次 wrapped 11B 请求；不接受 identity/owner/slot/任意 skill，不实现 HTTP、重试或结果确认。保留原通用 `send` 行为。

`_self_heal_identity` 初始为 None。来源仅为本实例 `connect` 登录响应的局部 uid 与本次按名字选中的角色 slot，组成不可变 bytes。当前 zone 首次收到 66 后才设置身份及 `_self_heal_zone`；认证前、无 zone、zone 不匹配或关闭后抛固定 `ProtocolError`。这个 66 门禁仅表示传输绑定：完整解析、4A/46/pets/68 ready、epoch、world、目标、自疗条件、意图锁和幂等仍由主网关负责。

收到 B1 后在调用外部 on_packet 前冻结私有发送；同 client 跨图保留认证身份来源，但须新 zone 66 后才能再次发送。connect 异常/取消退出会清理两项私有状态，并拒绝同时启动第二个 connect。close 在任何关闭 await 前清理私有状态，因此关闭阻塞或失败也不能继续施放。

发送在首个 await 前同时捕获 zone 和 identity，随后直接调用捕获的 socket，不经可能改读 `self.zone` 的中转方法。等待发送锁期间发生换图/关闭时，旧发送不可能落到新 socket；旧 socket 关闭造成的失败交主网关恢复，绝不重发。已开始的发送不能声称撤销成功。

trace 沿原 Connection.send 仅记录方向、角色、opcode、长度；未添加身份公开字段、日志或 SSE。发送异常转成固定 `Self-heal send failed`，在 except 外抛出，连 `__context__` 都不携带可能包含请求字节的原异常；取消继续以 CancelledError 传播。

## 离线验证

全部身份、账户、角色和 socket 都为测试构造；没有读取真实认证配置。模拟登录→manager→zone 运行生产握手代码与真实 Connection.send 加密封装，通过内存 writer 检查精确固定 11B 和 trace 元数据。首次运行因测试角色记录少一个零字节而超时，修复合成记录后通过；未修改生产解析器适配测试。

- `test_client_selfheal.py`：15 项通过，覆盖初始 None、认证未完成/失败拒绝、角色选择来源与精确编码、不同 client 隔离、关闭前置清理/失败、无 zone/换 zone 拒绝、发送异常无上下文且不重试、取消、首 await 后替换 socket/identity、真实 transport lock 等待期间关闭、跨图至新66恢复、连接失败/取消清理及重叠 connect 拒绝。
- 原路径回归：`test_protocol.py` 5、`test_entry.py` 7、`test_skill_cast.py` 20、`test_skill_session.py` 6、`test_equipment_session.py` 15，合计53项通过。
- `git diff --check` 通过。

复验命令：`python3 -B -m unittest discover -s tests/unit -p 'test_client_selfheal.py' -v`；其余使用对应上述文件名的 discover。

总计68项离线测试通过；没有真实98发送或自疗结果验收。主网关全 ready/意图/恢复集成与实服验收不属于本交付。
