# T1542 · 完成运动后真实重登及 Shift 选择（归档候选）

本目录是 T1545 的**原件归档候选**，不是新增业务审计。当前接受结论来自已冻结 root-audit；T1544 独立实际审查不在本目录，须由 root 后补，不能据此目录宣称独审完成。

原 report 保留 `observed_requires_root_review`，root-audit 保留 `root_completed_movement_position_reentry_verified`。按原件字段：895 入图 → 896 正常离线；11.878216秒；仅 login/select/logout 三POST，均200，无 move/cast/recall/resync。原69RX、五份完整资产观察、新66主人位置 `[93,106]`、页面 Shift 添加与同entry硬刷新零业务请求、最后实际尾为空是 root 已审事实。本归档不重证这些业务结论，不独立目视图片。

root 仅证明后续真实重登位置核同原已接受运动目标，`server_arrival_verified=false`、`completed_recovery_verified=false` 仍保持；不能将这次无resync流程写成完成态resync成功。原主人+22/宠跨entry生命差异、effect与persistence边界继续保留，不称已保存或已修复。

## 原路径映射

`manifest.json` 精确映射34原件：wrapper、pins/runtime/active/released，var/t1542的11件原草案/脚本/错误与修后日志，var/t1543全部10件审查文件，以及actual目录8件原件。

- 31件文本采用 gzip level9/mtime0；source SHA/bytes 对解压原字节，另列 stored SHA/bytes。
- 两张PNG与一个 execution-sources.tar.gz 逐字保留，不重编码、不再次gzip。
- 原件共13,882,388字节，artifact存储10,681,927字节。
- 623个执行源tar成员逐名称/类型/原字节SHA核对 report.source_sha256；唯一集合、原tar整体SHA及rootaudit关联核同。结果在 `execution-source-members.json`。内嵌旧tar仅作为普通成员字节哈希，未打开。
- 所有34原件末次SHA及原目录文件清单不变，见 `archive-checks.json`；没有修改、删减或重新格式化原report/raw/log。

`references.json` 引用既有 `docs/evidence/t1540-completed-position-helper` 中T1541的六件已公共归档，核解压SHA，未重复打包旧source或旧历史tar。当前executiontar自身包含什么则原样保留。

## 首轮归档错误

T1545首轮已完成原件压缩与623成员核验，随后因错误假定既有T1541引用为7件而停止。实际公共manifest列六件，均存在且SHA正确；改成准确六个文件名集合后通过。`preparation/` 保留首稿、首轮失败与修后脚本/日志。不是原游戏失败，也不是丢失归档。

本候选未做Git操作、公共docs写入、服务/游戏/浏览器/网络/SQL；T1544后补与正式复制由root完成。
