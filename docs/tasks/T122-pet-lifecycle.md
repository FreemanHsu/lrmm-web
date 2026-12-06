# T122 · 宠物主人容器纯归约器

2026-12-07，分派基线 `5a49f70` 加 root 的 T122 合同，待 root 审核。仅新增 `gateway/pet_lifecycle.py`、`tests/unit/test_pet_lifecycle.py` 和本任务单。已读 [CONTRACTS T122](../CONTRACTS.md)、T119 `pet_view.py`、T107 `pet_control.py`、`entry.py`、[T103 容器研究](../research/pet-summon-storage.md) 和 [T116 转换字段研究](../research/pet-conversion-fields.md)。没有另开原系统长期实现。

## 接口与本地默认值

`PetLifecycle(epoch)` 固定一个 entry epoch。`apply(body, epoch, sequence)` 接受完整 67 或 T107 支持的主人控制正文；实际调用既有 `PetView.from_packet`、`parse_pet_control`、`converted` 和 `updated_stats`，没有另写协议解释。`snapshot()` 返回独立 JSON 字典：

```text
epoch, revision, last_sequence, next_generation,
records: {"storage:slot": {generation, projection: PetView.public()}},
retired: {"active_slot": {generation, projection: PetView.public()}}
```

合同未指定的细节采用以下本地默认值，已告知 root：

- `epoch`、`sequence` 都必须为原生 `int`，拒绝 bool、int 子类和隐式转换；合同没有非负限制，负整数也接受。两者先校验类型，再判过期。
- 初始 `revision=0`、`next_generation=1`、`last_sequence=None`，首个合法序号可以为任意整数。新的 epoch 由调用方新建实例，不自动重置旧实例。
- epoch 不同或 `sequence <= last_sequence` 返回 `None`，不解析正文且完全零变更。新的合法序号正文错误或语义冲突抛 `ValueError`，同一序号可在纠正后重新应用；模块不自行重发。
- `apply` 只有 90 返回新建的 codec notice：`{opcode: 144, kind: "summon_level_rejected", pocket_slot: n}`；其他情况返回 `None`。notice 不持久保存，不含请求、generation、操作成功或操作拒绝归因；无需已知口袋源。
- 每个成功接受的事件推进全局 `revision` 和 `last_sequence`，包括新序号的重复 53、重复空槽 91 和 90；这些事件不额外分配 generation。相同序号重放则不推进任何字段。

## 容器与证据边界

|事件|归约行为|
|---|---|
|67|完整解析成功后建立/替换对应槽，每次取得新 generation，即使字节相同；active 67 清同槽 retired。只有收到的新完整 67 才替换 origin。|
|53|立即从 records 移除 active，将其当前投影及 generation 保存到 retired；重复移除保留已有最新预像；从未存在且无预像则拒绝。|
|8F|要求已知口袋源、空 active 且该 active 无未消费 retired；通过 `converted` 跨域迁移、分配新 generation、移除源口袋。|
|8E|必须先有 53 的 retired，active 已空且目标口袋空；转换最新 retired 投影并消费预像、分配新 generation。未收到后续 67 时仍为 conversion 来源且 `stats_current=false`。|
|BC|更新当前 active，或 active 已撤除后的 retired；保留 generation，更新投影 revision、14 项属性、HP/maxHP 和完整 synergy。没有已知源则拒绝。|
|91|移除对应口袋，空槽重复移除不改变容器/generation，不触碰 retired。|
|90|只返回无归因 notice，推进本地接收版本，不改变任何宠物槽或 generation。|

内部记录与 PetView 均为冻结对象；候选容器仅复制映射并共享不可变记录，所有解析、存在性/占用验证及派生完成后一次替换内部 state。错误不会推进 sequence、全局 revision、generation 或部分删除源。snapshot 每次导出全部可变层级，无输入 bytearray 或导出数组的引用泄漏。

origin 始终保留实际传入完整 67 的原始 120 字节、hash 和原地址，转换/BC 不 patch 字节、不造 67、不重算 hash。不同槽可具有相同 resource 乃至相同 origin hash，仍独立持有记录和 generation；不能按 hash 合并。

generation 是保守的本地版本：完整 67 及跨域迁移均更新，53/BC 保持。不代表服务端 serial，也不能凭事件中的槽识别一条“新收到但属于旧代”的 BC/转换；这些包没有服务端序号、serial 或请求 ID。epoch/sequence 只能阻止调用方已标识的跨 epoch/旧接收顺序重放。调用方未来必须管理接收顺序和错误重同步，不能将本地版本或某条 BC 解释为操作完成、协同刷新屏障或存档完成。

retired 只供预像保存与调试，不是有效 active 或可操作口袋。没有 actor、选择、移动、战斗引用、请求确认、超时恢复或意图状态机，也没有 dispatcher/网关/UI 接线。

## 离线验证

测试正文全部为明确标注的合成向量，经过真实 T107/T119 codec，不冒充实服捕获或服务器持久化证据。

- 新增 17 项测试覆盖 67→BC→53→BC→8E→67 完整链、8F→BC、来源/hash 不变、禁止派生时再调用 67 parser、重复/乱序/不同 epoch、同字节 67 新 generation、槽复用、同 resource 同 hash 独立槽、重复 53/91、90 无操作归因、未知源、缺 53、未消费 retired、占用目标、3 active/20 pocket 全满、未知装备槽数、非法类型/槽/截断/尾随正文、失败原子、JSON 深拷贝及实例隔离。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_lifecycle.py' -v`：17 PASS。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet*.py' -q`：70 PASS，含新增 17 项及既有宠物单元测试。
- `python3 -B -m unittest discover -s tests/unit -p 'test_entry.py' -q`：7 PASS。
- Python 测试均用 `-B`。只运行离线单元测试，未运行已有 live 脚本。

没有网络、18800、SQL、游戏、凭据、原 `system.dat` 或原始研究二进制访问；没有改公共源、既有测试、资源、配置或原目录，没有 commit。主任务进行独立实验期间本实现文件按 root 要求冻结。本交付待 root 审核整合，不表示已完成主人宠物实际操作支持。

## 主审
root逐行审查纯容器及17测试，独立运行全部70项pet测试PASS；原子更新、53预像、BC最新值与不可伪造67通过。尚未处理BD增量，也未接入网关/界面，不能宣称宠物管理已实现。
