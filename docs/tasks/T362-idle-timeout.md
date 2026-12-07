# T362 闲置连接误超时：离线定位与最小修复边界

2026-12-07；本任务只读原程序/本地事件和当前代码，新增本记录及 `tests/unit/test_idle_connection.py`。未联网、访问18800、SSH、SQL、凭据或游戏操作；公共代码由root修改。基线为root指定a7c2622，实际运行旧网关loaded60693f5，不把修复后代码称为实测。

## 结论与真实时序

当前 `Connection.recv` 把“没有新的完整帧”统一作为故障，`GameClient._connect` 在线后仍每轮调用 `zone.recv(90)`。原1707的空帧是客户端向服务端的单向保活，没有pong；游戏无状态变化时，不保证服务端每90秒发应用包。因此这一期限可以把正常安静连接误判断开。

只读取 `var/standalone-events.ndjson` 的phase、时间、协议元数据和snapshot中的packet_counts；下表为同运行进程的单调毫秒值，相减不转换成虚构墙钟时间。

|epoch|online bridge_ms|TimeoutError reconnect bridge_ms|差秒|retry|
|---|---:|---:|---:|---:|
|35|2056672136.874958|2056763181.908958|91.045034|1|
|36|2056765019.438166|2056855273.790041|90.254352|2|
|37|2056857173.491375|2056947400.831625|90.227340|3|
|38|2056949284.366083|2057039508.920750|90.224555|4|

epoch39 online=2057041265.403333，最终epoch40 offline=2057073113.920958/retry4，未发生第五次TimeoutError。每次新login在reconnecting后约1.03–1.04秒，吻合重试逻辑的1秒等待及close耗时。首次多出约1秒兼容入图后已有操作，不能拿online时间冒充最后一个完整RX时间。

`Standalone.trace`（本次读到146–149行）仅将选定zone opcode发布为protocol事件；None空帧及大多数游戏包只计数。journal的入图snapshot发生在首次心跳之前。因此“journal没有空帧事件”不能证明没发心跳，也不能从最后白名单66事件算准确RX超时。当前真实日志足以确定90秒静默期限触发链，但不能证明每个时刻服务器端socket仍健康，或此前每次心跳成功写出。

root已确认本次唯一C3成功、后续未重发，T361已完整比对恢复资产并正常logout；本任务不重验消费或资产。

## 真实控制流和两个额外缺陷

- `gateway/client.py:42–48`：`wait_for(read(), timeout)`涵盖3B头及整个body，成功后才更新last_rx。纯静默、半帧停顿统一抛TimeoutError。
- `gateway/client.py:335–363`：后台heartbeat与主接收任务没有共同监督；心跳任务send/drain失败，主读仍可等待90秒；finally的`gather(return_exceptions=True)`只消费异常。
- `gateway/client.py:364–366`：每30秒发送空帧；send/drain没有自己的deadline，且醒来才读取self.zone。现有handoff先取消heartbeat后换zone，仍应在修复中保留同一zone归属。
- `gateway/standalone.py:203–225`：读超时被捕获，`retry += 1`，关闭owned连接后重登。`was_online`为真令failures重置为1，所以这种每轮都成功入图的90秒故障不会撞到六次失败停止门槛。
- `gateway/standalone.py:488–505`：完整初始屏障通过、69成功发送、current再次验证后才设置loaded/ready。闲置放宽必须只用于此后，同一次连接初始屏障不可无限等待。
- 仓库没有 `gateway/session.py`；会话owner/retry在Standalone，其他专项session模块不拥有这个Zone读循环。

不能只在recv外catch TimeoutError后continue：3B头已被readexactly消费后，body超时取消；下一次recv会把剩余body当新头。新的离线测试实际演示此错位。只剩部分头时readexactly尚未消费，行为不同，也已单独覆盖。

## 原版保活证据

复用现有 `tools/research_inventory.py` 的路径、SHA及PE/ELF映射函数；本次离线读完整四源并匹配既有SHA，无新导出/服务器查询。

|源|SHA256|
|---|---|
|客户端 MixMaster.exe|666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a|
|client-disassembly.txt|baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e|
|ZoneServer|5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb|
|ZoneServer.asm|dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea|

客户端源路径 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`，反汇编 `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`；服务端源及反汇编 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer{,.asm}`。后者为既有离线文件，非运行进程内存。

|地址|核对机器码|控制流含义|
|---|---|---|
|client 0x00415f00|e88be4ffffe896e6ffff|周期路径调用0x414390，再处理接收|
|client 0x004143be|ff1520b251008b159c7353008bf02bc23d60ea0000723b8d|取时钟减上次时间，与60000比较，小于则跳过|
|client 0x004143d5|8d4c2404e852d103008d4c240451c78424fc15000000000000e8edfdffff83c404|构造空packet并调用0x4141e0，随后更新上次时间|
|client 0x00451530|8bc166c700000066c780e41500000000c3cc|构造器将长度置0|
|client 0x0041420e|66833e00898424ec150000750e56e85fffffff83c404e942010000|零长度直接走0x414180，不加uid/slot/滚动链封套|
|server 0x080e525a|c7042400000000e8427af6ffc68563ffffff006689b552ffffff8903|可读socket处理先写time(NULL)到该连接接收时间|
|server 0x080e53bf|0fb742080fb7d881fbfd0f00000f8fa40000006685c00f8440010000|取声明长度，长度0跳0x80e551b|
|server 0x080e551b|89fb031d087c2508c603008d430cc7430400000000890424e85872feff66c7831a1000000000c6831c1000000066c743080000c6430a00e91ffdffff|清接收状态/packet/头后回读；该空帧分支没有SendQ、业务分发或pong|
|server 0x080e4e1f|a1f87b25088b55ec2b14b081fadc0000008955e87eae|ZC_Check_Ping检查距最后接收>220秒才继续断连路径|

所以当前30秒空帧方向/长度符合原保活形式；原周期是60秒。本次故障不是需要把空帧变成带封套的游戏请求，不应臆造pong或随便发送游戏查询来维持在线。是否把30改60不是修本bug的必要条件。

## 最小修复建议（root实现）

1. 保留所有登录、Manager、Zone65握手、初始屏障期限。只在当前Zone完整69完成后启用idle读取模式；标记须绑定zone对象并在handoff/close复位。建议由Standalone current验证之后显式标记，不能仅看66推断完整入图。
2. idle模式先等待第1字节，随后用有界deadline一次读完另外2B头和body，仍验证MAX_FRAME。已经开始的帧超时必须使连接失败关闭，不能丢弃已消费字节并重试。默认`recv(15)`保持原语义。
3. 每个Zone只有一个读取任务；owner用`asyncio.wait(..., FIRST_COMPLETED)`同时监督它和该Zone的heartbeat任务。heartbeat异常或意外结束必须立即传播，取消并await剩余读任务；EOF、OSError、非法帧继续关闭/恢复。handoff及finally取消并await两任务，防止残留reader/write落到替代连接。
4. heartbeat固定捕获zone，写前guard检查closed及zone归属；每次send（包括锁等待和drain）有短的有限deadline，可复用现有3秒发送预算。保留单向空帧，不重发任何游戏意图。

这不是单独把recv改成无条件无限等待：合法安静期间由heartbeat任务、写入期限、EOF和owner取消共同管理；帧一旦开始仍有期限。单向心跳的成功drain只证明本地写入没有阻塞，不证明端到端服务器存活。无pong协议下，完全黑洞且本地缓冲未满的检测时间仍依赖TCP/SSH传输错误；不能声称90秒内必定检测，也不能用无入站包替代死亡证据。

根因已经足够修复，不需要扩大研究；若需后续安全诊断，仅记录固定枚举role/stage、last_rx年龄、frame_started、heartbeat发送完成计数/时间及任务错误类型，绝不打印异常字符串、payload、envelope或ticket。

## 离线验证与交付边界

新增6项内存StreamReader/MemoryWriter测试，真实调用生产Connection/连接主循环；无实际open_connection、账号helper或游戏服务。命令：

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_idle_connection.py -v
```

首次结果6项通过/0.087秒。覆盖：成功空写不解除静默读超时；真实收到空帧可完成读；EOF与静默不同；部分头超时仍保留字节；完整头已消费后不可重试；heartbeat异常目前不会唤醒Zone读取。后两类现状断言是缺陷特征，不是修复后的验收标准，root实现修复时应改成新预期并增加在线静默、半帧限时、心跳异常/阻塞、handoff/logout取消的回归。

公共实现、真实>90秒闲置和实际恢复验收均不由本agent执行；root已有唯一实服权。旧移动、卷轴消费及资产证据继续复用，不重复获取。
