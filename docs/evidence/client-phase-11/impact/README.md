# RC6 至新联合包的复核队列

本工具只读公开资料，向标准输出写 TSV，不生成验收 JSON，不写矩阵，不启动驱动。按联合包仅改同源 POST 的前提安排。若部署、发布内容、二进制或会话逻辑另有差异，先扩大复测范围。

在专树根目录使用 Python 3.11+ 与本地 Git。

```sh
I=docs/evidence/client-phase-11/impact
M=docs/evidence/client-phase-11/matrix
python3 -B "$I/test_impact.py"
python3 -B "$I/impact.py" --script party/main.py
python3 -B "$I/impact.py" --missing
python3 -B "$I/impact.py" --strict > /dev/null
```

- 冻结对照为 7be3120f 的 95 份记录，逐份核 Git 对象。396 行含 352 项、28 个 A–C 场景与 16 个流程。D 独立版本另验。旧版 75 项不适用仍需逐项查入口、拒绝、无写及理由。
- scripts 相对 server/acceptance/client11，trace 按旧样本列出关联驱动或辅助模块。按记录和样本名人工归组，供定位入口，不能证明脚本执行或全面覆盖。部分为人工操作，例如 compat 仅辅助实机。rc6_selected 为旧表归纳行，rc6_runs 还含分段补证。references 仅列异版，11B02 的两份参照无 rc6 签收。
- 先核目标清单、文件差异与实例隔离，再按 entry、party、competition、workshop 查登录选角、多人、交易故障和重登。用 scope 查边界，其余按 trace 与 retest 逐项补证。优先安排 upgrade、recovery、progression、restart，还要独立做自然 Lv50、模板抽验、双系统两引擎与性能。负载单列。旧版只复用操作、判据和对照值。
- 正式冻结后按 [矩阵规则](../matrix/README.md) 设置新 AC，追加去敏实测 JSON。工具直接读取该目录，不接受临时摘要覆盖。AC 仍为 rc6 或未冻结时全表待验。target_runs 是同包观察，selected 与 matrix_status 按矩阵规则归纳。新记录沿用旧样本名或同项六栏观测原文会报错，请核真实来源和独立样本标识。即使检查通过仍需人工对照样本、报告、设备、账本和复验条件。
- --strict 对全部 396 行检查，不受筛选影响。统计写标准错误。导出队列请重定向到新文件，禁止覆盖旧快照。另跑 matrix.py --write、matrix.py、test_matrix.py、matrix.py --strict 和 view.py，按矩阵说明重建与核验。队列始终标待人工复核，不等同签收。
