# T1451 W2 外层有限候选

交付 `w2_recall_candidate.py`，只在 `var/t1451`，没有修改共享实现、执行源或原报告。未 import 根执行入口、未调用 main/attest/prepare/execute、未启动浏览器/网络/SQL/进程。当前 W1 尚未开始，无真实新 A/B 材料，900 秒窗口没有由本任务启动。root 通知 Windows CUA 仍不可用；此候选归档待条件恢复，不能据此直接执行。

## 接入与阻断前件

复用 T1438 外层结构与 `var/t1411_web.py` 的实际认证、build、run_steps、正常 close；唯一业务运行是已审 `var/t1441/recall_composition.py` 返回的 `bundle.run(x)`。没有重写三宠召回流程，也没有召唤、移动、恢复或额外业务入口。实际 UI 是原 goto/select slot0/arlen1707 后调用 bundle；原完整 raw 生命周期和完整资产守卫不替换。

执行前由 root 审核并固定 `var/t1451/w2-evidence-reference.json`。本任务没有创建该文件，也没有创建虚假 report/release/native 文件。引用必须精确为 `{owner, purpose, paths, pins}`，owner=root，purpose 等于候选 PURPOSE 字符串，paths/pins 都恰好七键：w1_report、w1_raw、w1_release、native_journal、native_plan、native_closure、native_release。路径均为真实原件绝对路径，pins 为原字节 SHA256；完整文件位置/大小/普通文件、真实 A/B、自然 MP 门、W1 与 native 关闭/release 的验证仍由已审 composition.evidence 完成。七文件语义见 T1441 README，不另创 schema 或假 ACK。

当前默认 runtime/active lease/released lease/output 均在 var/t1451，首次路径一次性使用。root 若采用不同实际路径，应先修改候选常量/cfg 并重新冻结来源，不允许运行时传任意目录。候选无额外 CLI，只有继承方式的 --prepare/--execute；这只是供 root 后续审核采用，当前没有执行授权动作。

与 T1438 的必要区别：W2 的 attest 使用原 base.attest，再精确比本次已 seal 的 W1 terminal 全部 mode/phase/epoch/entry_generation/retry/world/pending/transport/ready/connected/latest。不能继续套开始 W1 前的旧873/历史 metadata。真实 native 已关闭/无进程与 UI 342 证据仍由 root 承担，纯字段验证不是现场证明。当前 base.DEPLOY/加载产品检查原样复用；若未来自有部署改变，root 须先更新并审核明确来源，不能跳过 loaded product 比较。

## 时限、来源与清理

prepare 与 execute 在任何 attest/browser/auth 前先核真实七文件与900秒边界；prepare 在 attest 后再核一次。W2 lease 为 min(issued+180秒, 本次 W1+900秒)，不重新开始总900窗口；issued/attested 同 UTC，执行时距签发<120秒且未过期。compose 使用真实同 host UTC/monotonic clock，每次非清理写前重核七文件、来源、当前W2与总窗。scope 固定 login1/business3/moves0/resync0/economics0。原 build 来源、base slot0/arlen、完整 body/UUID、当前源和 stage 顺序由 composition 与原 base 双层保留。

来源闭包沿 T1438：gateway/web、全部 browser Python、auth/filter/metadata/loading/base、T1436 及其全部 pins、原资产桥接、原分析器/计时源、固定七文件与引用 manifest。本候选 pin 已审 composition SHA。runtime/source/head/deploy/active lease/reference 均冻结，业务前 source_guard 重核；不改 base.SELF 或原函数对象。

finally 无条件走已有 x.close，先保存真实 close/end/root_action_required，再独立原 raw≤8MiB 与 source 审计，最外 browser.close。业务失败不会因 raw 失败被伪改为成功。正常清理不因业务时限到期被禁；完成后仍复核 W1→结束≤900、W2→结束≤180 和唯一六 POST（login/select/recall×3/logout）、真实 http_status200、errors空，越界仅保留失败并让 root 核收尾，不补业务。原 composition 的 normal_close_pending 中途字段保留；实际最终 normal_close/source/tail/root audit/lease release 必须 root 另行完成，本候选不自动释放 lease。

## 有限验证与原件

`check.py` 只 AST 提取 reference_shape/lease_end 及纯完成条件，六组首轮通过（check01.log）：引用缺键/额外键/非法SHA/相对路径，180秒与剩余总窗裁剪，缺真实材料在 attest 前拒，原 composition/base pins，正常六请求与错误HTTP/额外resync/超时拒，cleanup失败不被覆盖，关闭→归档顺序和语法。

没有运行真实 root main/prepare/execute，也没有以合成请求证明真实 W2/认证/关闭可用。完整三收回原包/资产组合已有 T1441 的有限离线验证，本任务未重复其整套。不会用本检查替代未来真实源冻结和 root 独审。

静态整理时发现新完成检查误取 request.status；原 OwnedSession.write 明确记录 http_status。已最小修正，保留 `candidate-before-http-field.py`；该旧稿没有被执行，不伪称运行失败。纯检查首轮全通过，无被覆盖的失败日志。

另，任务要求的 `var/t1441/REVIEW.md` 实际不存在；已读实际 `var/t1441/README.md`（含完整契约与原失败说明）及源码。未因此建立新研究范围。源码与本次读源指纹见 sources.json / SHA256.json。交付后停止。
