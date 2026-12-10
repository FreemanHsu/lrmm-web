# T1534 · 框选移动紧凑归档候选

候选仅位于`var/t1534/candidate/docs/evidence/`，尚未安装到公共docs，也未提交。原件未改；本项完成归档字节核验，不代替T1533实际独立审查。本冻结时T1533结论待root补入，不能预称独审通过。

## 候选内容与安装映射

`archive-mapping.json`逐件保存原source路径/字节数/SHA、建议target路径、编码、目标压缩SHA及回解SHA。`target-manifest.json`是83件候选的目标路径→SHA总表。建议六个目标目录：

- t1526-marquee-movement-assets：完整最终候选/测试、最初报告前稿、10项来源检查与7组组合日志、原source manifest。
- t1528-marquee-predecessor：891前像adapter、原16MiB错误版及probe失败、修后完整11项记录、指纹。
- t1531-marquee-root-review：原表达式/括号与版本误认失败、原draft/修后源、最终安全计划/接口检查及报告，保持原报告对各失败性质的区分。
- t1530-marquee-preparation：两原外壳、原draft及中间版本、freeze/build/audit/release脚本、pins01/02、runtime01/02、active/released两租约、prepare/execute01失败及02完成、root资产/审计日志。原`var/t1530-pins.json`是01文件，未伪改名或内容。
- t1530-marquee-unstarted01：原not-started-audit/offline-after。**不包含01 execution-sources.tar.gz**，仅`archive-mapping.json.external`绑定原路径/大小/SHA；必须保留原件。
- t1530-marquee-actual02：原report/raw/root-audit/root-replayed-assets/offline-after、3张原PNG、02原execution-sources.tar.gz。

文本全部UTF-8严格解码后gzip(level9,mtime0)，原字节回解完全一致；PNG与02tar原样复制，不重编码、不重新打tar。83件原18,958,881B压为12,555,243B，其中79gzip/3PNG/1tar。路径保留在总映射而非修改原文路径；旧文档中指向var的绝对/相对引用未“修成”伪原件。

01未启动原因是原环境缺playwright，在浏览器/游戏POST之前停止，原execute01.log及not-started-audit都保留。02不是对01报告洗白或覆盖；原02 status仍`observed_requires_root_review`、errors=[]，root-audit单独为`root_actual_right_marquee_four_member_movement_verified`。没有制造actual失败日志，也没有把本项压缩检查当root业务审计。

## 本次实际与未闭合边界

依据原root记录：893→offline894/released，正常login/select、一次move-members、logout共4POST，180秒内实际约14.979秒；630执行源、76原RX、7完整资产观察。普通右框四成员后左点，原73/三74与75/三76、本地完成均由原root审计记录；本项仅核这些原件字节/相互SHA绑定，没有重跑其原包或GUI验收。

服务器到达、持久化、Windows对照、活动宠生命回退修复仍false；主人旧+22原因未明债继续保留。不能把四成员样本称成非默认两成员样本。新T1533独审报告需root收到后单独增加目录/manifest，不改本冻结manifest或冒充已包含。

## 源码归档核验

`execution-members.json`保存02原tar的完整630普通成员路径/大小/SHA。已流式核：无绝对/父级路径、无重复成员、无link/特殊类型，成员全集和逐字节SHA精确等原report.source_sha256与runtime02.driver_source_sha256；原tar SHA亦等root-audit.archive_sha256。未解包运行、未重新打包、成员内无嵌套tar。

原report的一个opaque历史tar引用仅保留其原路径/SHA于`archive-mapping.json.opaque_history_references`，未递归复制/打开重打包；01重复约7MBtar同样只原件外部引用。**这个紧凑候选不是包括所有外部历史源码tar的自足包**。原02tar内既有JSON/源码仍原样保留，未删成员降低来源证明。

`archive_candidate.py`仅本地读取封闭路径、复制/压缩、逐字节/hash核验；首轮`archive01.log`通过。`checks.json`固定83文件回解、所有source末核未变、630成员与report/runtime一致、原raw76行、两lease released及01零业务状态。未调用wrapper/main/attest、未导入生产执行栈、未重测10/7/11或根功能组，没有网络/SQL/浏览器/服务动作。

`task-draft.md`是供root采用的小任务文案，未写公共task或CURRENT。此目录`sha256.json`覆盖交付脚本/清单/说明/草案及候选全部文件；自身摘要在最终交付消息中。
