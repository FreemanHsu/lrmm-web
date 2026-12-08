# T727 · 火球协议/界面边界独立复核

状态：已交付并停止；只读代码，独占本报告文件；代码基线65d3b4b。目标为在实服前发现实际会导致误确认/误扣血/重复发送/错误目标的缺陷，不能以泛化建议扩大任务。

必读CURRENT/CONTRACTS末T723–725与T724静止entry补充、T722契约、T723与T725交付、gateway/fireball_intent.py/skill_cast.py/skill_packet_capture.py/client.py、web/fireball-ui.js/quickbar-integration.js，按需world-player接线与对应专项。根已实际只读核20配置且退出，Chrome03仅合成12检查，尚未真实火球。T724共享会话正在独立树实现，本任务不读/改未交付session，不将缺后端接线当已有bug。

检查纯意图相邻MP/99/未知与冲突语义、默认脱敏及可信hint、client零尾/zone/writeguard、UI收据/旧上下文/F1/取消/目标换代与静止entry，指出能具体复现的缺口及影响；若有疑问给最小现有代码复现或证据，不改产品/测试期望。可运行约定现有专项、临时复现放自己var/t727-review且记录完整位置；不跑完整默认/浏览器/联网/SQL/游戏，不读凭据、不改共享cache，不spawn。

只写本文件，不git提交，root会归档；结果需基线/检查范围/实际运行/发现严重度和代码位置/未覆盖/产物；完成后停止。无问题也不得宣称完整验收，session/真实结果另审。

## 独立复核交付 · 2026-12-08

状态：限定离线复核完成，未发现可复现缺陷；不是完整火球验收。实际读取代码基线 `65d3b4b837bc741cae61c6dfdd405c54269c94c8`，主库 `/Users/jun/Repos/lrmm-web`。只修改本报告，不提交；由 root 集成。本任务没有读取 T724 未交付 session，也没有把待接 API/生产 hook 当作现有产品缺陷。

### 检查范围与事实

已读 CURRENT、CONTRACTS 最后固定火球接口及静止 entry 补充、T722 契约、T723/T725 交付；直接检查 `gateway/fireball_intent.py`、`skill_cast.py`、`skill_packet_capture.py`、`client.py` 与 `web/fireball-ui.js`、`quickbar-integration.js`。按依赖读取现有专项、`world-player.js` 的 sync/event/共享门禁/初始化、`gameplay-ui.js` 的关闭与目标选择接线、`skill-ui.js`、`quickbar-ui.js`、`live-connection.js` 的相关刷新路径和正常 HTML。

- 纯意图：`Fireball.observe_owner_stats/observe_alarm/observe_target_state` 用单一序列水位；自然恢复推进相邻 MP 基准，恰好扣65才取证；无关/旧序列不能补 ACK，非法新输入原子失败。成功99与 MP 双证即可确认，不等待怪物 HP；同代死亡只作辅助证据。2..8 只在无扣费/成功证据时 rejected；已有证据为 conflict；0/9/14/未知为 unconfirmed。成功后冲突保留首个 damage，失败尾不读取，终态锁定。
- 编码与 capture：`skill_cast.fireball_request/fireball_damage_alarm` 固定8/lv5→kind4、裸 id 0..1023、11B零尾；严格整数与8B99结构。通用99/9A仍不公开尾值。`skill_packet_capture.skill_capture` 默认清零全部99尾；可信整数 level5 仅对角色→怪物 skill8/result1保留伤害。独立枚举全部256种 result 证实失败/未知尾不因 hint 泄漏，98不进入 capture。
- sender：`client.py:411–435` 闭包忽略私有身份，复用捕获 zone/identity 的生命周期守卫；`Connection.send` 在真实写锁内重新核查后才更新封装/写包。独立排队后替换 zone、identity、identity_zone、closed 四种情形均零新增 frame；取消零写包；transport 异常变为固定 `Fireball send failed`，`__context__` 和 `__cause__` 均为空。
- UI：`fireball-ui.js:46–68` 核当前已学等级/能力/MP/权威主人静止、怪物代际和范围；真实静止6A/B只在 target/deadline同时缺失时接受，主人不套此例外。预览绑定上下文、目标三字段与 MP，取消零 POST；发送锁防重复。`fireball-ui.js:71–125` 只接匹配收据，终态不被迟到 HTTP/SSE 覆盖，旧 epoch/stream/map/owner隔离。死亡/移除/同id换代允许旧收据作为历史，但不扣新目标 HP；数值快照不补 ACK，组件无 HP/MP 写入。
- 正常入口：`quickbar-integration.js:41–48` 火球快捷项只打开面板和 `select()`，不调用 confirm/post；公共 gate 与 fireball 自己的 gate 都要通过。`world-player.js:402–419` 共享门禁没有把自身 busy 递归作为 fireball gate；关闭 I 面板调用取消，F1来源只允许当前支持的8lv5。现有 quickbar 专项覆盖 F键、焦点/重复键保护与零游戏请求。

### 发现与严重度

**无达到可复现缺陷标准的发现，未提出产品修补。** 上述代码位置是已检查边界，不是缺陷定位。不因构造畸形、生产路径无法产生的孤立状态扩张任务，也不重复 T722 原程序研究或已有浏览器证据。

### 实际执行

全部为合成离线输入，无跳过、无失败：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B -m unittest test_fireball_codec test_fireball_intent test_fireball_client test_skill_cast test_skill_packet_capture -q
node tests/js/test_fireball_ui.js
node tests/js/test_quickbar_integration.js
node tests/js/test_quickbar_ui.js
```

结果：Python **60项通过**；FireballUI **25项通过**；quickbar integration 与 quickbar UI 各自整份专项通过。另执行下面内联独立探针：**19项通过**，其中本次定义4项（sender换代测试含4个子场景），另15项是 unittest 自动发现导入的既有 `ClientSelfHealTests`；不是19项新增测试。该夹具将 account 和 Connection.open 全部替换为合成值/内存连接，不访问真实配置或网络。没有运行完整默认或浏览器。

独立探针原文归档在本报告，未创建临时脚本或其它 var 产物；从仓库根可直接复现：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -B - <<'PY'
import _paths
import asyncio
import struct
import unittest
import client
from test_client_selfheal import ClientSelfHealTests as Fixture
from skill_packet_capture import skill_capture

class BoundaryReview(unittest.IsolatedAsyncioTestCase):
    asyncSetUp = Fixture.asyncSetUp
    asyncTearDown = Fixture.asyncTearDown
    open = Fixture.open
    new_client = Fixture.new_client
    launch = Fixture.launch

    async def test_queued_sender_context_revocation(self):
        for change in ('zone', 'identity', 'identity_zone', 'closed'):
            with self.subTest(change=change):
                c, z, _, _ = await self.launch()
                count = len(z.writer.frames)
                await z.lock.acquire()
                pending = asyncio.create_task(c.send_fireball_guarded(17, lambda: True))
                await asyncio.wait_for(z.heal_started.wait(), 1)
                if change == 'zone': c.zone = None
                elif change == 'identity': c._self_heal_identity = b'NEW!!'
                elif change == 'identity_zone': c._self_heal_zone = None
                else: c._closed = True
                z.lock.release()
                with self.assertRaises(client.ProtocolError): await pending
                self.assertEqual(len(z.writer.frames), count)

    async def test_transport_error_context_redacted(self):
        c, z, _, _ = await self.launch()
        z.heal_error = RuntimeError('synthetic-private-marker')
        try:
            await c.send_fireball_guarded(17, lambda: True)
        except client.ProtocolError as error:
            self.assertEqual(str(error), 'Fireball send failed')
            self.assertIsNone(error.__context__)
            self.assertIsNone(error.__cause__)
        else:
            self.fail('expected redacted error')

    async def test_cancel_while_queued_never_writes(self):
        c, z, _, _ = await self.launch()
        count = len(z.writer.frames)
        await z.lock.acquire()
        pending = asyncio.create_task(c.send_fireball_guarded(17, lambda: True))
        await asyncio.wait_for(z.heal_started.wait(), 1)
        pending.cancel()
        with self.assertRaises(asyncio.CancelledError): await pending
        z.lock.release()
        self.assertEqual(len(z.writer.frames), count)

    def test_capture_all_results_default_and_trusted_hint(self):
        for result in range(256):
            raw = struct.pack('<BHBHH', 0x99, (3 << 13) | (4 << 10) | 17, result, 8, 0xabcd)
            default = bytes.fromhex(skill_capture(raw)['data'])
            hinted = bytes.fromhex(skill_capture(raw, fireball_level=5)['data'])
            self.assertEqual(default[6:], bytes(2))
            self.assertEqual(hinted[6:], raw[6:] if result == 1 else bytes(2))

unittest.main(verbosity=2)
PY
```

### 未覆盖、失败解释与产物

未检查 T724 未交付 session 或其实际 RX hook、request lock、cooldown、受信任 hint 来源、99伤害一次投影与目标换代控制；这些仍需集成时独审。未验证真实账号施放、成功/拒绝/随机0或14、致死结算、未知窗口恢复、资产持久化、资源轨迹或 Windows 对照；既有 T726/Chrome03仅引用交付背景，不冒充本任务实证。

本次业务/测试无失败。running-summary工具最初两次标题参数格式被拒绝，按工具定义修正后成功，不涉及产品执行。独立内联探针导入测试类导致额外发现15项既有离线专项，已如实单列，未为此重跑或派生新任务。

唯一修改和可复现材料均在 `docs/tasks/T727-fireball-contract-review.md`；无独有 var、无提交、无产品/测试/公共记录改动。未读取凭据、未操作联网/SQL/游戏/配置/共享cache/其它var，未使用浏览器、未spawn。交付后停止，等待root集成。
