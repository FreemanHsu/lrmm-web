# T110 · 等锁发送的写入前所有权守卫

2026-12-07；基线 HEAD `5b312f5` 加 root 的未提交 T108 等工作。本报告记录 client transport 子任务；gateway 调用方与共享 fixture 由 root 单独集成。未提交，未操作真实会话或资产。

## 修复前复现

先阅读 T109 的 queued 83 发现，再使用真实 `Connection.send` 和 `GameClient.send`、纯内存 writer 复现同一传输缺口：持有旧 zone.lock，启动合成六字节 83，yield 确认排队，将 `client.zone` 替换，再释放锁。修复前结果为旧 socket 写入 1 次、新 socket 0 次，trace 为 `('send', 'zone', 131, 6)`。本子任务的复现只覆盖传输层 zone 换代；T109 的完整 TransferSession / begin_transition 路径由 root 集成测试覆盖。

## 接口与行为

- `Connection.send(payload, wrapped=False, guard=None)`：可选同步零参数 callable 在取得连接锁后求值。False 抛出固定 `ProtocolError('Send context is no longer current')`；检查发生在 chain、envelope 拼接、frame、writer.write 之前。检查到 write 之间没有 await。旧不传 guard 的调用仍兼容。
- `GameClient.send_guarded(payload, guard)`：捕获当前 zone；锁内同时验证 client 未关闭、zone 仍是同一对象、调用方 guard 为真。原 `send(payload)` 保留接口并委托默认真 guard，因此普通发送也有 zone/close 保护。
- `GameClient.send_self_heal_guarded(entity_id, guard)`：捕获私有 identity 和 zone，锁内再验证未关闭、当前 zone、私有 identity 所属 zone、identity 对象及调用方 guard。原 `send_self_heal(entity_id)` 委托默认真 guard。不会将旧请求改发到新 socket，也不重试。
- Self-heal 的 transport/guard 异常在 handler 外统一抛出固定错误，清除异常上下文；取消仍为 `CancelledError`，重新抛出无参数实例，避免 cancellation message 携带 raw 98 或私有 identity。

guard 只能同步读取当前所有权条件。调用方仍需处理已 write 后的异常、取消、未知结果及过期回包；此补丁不能撤回已交给 writer 的字节。send trace 仍在 drain 成功后产生，缺少 trace 不代表从未写入。

## 验证

新增 `tests/unit/test_guarded_transport.py` 的 19 个实际 Connection + GameClient 测试，包括：

- guard 只在取得锁后执行；拒绝不改 chain/envelope、不 write、不 trace。
- default/guarded send 在 zone 换代、close、调用方所有权失效后拒绝；合法六字节 83 解密后内容一致且仅写一次。
- Self-heal 的 zone、identity、identity-zone、close、调用方 guard 失效均拒绝；合法 98 使用私有 identity，仅一次写入且 trace 只含元数据。
- raw 98 / identity 出现在 guard 或 writer 异常时，公开异常及其 cause/context 不泄漏；取消消息同样清除。
- 取得锁前取消写入为零；drain 中取消保留已写的一帧并传播取消，不重试、不迁移到新连接。

原 `ScriptedConnection.send` 增加 `guard=None` 并转交真实父类；原 pending self-heal 换代用例由允许旧写入改为固定拒绝，并断言旧 writer 帧数不增加。其余 handshake / manager 测试继续通过。

使用 `python3 -B`、audit hook 禁止 `socket.connect` / `socket.bind` / `socket.getaddrinfo`，运行 `test_guarded_transport`、`test_client_selfheal`、`test_client_manager_login`：**38 tests，0.092s，PASS**。全部账号、identity、payload、writer 均为合成数据。没有网络、18800、console、SQL、真实配置凭据读取或 live 操作；此结果不构成真实购买授权。

本子任务仅编辑 `gateway/client.py`、`tests/unit/test_guarded_transport.py`、`tests/unit/test_client_selfheal.py` 和本报告。gateway 对 epoch/client/world/zone/pending 状态的调用方 guard 以及完整经济操作回归由 root 完成。
