# T1796 F1 普通药资格与死亡现场离线审查

日期：2026-12-11。审查原基线 `22546c3b95321d43e4fa5b93491af143606b80af`。只读取冻结文件和源码，使用合成 JS 探针；没有 HTTP、浏览器、实服操作、服务或缓存变更，也没有提交。原现场文件保持原样。

## 结论与因果边界

旧客户端确有独立缺口：普通角色药的 F 键入口复用 `selfEvasionGate → allocationSharedGate`，即使角色存活、攻击 HTTP 已完成，只要 `world.combat.target` 仍存在就拒绝。离线探针把冻结存活状态的目标设为合成已确认目标，即可重现“请先停止移动、战斗或拾取”；去掉目标则通过。这是产品资格门缺陷，并不证明现场那次 F1 已在角色存活时被浏览器接收。

现场可证唯一用药是 MP3705：槽21从2到1，MP13到15，收到 **BD + 85** 双证。三个冻结状态都是同一 epoch1019 的累计状态，`zone:send:132`（0x84）始终为1，同一个已确认 MP 操作被保留，不能把它解释成三次用药。HP3704槽19数量始终为2，没有新增 HP 用药证据。

冻结记录不含 keydown、焦点、快捷栏页、当时成员选择、F1 接收时间或浏览器 HTTP 发起时间。不能断言 F1 发出了请求，也不能区分当时按键未被接收、客户端资格拒绝、服务器写前拒绝。死亡后 HP0/status1 及选择清理本身是正确保护，不应默认改选角色或继续发送。

## 冻结包时序

完整提取值、原始 hex 与9个输入文件 SHA256 见 `audit.json`；提取程序为 `audit.js`。其 `received_ms` 是网关接收时钟，不能直接当作浏览器按键时间。

| 事件 | received_ms | 可证内容 |
| --- | ---: | --- |
| MP BD | 2411846827.907458 | MP13 |
| MP BD | 2411848242.461 | MP15 |
| 背包85 | 2411848244.455291 | 槽21，MP3705，余量1 |
| HP BD | 2412298287.698625 | HP64 |
| HP BD | 2412299990.008875 | HP49 |
| HP BD | 2412301688.967875 | HP33 |
| HP BD | 2412303399.382041 | HP17 |
| HP BD | 2412305110.267625 | HP3 |
| HP BD | 2412306810.779583 | HP0 |
| MP BD | 2412306812.730125 | MP0 |
| 角色6e | 2412306815.660041 | status1 |

HP17至HP0约3411.398ms。该间隔不能用于推断 F1 接收顺序或归因工具耗时。最终快照的 combat.target 已为空，不代表死亡前没有攻击；累计日志及 combat events 保留角色与目标间攻击事件。现有 packets 文件是接收侧记录，不含原始 TX0x84 或浏览器请求。

## 精确资格链

1. `web/quickbar-ui.js:118`：仅接收 F1–F10，按当前快捷栏页寻址；默认已处理、重复、组合输入、修饰键、可编辑或 INPUT/TEXTAREA/SELECT 焦点均拒绝。接受后以 `function-key` 来源调用适配器。
2. `web/quickbar-integration.js`：识别支持的直接用药项目；冻结当前世界、epoch、连接代次、成员进入代次及选择修订。必须恰好选中一名当前成员，身份代次匹配，角色存活，状态和完整属性一致，物品源/数量/配置完整，冷却已知且结束。空选择不能退回角色。
3. 旧 `gate()` 一律使用技能门，持续 combat.target 会拒绝普通角色药。`live.pending.size` 也拒绝等待移动确认；仅本地动画还在移动、但 ACK 已完成则不因此拒绝。实际攻击 HTTP busy 与不明请求仍须阻止。
4. `GameplayUI.useStat` 重新核对选中物品、存活、配置、经济操作、世界与连接身份。`game.run` 会先置 busy 并 paint，随后执行最终 beforeDispatch；本补丁在该最后窗口再次核对攻击/移动请求门，且不以本次 run 自己的 busy 锁死自己。
5. 既有用药 flight、攻击未知、经济/技能/装备/存储互斥及底层 movementUncertain 仍生效。HTTP 不明不自动清锁，不自动重发；精确当前请求的源物品与属性双证才确认。

## 服务器与宠物边界

`gateway/stat_item_session.py:29–79` 的角色 `use_stat_inventory/stat_item_writable` 检查请求与epoch、去重、配置、业务互斥、完整快照、源物品、死亡、消耗状态及冷却。`gateway/standalone.py` 的经济发送最终调用该 writable 校验。该角色药链没有 combat.target、motion pending 或 position_valid/position_requires_resync 位置 taint 禁用条件，因此无需放宽服务器。

宠物药不同：`gateway/pet_stat_session.py:51` 的 `_pet_stat_idle` 明确拒绝 pending movement 或 combat.target；`PetStatItemUI` 的选择和确认也有自己的 gate。本修复只给冻结唯一角色药 F 键请求使用新门，宠物药、技能和指针预览保留原门；没有只放开首门却绕过下游资格。

## 已交付的最小补丁

本代理修改：

- `web/quickbar-integration.js`：`gate(ownerConsumable=false)` 分流；只有有效冻结、非宠物、target3 的直接药请求使用 `worldPreview.quickbarConsumableGate`，缺接口时失败关闭；`directState` 对角色增加 pending/movingPost/movementUncertain/attackFlight/attackUncertain 检查，使每次冻结比对及最终发前检查都生效。
- `tests/js/test_quickbar_member_item.js`：旧纯适配器夹具补齐新角色门接口，映射到既有严格 stub；原断言未删减。
- `tests/js/test_quickbar_combat_item.js`：新增30组合成检查，抽取实际生产 shared gate，使用实际 GameplayUI run/useStat 最终发送链及合成 deferred transport。

主代理独占并实现 `web/world-player.js` 依赖：allocationSharedGate 的 `ordinaryStatOwner` 只豁免 combat.target，新 `quickbarConsumableGate` 保留所有技能预览、经济、移动 pending/unknown 与攻击 flight/unknown。该文件未由本代理编辑，测时 SHA 记入 manifest。主代理负责接入默认脚本。

新增测试覆盖：HP17持续战斗一次发送；技能/宠物仍拒；缺接口失败关闭；11种业务与请求门；死亡/无选择/多选择/过期身份/空源/换世界；选择阶段源和HP漂移；**game.run paint 阶段分别注入5种攻击/移动请求门，最终零POST且无本次用药残留锁**；冷却结束不自动发送；ACK完成仍播放移动可用药；未知用药HTTP保留锁、重复F键不重发。适配器同步返回“已请求”不是服务器发送或成功证明，最终零发送断言以实际 sender 调用及本地拒绝消息验证。

## 验证与交还

`node docs/evidence/t1796-hp-key-failure/audit.js` 的输出保留在 `audit.json`，其中旧基线失败门是合成可复现证据。早期新测试曾因测试用 unknown token 缺少 owner 身份导致 fixture TypeError，补全合成 token 后通过，未为此修改产品行为。

最终原始输出：`final-regressions.log`；命令与退出码：`final-regressions.json`。以下7个文件全部退出0：

- `node tests/js/test_quickbar_combat_item.js` — 30组。
- `node tests/js/test_quickbar_member_item.js` — 296项。
- `node tests/js/test_quickbar_item_dispatch.js`
- `node tests/js/test_quickbar_integration.js`
- `node tests/js/test_quickbar_ui.js`
- `node tests/js/test_stat_item_ui.js`
- `node tests/js/test_delayed_consumable_ui.js`

`node --check web/quickbar-integration.js` 与本代理3个源码/测试文件的 `git diff --check` 通过。主代理另行复验新增30组、member296、dispatch、stat UI、petstat24并通过。全部是离线验证，不代替本补丁的实页用药验收。

产品/测试文件已交还主代理并停止写入。仅本 evidence 目录继续收尾。SHA256 见 `manifest.json`；日志 SHA256 为 `a65efe0b2ca7f2640bbcb16472de8e761b245252301e939b49f1eee9b080966f`。
