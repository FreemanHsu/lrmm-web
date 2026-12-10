# T1612 — 单一普通成长的纯结算与预算候选

按 root 后续缩限，本交付不改写旧 GrowthRun/q.Run，不新增认证或执行入口。旧 `--growth-only`、023/197 旧流程逐字未改。root 将使用当前 T1422/T1060 OwnedSession、fireball.walk 与 T1613/T1615 当前入图/导航资产桥。候选 `ROOT_REVIEWED=False`，没有 main、浏览器、HTTP 或 SQL；不能单独执行一次游戏流程。

## 当前前件

实际 877 `completed_before_close` 用现 `counter_learning_assets.entry` 原样独立复核：26 原捕获（46 精确相邻双捕获）、原66/六67/68/43/44/4A/46及随后主人BD均核同。产物 `historical877.json`、`historical-01.log`，仅证明历史完整 entry，不证明未来 fresh 或跨期保存。

主人 Lv20/XP65639/base65136/next81751/SP3，HP73/73、MP9/15、057/(88,111)。口袋1普通208 Lv20、variant0、HP182/182、MP58/58，原120B/全PetView在产物保留；有资格作为未来 fresh 必核候选。口袋5是278/Lv35/**variant0/HP610**，不能套旧成长 scope 的 variant1。当前六宠、原8326时效及全部库存/技能/任务/44仍须外壳完整保护；不通过删除旧278断言放宽。

原每级+1SP和+5自由点分开；到21实际B8 next必须102368。到22的下一等级阈值仅接受实际B8给出的正增长值，不预造原表。最多3次攻击不保证收益足够36729XP。

## 纯接口

文件 `candidate/tests/browser/fireball_prerequisite_growth.py`：

- `settlement_batch(s, events, *, binding=None, floor=0, initial_gold=None, initial_sp=None)` 与旧接口一致，可赋给**私有加载**的旧模块同名global。函数AST仅把 `q.current_events` / `q.target` 替换为本模块纯检查；保留2秒原结算窗、唯一actor0请求、同目标死亡/正伤、竞争伤害拒绝、移除仅已闭合后、换代拒绝。
- `current_target` 只核003当前kind4/id/resource/level/HP/entry_generation身份；移除197/023历史硬码。它**不授予任何资源新攻击资格**，不证明距离、射线、无门路径、可见/可选状态或产品发送能力。目标必须来自本次fresh正常页面及原生产 target/path/写前守卫，绝不从历史197坐标或旧实体生成。
- `threshold_proof(before, after, raw_rows)`：当前同entry owner B8→46→B6，逐级+1SP、+5自由点；技能表不变；到21 next精确102368；最终XP/base/next/free/level/SP核真实原包。只对原46双捕获调用既有 `logical_rows`，不泛化去重。返回 `full_assets_verified=False`，防止被误作完整账本。
- `GrowthBudget(started_ms)`，`reserve_move(now_ms)`，`reserve_attack(before,binding,now_ms)`，`accept_settlement(after,raw_rows,safe_events,*,now_ms,full_assets_check)`。同一可信毫秒时钟、600秒、总32段、最多3次攻击；arm预约一次，dispatch只重核而不重复计数；pending禁止再攻击/导航，目标token不能重试。实际7A计数+1、主人/宠正B6、完整结算/阈值后，必须调用外壳提供的完整资产函数。函数异常、未闭合、任何预算失败即永久poison；到22/SP5停止新动作。

`full_assets_check(before,after,raw_rows,safe_events)` 必须返回其独立证据dict，不能传恒真的stub。测试里的dict回调明确只测门控，**没有声称该callback完成资产验证**。root应捕获当前binding构造 `growth_reference(before)`，附 `_battle_binding` / `_battle_floor=before.last_event_id`，先完整原包/资产/健康历史核，再返回证据。所有输入深拷贝，不归一真实snapshot。预约数是保守may-send预算，实际请求/原7A仍由外壳绑定，不能用它替代唯一body/HTTP证据。

## 复用旧纯账本的必要边界

根提出的私有实例 `q.GATES={'003':...}`、替换 `settlement_batch`、复用 `growth_pet_ledger/apply_pet_event/growth_raw_proof/growth_assets` 可作为本次**同entry资产子账本**；不要调用旧 `growth_scope/GrowthRun/normal/recover`：旧map023、278死亡、到20即停、24段、认证与loaded==HEAD均过时。当前部署产品源与候选/测试HEAD必须独立attest，不为测试HEAD强制重启。

- 旧 `FIELDS` 保护player/inventory/pets/skills/SP/quests/complete，额外保护技巧及原44；但比较主动删除map、player.cell/entity_id。它没有完整latest/owner_motion、skill_effects、operation/drop门。外壳须固定真实角色、当前map/entry，逐75/76核导航/自动攻击路径/全成员代次，另核effect与未决状态，不能声称旧函数已覆盖这些字段。
- `growth_raw_proof` 必须从当前epoch原66起拿完整raw和safe owner_pets历史，否则PetLifecycle不可重建；snapshot cutoff不能遗漏capture已记但投影尚未发布的调度窗口。对该窗口只取新的真实快照，不删包/改旧state。每个mutation SSE的received_ms仍要求唯一实际包；原46按 `logical_rows`精确相邻同体处理后可用；其他同钟不同体仍停止，不猜匹配。
- 当前877主人没有mp别名，旧函数按stats[11]处理。若未来形状新增mp别名，旧BD/BC折叠遗漏会严格误拒；不得静默删字段。主人status/HP、宠B8头部reserved两字节仍按既有真实解析，不能当自由点或恢复治愈。
- full_assets原包证明不等于继续攻击授权。root必须保留 `growth_health` 完整历史首伤/宠半血/死亡锁存，不能reference重置后遗忘先伤后B8回满。怪物死/移除但缺正伤或任一XP，未知/部分仍停止；不借恢复补ACK。
- 本候选不包含召唤/召回/恢复/正常退出预算，也不声称跨图生命连续。这些由root新合同和真实生命周期/入图桥负责；不搬旧recall-only允许HPMP差异、不给生命债豁免。不拾取/加点/学习/施法/GM。

## 验证

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=var/t1612/candidate/tests/browser:tests/browser:gateway python3 -B var/t1612/candidate/tests/unit/test_fireball_prerequisite_growth.py`

9组检查首轮 `test-01.log`、严格原7A计数类型收紧后 `test-02.log` 均通过。覆盖历史877真实资格、生产decoder的明确synthetic21/22/不升级、错误21阈值/SP/技能、46双捕获不同体、竞争/换代/缺命中/超窗、强制资产callback失败锁存、pending/3击/32段/600秒/达到停止、旧settlement AST精确复用。

未运行任何实服、浏览器、服务或查询；未调用root wrapper/main/attest/凭据；未改公共文件/Git/共享缓存。首两次检索误写旧unit文件名的命令错误保存在 `inspection-notes.md`，不是产品回归。测试无失败，不制造失败日志。源码/候选/patch/日志指纹见manifest；已冻结后停止供root组合。
