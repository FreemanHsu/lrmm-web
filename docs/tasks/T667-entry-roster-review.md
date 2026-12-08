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

## 追加复核：旧测试夹具与 68 契约

主 agent 报告首次全默认运行 5432 项、225.818s、退出 1，发现旧 `test_owner_pet_dispatch` 仍期待 manager 名单中的未枚举宠物，以及两个 `test_queued_gateway_sends` 入图夹具没有建立当前 owner context。本节仅独立复核随后对这两个测试文件的调整，不把首次默认运行记为通过，也不替代第二次默认结果。

**结论：三处测试调整符合已有协议契约，未发现以修改夹具掩盖实现缺陷的情况。**

- `docs/research/core-entry-barrier.md` 的既有结论明确：正常当前连接的 67 枚举先于 68，合法 68 是枚举完成屏障，本身不含宠物数量；0 条 67 亦合法。manager 历史 roster 不是额外数量承诺。原测试删除一个有效 67、继续提供合法 68，却要求依据 manager 名单等待，并在 68 后补该 67 才完成；这不是现有正常入图枚举契约。不能把这种人为丢包模型升级为对陈旧 manager 名单的硬依赖。
- 调整后的 `test_complete_sections_still_require_current_active_motion` 先保留真实已枚举的 `0:2`，仅移除对应 `latest[3]`，断言快照已完成但 ready/69 仍阻塞，再恢复同一 generation 的 motion 后完成。它继续检验有依据的 active actor 必须就绪，不再断言一个无当前 67 依据的槽一定存在。相邻的缺 68 屏障、初始冲突 67 和前屏障控制拒绝测试没有被删除或弱化。
- 两个 queued entry 测试本来就直接构造 synthetic world、手工完成 PetSnapshot 与 REQUIRED。`fixture()` 将原 synthetic zone 换为真实 `Connection`＋内存 writer 后，新增 `reset_owner_pet_entry()` 将 owner context 绑定到这个最终 zone，等效于补上正常 66 路径执行的初始化。没有绕过、替换或放松被测 guard。该 fixture 无真实已枚举的活跃宠物，重置为空 lifecycle 与其合成 entry 相符。
- 排队测试仍明确检查任务未结束且 `Connection.lock._waiters` 存在；失效后 writer 写入次数为 0、framing chain 不变、ready/loaded 为 false。drain 测试仍等待实际 `writer.drain` 入口，验证失效前已写 1 次、失效后不能恢复 ready/loaded。这补充了前述新增 wrapper 测试未单独建立真实写锁竞争的覆盖边界，但仍为无网络内存传输测试。

独立执行仅这三项变更测试，`python3 -B`：**3 tests，OK（0.039s）**。主 agent 报告的 25 项相关通过作为其回归记录，本子任务未重复运行该整组或全默认。

## 交付边界

本子任务仅新增本文件。未修改待审实现、fixture、测试、CURRENT/CONTRACTS 或 T666 driver；未访问网络或实服，未启动／停止服务进程，未清理分支或 worktree。复核完成后停止，等待主 agent 验收。
