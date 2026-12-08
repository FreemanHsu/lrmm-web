# T833 · 普通堆叠13项纯模型与会话

2026-12-09；共同基线 `1ab90a5eb984a51c38fcbd9f54c03c8d8e7039c5`；独立分支 `codex/t833-stack-family`。有限离线实施完成，等待root集成与正常页/代表实服验收。依据CONTRACTS顶部T833–T834、T832任务与已归档 `docs/evidence/t832-stack-family/evidence.json`，未重新调查配置或原服。

## 实施结果

- 新增 `gateway/inventory_transfer_profiles.py`：固定tuple `TRANSFER_ITEMS=(311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391)`；`transfer_capability()`每次返回独立精确三字段能力；`ordinary_stack(record,slot)`严格核完整八字段、int非bool、槽位0..79一致、数量1..999及五附加字段0。独立于购买/使用provider，不读取cache/config或外部资源。
- `InventoryTransfer` 与session复用同一provider。合并显式要求同item并有999容量；空槽拆分保留非空源，合并耗尽源即清槽。不同item各1件仍走原swap，任一方多件跨ID不误合并。不预测原服满堆交换或超量截断。
- 公共请求、83、收据、两次实际85确认、full68/恢复/缓存/history和旧整堆move语义保持；未改standalone/shared history/web。root后续通过provider接顶层快照能力。

## 有限验证

以下全部为合成/离线，不是新增实服证据；未跑默认全量套件。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_inventory_transfer_profiles.py' -v
# 6 tests, 0.002s, OK
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_inventory_transfer test_inventory_transfer_session test_inventory_history test_inventory_ops test_inventory_session -q
# 67 tests, 3.250s, OK
git diff --check
# exit 0
```

新增专项覆盖固定13项、能力clone隔离、完整/严格类型与槽位、未知/max1/附加属性/超容量拒绝、跨ID拒绝与双single交换、319数量边界和精确后像。会话新增一组319拆1/合1，确认只在两个实际合成85投影后发生，以及跨ID/非普通请求零发送。既有67项中的其他测试复用旧3704、swap、公共锁/epoch、full68不补ACK、未决恢复history及move证据，不为13编号复制全流程。

首次执行均通过，没有生成资源/config缺失导致的生产改动。

## 后续边界与交付

root仍需集成能力snapshot/UI/拖放与正常页，并按T832选现有普通材料做有界代表实服拆合、必要恢复和所选保存。其它编号没有逐项实服样本；未知/特殊属性/时效/满堆交换继续不开放。第二账号及其它系统覆盖不被本任务阻塞。

本任务没有网络/API/SQL/Chrome/凭据/实服操作，也没有修改原资料、公共配置/cache。所有独有成果为本提交六个源码/测试/任务文件；没有独有var、外部测试产物或需额外归档的运行进程。提交后停止，工作树与分支由root在里程碑核验实际集成后统一清理。
