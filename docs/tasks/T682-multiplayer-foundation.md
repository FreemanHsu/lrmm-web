# T682 · 定向私聊与多人身份基础

状态：独立模块已实现、离线验证通过；公共API/UI由root集成，真实双会话待验收。基线6a50e29，任务分支codex/t682-multiplayer-foundation。未联网、未登录、未发送消息、未读配置/SQL、未修改共享entry/standalone/web/cache。遵循CURRENT/FEATURES/CONTRACTS双队列，有限新增覆盖交付后停工；第二账号不阻塞本模块。

## 已确认的原1707协议

|方向|格式|依据|
|---|---|---|
|定向发送|`7E recipient:NUL text:NUL`|client430695斜杠入口，430729限制目标12字节，430760写7E并两次451620写串；server分发表812cdd8索引→8088839→HZC_Whisper_Chat80de260|
|实际收件|`7E sender:NUL text:NUL`|server SendWisper808ac10；client7E→414a83→403360两次451720|
|目标级失败|`7F recipient:NUL`|server HGMS_ZS_Whisper_Fail808b61e写7F及名字；client7F→414a92→403450一次451720|

服务端80de2fe/80de333比较strlen目标≤12、正文≤127，超限走Make_ZC_Disconnect，不能尝试实服探界。字符串按NUL结束且长度按**字节**，不是Unicode字符；服务端转发本身不转码。没有发送成功ACK、请求ID或失败正文，收到对方消息不是自己发送确认。7F仅能显示目标级拒绝，不强绑定最近一次同名请求，也不武断断言离线/不存在等具体原因。

CheckSpChat80a3380受地图0x10标志限制，可能发系统消息6后不转发；接收侧HGMS_ZS_Whisper也会按目标地图标志静默丢弃。因此即使无7F也不能认定送达。F3仍沿既有系统消息投影，不能绑定为本次私聊ACK。

本批发送策略为可打印ASCII，目标1..12字节且无空格、正文1..127字节且非纯空格，禁止NUL/control；**这是首批部分支持策略，不是原版ASCII限制**。`whisper_request_bytes`只提供已证原始bytes布局，供离线原包复验/后续扩展，不能由API绕过策略。RX按现项目GB18030严格解码，无替换、不转HTML；Windows ACP与中文发送仍缺实际证据，不继续静态深挖阻塞首流程。

## 公共接线契约

`gateway/chat.py`纯模块无传输：

- `whisper_request(recipient,text)->bytes`；`parse_whisper(body)->{channel:'whisper',sender,text}`；`parse_whisper_failure(body)->{channel:'whisper',recipient,reason:'server_whisper_failed'}`。
- `ChatState(epoch)`只活在一个连接/世界代次。`prepare(epoch,request_id,recipient,text)`在I/O前预留ID，首次返回bytes，同ID同内容返回None且不重发，复用不同内容拒绝。ID严格1..128可打印非空白ASCII。
- `sent(epoch,id)`只能把sending变成sent_unconfirmed；`uncertain(epoch,id)`变unconfirmed；晚sent不能升级unconfirmed。`request(id)`返回独立副本，供重复HTTP返回已有记录，消息环淘汰后仍可读取。
- `receive(epoch,body)`创建incoming/received或notice/rejected消息。7F的request_id=null，不改已有发送记录。每条有当前epoch与本地单调id。
- `snapshot()`为独立副本，字段epoch/active/messages/request_count/request_limit/message_limit。最多128可见消息、256不可复用发送ID；满256拒绝新发送直到新会话，收件仍正常，不能淘汰旧ID后重发。
- `close()`冻结发送历史为unconfirmed/prior_session，之后旧epoch/关闭上下文拒绝收发。新66/新连接新建对象，刷新只投影快照，不重放旧发送；收到旧回调不能传入新对象。

root adapter须在已有请求锁内重验ready/epoch/client/world/zone、允许的自有接收目标，调用prepare后只发送一次、绑定发送完成/异常回调。只有root未来调度的明确自有会话目标可发；本模块不授权任意在线玩家，不开放默认/喇叭/公会/队伍频道。接收解码失败为显式异常，不留下部分消息；如何展示错误由adapter负责，不伪造文本。UI文本用textContent，清楚标示未确认送达；刷新快照和SSE不得重复追加。

示例（纯离线，不是实服结果）：

```python
state = ChatState(4)
body = state.prepare(4, 'unique-id', 'Player2', 'hello')
assert body == b'\x7ePlayer2\0hello\0'
# root transport sends body exactly once, after context checks
state.sent(4, 'unique-id')  # sent_unconfirmed, never delivered
assert state.prepare(4, 'unique-id', 'Player2', 'hello') is None
state.receive(4, b'\x7fPlayer2\0')  # separate target-level failure
```

## G01现有覆盖及有限缺口

原MakeNewHeroPacket80cf540和MakeNewHenchPacket80ceef0的14字节header/name，与当前entity_entry的6A/B基址15一致；kind0..2是同owner的三个宠物槽，kind3是玩家，固定位置packed身份`kind<<13|owner<<3|direction`。原MakeMovingHeroPacket80cf830的20字节header/name与6C基址21一致，身份为`kind<<13|owner`，78运动也同此身份。新增测试以owner513、三个宠物槽和玩家覆盖两种入场、运动入场和78的身份/目标/截止时间一致。

现standalone已维护6A/B/C→entities、78更新已知实体、6D按固定位置packed身份移除并发entity_removed；不另造多人世界。已有tests/unit/test_equipment_session.py远端6D移除、test_standalone.py移除及换图清空证据可复用。未发现本批需要抢改公共entry的身份小缺陷。

明确欠项：name之后的原hero装备、颜色/appearance、公会及效果尾当前未完整解析/校验；不能把基础名字/位置可见宣称完整远端外观，不能用最小合成header冒充完整真实包。没有第二自有会话的同时可见、实际移动、实际离开/换图、角色附属宠物归属或长时恢复实测。普通聊天/好友/组队/公会/交易仍保留原矩阵范围，不纳入本交付。

## 复验与清理

`docs/evidence/t682-chat-protocol.json`归档13个有限原代码窗口（client/server原SHA沿research_inventory pins）、3个TX/RX分派及窗口SHA；不含认证或真实聊天。`python3 -B tools/research_chat.py`只核归档和合成向量；`--full-source`额外只读原EXE/ZoneServer逐窗复核，不读配置或SQL。

实际通过：`python3 -B -m unittest discover -s tests/unit -p test_chat.py -v` 9测试；`python3 -B tools/research_chat.py --full-source`13窗口/3分派/3合成向量；`git diff --check`。测试覆盖长度/编码/NUL/每个截断点/尾字节拒绝、无ACK/拒绝不乱关联、旧epoch/关闭/不重放、ID冲突/防重/限额、消息有界、快照隔离和多人身份。不等于真实发送、拒绝、持久化或恢复通过。

独有产物全在上述跟踪文件，未生成var/t682产物；没有仅留var的必要材料。root集成验收后按里程碑归档提交、核补丁等价、确认停工/干净树后可清理任务树和分支，保留main/集成分支/活跃任务。
