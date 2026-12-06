# T019 通用 NPC 集成有限独立复核

日期：2026-12-06。基线 HEAD `081fe823711906cd70847b462ed9523b562c35d4` 加冻结的未提交集成。只读检查公共代码，只新增本报告；没有提交、修改测试/总状态、登录游戏、访问 Chrome、实服、控制台或缓存。Python 测试用临时目录和内存假 transport；Node 用最小 DOM 桩，不是真浏览器验收。

结论：发现两项 P2 集成问题。第一项允许身份变化前的旧 revision 在资源恢复后继续发送已开放的传送分支；第二项使迟到 HTTP 错误覆盖更新的对话状态提示。现有 46 项测试通过并不能覆盖这两个序列。建议修复后针对同样序列复验，再进入新 NPC 实服验收。

## F1：同索引 NPC 身份替换没有立即废弃旧会话（P2）

位置：`gateway/standalone.py:109–111`、`175–178`、`320–325`、`352`。

收到 `0x6a/0x6b/0x6c` 时直接用新实体覆盖同 key；只有 `0x6d` 才调用 `invalidate_npc`。因此 resource 暂时变化不会关闭已显示菜单，也不会把旧 pending 转为不确定。请求/接收检查只比较此刻的 resource，无法识别中途已经失效的身份。

独立复现（真实 `api_post`、`on_packet`，仅 transport 为内存桩）：

1. 当前地图057，实体 `5:3/resource283/cell[11,11]`，角色稳定在 `[10,10]`。调用通用 open；注入包含选项 ID2 的 A7，记录 revision1。
2. 注入同 key 的合法15字节实体包，资源改295；再注入同 key 资源283。没有注入移除包。
3. 用第一步保留的 revision1 提交 choice2。网关接受，结果 `pending`，发送列表为 `a603000100`、`a603000200`。中间没有新开窗请求。

另在 resource281 的 pending 期间执行 `281→295→281→旧A7`，结果为 `received`、dialog重新激活、未 abort。已收到菜单的同样替换则完全保留旧 dialog/revision。

实体替换包构造为：

```python
bytes([0x6a]) + struct.pack('<HH', (5 << 13) | (3 << 3), (resource << 5) | 5) + bytes([0, 11, 11]) + bytes(7)
```

修复建议：在覆盖当前实体之前比较旧/新身份；相关 NPC 的 resource/kind/index 身份发生变化时立即调用失效逻辑。已有菜单关闭并提升 revision；pending 保留不确定性、重同步且不重发。后续 resource 恢复也不得恢复旧 revision。重复广播同身份应保持正常，不应只按对象引用变化误判。

边界：本轮证明网关可接受该合法包序列及旧传送意图，未证明当前实服会在无移除包的情况下替换 NPC；没有发送任何真实传送或经济操作。

## F2：同 epoch 的迟到 HTTP 错误覆盖更新的对话状态（P2）

位置：`web/npc-ui.js:15–18`、`31–35`。

`run()` 的有效性仅看 generation/epoch；`npc_session` 权威事件不更新 generation 或单独的操作版本。开窗请求尚在等待 HTTP 时，A7/SSE 可以先到，之后旧 HTTP 的网络错误仍满足 valid，从而把“已收到NPC对话”覆盖为旧错误。相同 epoch 中别的页面或 legacy 入口产生新对话也有相同问题。

独立 Node 序列：构造 NpcUI 和未完成的 `live.post` Promise；`ui.run(()=>ui.open())`；投递 `npc_session/received`（正文 `NEW MENU`）；随后 reject 旧 Promise，错误为 `OLD HTTP FAILURE`。

实测输出：

```text
before = 已收到NPC对话；请选择可用选项或关闭。
after  = OLD HTTP FAILURE
dialog = NEW MENU
```

正文未被旧 HTTP 覆盖，也未直接重复发送游戏包，但当前权威会话与提示矛盾，可能诱导用户重新打开。建议记录提交 request_id 和操作/状态版本；权威事件已推进到当前或更新会话后，旧 HTTP catch 不再修改状态。忙碌锁的释放与状态提示的覆盖应分开处理，避免简单递增 generation 后遗留 busy=true。

同一 Node 桩另测 `phase=reconnecting` 后拒绝旧 HTTP：状态保留“连接变化，对话已失效”，dialog隐藏、busy=false，此跨 phase 隔离通过。

## 请求互斥与去重检查

独立序列把第一次 NPC send 阻塞在 Event 上，同时排队同 ID 打开和背包请求，再释放 send：仅一个 A6，两次 NPC 调用返回同一 pending 结果，背包请求被拒绝且 inventory_intent未建立。NPC pending 期间移动/攻击/拾取的拒绝另由现有集成测试覆盖。

锁已占用时排队 open，然后换 epoch/新 DialogSession 再释放锁：旧调用拒绝，零游戏包，新 pending为空。

原始选项ID与revision检查：当前策略281/295没有开放后续项；283仅choice2。纯协议保留ID256/零ID/重复ID，状态模块拒绝过期/歧义选项；现有测试均通过。未按文本批准新分支。

## 关闭与迟到回复检查

旧 close 在 request_lock 上排队，此间用状态模块建立 request_id=new 的新菜单，再释放锁：旧 close被拒绝，新菜单保留；无额外游戏包。现有 pending关闭→A7 用例通过，pending仍被保留至回复，返回 closed且不重开。没有构造或发送choice0。

## epoch、发送 await 与超时检查

独立 send 桩成功返回前更换 epoch/client/DialogSession：旧 HTTP被拒绝，新 flow未修改，未 abort新连接。已有测试另覆盖 send抛错后换代。

legacy开窗→收到菜单→选择2后执行 `begin_transition`，再等待旧3秒超时任务：新epoch2的 flow不变、uncertain=false、未 abort。现有超时测试确认未收到A7时转unconfirmed、冻结旧会话并重同步，只发送一次，不重发。

## NPC距离与移动时钟检查

独立冻结 `standalone.now`，角色 cell和target不同，map clock分别设为 `0xfffffff0` 与 `0x20`，deadline均为 `0x10`：前者拒绝、零包，后者通过、一包，32位回绕的截止判断符合预期。当前身份/可见/距离重检在锁内；资源失效缺口另见F1。未在真实网络延迟下校准地图时钟误差。

## legacy传送路径检查

离线地图057的283：`/api/teleporter choice1`→A7选项2→`choice2`，恰好发送 `a603000100` 和 `a603000200`；重复choice2在pending期间被拒绝。随后切图的旧超时不伤新epoch。这里只确认旧免费传送意图的适配与隔离；没有验证真实地图交接，也未扩大281的收费分支或其他283选项。

## F3归因与测试结果

F3解析只发布编号/参数和中性提示，不调用 DialogSession.receive/expire。现有 `f30900012a00` 用例确认 NPC pending保留，未当作拒绝或成功ACK。

已执行：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_npc*.py' -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_dialogs.py' -v
```

结果：29项NPC协议/集成、17项纯状态，全部通过。另执行本文所述独立 Python 与 Node 内存序列；未新增测试文件。没有运行 Chrome版 `test_npc_ui.py`，没有将 DOM桩结果表述为浏览器通过。

## 冻结代码指纹

SHA256：

```text
7e1f040de8489446b48b417cc86e657b14bbbbc3e641efd299a74073466b4726 gateway/entry.py
5abbafae9990a86144718d3a15c5fa694bc76876a7fdf3b18524ba34d8216d05 gateway/npc.py
2dadb8e45b8907fc4d01310ad26c7cab503678bef31dba7dce370dc27758735a gateway/dialogs.py
58ba1a3fa0b70c3295949029fe3aea2ba1850be8d74f49e3ab8dfb9b1f3566aa gateway/npc_policy.py
6d4c2184f9e7c230f2dc9962cd75c8af3a98854c1c2bdaff28b6d629ee7d13b2 gateway/standalone.py
08ba192a746fff3bf62695c25fb6f543883b644620682162ce68bfb4dd6d29ce web/npc-ui.js
a18506c1d2f74eb59d7655725ee77a82e81a37c5b8902387909525d51c53af41 web/live-connection.js
ae5d7fc11b8a9e89ae25eaef977440153a5f8559a7f990278b1c4775591a5941 web/world-player.js
7670748e3637a2e4df74a447dfbe996398c5d892ebae20fa1d7987450949be5b web/index.html
```

已读T019任务、T018状态契约、CURRENT、CONTRACTS、NPC研究及当前相关diff。当前部署匹配与旧实服证据依任务输入接受，没有重新访问远端。此次为有限集成复核，不是完整NPC功能验收。

## 首次限定修复复验（2026-12-06）

仅复验F1/F2，主agent重新冻结公共代码；仍只写本报告，没有Chrome、实服或代码修改。

### F1复验：已关闭

独立重跑最初283传送序列：open→A7/revision1→同key资源283→295→283→旧revision1/choice2。现在dialog为null，旧选择被拒绝，内存transport仅有 `a603000100`。pending期间的相同替换后再注入A7，dialog仍null、uncertain=true、abort=true，仍只有一个A6。覆盖前的身份比较有效阻止资源恢复后复用旧菜单。

### F2复验：同请求已修，更新会话覆盖边界仍存在

独立Node最小DOM桩捕获open实际生成的request_id，先投递该ID的received再拒绝HTTP Promise：提示保留“已收到NPC对话”，正文保留，busy=false。同请求的原问题已修复；新增回归也确认真实未收到回执的错误仍可见、close完成后晚错误不覆盖、旧epoch finally不解锁新操作。

原F2还包括“同epoch其他页面产生更新菜单”的情形，该边界仍复现：旧open尚待HTTP结果，先投递request_id=`other-tab-newer`的received，然后拒绝旧HTTP Promise。结果仍为正文`NEW MENU`、状态`OLD HTTP FAILURE`。其实际触发可以是旧请求已在网关被验证拒绝（因此没有pending/receipt），但错误HTTP迟到；另一页面随后已成功打开新菜单。当前receipt只识别同request_id，没有检查旧调用等待期间是否已有更新会话。

此残留仅为提示归属问题，不是重复A6或旧菜单覆盖。若要求原F2所述全部同epoch旧HTTP隔离，需要再记录提交时的会话版本，并在权威新会话推进后阻止旧错误写入当前提示；仍可在没有更新会话时显示真实验证错误。F2因此暂记为部分关闭，未将较窄同请求回归冒充全部修复。

### 复验执行与指纹

执行 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_npc_session.py' -v`：12项通过；`node tests/js/test_npc_ui.js`：通过。另执行上面两组独立Python/Node序列，没有新增测试文件。

```text
1780ab1fa9b9893e15f54b0ffeefa91f2db5572ee76d7331376a34a5d24b18c9 gateway/standalone.py
0553c33a778016c01a1699d5c2697a439f3393d52d2dadbd62482609a42b1708 web/npc-ui.js
3f6d283c8b4a7c45893e32c0a07e1e7a4a30111437d5d3d8323dc6af1773b5ec tests/unit/test_npc_session.py
bc01f6dde1a92caf6e8be67416f6bf3e9a2422d2df8a3393d1cf1f075381e23a tests/js/test_npc_ui.js
```

## 第二次限定修复复验（2026-12-06）

仅检查F2剩余的“旧请求无receipt、同epoch其他页面新菜单、旧HTTP迟到错误”边界。`NpcUI.run`现捕获stateVersion；每个npc_session推进版本，catch仅在版本未变时更新提示，finally仍独立按generation/epoch释放busy。

使用实际NpcUI构造函数与最小DOM桩，重新执行与首次复验完全相同的跨请求序列：open的Promise未完成→收到`other-tab-newer/received`和`NEW MENU`→reject旧Promise为`OLD HTTP FAILURE`。结果：提示保留“已收到NPC对话；请选择可用选项或关闭。”，正文`NEW MENU`保留，busy=false，独立断言通过。`node tests/js/test_npc_ui.js`新增跨请求回归及原有用例全部通过。

F2剩余边界已关闭；结合首次限定复验，原F1/F2两项均已关闭。此结论只涉及这两项修复，未扩大为浏览器或实服验收。仍未修改公共代码或测试。

本次SHA256：

```text
bea534bfd93211246d065f6e8b75bd86dce0283a85880401b8525cc3ebf373e6 web/npc-ui.js
2900475da0c7522711dba6eff0d5391a122c47b3b88d326f771617efd618614c tests/js/test_npc_ui.js
```
