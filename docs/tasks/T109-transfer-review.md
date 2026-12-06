# T109 · 普通3704数量转移独立有限审查

2026-12-07；基线 HEAD `5b312f5d0c0681d4537520460ca00424abdfbe71` 加未提交 T105/T108。独占本报告，未编辑实现、测试、UI、配置或缓存，未提交。已读 CURRENT、CONTRACTS、T102 任务及研究、T105/T108 任务。审查纯意图、session mixin、公共导入/路由/观察/共享发送/移动战斗门禁及相关单元测试；移动中的 UI 接线不在本次范围。

## 发现一：非在线阶段仍可被缓冲85升级成功（root已修，复验通过）

原 `gateway/standalone.py:set_phase` 只失效技能/商店等状态，没有终结 pending inventory。`observe_inventory` 仅按请求缓存 pending 放行。因此一次 transfer 已返回 pending 后，经 `/api/fault` 或收到 `47` 技能失效包进入 reconnecting、ready=False，再收到原源/目标精确后置的两个85，仍发布 confirmed。

两个独立离线复现都得到 `reconnecting confirmed sends 1`。问题不是多发83，而是已失效上下文继续给旧经济请求成功归因。已在发现时通知 root。root 在 `standalone.py:47–48` 增加非 online 时 pending inventory → unconfirmed，保留已终结结果。对同样 fault/47 两条公开入口重跑，均为 `reconnecting unconfirmed sends 1`，迟到权威数量仍按服务器投影。

## 发现二：等待连接锁的旧83在换代后仍写出（后续已修，见末节）

`gateway/standalone.py:482–491` 捕获所有权，却只在 `await client.send(payload)` 返回后检测换代。`gateway/client.py:24–35` 的 `Connection.send` 可能先等待连接锁；取得锁后没有再次检查请求上下文，直接 `writer.write`。heartbeat/其他发送持有锁等待 drain 时，地图转换可使 epoch/world 失效，而已经排队的旧83仍在锁释放后写入原连接。HTTP随后拒绝旧结果不能撤回已写出的经济请求。

用真实 `Connection.send`、真实 `GameClient.send` 配纯内存 writer 复现，网络 audit hook 禁止 connect/bind/getaddrinfo：

1. TransferSession 建立合法3704拆1状态；将 client.zone 替换为 Connection(None, fake_writer, 0, 'zone', fake_trace)，绑定真实 GameClient.send。
2. 持有 `zone.lock`，create_task(transfer)，yield 一次；确认 pending已建立而 writer尚无写入。
3. 调用 `begin_transition(101)`，epoch由1变2、旧world清除，再释放锁。
4. transfer返回“会话已变化”ValueError，但 fake_writer累计1次写入，trace为 `('send', 'zone', 131, 6)`。

这条路径继承已有共享经济发送实现，新 transfer 也可触发。应在连接锁取得后、写包前校验原 epoch/client/world/zone 与未决状态，或等效地取消尚未写出的失效发送；单纯增加 await后的守卫不足。不得改成在新上下文自动重发。本项发现已通知 root。

## 已核对且未另发现具体缺陷的范围

- 新API精确字段、严格整数及bool拒绝在缓存前；source/target完整expected、count、mode、kind参与同ID匹配，不跨move/use_hp/core复用。
- 普通3704零属性、空槽split保留源、merge不超过源和999容量，满目标/不同物品/属性被拒绝，避免服务器交换路径。
- 完整pocket保护无关槽的成员、数量和稳定属性；只有合法duration变化允许。数据副本隔离、终态锁存、两85正反序/重复/回退及full68不能代替ACK符合约定。
- request_lock内重验，pending transfer阻塞移动、攻击、停止、拾取及其他资产/NPC/技能/商店请求；主动转移检查待确认移动和当前combat target。
- 独立补跑 transfer专用16种交错：epoch/client/world/zone分别换代 × send返回/异常/取消/timer，均未改写新world、未中断新上下文，且只调用一次send。这证明返回/计时器隔离，不覆盖上述连接锁写入缺口。

## 离线检查与指纹

Python 3.14.4，全部通过 `python3 -B` 执行，audit hook对 `socket.connect`、`socket.bind`、`socket.getaddrinfo` 直接抛错。无网络、游戏、18800、SQL、console或购买动作。

- 初始 inventory全部单元测试 + economic_send_ownership：47 tests，3.139s，PASS。
- root阶段锁存修复后同一范围：49 tests，3.125s，PASS。
- 独立16交错PASS；fault/47修复前失败、修复后PASS；连接锁旧83复现仍成立。

本报告检查点SHA-256（含root阶段修复，不包含未来修复）：

| 文件 | SHA-256 |
|---|---|
| gateway/inventory_transfer.py | `36456fecb8ce2cdb317799e436ff7007da781a23f9a55d47683f1f279609687e` |
| gateway/inventory_transfer_session.py | `ce83fefc334af1144e9929641d410a052fb0efce2a30c505895a583689622754` |
| gateway/standalone.py | `f76abf259804336a7a39c8519611c661337f4f1022aa5c0694f2119493900b6e` |
| gateway/client.py | `612a02f516ee0684a48f46ea1e0a6cc2b808d73947f085ac0fcd426865eb8ab9` |
| tests/unit/test_inventory_transfer.py | `00562b85ff08c52eab0b3436514bd103979a8b0b057b06dfed18487cfe2b4d46` |
| tests/unit/test_inventory_transfer_session.py | `8c246416686d9652e87e112d0e8bdbf21ad6b732a45290f046cf52ba9feb86c3` |
| tests/unit/test_economic_send_ownership.py | `0e9de1f2c2f01432dfaafbb0ff51dfb7bab7b74f2547fd44ee6d4431e67d2ff0` |

未做默认全回归、浏览器/UI、原Windows、当前部署表复核、真实双85/恢复或数据库serial/落盘验收。8宠/原资产无任何操作；购买授权仍待定，本审查不提供真实经济操作授权。

## T110发送守卫后续独立复验

root显式追加授权本agent独占 `tests/unit/test_queued_gateway_sends.py` 与本报告；不修改共享实现或既有fixture。新测试复用T105/T095纯离线状态，绑定真实 `GameClient.send_guarded` / `send_self_heal_guarded` 和真实 `Connection.send`，内存writer只累计write/abort次数，不保留帧或打印身份。自疗身份固定合成5个零字节，未读账号。

发现二的原 queued83 → begin_transition →释放连接锁复现已转为PASS。transfer83、purchase9D、selfheal98分别覆盖 transition/phase/epoch/world/client/zone 六种换代；18子例均确认旧连接无write、chain不变，其中98的zone替换仍有下列恢复侧缺陷。另有三种有效上下文排队请求各只write一次；fault/47后迟到85仍unconfirmed。专门断言sender确实进入Connection.lock等待，避免仅测试返回值/回调。

新增发现三：`standalone.py` 入图69前后仅检查epoch/client/world/zone，未检查同上下文非online失效。完整屏障已到、69排队期间set_phase(reconnecting)，释放锁仍write69并设置loaded/ready=True。另一独立切点为69已write而drain未结束，set_phase后drain返回同样恢复ready。前者应零写，后者已写无法撤回但不得恢复ready。两个回归均已持久化并通知root。

新增发现四：`skill_session.py:skill_is_current` 只绑定epoch/client/world。98等待Connection.lock时替换client.zone，底层guard正确阻止写出，但异常分支误认旧skill仍当前，finish/recover修改world并abort**替换后的zone**。新回归直接断言replacement.writer.aborts为0，实测为1。应将zone纳入技能上下文及恢复所有权；不能只依赖底层拒绝写入。

后续初跑：5个方法、25个子场景，3处失败（发现三两切点及发现四），其余通过；0.066s，网络audit禁止connect/bind/getaddrinfo。没有访问真实API或套接字。原文件指纹属于上一检查点，后续root修复将另记最终指纹与结果。

本次失败检查点SHA-256：新测试 `d5b95fc2f0ea19f60c2b0bc7de32c1b652deda204580bac76bb69653b7ea32a0`；client.py `9505e700302fdc5f4eba4f694df94f47db9f176587d8cddc2c3c0ad536e7c7c8`；standalone.py `17a565c604efe33266f5957f6e774a5a1862f6b1ece28fc20eb726265f421247`；skill_session.py `5cbee53bf14cea1fbcf59ea2f0d22e3cc5e238a9ae693491b4a46662d025603a`。

## 最终有界复验：四项发现均已修复

root修复后，本agent独立源审并原样重跑持久化回归，未改测试以迁就实现：5个测试方法、25个子场景全部PASS（0.065s）。仍启用禁止connect/bind/getaddrinfo的audit hook，未使用任何真实API或网络。

- `Connection.send` 在取得连接锁后、更新chain或framing前执行guard；83/9D/98失效上下文排队均零write、chain不变，新zone零abort，有效上下文各一次write。
- `entry_generation` 每次非online阶段递增。69在写前和await后同时检查原generation、pet_snapshot实例及完成标记、skills完成和REQUIRED屏障，故排队失效不写，已写后drain期间失效也不恢复ready/loaded。
- `skill_context` 增为epoch/client/world/zone；所有权检查含原zone，recover只abort捕获的zone。旧98被底层guard拒绝后不再改写或关闭替换上下文。
- fault/47导致的pending transfer终态仍锁存unconfirmed，迟到双85不会升级成功。

最终检查点仍为HEAD `5b312f5d0c0681d4537520460ca00424abdfbe71` 加工作树，SHA-256如下；本次只更新报告，测试文件未变。上述离线PASS不延伸为UI、实服或落盘验收。

| 文件 | 最终SHA-256 |
|---|---|
| gateway/client.py | `9505e700302fdc5f4eba4f694df94f47db9f176587d8cddc2c3c0ad536e7c7c8` |
| gateway/standalone.py | `cd1e1c130b75b6350b83f8ad51592fd2eb12042998523643552c512d5fb55497` |
| gateway/skill_session.py | `3b61e85d884571b459807842524b7a8db19548a3b203adc98e2fd87ec1335b7e` |
| tests/unit/test_queued_gateway_sends.py | `d5b95fc2f0ea19f60c2b0bc7de32c1b652deda204580bac76bb69653b7ea32a0` |
