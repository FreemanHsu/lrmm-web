# T573 普通掉落拾取的有限双证模型与会话

基线 `a5e6602`；独占工作树 `/Users/jun/.codex/worktrees/t573/lrmm-web`，分支 `codex/t573-ordinary-pickup`。只新增本任务单、`gateway/ordinary_pickup.py`、`gateway/ordinary_pickup_session.py`、`tests/unit/test_ordinary_pickup.py`、`tests/unit/test_ordinary_pickup_session.py`。完成仅待 root 验收；没有改公共接线、UI、历史模块或配置，没有实服验收声明。

按用户最新重心完成正常玩家采集缺口，复用现成地图、移动、战斗和可靠协议证据；未重新启动区域研究。完整交付仍需 root 接线、真实三珠自然掉落/拾取及恢复验证。下一里程碑由 root 在验收/集成/材料归档后清理本树及任务分支，不提前清理活跃成果。

## 模型与有限支持机制

`OrdinaryPickup(request_id, drop, pocket, actor_id, *, sequence)` 绑定发送前完整背包、裸 drop ID、kind0、item1..65535、正 count、cell、generation、本人13位 actor。请求只接受原 `81 bare_id:u16LE`；ID 仍严格0..255，bool 不作整数。金币 item0 不属于本机制；count0 不开放，本轮未得到其合法自然掉落证据。

与 root 协调后按结果机制支持普通物品，不以三珠白名单回退原 6162/107 等普通拾取：

- 必须是写屏障后的实际85，权威归约后完整背包仅一个槽变化。目标槽由服务器选择，不自行预测首堆/首空/maxCnt。
- 原空槽的新记录 `item=drop.item,count=drop.count`；所有附加字段来自真实85，绝不从70假定为零。原占用槽必须同item、count恰加drop.count，五个附加字段全部保持。其余背包槽逐字段相等。
- 第二证据为同一目标的本人 kind3/actor 的实际87，两证可任意次序；不相关87不确认，别人87为conflict。完整68不能提供85证据，新entry不补旧ACK。
- 唯一在途意图才能关联裸86；无部分证据时rejected，有85或本人87时conflict；无归属86触发恢复。70复用目标版本为conflict，71/77丢失目标且尚无本人87为unconfirmed。
- 单证、超时、发送/取消不明确均保留unconfirmed并恢复、不重发。终态不改判；晚到矛盾另记录 `recovery_required/reason`，不可把旧失败升级成功。重复同值85/本人87不累计成第二份证据。
- `public()` 为隔离副本，包含 kind=`pickup_item`、request_id、drop、status、slot、item_observed、own_pickup_observed、recovery_required、reason。模型没有world/网络副作用。

这是有限可证明的单槽数量守恒机制，不宣称全部物品类型已完整复刻。原非堆叠归一为count1、type60特殊溢出及某些时效变换若不能满足条件，将保守冲突/未确认并恢复，不能伪造收据；实际权威85仍保留。

## 会话与 root 接线

`OrdinaryPickupSession` 为协作mixin，沿现有 `request_lock`、`inventory_intent`、`inventory_requests`，没有第二套资产锁或ID空间。`pickup_item(obj)` exact `{epoch,request_id,expected:{id,kind:0,item,count,cell,generation}}`，拒绝旧仅drop_id弱绑定。相同ID同意图直接返回原收据，即使当前gate已经关闭也不重发；不同意图拒绝。256ID上限沿原inventory会话。

旧 `submit_economic` 的guard仅检查当前context/ready/intent，不能覆盖目标版本和全前像，故本mixin提供有限发送实现。实际 `client.send_guarded` 写锁guard 内重验当前epoch/client/world/zone/entry_generation/owner_pet_context/角色身份、ready、完整66/68/pets/skills、完整背包/装备和其它资产、当前drop全部字段、存活、无移动/战斗、无污染的位置证明及 `reported_near(...,1)`。再次执行 `check_skill_idle/check_shop_idle`，仅允许自己的 inventory_intent/对应pickup_pending；NPC pending/uncertain仍阻塞。在真实guard通过时设置 `write_started` 与RX屏障，发送前到来的85/87不能计证。

全部非目标资产沿现有 `_storage_item_assets()` 的完整equipment/gold及稳定宠物ownership/equipment投影，并另冻结skills/SP/quests。自然宠物HP/MP不当成资产转移；完整背包单独逐条保护。观察双证之前先检查其他资产，防止先confirmed再发现冲突。发包、计时器和观察都绑定旧上下文；旧发送返回只能封存捕获的旧requests表，不写新world/不关闭新client。

root 接线清单：

1. 类继承加入mixin，初始化时 `init_ordinary_pickup()`；正常 `/api/pickup` 直接路由 `pickup_item`，移除旧弱路径。
2. `observe_inventory()` 排除 `OrdinaryPickup`，避免套用其它模型的observe签名。`finish_inventory` 对本类的unconfirmed/conflict调用 `finish(status)`，任一terminal清理对应pickup_pending，并继续现有发布/历史流程。
3. 在当前包完成真实权威归约后只调用一次 `observe_ordinary_pickup(body)`，随后 `check_ordinary_pickup_continuity()`；85永远先落world再观察，70已递增generation，71/77/87已按原路径移除drop。普通新请求不要再执行legacy普通86/71/77/他人87恢复分支；core路径保留。
4. `submit_economic` 开始新普通背包/核心/药水/拆合意图时调用 `retire_ordinary_pickup_watch()`。独立经济域无需几十处新增hook：watch记录现有17类经济request cache的ID集合；出现新请求ID即退役，即便其确认包内已清pending也可识别。新entry与成功后的地面代次复用同样隔离旧watch。旧receipt仍保留。新增未来经济域应加入 `ASSET_REQUEST_CACHES` 或显式退役。
5. InventoryHistory 扩展本类，继续原 `world.inventory_previous={original_epoch,prior_session:true,operation:receipt}`，不另造history；除unconfirmed/conflict外，普通旧terminal附带recovery_required也须保留。mixin晚到矛盾分支会调用原remember方法。断线/转图仍由host先finish旧pending再换entry，新68绝不能倒填旧成功。

终态watch的范围是当前entry、尚未开始下一项已登记经济意图且目标未复用的收据窗口；其间迟到矛盾保留原status并恢复。不会让旧watch把新的合法购买/库存变化写回旧收据。纯watch恢复只关闭当前自有context。queued未写取消/guard拒绝统一unconfirmed+恢复，没有引入not_submitted语义；底层包数仍为0，不重试。

## 复用证据与有限原源核查

已读CURRENT、CONTRACTS、T571及当前core_pickup/standalone/inventory_history/inventory_transfer/gameplay。原裸81、70/85/86/87布局沿 `docs/research/core-pickup.md` 与 `combat-packets-evidence.txt`。原二进制SHA沿T020归档 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，没有重新联网取映像；只有限读取现有 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` 指定两个函数窗口，不再扩展其它经济研究。

- `PickupFieldItem@080bbaf0`：普通非金币 `080bbe95..080bbea2` 调 `AddMyPocketItem@080a3ff0`；原87广播 `080bbd9f..080bbe0c`，之后移除地面；86归属拒绝 `080bbe3d..080bbe75`。
- `AddMyPocketItem@080a3ff0`：maxCnt读取 `080a401f..080a404b`；普通可堆叠扫描同ID和容量 `080a4092..080a40b3`；type60容量异常 `080a40b9..080a40ca`；原非堆叠首空强制count1 `080a40df..080a4114`；普通首空完整Set `080a4158..080a4197`；原堆仅增count `080a41a9..080a41b6`；单槽85刷新 `080a4139..080a4150`；duration_type2分支 `080a41c1..080a41e1`。
- 三珠证据复用 `docs/evidence/t558-quest-entry-source.json` s_item原三行：354/355/356 type0、maxCnt999、duration_type0。只是已证路径，不能从它猜实际掉落的option/synergy为零，也未把它作为运行时白名单。

## 离线验证与边界

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_ordinary_pickup*.py' -q`：39测试全部通过（模型19、会话20，0.032秒）。两序双证、历史/合成隔离、非三珠物品、未知新槽附加字段、全旧堆属性/数量/其它槽、RX屏障与严格类型、无归属/部分86、其他actor、70复用/71/77、取消前后、写guard排队目标/资产/共锁变化、完整68及新entry不补ACK、旧sender/timer隔离、重复UUID不重发、late drain failure不覆盖双证、终态晚到矛盾、新经济cache标记退役均覆盖。

历史fixture `tests/fixtures/gameplay-fixture.json` 的6162真实70+85+本人87回放确认；107只有两条实际85（count1→2），测试明确使用合成意图且保持pending，没有虚构它的70/87或新实服样本。会话测试FakeHost/FakeClient只模拟既有接线；root另外负责真实Connection写锁取消测试和生产dispatch/历史/UI验收。

本任务未联网、启动网关/进程、登录角色、使用Chrome/API/SQL、操作凭据/配置/registry/共享缓存、GM或改率；没有真实新三珠、随机属性或成功采集/保存声明。没有新增var产物；所有可复现测试与来源说明均在Git内。完整集成与实服交付归root；不把本任务完成作为审批节点。
