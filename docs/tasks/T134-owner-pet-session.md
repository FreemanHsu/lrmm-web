# T134 · 主人宠物会话适配 mixin

2026-12-07，基线 `ff50fc4abc84d27056ddfce4ddc01b2c2baff6d8`。仅实现 `gateway/owner_pet_session.py`、`tests/unit/test_owner_pet_session.py` 与本文；没有接入 standalone、前端、公共 HTTP API 或真实服务器。全部测试均为 **synthetic offline**：假 Bridge 字段、合成包，通过真实 entry/control codec、PetView、PetLifecycle、PetSnapshot 和 OwnerMovePlan。

## 接口与数据

- `init_owner_pet_session()` 初始化私有 lifecycle/context；`reset_owner_pet_entry()` 必须在真实 66 已建立 world/player/latest0 后调用，建立本 epoch 的新 lifecycle，绑定 epoch/client/world/zone/entry_generation，设置 latest0.generation=0、空 pets 与 roster revision 0。
- `invalidate_owner_pet_context()` 撤销归属；caller 每次非 online phase 必须调用。单纯恢复 phase 字符串不能恢复归属。`observe_owner_pet(body,t)` 同步校验完整上下文，过期上下文（包括 client/world/zone 对象替换）返回 None 且不变。初始 entering 仍可枚举 67；其它控制须完整 PetSnapshot。顺序来自 `skill_rx_seq`，过期序号不写 barrier。
- 完整 67 先严格 `pet_entry`、候选 `PetSnapshot.observe`，再归约。返回值是未经附加/改写的原解析字典，供 caller 既有 CorePickup 证据链使用。其它包返回 None；派生 view 从不送回 pet_entry，不生成 67 或新哈希。
- 成功后一次替换 `world.pets`：projection.view 加 generation、origin、projection_revision、provenance、stats_current。仅 origin 与当前地址相等时保留兼容 record_hex/raw_hash；这两个字段仍指原始收到字节，BC/BD 后也不会变成当前 view 的序列化。
- `self.owner_pets` 是真实 PetLifecycle，供 T133 取已有口袋基线；每次成功以候选实例替换，不承诺实例身份稳定。外部操作仍必须绑定 session context 和 record generation。PetSnapshot 对象身份保持不变，避免破坏 caller 的 69 写前守卫。
- `world.pet_roster_revision` 来自 lifecycle.revision。普通成功归约 emit `owner_pets(revision,pets,actors_added,actors_removed,pending_cancelled_slots)`，event 的 pets/新增动作均独立深拷贝。emit 不重复外层 epoch。
- 独立 90 仅 emit `pet_notice(notice=<完整 codec notice 深拷贝>,received_ms=t)`。嵌套 notice 保留 codec 的 kind 字段，避免与现有 `emit(kind, **data)` 参数冲突；无 request_id/status，不确认管理意图。

## 动作与取消

before/after active generation 决定动作增删；真实 motion slot 为 active+1。53 当包撤除动作及公开记录，retired 只保留在私有 lifecycle；53 后 BC/BD 可更新预像，8E 仅建立口袋。完整 active67 与 8F 换代并建新动作，BC/BD 同代保持原动作对象、路线、预算及 pending。

初始 67 定义经 root 同意：`!loaded && !pet_snapshot.complete` 且该 active 此前不存在。该首次动作可使用 66 server tick；重复初始 67 也换 generation，但不复用旧动作。动态新动作 deadline=None、motion_revision=0、预算 min(view.budget,31)，原记录 budget 不改。

所有新动作 seed 复制 `latest[0].cell`，从不回退到过时的 `world.player.cell`。仅主人 cell==target、position_valid=true、无 pending、无 combat.target、motion_proof=true 且未 attack_tainted 时，标 `owner_stationary_report` / position_valid=true；否则 `owner_projection` / false。8F 本身没有坐标，不产生伪造 76，也不声称可证明位置。

移除或替换动作会从 pending 的平行 slots/targets 与 received 中删除对应成员，保留其它字段/成员。剩余未确认集合 `set(slots)-set(received)` 为空时置 None：包括全部成员被移除，以及取消移除者后、此前真实 ACK 已覆盖全部剩余成员的情况。剩余未 ACK 成员仍保持等待。事件的 pending_cancelled_slots 只表示 actor_removed 取消等待，不补写 ACK、不发布移动成功；不能继续等待已收到的 ACK 而导致超时误重连。

## 原子性与错误

PetLifecycle 的浅候选共享其不可变旧 state，apply 只替换候选 state；PetSnapshot 使用深候选。包解析、语义归约、seed 与 pending 成员验证、公开投影均在提交前完成，出错不消耗 lifecycle sequence/generation，不写 barrier/world/latest/pending/events。所有错误向上传递，不静默忽略、不请求网络。

事件 sink 的 I/O 异常也向上传递；该异常发生于完整内存状态提交之后，不声称可回滚已经发生的外部 I/O。caller 仍按既有 fail-closed 会话错误路径处理。

## 离线验证

实际执行：

|命令|结果|
|---|---|
|`python3 -B -m unittest discover -s tests/unit -p test_owner_pet_session.py`|28 PASS|
|`python3 -B -m unittest discover -s tests/unit -p 'test_pet_*.py'`|79 PASS|
|`python3 -B -m unittest discover -s tests/unit -p test_owner_move_plan.py`|19 PASS|

测试覆盖旧 epoch/client/world/zone/entry_generation、无归属 malformed 忽略、初始 67 barrier/冲突、所有控制未完整拒绝、空槽 active2 召唤、53→BD→8E→67、同资源不同 origin、BC/BD 动作对象不变、原 67 CorePickup 双证兼容、动态种子不取旧 world.cell、所有静止证明缺口、pending 单/多成员取消（未 ACK 剩余成员继续等，已真实 ACK 的剩余成员释放等待）、active67/再召唤换代、深拷贝、畸形包/语义冲突/未知装备profile原子性、事件异常传播。

交付工作树 SHA-256：

- `gateway/owner_pet_session.py`: `a53bea40634ac75887b5a7c5dc5c2000ca495a4780dfee5101de5357bcd52055`
- `tests/unit/test_owner_pet_session.py`: `a7c8f15b31782099835c284f5be27ff50637ae17fc5eaad15c674120dd07ce89`

## 尚未完成的主集成边界

root 后续接 dispatcher、66 reset/phase invalidate、原67 CorePickup observer 与 75/76 generation/motion_revision 保持；延迟 deliver、真实 write guard、攻击循环、前端选择/战斗/特效与 pending 清理均不由此 mixin 完成。协议无代际字段，槽复用后才收到的旧包仍不能仅靠本地 generation 归因。

没有运行网络、游戏、SQL、浏览器；没有读取配置/凭据、改公共 API 或提交 Git。该交付是独立适配模块，不能视作完整宠物管理功能或实服验收。
