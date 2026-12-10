# T1450 固定所选保存外壳有限差分审查

结论：根修正一处来源校验顺序后，当前差分范围没有剩余具体阻断。未 import/执行任何 wrapper、main、check、attest 或 transport，未访问 SQL/网络/凭据文件。独审最终字段和 pins 仍由 root 冻结；本审查不声称所选保存已发生。

## 发现及修正

初稿在校验 actual 完整 source_sha256 前动态导入 `var/t1444_completed.py`，且 required 未明确列该文件。后续 hash 拒绝不能撤销此前 import。root 最小修为 required 包含该 wrapper；pins 全核后只读已 pin actual report 到 frozen，先全部源 SHA 校验，再动态 import。后方全源校验保留。`check01.log` 保存这个真实初稿失败。

`check02.log` 为复核探针误报：探针只匹配旧变量 r，root 新变量是 frozen；源代码已正确修复。只修探针匹配后 `check03.log` 四组全部通过，没有改执行源。

## 相对 T1428 的实际差异

准入改成 T1444 的 completed actual 与 released lease、root 全资产/零业务/刷新/恢复/正常关闭审计、T1448 独审，以及 T1444.prior_reference 对原 actual874 failed 的固定保留。未遗留“首次学习7、4000GP、7lv0”的旧约束。T1447 纯投影实际运行在两份只读报告上，得到七行五列：GP7978624/SP3，六技能含7lv1/allocated_sp5；其类型、全量一致和错误旧等级/重复/布尔/GP 反例拒绝通过。这里只核报告投影，不冒称重做原包独审。

查询仍逐字为 T1424 固定 owner1/order2/type0/BINARY name1707120702、GP/SP 全技能、LIMIT34，SHA `32505de9946feaedd990044cef020554c820b56f9b1b5e2f320f7ed0236b91a3`。无任意 SQL/角色输入。实际 rows 先严格真 int 五列，再与经纯 matcher 校验的完整 expected 精确全等；等价继承旧边界，不会忽略重复/额外行。

唯一 run_fixed_query 与 load_credentials 调用 AST 完全同 T1428；allowed_queries 仍 singleton。凭据调用仅位于实际执行分支唯一 query 参数，无凭据内容输出，异常只保存类型。query try/except/finally 和 release 条件 AST 与旧版相同；正常 console 关闭、完整 offline 前后不变、源码及证据稳定才能释放，complete 另需字段核同。没有重试或新 transport。pins 文件本身纳入前后 source 集。

## 剩余执行前件

root 须等待 T1448 最终审计并核其真实 status/字段，生成完整 pins 和其自身来源闭包，随后按原外壳 fresh 核 offline878/完整 close877 及独占现场。当前审查不代替这些现场条件，不证明未来 SELECT 或 console 关闭成功；不扩展长期保存、全库、收益或活动宠生命欠项。

`check.py` 为有限 AST 比较及纯投影，四组通过；源码与报告绑定 SHA 见 sources-sha256.json。仅写本目录。
