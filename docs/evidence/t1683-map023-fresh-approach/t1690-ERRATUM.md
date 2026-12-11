# T1690 文档事实勘误

原 REVIEW.md 与 manifest.json 原样保留。原报告首段“候选仍 ROOT_REVIEWED=False”及交付中把最终 b80b4296… 标为 disabled 的表述已过时，现予纠正。

根据 root 的 var/t1683/root-enable.json：

- disabled SHA：`84ce79dd4a3ef257407165bb20f325eea4527890466a38002cb8f206cb93e505`。
- enabled SHA：`b80b4296065155424a36b90fb916af05bb6301517bd43ba6206823ab99ae97b1`。

本审查采集最终 source-sha256.json 时，root 已将 ROOT_REVIEWED 改为 True，并更新相应注释。因此本审查最终记录的 b80… 确实为已启用版本。此前功能审读与有限检查针对原业务及 NAV 差分；root 的启用差异仅开关/注释，没有新增业务逻辑。启用授权状态不能继续写成 False。

本子任务未执行任何 root 外壳程序、prepare/execute/attest 或现场操作；只进行了此前已注明的纯离线审查检查，以及本次文档读写。root 自己的 prepare 和后续实际操作不计为本审查亲验。本勘误不修改源码、pins、原报告、原指纹清单或检查日志。
