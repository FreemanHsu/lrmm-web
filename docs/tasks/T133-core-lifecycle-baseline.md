# T133 CorePickup 生命周期基线

状态：纯模块实现与离线单元测试完成，交 root 集成，未提交。

分派基线为 819427d；共享工作区在验证时 HEAD 为 ff50fc4abc84d27056ddfce4ddc01b2c2baff6d8。本任务只改 `gateway/core_pickup.py`、新增 `tests/unit/test_core_lifecycle_baseline.py` 和本任务单；其余并行修改不属于本任务。

## 行为

新增 `CorePickup.from_lifecycle(request_id, drop, lifecycle, actor_id, epoch)`：要求实际 `PetLifecycle` 实例、严格 int epoch 与容器一致、没有 retired 待迁移预像。读取一次隔离 snapshot，核验所有当前记录的地址、resource、generation 与 key；仅保存 storage1 当前 slot/resource 占用事实。派生 active 记录不占口袋，也不因原始67仍指向口袋而阻断核心拾取。

67→8F→53→8E 后口袋当前位置可以作为既有占用基线；原始 origin 不改、不重新编码67、不合成或搬用 raw_hash。新入口复用原 drop/actor 校验、20槽容量限制、状态初始化与后续观察状态机。旧构造器 `_check_pet(..., fresh=False)` 校验保持；`observe_pet` 的严格完整新67校验未改。

确认仍要求请求前空槽的新完整67与自己的kind3/actor 87双证，顺序不限。既有占用槽换resource为conflict，同候选槽刷新不计第二个新宠物，终态锁存。

调用方仍须检查完整入图屏障、ready、epoch/client/world/zone、经济/宠物互斥、请求归属和未知结果恢复。本入口不发包、不证明ready，不接standalone或UI。

## 验证

2026-12-07，本地 Python unittest，全部离线：

- `python3 -m unittest discover -s tests/unit -p 'test_core_lifecycle_baseline.py' -v`：12项通过。
- `python3 -m unittest discover -s tests/unit -p 'test_core*.py' -q`：58项通过，包含新增12项与旧核心构造器/状态机/会话/恢复测试。
- `python3 -m unittest discover -s tests/unit -p 'test_pet*.py' -q`：79项通过。
- `git diff --check`：通过。

新测试用明确标记 synthetic 的完整67/8F/53/8E/87字节形状，经过真实 PetLifecycle / pet_entry 纯解析归约；不是实服捕获或实服验证。覆盖完整召回链当前槽基线、active转换释放旧口袋槽、双证顺序、占用换resource、候选刷新/第二候选、他人87、跨epoch/类型/retired拒绝、满口袋/洞、输入与public隔离、旧构造器未放宽、partial/派生/伪字段不能作为新证据。

未联网、未登录游戏、未访问SQL或浏览器、未读取凭据；未修改现有测试期望。

## root审查
主agent审查入口/共用验证及新证据状态机，独立运行全部58项core测试通过；旧严格构造器和observe_pet未放宽。尚未接入当前standalone调用点，待T134主人容器接线。
