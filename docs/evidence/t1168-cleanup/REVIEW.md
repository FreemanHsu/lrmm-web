# T1168 · 五棵停止旧树清理前只读核验

结论：五树均可在root补齐所列产物归档、建立并verify恢复bundle后清理；此处没有执行清理，也没有创建bundle／改.git／分支／附件／进程。root确认的停止状态作为任务前提，本审未作进程或实服查询。活跃T1166／T1167只在worktree登记表中记录，未进入或扫描其树。

冻结主HEAD `172b3ad5bd593a15c63840289cc911ddad2052e7`，审查前后未变。五树都在当前git worktree登记中，porcelain状态为空、无未跟踪非忽略文件；独占产物均为ignored普通文件。无private-name、symlink、非var独有文件或缓存文件。旧树中的tracked var均与主库Git内容相同；这些历史tracked文件由Git恢复，不应重复当成独有未归档材料。

## Git交付与恢复基线

全部交付HEAD都不是main的实际祖先（顺序cherry-pick）；各只有一个分叉交付commit。`git cherry`全部为 `-`，独立stable patch-id也分别找到下表精确主库对应提交。各merge-base均为main实际祖先。

|树／分支后缀|交付HEAD|主库等价commit|bundle所需共同基线|
|---|---|---|---|
|t1144-pet-unequip-session|3b7be1020aa71dfda9d78c3f81fc0edc59d11525|5a1147a61892443e7a03e76af2b10e12061ff1d5|e48a3276a7c259b1f488a5c5e75cb574af0a149d|
|t1157-refined-attack-source|d5f15f9b1eb759d46c7a29b414475785ea249469|d3beb76d69542b1041674b4e4d3a5dfcab7f64b4|c938a3b13e0f074140411c891f7fee8a2e89eab6|
|t1159-refined-attack-model|535efe71920b92237a4154ff16889273584e32bb|7f67a448e5517ab3337b14ecec36ee930931b38c|64defce1dd5b0795f7570fa07d0571f58131d64c|
|t1160-refined-attack-ui|54a279800a028964fd2082a43dc76d0ac604c650|7ca0cdca6b4e22eb557bd763036c766891e9607b|64defce1dd5b0795f7570fa07d0571f58131d64c|
|t1161-refined-attack-config|5f5c76b0a183e610516fdc776c435b36a182f92a|b344d57e29f7cf151b36cab2755cbbfd4b86b62e|64defce1dd5b0795f7570fa07d0571f58131d64c|

实际分支均为 `codex/` 加上表后缀，路径均为 `/Users/jun/.codex/worktrees/tNNNN/lrmm-web`。逐提交patch-id、完整分支／head／基线见各inventory JSON。root可做包含交付HEAD的独立bundle，或以表中基线为前件的增量bundle；后者必须保留基线对象和映射。清理前后均需verify并核SHA，不能把ref字段存在当作恢复验证。

## 产物归档最小清单

|树|既有独占产物|现已核同归档|仍需补存|
|---|---:|---|---|
|T1144|43文件／506,953 B|var/t1144→docs/evidence/t1144-delivery；t1147→t1147-public-review；t1152→t1152-occupied-equipment-review；t1153→t1153-option319-current-review；t1155→t1155-synthesis-material-source，43份SHA全同|无旧材料缺口；仍需本树恢复bundle|
|T1157|16文件／166,508 B|var/t1157→docs/evidence/t1157-refined-attack-source，16份SHA全同|无旧材料缺口；仍需本树恢复bundle|
|T1159|6文件／30,070 B|var/t1162→docs/evidence/t1162-target-acquisition-review，2份／13,956 B核同|**完整var/t1159：4文件／16,114 B**|
|T1160|14文件／108,323 B，不含本次审查|var/t1164→docs/evidence/t1164-browser-review，5份／16,574 B核同|**完整var/t1160：9文件／91,749 B；另加完整var/t1168最终审查目录**|
|T1161|6文件／13,540 B|未找到已指定归档对应|**完整var/t1161：6文件／13,540 B**|

已列旧产物共85文件／825,394 B，66文件已有精确归档，19文件／121,403 B需补存。目录内原失败、空日志、生成脚本、真实模型fixture、查询模板与sha256都应保留，不能只拿最终成功日志。每个文件路径、大小、SHA、archive路径与核同结果在 `tNNNN-inventory.json.artifacts`；未归档精确文件清单在同件 `not_yet_verified_archived`。

本次T1168报告生成会改变自身目录，因此inventory明确排除 `var/t1168/`，以最后 `final-review-sha256.json` 单列最终报告文件。root应在收到“已停止”后归档整个目录（包括该manifest本身），避免归档运行中的自引用清单。报告01最初只配置部分已知归档映射，报告02补齐T1147/1152/1153/1155/1162逐文件核同；不是产物丢失或恢复失败，两日志均保留。

## 执行边界与交接

所有git操作仅status/list/show/log/cherry/merge-base/patch-id，`GIT_OPTIONAL_LOCKS=0`、fsmonitor关闭；读取候选文件仅为路径、大小、SHA，未打印文件内容。没有访问凭据、服务、网络、游戏或SQL；private-name规则在哈希前筛除敏感候选，本次没有命中。没有移动、删除、清理、改分支或解除附件。

主库／集成分支、T1166 `codex/t1166-refined-attack-live`、T1167 `codex/t1167-refined-attack-assets` 全部保留。本子任务完成即停止，不再写旧树；最后是否清理由root按归档/bundle/fresh登记执行。
