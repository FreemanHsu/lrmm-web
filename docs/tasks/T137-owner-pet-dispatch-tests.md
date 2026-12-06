# T137 主人宠物 dispatcher 离线回归（待主验收）

日期：2026-12-07。基线分支 `codex/1707-complete-client`，HEAD `54ca64ec5907e8f9b9691648f8935f90f71c3827`，叠加 root 同目录未提交 T135 接线及其他已分派任务改动。本任务仅修改 `tests/unit/test_core_session.py`，新增 `tests/unit/test_owner_pet_dispatch.py` 和本记录；已阅读但未改 `test_pet_snapshot.py`。无 commit、实服连接、网络请求、凭据读取或原始 source 修改。

## 基线检查

已阅读 CURRENT、CONTRACTS 末尾 T133/T134/T136、T135 任务单、OwnerPetSession、standalone 的 on_packet/pickup_core，以及指定旧测试。执行：

```sh
PYTHONPATH=tests/unit .venv/bin/python -m unittest test_core_session test_pet_snapshot test_owner_pet_session test_standalone
```

结果：60 tests，9 errors、1 failure。均位于旧 CoreSession：它直接手写 `world.pets`，缺少 `from_lifecycle` 所需真实生命周期；旧 91 测试还假设未实现删除而必须全量重同步。其它指定模块通过。

## 修改与覆盖

- CoreSession 保留已有 synthetic world/transport 框架，在 entry reset 后将历史原始 67 经实际 `on_packet` 路由建立 lifecycle，再结束快照；不直接写 lifecycle records。原双证、拒绝、并发锁、超时和旧发送边界断言保留。
- 将旧 91 测试改为完整有效上下文下删除指定 pocket，active motion 保持、快照仍有效、无需 abort；新增 core pending 收到 91 时先投影真实删除，再 unconfirmed/resync，迟到 67/87 不倒填确认。
- 新增 12 项实际 StandaloneBridge dispatcher 测试：历史 `transition-entry-fixture.json` 完整 66/67/68 入图回放；68 屏障前不发 69；所有必需节完成仍须预期 active 67；初始冲突 67 与未完成屏障的控制包拒绝且宠物状态原子不变。
- 53 撤 active actor、取消对应 pending 成员但不伪造 ACK；retired BD 后 8E 得到更新后的 pocket view，8F 创建新 generation/fresh motion，origin 不变，不合成 67。BC/BD 仅改变宠物派生字段，不覆盖 player 或当前 actor 路线/预算。
- 普通 91 仅删除同号 pocket；90 仅 pet_notice，不确认或拒绝核心 intent；phase 非 online 后缓冲包锁存至新 66；epoch/client/world/zone/entry_generation 任一旧归属都不能写主人宠物状态。
- 转换过的 pocket 可作为核心基线，转换及 admission 期间将 67 parser 替换为抛错断言，证明该路径无需伪造 67。已有槽原始 67 与本人 87 仍不足，新空槽完整 67 才补足双证。另以 wraps 观察器断言只将 `pet_entry(original_67)` 传给 CorePickup，BC/BD/90 不提供核心证据。

## 新离线验证

首轮新增测试后，指定五模块 72 tests 通过。补充原始 67 观察器断言后，扩展命令曾误写不存在的模块名 `test_core_lifecycle`：104 个真实测试通过，另有 1 个 loader error；随后更正为仓库实际模块 `test_core_lifecycle_baseline`，最终执行：

```sh
PYTHONPATH=tests/unit .venv/bin/python -m unittest test_core_session test_owner_pet_dispatch test_pet_snapshot test_owner_pet_session test_standalone test_core_pickup test_core_lifecycle_baseline test_core_recovery_probe
git diff --check -- tests/unit/test_core_session.py tests/unit/test_owner_pet_dispatch.py
```

结果：116 tests，3.287s，OK；diff whitespace 检查通过。环境为本地 `.venv` Python 3.14.4，地图使用有界合成 fixture、传输为内存 fake client，测试不连接服务器。未发现须修改生产代码的问题。最终测试后记录 SHA256：

| 文件 | SHA256 |
| --- | --- |
| gateway/standalone.py | `07f7bb9e6a12842d259202206823b3326a0b96659ec223ba227f21fdec3a58f4` |
| gateway/owner_pet_session.py | `92b824a3279b22fbd60385abcf0d17a9f851de881770ee164f89a1dec4be2925` |
| gateway/core_pickup.py | `550a374a4cbc092154752c66cd6866774007d6f08e95203e0c82756ff5e367ec` |
| tests/unit/test_core_session.py | `44e9791c6423012dc3a6a760f01c0210d2f827358eebc6f676e79108a3b23a5e` |
| tests/unit/test_owner_pet_dispatch.py | `1e55d256f875217af1363ed46aa1d15cec66d6c276537a3d8bfa103ee64cccb3` |
| tests/fixtures/transition-entry-fixture.json | `9b192ebc74e1170fdf9e6636de2db47b38c0617c94200c9655f16c80904ac919` |
| tests/fixtures/entry-packets.json | `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a` |

## 未验证范围

历史 entry fixture 是既有证据的此次离线回放，53/8E/8F/BC/BD/90/91 和新增核心为合成向量，不能当作新实服管理/获取结果。未测试真实召唤收回发送、服务器经济归因、存档、SSE/浏览器表现、完整全仓矩阵或线上进程加载；这些仍由 root 分别验收。仅待主验收，不宣称整体任务完成。
