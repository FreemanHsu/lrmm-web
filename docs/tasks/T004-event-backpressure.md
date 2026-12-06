# T004 · SSE事件背压恢复

执行者：主 agent；状态：已实现未实服验证；基线143063a。

确定缺陷：gateway/bridge.py:emit 在监听队列达到512后仅移除订阅者，http事件循环仍消耗旧队列并无限发送keepalive；浏览器不会触发EventSource重连/全量同步，可能长期显示陈旧背包或实体。

修改范围：gateway/bridge.py、tests/unit/test_event_stream.py。约定：满队列丢弃旧积压并发送本地关闭哨兵，结束SSE连接，浏览器现有onopen从/api/state重建；慢消费者不影响其他订阅者。写出drain必须有上限，释放连接。无协议/资产修改。

验收：离线证明满队列不会静默挂起、HTTP流会关闭、健康订阅者不中断；默认回归；后续浏览器真实网关刷新验证单独记录。不得将模拟当实服。

离线验证：25 Python及全部默认JS回归通过，无跳过；证据 docs/evidence/t004-offline-validation.json。尚未重启现有网关，运行进程不含此修复。浏览器自动重连与实际页面验证待补。
