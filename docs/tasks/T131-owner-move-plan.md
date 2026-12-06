# T131 主人共同移动计划

状态：纯模块与离线单元完成，待 root 接入公共移动/停止 API；没有实服验收。

任务接收基线 `abd24c5`，依据 `docs/CONTRACTS.md` 的 T131 实施契约及 T129 原版静态分析。只新增 `gateway/owner_move_plan.py`、`tests/unit/test_owner_move_plan.py` 和本任务单，未改既有 codec、生命周期归约器、公共 API 或旧测试。无网络、游戏、SQL、配置、凭据访问或提交操作。

## 已实现接口

`build_owner_move_plan(records, motions, actors) -> OwnerMovePlan`：

- records 来自 `PetLifecycle.snapshot()['records']`；active key 必须规范且与 projection.view 的 storage/slot 一致，generation 为严格正整数。口袋仅检查 key 属于合法 `1:0..19` 地址，其投影内容不参加移动判断。
- motions 为整数槽 0..3 字典。每个 motion 含严格非负整数 generation；玩家 motion 必需，宠物 motion 必须能对应当前 active 记录且 generation 相同。variant=0 宠物必须有 motion，variant=1 可以有或没有。
- actors 必须是明确列表，每项恰好 `{slot,generation,target:[x,y]}`。所有数字拒绝 bool、float、字符串及 int 子类；坐标 0..255。拒绝重复、缺失、多余参与者及不匹配的 generation，调用失败不改输入。
- 参与者始终为 player0，随后按真实 active0/1/2 升序取 variant=0 宠物，motion slot 为 active+1。variant=1 不消费坐标；其他 variant 拒绝。HP 和 effect 不决定集合，不给空槽补位，不把真实槽压紧重编号。
- 返回 frozen dataclass，内部 actors/target 为 tuple，payload 为 bytes；`public()` 返回独立 JSON 形状 `{actors:[...]}`，每次重建嵌套列表/字典。payload 调用原 `protocol.movement`，只包含 72 与坐标，不含 slot 或 generation。

`plan.matches(records, motions)` 同步重算当前消费集合和 generation；无效/矛盾输入返回 false。参与者增加、移除、variant 改变参与资格、任何原参与者（含玩家）换代均失效。合法 variant=1 换代且对应 motion 一致时不影响计划，variant=1→0 则失效；这是 root 明确确认的契约解释。口袋变化、同代属性更新和 motion 坐标变化不影响匹配。

## 离线验证

环境：macOS 本地工作树，Python 3.14.4，使用 `-B` 禁止写字节码；合成包及既有只读 fixture，不接真实服务。

```text
python3 -B -m unittest discover -s tests/unit -p test_owner_move_plan.py -v
19 tests PASS

python3 -B -m unittest discover -s tests/unit -p 'test_*pet*.py' -v
79 tests PASS
```

19 个新测试覆盖全部 8 种 active 占用组合，目标依真实槽各不相同，并逐项对照独立 literal 72 bytes 和原 `protocol.movement`。另覆盖三个位置分别 state1、全 state1、未知状态、稀疏槽、u8 两端、极大本地 generation 不入包、严格类型/字段/重复/多缺目标、无主 motion、悬空 motion、active 地址与代际冲突、输入零变更、public 深拷贝与不可变存储。

生命周期场景实际调用 `PetLifecycle.apply`：相同完整67仍换代；53撤除与清 motion 后旧计划均失效；53→8E→8F同槽复用不能恢复旧计划；BD和口袋67替换/91移除不使参与集合失效。测试仅验证本地归约与纯计划，未宣称原包携带 generation。

交付源指纹 SHA256：

|文件|SHA256|
|---|---|
|`gateway/owner_move_plan.py`|`12af4e70e3d33be890d42c5eca293f658c56c80bed954f00098ae63793decb2f`|
|`tests/unit/test_owner_move_plan.py`|`d8ecd59b8f0482103d56918c8e0b8dc552f78c27cf4ff688d4a224931f962d0b`|

## 后续接线与边界

root 后续让普通 move 和 stop 共用计划，并在取得实际 connection 写锁后，将 `plan.matches(current_records,current_motions)` 与 epoch/client/world/zone/ready 守卫组合，检查至 write 间不得 await。本模块不持锁、不发包，不判断 ready、可通行、距离或到达，不改变 pending，也不确认操作成功。

当前未接公共 API/前端，没有检验真实写锁竞态、真实稀疏移动或停止。新66/连接身份需要外部守卫，generation不能辨认槽复用后才接收到的无代际旧服务器包。未知 variant 仍要求同步，不补猜测兼容逻辑；8F出生位置、动作渲染、延迟76及管理意图属于后续接线范围。

## root审查
主agent审查全部实现及核心测试，独立专项19Python与稀疏槽JS通过；接入默认脚本后712Python+全部JS通过，地图无跳过。仅离线，尚无实服稀疏宠物操作验收。
