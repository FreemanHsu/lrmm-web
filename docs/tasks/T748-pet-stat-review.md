# T748 · 自有宠药品会话独立有限复核

只读审查提交0fba5bc9ec8b629609fa9b14f28475b85c862784，路径/Users/jun/.codex/worktrees/t745/lrmm-web；该实现者已停止。root正接UI，禁止修改实现树、网关、其它任务/公共文件。允许仅写本任务记录与docs/evidence/t748-pet-stat-independent.json到主库，无需新实现worktree。生产共同基线是T745冻结提交，不依赖root未提交UI。

目标：独立查共享submit_economic集成、真实OwnerPet BD归属、85双证、写水位、旧连接/代际/全快照/未决恢复/自然回复是否误确认、复用请求ID是否重发。必读T745/T743任务与research、pet_stat_session.py、pure、standalone改动、inventory_history、owner_pet_session以及相关25项测试。不要重复全量默认或扩大原族研究；选3–6个具体独立边界探针，使用已存在正常生产fixture，不修改期望让错误消失。原数据全量可复用。

所有检查仅离线，禁止网络/API/SQL/Chrome/进程服务/账号/配置/共享缓存/旧项目；测试python -B避免写实现树缓存。输出具体发现、代码位置、探针结果和未验界限，有bug报root不自行改。root唯一实服与最终验收。交付上述两文件，列独有材料位置后停止，不提交主库公共文件。

## 独立复核结果（2026-12-09）

已完成并停止。审查 HEAD 严格为 `0fba5bc9ec8b629609fa9b14f28475b85c862784`；冻结树检查前后均干净。限定范围未发现实现缺陷，无实现修改、无提交。T745/T743任务、原机制research、纯模型、共享发送/恢复接线、OwnerPet适配及25项既有session测试均已阅读；复用既有报告，不重跑默认全量或原族研究。

六个独立离线组合探针通过，0.151s，0失败/错误/跳过。使用既有正常生产入图片段、真实dispatcher与Connection锁，writer/地图为原测试夹具；不把这些结果称为实服证据。

|探针|结果|
|---|---|
|写锁等待时主人HP/MP、其他宠BD和目标同值BD共同到达|未写前零帧、零ACK；实际write RXfloor=14；之后源85单证仍pending，当前目标BD后confirmed，仅1帧84|
|实际应用其他宠BD后，适配器尝试冒认目标槽|候选重放与真实after不符，conflict；stat证据仍false。故障仅注入观察接线，未改生产投影或预期|
|源3→1多扣、3→2→3回滚|两例均conflict；迟到目标BD及同ID请求不改变终态，不重发|
|先目标BD，再真实完整68，再真实66入图与旧timer到期|旧结果unconfirmed保持在inventory_previous；旧timer不关闭新会话；迟到BD/85不补ACK、同历史ID拒绝；84共1帧、69共1帧|
|排队取消及排队时替换zone|两个分支均零帧；取消保留unconfirmed；旧发送/连续性检查不abort替代连接|
|旧水位回调、重复回调、其他宠/主人/错误属性BD与同ID重入|都不提供目标stat证据；当前源85+目标BD才confirmed；变体拒绝、返回副本隔离；仅1帧84|

## 代码结论与界限

- `gateway/standalone.py:932`：复用共享submit_economic，Connection写锁内复核entry/client/zone和完整宠/源前像；无await的write guard才开放RXfloor。
- `gateway/pet_stat_session.py:212`、`gateway/owner_pet_session.py:119`：只有成功应用的当前OwnerPet记录提供代际/资源；before、候选apply与实际after严格比较，不给浏览器身份或错误BD补归属。
- `gateway/pet_stat_session.py:184`、`gateway/pet_stat_consumables.py:118`：源必须实际85精确减一或末件清槽；完整快照结束旧操作。属性和源任一单证均不够，回滚/多扣不确认。
- `gateway/pet_stat_session.py:100`、`:146`、`gateway/inventory_history.py:26`：请求ID重入复用回执，变体和保留的历史ID拒绝；旧上下文/恢复历史不重发，不关闭替代传输，不以恢复快照补ACK。
- 自然回复不要求等于本地预览。协议85/BD无请求ID，目标写后自然回复可能成为stat观察，但仍必须配合实际源85精确减一；这不证明药效的精确因果增量。主人/其他宠/错误属性的自然回复不能补目标证据。

未验：真实消费/拒绝/隐藏门禁、断线持久保存、网页和原Windows操作；未独立穷举十项profile或所有罕见生命周期切点，未复跑既有25/247项。root继续按功能闭环做代表实服验收，本报告不把功能标为完整验收。无网络/API服务/SQL/浏览器/后台服务/账号配置/共享缓存操作，Python使用`-B`。

## 可复现材料与停止

唯一材料为本任务单与 `docs/evidence/t748-pet-stat-independent.json`。JSON内含完整六探针源码、逐项结果、原始unittest输出、输入SHA256与复现命令；不依赖任何独有var产物。未新建worktree/分支，无后台进程，冻结树已停止使用。清理T745前保留该冻结提交可供重建；JSON中FROZEN路径重建时应对应同一提交。
