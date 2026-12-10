# T1365 最终增量附录

新增保护已核，未发现确定阻断。最终外壳SHA：`70602fcb22b12a052f5ab73a70fb59a66025ec6bfb5bff7b8dd82823e0ee0a8b`。原REVIEW.md、checks.json、check-01.log、check.py及SHA256.json均未覆盖，逐SHA复核保持。

本轮只审新增15项required pins和T1362语义：

- 必须包含本次actual report/raw/root-audit、完整执行源tar与members、released记录，T1362 audit/REVIEW，T1363 expected/query/metadata，原T1365 review/checks，以及旧纯checker与wrapper自身。required须为pins子集，然后对所有pins逐文件核SHA；缺项/漂移在任何query前失败。
- T1362 status必须`independent_local_evidence_verified`；report/raw必须等于已经与实际文件核同的root-audit绑定；archive必须等于实际执行源tar SHA；source_count等于本次report完整来源数；lease_released严格True；offline_epoch绑定实际terminal。它不再只依赖“被hash过的任意独审文件”或待审状态。
- 将这次明确新增行反向去除，恢复文件SHA精确等于上一审查的`ccc732a3e37f9ba249a91814c531561809e62ae430c0075d59fa1dc3402394e3`，证明其它一次SELECT/完整行匹配/关闭与释放逻辑逐字未变。因此没有重复原13组矩阵。

`python3 -B var/t1365/final-delta-check.py`首轮通过，产物final-delta-checks.json / final-delta-01.log。只AST、文本和hash；没有导入/执行wrapper、main、--check、attest、loader、SQL或网络。没有生成pins、伪造T1362报告或执行保存。root仍需等T1362最终审计与REVIEW冻结后生成真实pins，再独占执行；这属于已知剩余执行步骤，不是代码缺陷。本次完成停止。
