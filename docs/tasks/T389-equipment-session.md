# T389 普通装备穿脱会话

2026-12-07，基线 `1614216`，隔离树 `/Users/jun/.codex/worktrees/t389-equipment-session/lrmm-web`，分支 `codex/t389-equipment-session`。只新增 `gateway/equipment_session.py`、`tests/unit/test_equipment_operation_session.py` 和本记录。已读 CONTRACTS 的 T386/T388、T387 provider 合同、T385/T386、现有 sale/scroll 会话与 Standalone/owner reducer。未改公共合同、Standalone、provider、codec、页面或其他测试。

## 实现与 root 精确接线

`EquipmentSession(ShopSaleSession)` 保留现有购买/出售 super 链，覆盖 `init_shop_purchase`、`reset_shop_purchase_entry`、`invalidate_shop_purchase`、`check_shop_purchase_idle`。root 将 Standalone 基类中的 `ShopSaleSession` 替换为 `EquipmentSession`；现有四个 lifecycle/gate 调用保持，不另行重复初始化。

- POST `/api/equipment/equip` → `await self.equip_item(obj)`，严格仅 `{epoch, request_id, pocket_slot, equipment_slot, expected_item}`。
- POST `/api/equipment/unequip` → `await self.unequip_item(obj)`，严格仅 `{epoch, request_id, equipment_slot, expected_item}`。脱下首空背包槽由 pure 从当前完整背包计算，不接受 HTTP 落点。
- 内部生产注入 `_equipment_profile(item)` → `equipment_profiles.profile(item)`；`_equipment_hero_mask(type)` → `equipment_profiles.hero_mask(type)`。二者默认 None，无可靠配置时拒绝发送，不需配置缓存才能导入测试。
- snapshot 顶层 `equipment_capabilities=self.equipment_capabilities_view()`、`equipment_operation=self.equipment_operation_view()`、`equipment_operations=self.equipment_operations_view()`。
- session 自行 emit `equipment_operation`，参数仅 `operation`，epoch 沿 Standalone.emit 注入；root 将事件加入 SSE 白名单及页面分派。
- 实际 pending 属性为 `self.equipment_pending`。packet 开始、递增实际 `skill_rx_seq` 前后均可保存前像，但必须在 reducer 前记录 `(self.world, self.owner_pet_context, deepcopy(world['inventory']), world['player']['gold'])`。仅 pending 时需要保存。
- 每个成功应用的实际包后，仍同 world 和同 owner_context，调用 `self.observe_equipment(body, inventory_before=before_inventory, inventory_after=self.world['inventory'], gold_before=before_gold, gold_after=self.world['player']['gold'])`。须包括角色 BC03/BD、owner 宠物 BC/BD、85/68/BE、本人及远端 8A/8B；不要沿 sale 的有限 opcode 列表过滤，也不要只喂本人装备。
- 每包尾调用 `self.check_equipment_continuity()`。owner 或 entry 变化走已有 invalidate/reset 钩子；新 66 不作为旧操作 ACK。调用时序是先权威 reducer，再 observer，再 continuity。observer 用当前 `skill_rx_seq`，不自行增加序列。

测试 `EquipmentBridge.on_packet` 展示上述捕获/归属/观察顺序。为避免重复 MRO，测试临时把 **既有 Standalone.__bases__ 中的 ShopSaleSession 替换为 EquipmentSession**，并在 cleanup 恢复原 tuple；没有创建 `EquipmentSession, StandaloneBridge` 双重继承。root 集成后基类已经替换时测试仍适用，同序重复观察在 parsing 前忽略。

## 权限、证据和恢复

当前 profile 仅 5910/6162/9004；严格19字段、整数类型、type1/maxCnt0、require_type/value0、duration/type0、候选普通槽1..10、block槽0..10、restrict_type2、ech6三个字段0、非空配置来源标识。restrict2 是本批已证边界，不猜其他位组合的普通语义。完整 item 八字段保留9004非零 option/synergy。穿上核当前角色整数mask与level、候选顺序首空及block空位；拒绝交换。脱下核源 profile/候选槽、count1/duration0 和首空背包，不因当前level/type-mask禁止普通脱下。

request_lock 内冻结完整 inventory/player/owner snapshot/profile/mask；实际 `Connection.lock` 内 guard 重核当前 client/world/zone/epoch/entry_generation/owner_context、完整前像、ready/alive、完整背包/宠物/技能、金币上下文、服务器确认的静止位置，以及 buy/sale/skill/inventory/pet/revive/reward/move/combat/pickup/NPC 共锁。随后在真实 guard 里重建 `EquipmentIntent`，捕获当时 RX floor；guard 前收到的 BC 不可倒填本次 stats 收据。默认 provider 未安装或验证失败零发送。

穿上实际85→BC03→own8A；脱下实际85→BC03→可能宠物BC/BD→own8B。pure 重放真实完整 inventory 前后，远端事件不动 owner。session 同时逐包核金币与玩家/宠物连续性：

- 玩家从上一已观察 role 仅重演实际 BC03 的14 stats/free_points/budget/hp/max_hp、BD03 指定数值，及本人8A/8B的 appearance，然后与真实 world.player 完整严格比较。不冻结合法装备变化，也不忽略身份/type/level/guild/cell等未授权改变。
- 宠物从上一真实 `PetLifecycle` 的不可变状态浅复制，仅重演实际 owner BC/BD，再和当前真实 lifecycle 完整 snapshot 及 public world.pets 严格比较。允许同代stats/hp/mp/max/synergy变化，origin/generation/slot/resource/level/装备记录/owner拓扑仍须一致；容器替换、未经观察的数值变化及完整67换代不冒充装备效果。
- 这些重演仅校验已经收到的权威值，不预测加成，不造67，不把数值差值当事务 ACK。

公开 operation 是 pure.public() 另加 `assets_status`。pure `assets_confirmed` 且 stats_observed 才转换 `status:'confirmed'`；没有 BC 即使双资产已到也立即公开 `unconfirmed, assets_status:'assets_confirmed'` 并恢复。pure终态不再补stats，迟到 BC 不改原收据。confirmed仅资产和角色同步子范围，不宣称8A之后全部宠物效果或存档；正常后续宠物权威 reducer 仍继续投影。

3秒发送/结果期限沿既有资产会话。单侧、完整68、超时、发送异常为unconfirmed；意外资产、金币、身份、reason2等为conflict。保留已实际变化资产，不rollback、不退款、不重发。正常完整结果在 drain 中先到时胜过迟到发送异常。共锁在 pending/uncertain 持有，只有新entry解除不明操作锁。

每entry至多256请求ID，严格完整请求含kind去重；同ID同请求返回既有收据，异请求拒绝。当前entry history仅公开结果副本；新entry清表，同名角色最近旧结果为prior_session只读历史。context对象身份、owner_context及entry_generation保证旧HTTP/timeout不发布、不abort新owner。显式同步 lifecycle 失效可在原world保留终态，异步旧回调没有此特权。

## 验证

- `python3 -B -m unittest discover -s tests/unit -p test_equipment_operation_session.py -v`：29项通过（0.233秒）。
- `python3 -B -m unittest discover -s tests/unit -p 'test_equipment*.py' -q`：95项通过（0.509秒），覆盖本会话、已存codec/pure/被动接线/profile相关测试，未运行无关全套。
- `git diff --check`通过。

专属测试使用真实 Connection.lock/send_guarded、生产 Standalone/owner reducers、纯意图与真实解析器。依赖已有 `test_pet_summon_session`、`test_standalone` 的临时 map/runtime fixtures、`tests/fixtures/transition-entry-fixture.json`、`test_owner_pet_session` 的明确合成宠物包，以及 `test_equipment_intent` 的明确合成85/8A/8B工具；只mock writer/drain、内部provider和临时文件位置，绝不patch纯意图来造成功。

覆盖正常穿脱/首空/非零附加、同值BC、角色BD、合法宠物BC/BD、远端隔离、缺BC/缺边/全量68/反序/reason2、等级/type/满包/占用/首候选/profile/strict schema、本地ready/alive/reward门禁、共锁双向和实际共享API、并发去重、写锁内全前像重核/真实floor、成功优先迟drain错误、单侧发送错误、旧owner在锁前及drain中替换、旧timer不发布/abort、same-character历史和256上限。

第一次测试运行仅测试harness失败：使用了不存在的 `Connection.write_lock`，以及 unittest.patch对__bases__执行删除式cleanup；改为实际 `.lock` 和显式保存/恢复 `__bases__` 后全部通过。不是协议、实服或资产失败，不隐藏该调试记录。

## 边界与清理

无实服88/89、18800、SQL、凭据、共享进程或cache操作；未验证真实穿脱、断线恢复、原角色完整加成或退出存档。当前lv1限制、真实高等级样本与正常页面闭环由root唯一操作权继续验收。编写三文件需工具自动批准隔离树路径写入，未改变授权范围。

交付后停止写入，由root验收集成并在本里程碑边界清理。必要材料均已提交本三文件并引用既有fixtures，无独有var产物；不自行删branch/worktree，不推送，不改main推进方式。
