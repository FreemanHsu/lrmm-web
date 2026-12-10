# T1426 单次返城实际离线复核

结论：本次有限复核通过，未发现阻断。审查对象是 T1422 已结束的唯一返城，不执行现场验证，也不证明技能 7 学习或数据库保存。

## 实际结果与完整资产

原 report 状态为 `observed_return057_requires_root_review`，errors 为空，正常退出与 source_hashes_stable 均为 true。4 个 HTTP POST 恰为 login、characters/select、唯一 use-return-scroll、logout，均返回 200。实际 868/map111 → 869/map057 `(88,111)`；卷轴袋 1 的 8593 从 98 到 97。

使用实际源码归档中的纯 return_assets helper，重新运行 fresh_proof、808 前像 prior_mapping、三个 idle_proof 和 return_proof。完整原模型收据、原包证明及全资产结果与 report 和 root audit 的 canonical JSON 精确一致，不四舍五入、不扩大容差。只导入纯资产依赖，未导入或执行任何 root wrapper、attest、main。

实际 B0 一次，B1 为零；retry 和 transport 前后相同，64/65 增量均零，69 增量一。因此本次为同 client/同 zone 的正常 B0 新入图，不冒称观察过 B1 交接。原 B0→完整源 85→66→六个 67→68 等入图包由真实 reducer/模型核对；完整 66/68、43/44/4A/46 及必要精确双捕获继续受原守卫保护。

六只口袋宠完整 decoded、地址和本次前后各 120B 全同（每只 offsets=[]，没有实际动用 96..99 例外）；无活动宠。8326 袋 0 完整八字段保持，duration 为 10800；除唯一卷轴减一外，全库存和装备保持。GP 为 7982624、颜色 22176、SP 为 8；全旧技能 1/2/3/4/8 保持，7 未出现。完整 owner14stats、XP、预算、任务等由实际旧代 BD 尾→新 66 与完整资产投影核对，没有以替换 player 比较副本跳过这些前置。

取消前后和真正提交前的 command_writes 相同、无源 85/B0；完整 4 POST 列表与已归档 run 顺序共同支持取消零 POST。总 42 条原 RX，最后 return_final.bridge_ms 之后尾包为空。RX 日志没有被称为捕获 outbound 84；发送结论同时使用真实请求记录和 packet_counts。

记录末态为 offline870，world=None、latest=[]、pending=None、ready=false、zone_connections=0；last_close 为 attempt868/complete=true、roles=login/manager/zone。root-audit 与 released lease 的 report/raw/audit SHA 交叉绑定通过。这里只核保存的正常关闭证据，没有重新读取当前实服状态。

## 执行源与原失败区分

execution-sources.tar.gz 恰 574 个唯一普通文件，逐成员 SHA 与 report/source-sha256.json 一致。550 个 tracked 文件逐一与实际 source_commit `a48ebdc7bdb934e3f3f3652ec1918b48c49ade85` 的 Git blob 相同；24 个非 tracked 文件由原 archive 与运行 source map 绑定。没有用当前主库编辑替代执行源。归档 report 解压后与原 report 字节相同，归档 raw/root-audit 与原件字节相同。

首次本审查探针在纯依赖 import 时缺少不属于 Python tar 的公开静态 cipher-table.json，日志 review01.log 原样保留。仅从实际提交取该 tracked 文件，并核对归档 runtime 内 SHA 后加入独占离线目录；辅助依赖单列 auxiliary-import-dependency.json，不冒充第 575 个归档成员。review02.log 全部通过。

另独立复现根第一次 post-run 审计脚本的 strict_equal 问题：它拒绝原 received_ms 浮点，但原 proof 与重新生成 proof 的 canonical JSON 完全相同。根原失败脚本及说明仍在原 archive/audit-notes；本次不修改。该失败发生在根事后审计，不是实际返城失败；无重复消费或业务重发证据。

## 界限

只离线复核原运行、资产和记录关闭；无网络、游戏、SQL、凭据、浏览器或服务调用。不核当前现场，不作 selected-save、长期保存、活动宠 HP/MP 回退修复或 Windows 对照声明。不修改原 report/raw/归档或公共源。后续首次学习由 root 按独立合同处理。

可复核入口：review.py；结果 audit.json/source-audit.json；原探针失败 review01.log；通过日志 review02.log。执行源原文件及六宠完整前后 raw 在独占 execution/ 和 audit.json 保留。
