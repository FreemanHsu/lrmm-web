# T033 交付 · 全局 core 倍率来源

2026-12-06；有限静态研究完成，待主 agent 审查。只新增：

- `docs/research/core-multiplier.md`
- `tools/research_core_multiplier.py`
- `docs/tasks/T033-core-multiplier-delivery.md`

结果：`CORE_DROP_RATE@0814cc30` 的ELF初值float1.0；启动从相对 `zs.cfg` 的 `CORE_RATE` 直接读取乘数。离线镜像zs1配置单行是 `CORE_RATE=100`，不是百分比100%。找到5个直接写点（配置1、活动2、管理2）、4个直接读点，并追到活动 `event.cfg` 的同名键。离线zs1缺少event.cfg，不能据此断言现服状态。

当前全局值、角色+1af64及现服活动状态仍未知；没有当前倍率的实服观测。现服419基础SQL=324是任务输入，不能等同实际概率。200级差≥50仍是50%档，不是0门槛。报告给出已有脱敏配置/日志/活动通知的最小只读核对路径，不提出概率修改、管理命令、ptrace/暂停或服务重启。

## 默认归档检查

`python3 -B tools/research_core_multiplier.py`：PASS，mode=`archive-only`，32锚点。只验证永久内嵌摘录，不冒充原文件检查。

## 原文件复验

`python3 -B tools/research_core_multiplier.py --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm --root-image /Users/jun/Documents/lrmm/server-test/run/root-read.raw`：PASS，mode=`source-verified`。ELF完整SHA/段映射/32锚点、反汇编SHA/9直接引用、离线镜像内同SHA服务端与配置单行、event.cfg缺失均核验。

归档SHA `a5a568bf797de8b400acde7d6c63f762cc5dfb3669e9459418784974c6d75cc7`；详细源指纹及机器字节见报告和工具。没有网络、SSH、控制台、DB、游戏、进程或缓存操作，没有修改概率或提交。上述PASS不表示实服概率或自然核心样本验收。
