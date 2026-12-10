# T1351 · 两模块有限交叉审查

**发现一项采集阻塞：原流正常，观察顺序却被双向 drain 完成顺序颠倒，导致首65未建立前误收TX并永久停止正文采集。** 没有修改两模块；本轮只运行三例纯假stream，调用实际集成的relay与observer，不使用网络/VM/服务/凭据。

## 具体反例与最小建议

`gateway/native_passive_relay.py:108–116` 先write、await drain，再调用observer。`gateway/native_vitals_observer.py` 对anchor前非空TX固定停止。可控反例：

1. server RX首65进入relay，client_writer.write已经交付，模拟客户端据此产生TX应答；
2. client_writer.drain暂未完成；TX方向server_writer.write/drain先完成；
3. TX先进入observer.feed，触发tx_before_anchor；随后RX65/首BC虽然原样转发，正文采集已停止。

实际 `probe-01.json`：两方向字节全等、normal_transport_close=true；observer early_anchor=false/body_records=0/reason=tx_before_anchor。正常TCP仅4B时drain常立即返回，不表示这个调度边界成立；测试用因果Event而非随机延迟，稳定重现。此为观察误拒，没有伪称丢失转发或服务器错误。原失败证据保留。

**最小建议需要root调整原合同中的观测位置：** 对每块保持原样writer.write成功在先，随后同步observe，最后await writer.drain；成功转发chunks/bytes/last_sequence仍在drain成功后递增。这样不增加缓存、不保留TX认证字节、不加跨方向等待锁、不新增接口/业务。同步观察/emit异常仍仅停止记录，不能跳过drain或终止转发。白名单事件表达“从原RX观察到且已提交writer.write”，不能声称对端收到或drain完成；若随后drain失败，原观察事实保留，方向状态明确drain_error、normal_transport_close=false。

将feed继续放在drain后却要求准确跨方向先后，需要额外重排或预校准接口；不能直接放宽observer的真实TX先到拒绝。把TX等待RX drain的锁也会因日志/观察需要延迟转发并可能引入背压依赖，不建议。即使改到write后，时间仍是本地观察序，不是内核网络到达精确时钟。

## 另两项窄检查

- emit抛带合成秘密哨兵的异常：两方向仍原样转发、双方EOF/close/wait_closed完成；返回recording failure=emit_error，结果不含哨兵或认证帧正文。记录失败与正常transportclose分列，不能拿transportclose当观察完整。
- 外部cancel：两个等待read的合作任务被取消并回收，两个writer均close/wait_closed，最终固定事件normal_transport_close=false/forced_cancel=true，原CancelledError向调用者传播。三例结束无遗留async任务。

静态核查：EOF后另一方向有grace窗口；half_close错误/timeout、读写异常、close/wait_closed错误与强制取消保留各状态；双泵结束后才finish观察器，不因单侧EOF提前清掉反向尾部。当前未发现本范围另一项必改问题，未重跑整套T1347测试，也未把三个反例称为所有真实传输行为验证。

**有界等待限制：** sync observer/emit/clock和writer.write/close必须及时返回；阻塞同步回调会阻塞事件循环，当前实现不能隔离它。reader/drain/wait_closed必须合作响应cancel；asyncio.wait_for会等被取消协程实际退出，cleanup gather也如此。自定义吞cancel的stream可使所谓grace/close上限失效，不能声称面对任意非协作await都有硬时限。现模块docstring已要求合作的asyncio streams，后续root接入不能换成未知阻塞适配器。这一限制不需要本轮新造线程/进程或传输框架。

## 证据

运行：`PYTHONDONTWRITEBYTECODE=1 python3 -B var/t1351/probe.py`。

`probe-01.json` 保存三例结果及实际两模块/protocol读取前后相同SHA；`probe-01.log`只输出安全摘要。原竞态case明示blocking_for_capture=true，脚本成功表示反例被验证，不表示模块已修。没有读私密system.dat或任何真实认证资料，没有修改生产代码/旧工作树。最终指纹见SHA256.json。完成有限审查后停止，修复由root决定和实施。
