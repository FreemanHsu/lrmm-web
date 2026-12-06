# T112：NPC 与普通拾取取消及迟到发送复核

状态：root 生产修复后独立源审与原样回归通过，待 root 最终归档验收。

## 范围与环境

- 2026-12-07，Darwin / Python 3.14.4，工作目录 `/Users/jun/Repos/lrmm-web`。
- HEAD `5b312f5d0c0681d4537520460ca00424abdfbe71`，包含 root 未提交的 guard/transfer 集成；实际审查工作树，不以 HEAD 替代。
- 修复前 SHA-256：`gateway/standalone.py` = `cd1e1c130b75b6350b83f8ad51592fd2eb12042998523643552c512d5fb55497`；`gateway/client.py` = `9505e700302fdc5f4eba4f694df94f47db9f176587d8cddc2c3c0ad536e7c7c8`。
- 本任务仅新增 `tests/unit/test_npc_pickup_cancellation.py` 与本文；无生产/公共旧测试改动，无提交。
- 已读 README、CONTRACTS、CURRENT、standalone 相关发送/观察路径、client guarded 发送、既有 standalone/economic-send/queued-send 测试及 NPC/DialogSession 测试。
- 全部离线，真实 `Connection.send` / `GameClient.send_guarded` 配纯内存 writer；复用现有合成地图夹具，禁止 asyncio 建连/监听。未登录、未访问 18800、未操作角色/SQL/凭据/system.dat/生成资源。

## 复现命令与修复前结果

```sh
.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc_pickup_cancellation.py -v
```

首轮 5 个测试方法，共 53 个 subtest 场景，0.143 秒；6 个 subtest 失败。每次事件等待和任务回收均有 1 秒边界，计时器在测试中直接推进，不等待实时时钟，不重发。

| 场景 | 数量 | 修复前结果 |
|---|---:|---|
| NPC/普通拾取，写锁排队中或 write 后 drain 中取消 | 4 | 全失败：abort=0、ready 保持 true、timer 尚未建立 |
| NPC A7 或普通拾取 own87/86 先到，send 后 success/error/cancel | 9 | 7 通过；own87/86 后 drain OSError 两例错误 abort=1 |
| 旧 drain success/error/cancel，分别替换 epoch/client/world/zone | 24 | 全通过，无世界/对话状态变更或断开新连接 |
| 写锁排队后分别替换 epoch/client/world/zone | 8 | 全通过，不 write、不改变 chain、不 abort |
| 已发请求的 timer 运行前分别替换 epoch/client/world/zone | 8 | 全通过，无状态变更或断开新连接 |

终态测试另直接推进可能残留的计时器，验证终态不会在迟到 timer 中重新触发恢复。所有请求每次至多一次 write；只计数，不保留传输帧。

## 已确认缺陷与最小建议

1. `npc_action` 和普通 `/api/pickup` 的 await 只捕获 OSError/ProtocolError/TimeoutError。取消抛出的 `CancelledError` 不经过恢复，发送后的 timer 也尚未注册。NPC 的 `flow.pending` 和普通拾取的 `world.pickup_pending` 保留，ready 仍为 true；无回复时后续请求持续被未决状态阻塞。write 前排队取消和 write 后 drain 取消均可复现。
   - 最小建议：捕获 `CancelledError`，仍属于原 epoch/client/world/zone/flow 且本操作仍 pending 时才转 uncertain/触发自己的恢复，最后保留 `CancelledError` 重抛，不发送重试。
   - NPC 可复用 `flow.expire(request_id)`，其只处理匹配 pending，能保持 A7 终态。普通拾取无公开 operation 状态，不要求引入新 API 或纯状态模块；恢复期间不能提前开放新拾取归属窗口。
2. 普通拾取先收到本人 87 或唯一请求的 86，pending 已清除；随后同一发送 drain 抛 OSError，现有 except 仅判断上下文仍归属，仍调用 reconcile。该行为丢弃已明确终结的正常会话、制造多余重连。
   - 最小建议：发送错误/取消恢复前，除完整上下文归属外，还须确认本次 pickup pending 仍存在；收到终态后不再次恢复。

本测试不把普通拾取 own87 当作完整经济双证，仅验证该协议分支已结束 pending 的事实；NPC A7 也仅为 received，不表示服务业务成功。

## 没有发现缺陷的边界与保留范围

现有 guard 已阻止旧 NPC/81 在锁内真正写出；epoch/client/world/zone 任一替换后的迟到发送完成、失败、取消及 timer 均没有误伤新上下文。不能据此省略取消清理，也无需扩大重构。

未做实服断线、实际 HTTP handler 生命周期、原客户端对照或自然网络故障测试；测试覆盖的是有界可达的 asyncio 取消/发送顺序。真实系统整体能力与运行网关加载版本不由本任务变更。

## Root 修复后的独立复核

2026-12-07，HEAD `114536a21653a76ed8b975baad83a0c57c0f5bbb` 后未提交工作树。只读核验 root 的生产变更，测试文件原样保留；本阶段仅补本报告。

修复后 SHA-256：

- `gateway/standalone.py`：`29d5e5bbd69172e0a59717bdc5ed818031d7d9f0b76e1d14c04236aea43fc07c`
- `gateway/client.py`：`9505e700302fdc5f4eba4f694df94f47db9f176587d8cddc2c3c0ad536e7c7c8`
- `tests/unit/test_npc_pickup_cancellation.py`：`1718d2163dc704d04bfe959a75a474311a87401f2e5c544053dbd4c4db88b94d`

原命令独立复跑：**5 个方法 / 53 个 subtest 全部通过，0.151 秒，OK**。原 6 个失败场景均已转通过，无测试预期修改。

源审确认：NPC 发送异常现在包含 CancelledError，恢复先核验 epoch/client/world/zone/flow；`flow.expire(request_id)` 只消费本 pending，A7 已终结时不降级。普通拾取也捕获取消，完整上下文仍归属且本 pending 尚在时才恢复；pending 已由 87/86 消除后不再恢复。两条路径均在清理后重抛取消，旧上下文取消不影响新会话，也未引入重发。普通拾取终态后的 `sent: true` 沿用 API 发送结果语义，不代表新增经济确认。

本轮目标范围内未发现新的具体缺陷。以上仍为离线验证，不扩展为实服或长期运行验收。
