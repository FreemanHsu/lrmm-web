# T686 · 定向聊天会话与一次发送保护

状态：独立会话模块和离线测试已完成，待 root 审查集成、API/UI 接线及真实自有目标验收；没有实服结果。基线 `a149648237329e110fdad3f20017a9d0fe58d322`，分支 `codex/t686-chat-session`，工作树 `/Users/jun/.codex/worktrees/t686/lrmm-web`。

## 范围及证据复用

只新增 `gateway/chat_session.py`、`tests/unit/test_chat_session.py` 和本记录。未改 standalone、API、web、原 chat.py；未联网、登录、读取配置/账户/SQL，未操作 Chrome、共享缓存或运行服务。原 T682 的 7E 两 NUL、7F 目标失败、12/127 字节限额、无发送成功 ACK、原地图 F3 提示及 ASCII 部分支持结论全部复用，不重新研究。9 项既有 codec/state/多人身份单测原样运行。

产品不设固定自有目标白名单；真实 agent 测试只可发给 root 明确调度的自有目标，二者不能混淆。没有原证的经济忙锁不阻塞普通聊天。没有增加默认/广播/组队/公会或其他社交功能。

## 模块接口

- `init_chat_session()`：创建关闭的空 `ChatState(self.epoch)`；属性 `chat_state`、`chat_context=None`。
- `reset_chat_entry()`：新 66 完整解析、world 安装后调用；关闭旧对象，新建 journal，绑定 `(epoch, client, world, zone, entry_generation)`，发布完整 `chat_state`。
- `invalidate_chat_context()`：关闭旧 journal，清 context；坐标仍相符才发布关闭快照。每个非 online 通知都需调用，即使 phase 名称不变；重新设 online 不能恢复旧 journal，必须新 66。
- `chat_snapshot()`：直接返回 `ChatState.snapshot()` 的独立副本，供顶层 `chat`，不写 world。
- `observe_chat(body, context=None)`：同步投影当前 7E/7F；可传显式捕获 context 排除排队的旧回调，缺省用于已核 source client 的同步 dispatcher。非法严格解码/长度仅发 `chat_diagnostic`，字段为 `reason='invalid_chat_packet'`、`opcode`、`bytes`，不输出正文、异常文本或原包，不触发重连。7F 单列 notice/rejected、request_id=null，不改变任何发送结果。F3 返回 False，由既有系统提示路径处理。
- `await whisper_chat(obj)`：只接受严格 `{epoch, request_id, recipient, text}`，epoch 为非 bool 的 JS 安全非负整数；其余复用 T682 字符串/字节界限。进入公共 request_lock 前捕获 context，锁内重核 ready/online/全部坐标，`prepare` 预留 ID。首次只调用一次 `GameClient.send_guarded`，真实写锁内再次重核，3 秒有界；同 ID 同内容仅返回旧记录，不同内容拒绝。没有经济/移动/战斗忙锁。
- HTTP 返回 `{message, chat}`：message 是该请求记录副本，chat 是响应时当前完整快照。旧请求完成可能带旧 epoch message 与新 chat，前端不能把旧 message 合入新 journal。写完成只 `sent_unconfirmed`，失败/取消/超时 `unconfirmed`，无补发、无 ACK 等待计时器、无经济重连/abort。取消及未知编程异常保留 ID 后继续抛出；已知传输失败返回未确认记录。
- SSE `type='chat_state', chat=<完整有界快照>`；每次覆盖而非逐条 append。128 消息环、256 不可复用 ID 沿 T682；淘汰的消息仍可返回去重记录。新 66 不重放旧请求。

## root 精确接线位置（a149648）

1. `gateway/standalone.py` 导入区添加 ChatSession，`StandaloneBridge` mixin 列表增加它；构造器最后持久 epoch 高水位确定后调用 `init_chat_session()`。
2. `set_phase` 非 online 分支在 `entry_generation += 1` 前调用 `invalidate_chat_context()`；`logout`、`run_session` 每轮与 `begin_transition` 的现有 invalidate 连串中同样添加，必须早于 epoch/client/world 替换。多次 invalidate 安全。
3. `on_packet` 新 66 分支在 `self.world=new_world` 后现有 reset 列表中调用 `reset_chat_entry()`。入图阶段可以收件，发送仍需完整 ready/online。
4. `on_packet` `op=b[0]` 后，对 `op in (0x7e,0x7f)` 调用 `observe_chat(b)` 后直接 return，保留 `run_session.packet` 的 source client 过滤；若以后排队处理，捕获并传入当时 chat_context。不要加入 capture_packets 白名单，不让聊天触发无关经济观察/连续性路径。
5. `state()` 顶层加 `chat:self.chat_snapshot()`。`POST /api/chat/whisper` 调 `await bridge.whisper_chat(obj)`，沿统一 HTTP 错误处理；返回包含 message/chat，前端按 epoch/当前流投影完整快照。API 不接受正文以外的 raw payload、频道或编码旁路。
6. `Bridge.emit` 当前会把所有事件写永久 `standalone-events.ndjson`。root 已同意对 `chat_state` 仅广播 SSE/内存，不写磁盘；元数据 `chat_diagnostic` 可保留。还须核 state_snapshot 等包裹路径不会将 chat 正文间接落盘。此模块本身没有磁盘 I/O、原包采集或异常字符串日志。

## 离线验证

实际命令：`python3 -B -m unittest discover -s tests/unit -p 'test_chat*.py' -v`，**33 项全部通过 / 0.183s**，其中 9 项既有、24 项新会话测试。测试使用 fake writer 和真实 `GameClient.send_guarded` / `Connection.send` 写锁逻辑，不调用连接方法、不读取账号。

覆盖：严格 schema/编码/限额、任意合法目标而无产品白名单、经济 busy 不阻聊天、发送准确 7E/一次写；并发同 ID/异内容冲突；请求锁等待期间换 entry；写锁前重核 ready/phase/epoch/client/world/zone/generation；旧完成和旧异常不写新 journal；显式旧 RX context 拒绝；非 online 锁存直到新 66；收件/7F/F3 无 ACK；非法解码仅元诊断；失败/超时/取消不重发、不重连；消息环淘汰后 ID 不重用、256 上限仍可接收；快照及事件独立副本。

这不等于公共 API/UI 已接好，不等于真实发送、真实 7F、两自有会话聊天、原中文发送、Windows 视觉或真实断线恢复通过。上述欠项交 root，不能将部分支持改标完整验收。

## 交付与清理

全部必要产物为上述三个跟踪文件，没有 var 独有产物，没有服务/进程或实服会话需要交接。交付提交后停工；root 验收集成、核补丁等价及干净树后可在本里程碑清理工作树/临时任务分支，保留主线/main/活跃成果。
