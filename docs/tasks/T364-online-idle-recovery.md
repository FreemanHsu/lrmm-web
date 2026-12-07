# T364 在线闲置恢复修复

2026-12-07，root指定在a7c2622主库基础实施；仍运行loaded60693f5的实服不属于本agent操作范围。原规则、真实90秒重复重连时序和no-pong证据复用T362，不另做原程序研究。

## 最终实现

- `Connection.recv(timeout=15, *, idle=False)`默认行为保持原有整个帧期限。只有idle模式等待首字节时不设应用静默期限；首字节到达后，剩余两字节头和完整body共用一个期限，MAX_FRAME和EOF校验保留。半帧超时向外传播，绝不catch后重新读头。
- `GameClient._idle_ready_zone`初始、connect开始/结束、enter_zone、B1和close清空。只有`send_guarded`成功发出精确69，且仍是相同zone/未closed时才记录该zone。69失败、取消、写后换连接或close都不会放开idle。回调中发69完成后下一次读自动切idle；初始65握手仍15秒，69前初始化仍90秒。
- 每个Zone一个receive任务，和捕获该zone的heartbeat共同由FIRST_COMPLETED监督。heartbeat异常优先传播，意外正常返回变为固定ProtocolError；主循环finally取消并await两任务。B1交接也先停止旧任务再close旧socket并握手新Zone。
- heartbeat保持30秒单向空帧，不新增游戏查询或消费请求。一次send（含锁等待、write/drain）共享3秒期限，写前guard检查owner未close且zone仍是当前对象。故障立即唤醒静默reader并沿已有Standalone关闭/重连路径处理。
- 新增三个具名常量保留生产90/30/3秒值，使离线测试可只缩短自身时钟预算。没有改Standalone、经济收据、重试计数策略或公共协议。

本修复不是证明单向心跳成功即服务器活着；成功drain仅证明本地发送未阻塞。完全黑洞且本地缓冲未满的检测仍依赖TCP/SSH错误。原协议没有pong，因此不能声称任意静默连接90秒内必能识别死亡。

## 离线验证

`tests/unit/test_idle_connection.py`从T362的缺陷特征测试更新为实际修复回归，使用真实asyncio StreamReader、真实Connection帧解析和GameClient控制流，内存writer配合EOF/阻塞/错误；未调用账号helper或实际open_connection。

覆盖静默超过缩短90秒预算且连续心跳成功后保持同一会话；初始握手/未69的期限；空帧、EOF、超大帧；首字节后的半头/半体及共享期限；半帧超时不创建新reader；心跳异常、drain及锁等待超时；心跳意外结束；handoff取消旧阻塞写并恢复新zone门禁；owner取消、close及旧zone写前guard；69失败/取消/close/替换不标ready。每Zone最多一个reader，并检查结束后没有残留reader/继续空写。

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_idle_connection.py -v
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p 'test_client*.py' -q
```

第一次新增19项通过/0.511秒；既有client全部54项通过/0.567秒，包含manager、selection、creation、selfheal、handoff和close。随后补充锁等待期限1项，最终20项通过/0.525秒，变更空白检查通过。共享`test_client_selfheal.ScriptedConnection.recv`仅新增keyword `idle=False`以兼容接口，队列行为未改；该一行已获root许可。没有运行无关全量默认套件，root集成后负责。

## 交付与真实验收边界

只改`gateway/client.py`、`tests/unit/test_idle_connection.py`、共享helper一行及本任务记录。无commit，无实服、18800、SSH、SQL、凭据或资产操作。root接手后应使用新进程且确认loaded来源，在后续实际批次保持超过90秒闲置、观察epoch/retry不变与心跳计数，再正常退出核关闭；复用已完成卷轴/资产证据，不能为本修复重消耗卷轴。

root主审：已逐行核recv首字节与总帧期限、on_packet同步等待69成功路径、心跳固定归属及两任务清理；T367独立复核未发现阻断。第一次默认回归var/t364-integrated-default-01.log在T366仍修改自己测试文件时启动，2981 tests/95.555秒出现两处新静默片段与旧mock时钟不匹配（堆栈源码行已变），不是产品网络失败；这是root过早启动跨任务全量的调度问题，保留失败。待T366停写后同文件20项root复跑通过0.547秒，再在稳定源上运行默认02；不修改产品代码或只改期望掩盖失败。

稳定源默认02已完成exit0：2984 Python/90.065秒、scripts/test.sh所列全部JS/配置资源检查通过，无生成资源跳过。日志var/t364-integrated-default-02.log。T366独审另发现验收计时把首GET算入静默窗，后续只修工具/专属测试并局部复验；不改变本次生产传输通过结论，也不把离线结果冒充实服。
