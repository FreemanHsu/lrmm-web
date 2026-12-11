# 阶段暂停保全 · 2026-12-11

用户明确要求停止新批次、整理后paused；不是完成项目。收尾零游戏POST，未重启/停止共享服务，未为补保存而登录。最新实际1001已正常offline1002并released，活动208仍出战，保存待。功能基线10fe400b，交接提交用git读取。

## 保存内容

|材料|内容与边界|
|---|---|
|runtime-and-recovery.json|2026-12-11 14:38:22 CST只读源/缓存/HTTP/进程/无人使用、精确offline1002及释放记录；16份原bundle fresh验证与SHA/heads；旧附件恢复映射路径/哈希|
|runtime-preservation.py|执行该只读核查及依赖保全的原脚本。独占输出，已运行，不可当作新游戏执行入口|
|coordination.json|只有主工作树、无附件/运行子任务；旧三个子执行者额度错误，服务未停|
|original-documents/|五份收尾前核心文档的无损gzip及原SHA，保留原措辞，禁止当当前授权|
|contract-headings.json|原接口标题到CONTRACTS-HISTORY稳定锚点映射；没有删除技术细节|
|matrix-preservation.json|FEATURES的A–I完整矩阵逐字保留校验，不移出任何系统|
|pending-candidate/|T1792严格1001参考、T1793禁用召回包装、预检与6组合日志/输入；未启用、无租约/执行。部分复制元数据仍有旧名称，不当作新实服结论|
|pending-recall-sources.tar.gz|T1793预检的完整616源文件加一个既有opaque证据，成员与SHA已逐一核对；不包含私有配置/凭据或原资源分发|
|PINS.json|本目录文件SHA；不包括它自身，避免自引用|

T1787/T1789/T1790原failed或已接受记录、原包、执行源、独立审计、原journal扩展和释放证明分别在相邻evidence目录；未改写原结果。T1791相关30离线见t1791-unreserved-candidate-wait。没有新完整回归/随机/恢复/SQL/Windows验证。

## 恢复方式和限制

首选保留的主Git工作区及现有var依赖，先读HANDOFF。用户明确恢复后重新核Git、源/缓存/进程使用者、现场及操作权，再重审T1792/T1793。不要使用旧租约或直接执行禁用候选，不把tar中的旧文件覆盖当前后续改动。

必要时可在独立临时目录解包核对保存源。tar保留原仓库相对路径，完整成员哈希位于runtime-and-recovery的pending_source_sha256/pending_opaque_sha256；其中历史opaque只复用已根审记录，不代表重新执行全部祖先。恢复依赖已有Git历史、原客户端资源、生成缓存和本机私有配置；该tar不是完整可独立部署包。

16份已归档旧任务bundle保持原位置`var/milestone-archives/<task>/delivery.bundle`，未删。旧附件解除映射仍在原visualizations路径；实际恢复以verified bundle和heads为准，不因为旧refs字段存在就认为该ref可解析。主聊天附件为空，无额外任务树可清理。

本次交接提交后，主agent会在忽略的`var/stage-pause-20261211/`保存最终HEAD/工作区及fresh现场记录，并建立从771bb3b6到交接HEAD的增量bundle、验证其恢复条件和SHA；该增量bundle需要已有771bb3b6祖先，不能独立重建全部仓库。保全后宿主目标设paused，等待明确恢复。
