# T406 成长分配独立只读审查

2026-12-07；审查目标 HEAD `ce4f4db`，范围为 T400–404 合约、T403 集成、growth intent/session、Standalone 实际接线、B6/B8 投影、GrowthUI/LiveConnection/共享门禁及相关测试。仅新增本文；没有生产代码、git、实服 API、浏览器、SQL、配置、凭据、进程或缓存改动。复用 root 已报告的 default 3294 Python 与 allJS 通过结果，不重复全量回归。

## 发现：P2 切图时丢失最新未决加点收据

位置：`gateway/growth_session.py:109–114`，关联 `invalidate_growth():61–72` 与 `gateway/standalone.py:249–255`。

`StandaloneBridge.begin_transition()` 先增加 epoch 并将 world 置空，再通过 `set_phase('transitioning')` 调用 `invalidate_growth()`。此时 `_finish_growth()` 虽然把原 receipt 变成 `unconfirmed`，但 `_growth_owned()` 已为 false，因此没有更新 `last_growth_operation`/`_last_growth_character`。随后 `invalidate_growth()` 清除当前 reservation，新 entry 又清空 `growth_requests`，最新不明收据便不能在 snapshot 中恢复。

若上一笔曾 confirmed，则 `reset_shop_purchase_entry()` 反而把**更早的成功操作**作为 `prior_session` 返回；若此前没有操作，则返回 null。服务器强制切图或直接新 66 均可经过这个生产路径，并不要求 UI 在 pending 时允许玩家移动。实际属性没有被回滚或伪造，也没有自动重发 BB；问题是最近操作的不明结果被丢弃，重入后的玩家提示可能展示旧成功记录。

已执行离线复现，使用现有 `GrowthSessionTests` fixture 的真实 `StandaloneBridge`、Connection 写锁与 packet dispatcher，只有 writer/资源与临时 runtime 使用既有测试替身：

1. 提交 request_id=`growth`，送入自由点 3→2 的 BC，得到 confirmed。
2. 按当前 expected 再提交 request_id=`second`，保持 pending。
3. `await bridge.on_packet(b'\xb0', 2000)`。
4. 用 `tests/fixtures/transition-entry-fixture.json` 的正常 entry_packets（跳过 67，与现有 fixture 一致）完成入图。

实际输出：

```text
after transition: pending receipt= unconfirmed last ID= growth visible= None
reentry: ready= True prior receipt request_id= growth status= confirmed prior_session= True
```

期望重入后的 prior receipt 是 `second / unconfirmed`。最小修复方向：在撤销仍由自身持有的 reservation 时保存终态历史，即使 epoch/world 已被生命周期切换；继续保留发布事件、恢复连接和写入当前 world 的严格 context 门禁。也可在 `begin_transition()` 失效旧 context 前显式终结该操作，但须覆盖直接 66 与同类退出顺序。新增定向测试应走真实 `on_packet(B0)`/新 entry，不仅手动先 invalidate 再更换 context；验证未知记录保留、旧 timer 不发布到新 world、无额外 BB。

可直接复用的复现命令（预修复断言故意验证错误结果；修复回归应断言 `second/unconfirmed`）：

```sh
.venv/bin/python -B - <<'PY'
import sys, asyncio, json
from copy import deepcopy
sys.path.insert(0, 'tests/unit')
from test_growth_session import GrowthSessionTests
import _paths

async def check():
    t = GrowthSessionTests()
    await t.asyncSetUp()
    try:
        await t.submit()
        await t.receive(t.bc(points=2))
        expected = {k: deepcopy(t.b.world['player'][k])
                    for k in ('level', 'free_points', 'stats')}
        await t.submit(request_id='second', expected=expected)
        pending = t.b.growth_pending
        await t.b.on_packet(b'\xb0', 2000)
        fixture = json.loads((_paths.ROOT /
            'tests/fixtures/transition-entry-fixture.json').read_text())
        for body in fixture['entry_packets']:
            body = bytes.fromhex(body)
            if body[0] == 0x67:
                continue
            await t.b.on_packet(body, 2001)
        assert pending['receipt']['result']['status'] == 'unconfirmed'
        assert t.b.ready
        assert t.result()['request_id'] == 'growth'  # BUG: expected 'second'
        assert t.result()['status'] == 'confirmed'  # BUG: expected 'unconfirmed'
        assert t.result()['prior_session'] is True
        print('Reproduced: new unknown receipt replaced by older confirmed history')
    finally:
        await t.asyncTearDown()
asyncio.run(check())
PY
```

按 root 追加要求对照 Equipment 的相同继承处理：`_finish_equipment()` 在 `self.equipment_pending is operation` 时即保存 last receipt，没有额外 `_equipment_owned()` 条件；`_publish_equipment()` 和 invalidate 中事件发布仍各自要求当前/拥有的 context。因此其对应历史保存分支没有本次 Growth 新增条件导致的问题。此处只做相邻实现对照，未扩展为 Equipment 全面审查。

## 其它重点检查

未发现其它达到可复现正确性问题门槛的项：严格四枚举 BB 与 expected 校验；请求缓存和单次发送；Connection 锁内 guard 重新取接收序号并检查完整前像；BC 先于 drain 异常或 timeout 的终态保持；timeout/conflict 不重放并仅恢复当前拥有的 zone；自己 B6/B8 即便同值也使当前发送后的 pending 冲突；B8 无 budget 且 u64 使用字符串；UI SSE/snapshot 收据优先于迟 HTTP、epoch/generation/eventID 隔离和共享 gate 的单向 busy 依赖。

现有生命周期测试 `test_reentry_history_readonly_and_stale_timer_cannot_publish` 先执行 invalidate 再增加 generation，未覆盖上述生产切图的 epoch/world 先失效顺序，因此不能排除此发现。本文的复现不是实服分配、真实升级或持久化保存验收；该限制沿用 T403/T404。

## 修复复核：P2 已解决

root 随后在当前工作区修改 `invalidate_growth()`：仅当 `self.growth_pending is operation` 时，把已经终结的 receipt 与角色名保存到 last history，再清除 reservation。`_publish_growth()`、invalidate 的事件发布及 `_recover_growth()` 原 context 门禁均保留；通用 `_finish_growth()` 的旧 timer 限制未放宽。审查确认这覆盖上述生产切图顺序，也不会使旧 callback 覆盖已替换的 pending。

root 新增 `test_transition_retains_latest_unknown_not_older_confirmed_history`，通过真实 API/BC/B0/全 entry 路径验证第二笔 unconfirmed 保留、旧 epoch 收据不发布成新 epoch 事件、prior_session 返回第二笔、旧操作终结调用不覆盖新 entry 或追加发送。本审查独立执行该单项回归通过：

```sh
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest \
  test_growth_integration.GrowthIntegrationTests.test_transition_retains_latest_unknown_not_older_confirmed_history -v
```

root 报告本次 48 项成长测试通过，未重复执行其完整组合。本审查不修改生产代码/测试，修复由 root 持有；截至此复核，无剩余已确认的成长正确性发现。
