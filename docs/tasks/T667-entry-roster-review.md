# T667 入图宠物名单有限独立复核

日期：2026-12-08。基线：`b6af56f3a4be39d8ff31299cf28fb89bdbfb1c09`，复核其工作区中的 `gateway/standalone.py`、`tests/unit/test_pet_entry_session.py` 与 `tests/fixtures/recalled-pets-entry-059.json`。仅开展离线代码与归档证据复核；未连接实服、操作服务进程、修改 driver 或提交代码。

## 结论与发现

未发现本次改动引入的阻断性问题。以本次 entry 的 owner lifecycle active roster 替代 manager 历史名单是正确修复；generation 检查和写入前 guard 保留了当前会话与宠物代际边界。此结论支持集成该修复，不代表 T664 的完整玩家流程或实服恢复已经通过。

1. **故障与修复相符。** `docs/evidence/t664-root-verification-01.json` 记录 epoch 293、map 059 缺少 69；`t664-before-root-close-01.json` 中 `ready=false`、`phase=transitioning`，宠物与技能快照均完整，7 个宠物均为 `storage=1`，`latest` 仅包含玩家 slot 0。旧代码仍从 `client.character['pets']` 得到已失效的出战 slot，因而永久等待不存在的 actor。新 `_entry_pet_motion_ready()` 从当前 lifecycle 的 `records` 中仅选 `storage=0`，正确允许全部召回后的空 active roster。
2. **空名单不会绕过入图快照屏障。** 调用仍受 `world`、`not loaded`、`pet_snapshot.complete`、技能完整和 `REQUIRED` 全部成立约束。`PetSnapshot.finish()` 仍只在有效 68 解析后执行；缺失或损坏快照不会因 active 集合为空而完成入图。
3. **活跃宠物不能借历史 motion 完成屏障。** slot 转换 `view.slot + 1` 与 `owner_pet_session._active()` 一致。每个 active record 必须存在对应 `latest` 且 generation 一致；manager 空名单也不会减少该要求。lifecycle 的 fresh 67 / 8F 等建立新 generation，owner adapter 同步替换 actor；53 移除的 retired 记录及口袋记录不再参与 active 等待。
4. **写入时再次核查有效。** `_owner_pet_current()` 校验 epoch、client、world、zone 与 entry generation；现有 69 guard 另外保留 `pet_snapshot` 对象及完整性约束，并再次调用新的 roster 检查。`client.Connection.send()` 在持有写锁后、修改 framing 状态及 `writer.write()` 之前同步执行 guard。新测试证明 motion 被移除或 owner context 失效时不发送 69、不置 ready/loaded。写后复查仍然保留。
5. **无额外经济或随机动作。** 改动仅改变现有 69 入图确认的资格判断，未新增召回、召唤、复活、付款或重放动作；全部召回 fixture 的尾包重复不会再次发 69。

## Fixture 真实性与脚手架边界

- 实际核对 `docs/evidence/t664-core-return-actual01/transition-packets.ndjson` 中 epoch 293 的归档：fixture 内 66、43、7 个 67、68、44 全部逐包相同。
- 7 个 67 也与关闭前状态中的 `world.pets[*].record_hex` 一致；68、44、CE 与该状态的 `world.initial_sections` 一致。CE 是公开状态截面中的包体证据，不宣称存在于上述 raw 抓包文件。
- 4A、46 与 `transition-entry-fixture.json` 相同。fixture 的 `source` 已明确说明它们是早先 transition fixture 的测试脚手架，不是本次 raw 包。
- opcode 集合仅为 `43/44/46/4A/66/67/68/CE`，没有认证／登录请求或票据包。角色名和游戏资产数值仍是正常游戏数据，非脱敏空数据。
- 测试继承 `test_standalone` 的临时 WEB/RUNTIME，059 的 `world.json` 从临时 synthetic 111 地图复制。它验证的是屏障行为，不验证实际 059 碰撞、画面、移动反馈或网络恢复；未写入仓库 web 地图。

## 定向离线验证

使用 `python3 -B`，通过 `unittest` 仅加载：

- `test_pet_entry_session`：包含新增的全部召回、manager 空但实际 active、motion guard 失效、owner context guard 失效四项。
- `test_owner_pet_session`。
- `test_pet_lifecycle`。
- `test_standalone.SessionTests.test_real_map_transfer_resets_every_entry_section`。

结果：**58 tests，OK（0.167s）**。没有运行全量默认测试，没有写 Python bytecode cache。

局限：两个新增的“waiting for write lock”测试通过替换 `send_guarded` 在实际 guard 调用前改变状态，验证拒写条件；它们未建立真实 socket 写锁竞争。真实 transport 的 guard 位置已通过源码复核，当前没有证据要求扩大为额外并发研究。修复部署后的正常入图、服务器权威移动结果及恢复闭环由主任务继续验收，保留 T664 原始失败记录。

## 交付边界

本子任务仅新增本文件。未修改待审实现、fixture、测试、CURRENT/CONTRACTS 或 T666 driver；未访问网络或实服，未启动／停止服务进程，未清理分支或 worktree。复核完成后停止，等待主 agent 验收。
