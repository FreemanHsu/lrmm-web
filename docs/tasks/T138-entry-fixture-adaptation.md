# T138 · 离线入口 fixture 适配与复核

2026-12-07，基线 HEAD `54ca64e`，在 root 尚未提交的 T135 OwnerPetSession 接线工作树上验证。本任务仅修改 `tests/unit/test_equipment_session.py`、`tests/unit/test_gold_state.py`、`tests/unit/test_core_recovery_probe.py` 与本文；不修改生产代码。CoreSession 的共享 setup 由 T137 负责，本任务只复用其结果。

## 原因与适配

- T134 的 `reset_owner_pet_entry()` 在真实 66 已建立 world/player/latest0 后要求 client.zone 存在，并绑定 epoch/client/world/zone/entry_generation。equipment 与 gold 的旧 synthetic client 没有 zone，真实 66 因缺少完整私有上下文而拒绝；现在为这些假客户端提供生命周期内稳定的 zone 对象，包括 gold 的替换客户端及重试客户端。没有放宽生产守卫。
- equipment 的旧测试将 BC kind 0/1/2 当作未实现包静默忽略，这与已接入的主人宠物协议冲突。经 root 同意，未知 kind 4/10/255 仍断言不修改角色；kind 0/1/2 则先经真实 dispatcher 接收完整合成 67，验证严格 31B（opcode + active + 14u16 + synergy）BC 更新宠物 stats/hp/max_hp/synergy，保持 generation/origin/原 record_hex、角色数据和动作不变。还覆盖各 active 的所有已知 kind 截断长度、额外尾字节、误用角色布局与缺少已知宠物的拒绝，检查 world/latest/events/lifecycle 原子不变。
- CoreRecoveryProbe 复用 T137 的 CoreSession setup：收到原 67 字节并由真实 dispatcher 建立私有 lifecycle，不再依赖只写 `world.pets` 的假基线。切断之前断言 owner context 当前、公开 pets 与 lifecycle records 集合一致；切断保存的记录必须匹配 lifecycle generation/origin，origin.record_hex 必须等于实际输入 67 的 record 字节，provenance 为 packet。

## 实际离线验证

| 命令 | 结果 |
| --- | --- |
| `python3 -B -m unittest discover -s tests/unit -p test_equipment_session.py` | 18 PASS |
| `python3 -B -m unittest discover -s tests/unit -p test_gold_state.py` | 10 PASS |
| `python3 -B -m unittest discover -s tests/unit -p test_core_recovery_probe.py` | 4 PASS |
| `python3 -B -m unittest discover -s tests/unit -p test_equipment.py` | 16 PASS |
| `git diff --check -- tests/unit/test_equipment_session.py tests/unit/test_gold_state.py tests/unit/test_core_recovery_probe.py docs/tasks/T138-entry-fixture-adaptation.md` | PASS |

32 项目标测试及 16 项 equipment codec 回归通过。equipment 的新增 67/BC 均为合成包；原有 66/68 仍是离线历史 fixture。gold 的 BE 和会话变化均为合成输入。恢复探针仅导入 Probe 类并使用假的 transport.abort，没有启动真实探针或建立连接。

## 验收边界

没有网络、实服、SQL、配置/凭据读取、浏览器或 Git commit；未改变公共 API、生产上下文守卫或探针生产行为。此次不声称修复默认测试日志中的全部失败，也未代替 root 的整套集成验收。当前授权范围内未发现需改生产逻辑的冲突；T138 仅待 root 主验收，不构成实服证据。
