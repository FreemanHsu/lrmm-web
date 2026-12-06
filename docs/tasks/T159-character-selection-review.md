# T159 玩家选角主接线独立离线复核

状态：下列指纹工作树的限定离线复核通过，发现经 root 修正后独立复验；只待 root 验收，不是实服选角验收。

## 范围与来源

- 起始 HEAD：`0c491d3e4c813c17f541015456f69c5c129f8465`，审查此 HEAD 上未提交工作树。
- 已读 `docs/CURRENT.md`、`docs/CONTRACTS.md` 末尾 T156–T158、`gateway/client.py`、`gateway/character_selection_session.py`、`gateway/standalone.py`、`web/live-connection.js`、`web/character-selection-ui.js`、`web/world-player.js`、`web/index.html` 及相对基线 diff。
- 本任务只写本文与 `tests/unit/test_character_selection_review.py`、`tests/js/test_character_selection_review.js`；不改生产源码、公共测试、配置，不 commit。
- 所有验证使用离线状态模型、内存 StreamReader、假 writer、假 HTTP promise；没有打开 socket、浏览器、游戏、SQL，也没有读取账号配置或原目录。

## 初次发现及原失败保留

### R1：选择完成时取消半帧 Manager 读取

初始 `GameClient._select_on_manager` 在正常选择返回的 finally 中取消 `manager.recv(90)`。真实 `Connection.recv` 先消费 3 字节头，再读取包体；选择若发生在二者之间，后续同 Manager 的 06 等待从包体开始读，破坏帧边界。

最小复现：实际 Connection 配内存 reader，只喂合法 09 的 3 字节头；确认已经开始等待 5 字节包体后完成选择；在唯一 06 write/drain 时再喂 09 包体和合法 06 响应。初次执行 `python3 -m unittest discover -s tests/unit -p test_character_selection_review.py -v` 为 **ERROR**，`manager.recv` 抛 `ProtocolError: Oversized frame`，未进入 Zone。不是服务端故障推测，也不依赖真实网络时序。

root 后续改为将未完成读取移交给 06 响应循环，仅在失败/退出时取消。独立新增竞争测试同时要求移交的未知 05 被拒绝，不能通过旧 06 等待循环丢弃未知状态。

### R2：退出 HTTP 与 SSE 顺序、替换 stream、输入冻结

初始 `LiveConnection.disconnect` 仅 await POST 后 close，不主动投影已确认 offline：HTTP 成功可能早于 SSE offline 处理，close 又使旧事件队列无效，选角面板和登录按钮无法保证恢复。另一个旧 logout HTTP 在新的 attach/connect 后返回仍会 close 新 stream；等待 HTTP 时 ready 仍为 true。

独立 `node tests/js/test_character_selection_review.js` 首次 **0/3 PASS**：

- 无 SSE 的明确 logout 成功，没有 phase offline。
- 新 generation=1 建立后，旧 HTTP 返回错误推进 generation=2 并关闭新 source。
- logout await 期间 ready 仍 true。

root 已接收发现并修改 transport 及页面；完整最终结果见下面复验记录，不抹去原失败。

补测发现：只在 disconnect 开始置 ready=false 仍不足。之前 `sync(ready:true)` 已进入 await onState，退出 HTTP 正在等待时若水合返回，旧 sync 会重新置 ready=true。新增第 4 组 JS 精确复现，首次结果 **3/4 PASS**，已反馈 root。需要使旧 stream/水合的 generation/valid 失效，而不只是改变一个布尔值。

### R3：过期选角取消与 09 总边界

静态反馈：选角取消原使用 `/api/logout {}`，没有身份边界，旧标签的过期取消可能关闭另一标签的新会话；建议仅新选角取消携 epoch/selection_id 并在锁内重验，保留旧空 body 兼容。

静态反馈：正常移交 pending receive 后，06 等待阶段也必须继续严格校验和限制 09；不能把未读完的未知包丢弃，也不能通过反复 09 永久延长等待。

root 新增 `/api/characters/cancel {epoch,selection_id}` 并在同一 logout 锁内验证 lobby，保留普通 logout 兼容；09 计数跨选择/06 移交保留，总上限 64。再次审查发现专用 cancel 的 JSON `null` 被透传为 `logout(selection_guard=None)`，与普通 logout 的默认值混淆，绕过全部身份验证。新增第 3 个 Python 用真实 route/logout 加内存对象复现：首次 **2/3 PASS**，`ValueError not raised`，已反馈 root。对象使用 `StandaloneBridge.__new__`，不初始化运行目录/日志。

新公开 `transport.last_close` 静态复核仅含 attempt epoch、完整关闭布尔值与 login/manager/zone 白名单 roles；仅当前 client 的 finally 写入，无配置或认证字段。该摘要不等于真实服务端已落盘或资产确认。

## 已确认的离线约束

- 新登录只接受严格 `{select_character:true}`，空对象仍走配置角色；仅显式 selector 停在同一 Manager 列表，不为点击重新认证。
- `select_character` 在 request_lock 内核对严格 epoch/selection_id/slot/name、client、phase、desired 和同一 future；重复提交不能再次完成 future。旧 finally 不能清除替换 lobby。
- 自动恢复以原 slot/name 精确匹配；同名异槽、原槽改名或缺失均拒绝，不默认回退。手动登录/退出清固定身份。
- 后端选角/登录/退出共用请求锁；前端明确发送只标 submitted、未确认错误锁存 uncertain，不靠本地状态宣称已经入图。
- attach 只读配置并恢复 SSE/state，不 POST login；SSE selection 要求当前 epoch；UI 本身还防旧 selection_id、迟到 HTTP 和替换状态。
- index 加载独立 UI 模块早于 world-player，并有选角与刷新入口；原普通登录入口仍保留。

## 复验记录

初始已有检查：22 个 selection session Python、6 个客户端选择 Python、20 组 CharacterSelectionUI JS、既有 `test_live_connection.js` 均通过。它们未覆盖 R1/R2，不能以这些通过代替边界检查。

修正中的独立复验：半帧/未知通知 Python 2/2 通过；退出 JS 曾为 2/3 通过（当时尚缺 await 前 readiness 撤销）。这些中间结果保留，不代表最终冻结。

最终针对下列指纹重新执行：独立 Python **3/3 PASS**，独立 JS **4/4 PASS**；既有 session **22/22 PASS**、client selection **6/6 PASS**、UI **20 组 PASS**、既有 LiveConnection 脚本 PASS；`git diff --check` PASS。root 的全量/集成检查由 root 单独记录，本文不冒充执行了全量测试。

R1 修正保留完整未完成读取，且严格 09 解析和累计 64 上限跨 06 交接；R2 修正退出开始 close 撤销旧 stream/generation，再 await HTTP，只当前 generation 的成功回复投影 offline，旧回复返回 false，不清新页面；R3 专用路由拒绝 null/非 dict，锁内检查当前 lobby 身份，UI 取消传固定 epoch/selection_id。未发现仍阻塞本次限定离线验收的问题。

最终审查源指纹（SHA-256；HEAD 仍 `0c491d3e4c813c17f541015456f69c5c129f8465`）：

| 源文件 | SHA-256 |
| --- | --- |
| gateway/client.py | cf7b601860a0403cd3b76ac05a50b3e2523e13dddae3882233413ce41dc7fcc5 |
| gateway/character_selection_session.py | bdec6a2d93b8290a7689613c0d14635571fbc2faa83d98e7bcf58a82bc42698e |
| gateway/standalone.py | 2954a9507e0fac343524530244596542adffe255a3a1114b85fb29fd41f3e40c |
| web/live-connection.js | 515ffa11933ba95adcb68ca94c2038b8148b25be2b5b50433058716355585b47 |
| web/character-selection-ui.js | f25abb9be93d641a466ae87de2bee6eba368cad9033e4fb786b6ba7ad7ee3e68 |
| web/world-player.js | 6773b23788a99db7dd21763f409218b92c46c4ced927a3c91ba84474d2448fa3 |
| web/index.html | 5a9f2e0f7705b603eff457927113234bf3416b87cdf8166c95adb741acc50b54 |

## 未验证边界

未真实认证、选角、发送 06 或进入 Zone；未验证真实多标签/浏览器 SSE 调度、实际 90 秒等待、服务器拒绝、真实网络分片/断线或存档持久性。未创建/删除角色、发送 05、消耗资产或查询 SQL。离线测试中的“进入 Zone”只由假 `_open` 抛出 `ReachedZone` 哨兵证明执行到入口，绝不是服务器入图证明。全角色/所有职业、Windows 原版对照与完整可玩流程仍未验收。
