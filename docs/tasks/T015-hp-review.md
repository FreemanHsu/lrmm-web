# T015 普通 HP 药水集成独立复核

日期：2026-12-06。结论：**发现 6 项需修复的集成问题，当前不建议直接进入药水实服验收**。没有发现跨类型 request_id 复用会重复发送，或仅宠物 HP/仅数量事件就确认药水的路径。满 HP 仍允许使用且明确提示消耗，是已批准规则，不列为问题。

## 范围与指纹

只读审查主工作树，HEAD `790c3f9d00246ccf81dd30a1192778debfe65ac1` 加未提交集成；macOS、Python 3、Node，全部验证离线。读取 CONTRACTS、CURRENT、T011 研究、T013 契约及 standalone/consumables/inventory_ops/gameplay-ui/index，并沿实际事件链检查 live-connection/client/bridge。仅新建本报告；未修改代码、测试或其它文档，未启动 Chrome/网关、未登录实服、未改 DB、未消费物品。

审查时 SHA-256：

| 文件 | SHA-256 |
| --- | --- |
| gateway/standalone.py | afd27e25362234c59b9511246741819842add1054c7bbd23c3b22d8a52259f73 |
| gateway/consumables.py | de98c87fc8344a614d6ed49a1185132855b9a32631d34d8a98ba6179512b0f5d |
| gateway/inventory_ops.py | f504f5e244d982349b1ec927a3533646aa64796061da16b64e6c37848f3066ea |
| web/gameplay-ui.js | b9b653ddc69c056111e10034ab42399e53e500ec513276c4b8fb7bfef79f12df |
| web/live-connection.js | 6081fa435507e78fc7930bd5ed4e4c63e94b6442542ed84559c4ac073d32e890 |
| web/index.html | 41c400d679aec8838631071f993598a5d6a261b86217e99bca841b038e23ce19 |

以下行号均属于上述指纹。

## 发现

### 1. P2：旧连接发送结束后没有核验归属，会误中断新连接

位置：`gateway/standalone.py:289–299`，尤其异常分支 292；`reconcile_inventory` 254–257；换代清空 55–57、81–82。

触发顺序：请求 A 在 epoch 1 建 pending 并进入 `await client.send()` → 发送仍挂起时连接/地图换代，epoch 2 清空旧 intent/ID 表并建立新 client → 旧 send 抛 OSError → 异常分支对当前 self 调用 reconcile，令新会话 ready=False 并 abort 新 client，随后查旧 ID 引发 KeyError。若旧 send 正常结束，299 也会因旧 ID 已清空而 KeyError。`request_lock` 不保护 run_session/begin_transition，因此锁不能消除此竞态。

离线复现使用现有 `HpSessionTests.asyncSetUp`；将 send 替换为 Event 控制的协程，记录 payload 后等待；挂起时将 epoch 加 1、清空 intent/requests、替换为带独立 abort 记录器的新 client；放开 send 并抛 OSError。输出：`KeyError ['new client'] False`。只发送一次，但新连接被旧请求错误终止。

建议：发送前捕获 epoch、client、operation 与独立结果对象；成功、异常、取消所有 await 返回路径先校验归属。旧请求只返回旧请求的未确认/已换代结果，不能读取新 ID 表或改变新连接；reconcile 应绑定所属 client/epoch。增加上述双分支回归。

### 2. P2：已确认消耗被迟到 HTTP pending 文案覆盖

位置：`web/gameplay-ui.js:81–86`；相同旧模式也在 88–95。

触发顺序：药水 POST 仍在等待 HTTP → SSE 先收到数量/HP，inventory_operation confirmed 清空选择并显示已消耗 1 瓶 → 先前序列化的 HTTP pending 才到 → epoch/generation 未变化，86 将文案改回“等待服务器生命值和数量确认”。此时 world 的操作状态实际仍是 confirmed，按钮可重新选择使用；误导用户认为消费未完成。

Node 直接加载实际 GameplayUI，使用延迟 Promise 代替 post，先调用真实 `event({type:'inventory_operation',operation:{kind:'use_hp',status:'confirmed'}})` 再 resolve `{status:'pending'}`，得到 confirmed 文案被 pending 覆写，world status 仍为 confirmed。

建议：记录本次 request_id；HTTP 回调仅在该 ID 仍是当前操作且当前状态仍 pending 时更新提示，或只让权威操作事件/快照负责结果文案。同样保护移动入口。不要仅依赖 epoch/generation，因为同会话跨通道乱序是本例关键。

### 3. P2：旧会话 HTTP 失败通过通用 run 写入新会话

位置：`web/gameplay-ui.js:22`、24、81–85。

触发顺序：旧 useHp 的 post 挂起 → clear/sync 递增 generation、清 busy，重建新会话 → 旧 HTTP reject → useHp 的成功分支 guard 不会执行 → run.catch 无条件覆盖新 battle-status，finally 无条件把 busy=false。若新会话此时另有异步操作，旧 finally 还会清掉新操作的忙状态。

Node 以真实 run/useHp、延迟拒绝 Promise 复现：等待期间切 epoch/generation，设新状态文案，随后 reject `old session error`；最终显示旧错误。

建议：用单独的会话/操作 token 保护 catch 和 finally 的 UI 写入及 busy 所有权。不要简单复用会在攻击/拾取函数内部递增的 generation 做统一判定，以免正常操作无法释放 busy。增加旧失败与新请求同时挂起的回归。

### 4. P2：缺少死亡、未知或不一致 HP 状态的发送前校验

位置：`gateway/standalone.py:279–280`；`web/gameplay-ui.js:109`。

T013 明确由集成层承担死亡/未知 HP 校验，但当前在验证物品后直接发 84，完全不读 player.hp/max_hp。使用现有离线 fixture，每次重新 setUp 并设置 `(hp,max_hp)` 为 `(0,1000)`、`(None,1000)`、`(1001,1000)`、`(1,0)`，全部返回 pending 并发送 `841203`。死亡时服务器按已研究路径静默拒绝，最终网页会触发不必要的未知结果重登；未知/不一致快照则不应被当作可用状态。

建议：在 request_lock 内校验当前 epoch 的 hp/max_hp 严格整数及 u16 域，max_hp>0、hp>0、hp<=max_hp；UI 同步禁用并说明原因，服务端必须独立校验。`hp>max_hp` 是“不一致快照保护”，不是声称原版存在这种使用限制。**保留 hp==max_hp（包括 65535/65535）允许使用**，不得把本建议误实现为满 HP 拦截。

### 5. P2：发送阶段不受三秒未确认恢复期限保护

位置：`gateway/standalone.py:290–298`；底层 `gateway/client.py:23–34`。

pending 在 send 前建立，但 expire 在 `await send` 返回后才创建；底层 writer.drain 没有发送期限。若 drain 持续等待，或等待 Connection.lock，经济 request_lock 持续占用，三秒恢复完全未启动。协议读循环继续有数据时，不能依赖读超时一定终止发送。

离线用 Event 阻塞 mock send，等待 3.1 秒：`status pending; timer tasks 0; request lock True; aborted False`。此时字节可能已经写入，属于结果不确定，不能按未发送处理或自动再发。

建议：为整个发送/确认过程设置有界期限，包含发送 await；在归属仍有效时按 unconfirmed 保持资产保护并对所属连接重同步。取消/超时均不得自动重发。与发现 1 一起设计，避免旧超时触发新会话恢复。

### 6. P2：新增系统提示在浏览器事件过滤层被丢弃

位置：`web/live-connection.js:71`；生产者 `gateway/standalone.py:167–168`，消费者 `web/gameplay-ui.js:32`。

网关已把已知 `f3050000` 转为 system_message，GameplayUI 也有显示分支，但 LiveConnection 的白名单没有 system_message，实际永远传不到 UI。Node 调用实际 `LiveConnection.event`，ready=true、当前 epoch、递增 ID 的 system_message，onEvent 收到 0 次。地图使用限制因此只能看到后续超时，新增提示功能未生效。

建议：加入事件白名单并验证当前 epoch 正常显示、旧 epoch 丢弃；保持提示“不替代消耗确认”的语义，不因此释放资产锁或判定拒绝。

## 已验证的保护与边界

- use_hp/move 共用同一 request_lock、intent、ID 表；去重比较包含 kind，两个方向跨类型同 ID 均拒绝；同 ID 同 payload 不再次发送，达到 256 上限不驱逐历史。epoch 在锁内复查。
- HP intent pending 在 send 前登记；普通发送 OSError 按 unconfirmed 而非未消耗处理；确认超时后不自动重发。问题限于上述 await 期间换代/发送阻塞边界。
- 角色 BD index 10 才进入 HP 观察器，BC 必须角色 kind=3；宠物 HP 不完成药水。HP/数量任意先后均可确认，单独任一半不确认；源槽/全量不变继续 pending；最后一瓶清槽、重复数量包替换不重复扣减。
- 相关代码没有 HP 乐观增加或药水乐观扣减。confirmed 表示同时观察到恰减 1 与角色 HP 同步；无事务 ID，不能证明 HP 变化完全由该药水导致。未把自然回复/战斗并发下净增量当作精确因果。
- 新背包操作拒绝 pickup_pending，拾取拒绝 inventory_intent；不确定操作经 reconcile 使 ready=False。未开放装备写操作。拾取自身已有超时清 pending 机制的全面重设计不在本次范围。
- SSE 层会拒绝旧 epoch 事件；useHp 的成功 HTTP 回调有 epoch/generation guard，但不能解决发现 2/3。严格式 epoch 类型检查尚不完整：Python 相等比较可能接受 1.0/True 与 1；它不绕过不同数值 epoch 的隔离，本次不单列为实质消费漏洞。

## 执行记录与局限

执行以下离线测试，全部通过：

```text
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_hp_session.py' -v       # 6
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_consumables.py' -v      # 14
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_inventory_session.py' -v # 5
```

额外复现均通过命令 stdin 执行，无新增测试文件：Python 复用 HpSessionTests 的 mock 客户端与临时目录；Node vm 加载实际 JS，通过延迟 Promise 控制事件顺序。未连接游戏或本地运行网关，不读取账户配置值。已向主 agent 即时报告问题；测试通过不代表上述竞态已被覆盖。

尚未验证真实药水包顺序、真实 drain/换代时序、地图拒绝提示实包、实际消耗/重登持久化或完整浏览器布局。报告只证明离线控制流与合成事件结果，修复后应补相应集成回归，再由主 agent 单独安排真实验收。

## 修复短复核 · 2026-12-06

主 agent 修复后重新冻结公共代码。本轮仅复核上述 6 项原触发路径及新增回归，**6 项均可关闭；本次有限范围内未发现仍需阻塞的原问题**。前文发现及初审结论保留为历史，不代表下面修复指纹的当前状态。

| 原发现 | 关闭依据 |
| --- | --- |
| 1：旧 send 误中断新连接 | 发送前捕获 epoch/client；成功及 OSError/ProtocolError/TimeoutError 返回路径先校验归属，旧请求抛明确 ValueError，不读新 ID 表、不 reconcile 新连接。新增失败与成功换代测试均通过。 |
| 2：HTTP pending 覆盖 confirmed | useHp/moveInventory 在更新 pending 文案前检查同 request_id 当前已是终态的情况；原“同会话 SSE confirmed 先于 HTTP pending”触发路径在两个入口均不再写提示，新增 JS 回归通过。 |
| 3：旧 run catch/finally 污染新会话 | run 捕获 world 对象与 epoch，catch/finally 仅在二者仍相同时写 UI 或释放 busy；新增测试同时验证新会话提示不被旧错误覆盖、新 busy 不被旧 finally 清除。 |
| 4：死亡/未知/不一致 HP 缺校验 | 网关在锁内检查严格整数与 `0<hp<=max_hp<=65535`，UI 也按该有效范围禁用。无效状态测试不发包；现有 65535/65535 满 HP 使用测试继续通过，未改变批准的满 HP 消耗规则。 |
| 5：发送阶段无期限 | send 使用 asyncio.wait_for(...,3)，超时归入 unconfirmed 并只对仍所属的会话恢复；阻塞 mock 发送在外部 4 秒期限内返回，触发 abort 且只有一次发包。确认阶段另有 3 秒期限，因此最坏总期限并非统一 3 秒，但原无界等待已消除。 |
| 6：system_message 被过滤 | LiveConnection 事件白名单已加入 system_message；新增 JS 回归确认当前 epoch 的提示可到达 GameplayUI 上游回调。旧 epoch 仍经过原有统一过滤，未新增绕过路径。 |

本轮运行：`test_hp_session.py` 10 项、`test_inventory_session.py` 5 项全部通过；`node tests/js/test_inventory_ui.js` 通过。只读查看实现与测试；仅追加本报告，没有修改公共代码。未重跑未变动的纯 consumables 测试，未进行联网、真实浏览器或消费验收。

复核时 SHA-256：

```text
b31a12af545d35b35e3329aff4142399fdb0cfedb9a7cf2c48034e863265310c  gateway/standalone.py
965f1cc8f5956fc175e04b0ded4c524bc28ca73a7fff58d18f06773d3bd614cd  web/gameplay-ui.js
7cbf53f7a4174e7434359240578681c6dba3b78935846721047cb4156bcb152c  web/live-connection.js
9bf0bb5c2c863af52d269259542d0f59be4cc681b418366e42f1cc58dbd2ff88  tests/unit/test_hp_session.py
a90741a2fa1d9f6d3f8ae72283ce97b894c4eb06c5fd418c0bd13c10859d5961  tests/js/test_inventory_ui.js
```

关闭结论仅针对已报告的六个具体触发路径，不升级为全面并发正确性或实服药水验收声明；原报告的实服、持久化及无事务 ID 归因局限仍适用。公共代码冻结可解除。
