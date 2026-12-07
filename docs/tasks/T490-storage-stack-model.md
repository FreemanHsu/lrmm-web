# T490 普通堆叠仓库存取纯确认模型

2026-12-08；独立分支 `codex/t490-storage-stack-model`，基线 `6359cb9`。仅修改 `gateway/storage_transfer.py`，新增 `tests/unit/test_storage_transfer_stacks.py`、`docs/evidence/t490-storage-stack-source.json` 和本记录。目标是为后续正常玩家入口提供可集成确认模型；本次不开放生产物品资格、会话、HTTP 或 UI。

## 接口与普通堆叠范围

`StorageTransfer(..., barrier, *, stack_limit=None)`：原八个位置参数、`public()` 字段与状态完全不变。省略或显式 None 保持 T464 行为，包括目的域存在任意同 ID 即拒绝，以及接受任意合法空目标槽。新增模式不改变现有会话调用。

`stack_limit` 是调用方可信物品 profile 的内部参数，必须为严格 int 1..65535，不能来自用户 HTTP 字段。传入即声明已经核验物品为普通可堆叠、可存、无时效及无特殊行为，尤其排除 type60 和 duration_type2；仅凭 wire 字段全零或 maxCnt 大于零不能完成资格认证。本模块不读取配置、不猜物品 ID 资格，8115 只是合成测试 fixture，尚不代表其本批运行时资格。

堆叠源与目的域所有同 ID 记录必须 count<=stack_limit，且 option/option_level/duration/synergy/synergy_level 全零；任一不满足即 ValueError，不尝试特殊归并。此限制也保守覆盖目的仓库容量外同 ID 记录。其他 ID 物品允许原有附加/时效，但转移窗口内必须逐字段不变。

源数量合法后，源后像只能精确减 quantity，或数量全取时普通清空。普通目的按原代码升序查找容量内首个可完整容纳 quantity 的同 ID 堆；无合适堆才选首空槽，不把 quantity 分散到多个堆。存入时仓库满但存在能容纳的堆允许创建；取出时背包占满80格即拒绝，即使有能容纳的同 ID 堆。目的仓库容量外记录不得作为目标，也不得发生变化。

模型计算私有预期后像用于验证实际增量；不会写 world、发送指定目标、提前公开成功或目标槽。`public().target_slot` 仍只在真实目的增量符合预期后填写。目的必须整个 map 与预期一致，changed_slot 为实际目标、mode 为普通更新；源也核对整个 map。因此两域数量、字段及所有非目标资产均受约束，不只核数量净和。

沿用 T464 的发送屏障、唯一 pending 与终态锁存：sequence<=barrier 无证据，两个方向和两个域顺序均可；前像刷新无证据，单域重复不确认，已见后像回退或二次变更 conflict。拒绝原码不改，任一单证后拒绝为 conflict。目录、详情、完整68或恢复快照不能补 ACK。`observe` 无快照入口，调用方只转交已归约的真实85/F8-05普通增量；断线/超时先 finish，再进行独立恢复，不能给快照伪造增量元数据。正常增量事件携带完整当前 map 是核对用途，不是授权将任意完整 map 当 ACK。

## 原代码窄定位与复用证据

复用 CONTRACTS 仓库段、T459/T460、T464、T469，以及 [`t460-storage-source.json`](../evidence/t460-storage-source.json) 中 `label=Store_Item`、VA `[0x80a8f20,0x80a9437)` 的原始字节窗口（SHA256 `4f98f458056b9e654d9ba61751917fff19ef859814eb04f290559440d28a6d64`）。T460没有归档 AddMyStoreItem/AddMyPocketItem，因此补充 [`t490-storage-stack-source.json`](../evidence/t490-storage-stack-source.json)：4个窄窗口共899原始字节，涵盖下列首堆/首空、容量、type60及duration_type2依据，每窗保存函数起点、精确VA范围、ELF文件偏移、hex、SHA256和解读。

原 ELF SHA256 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` 已在提取时核实；既有 ASM SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` 仅是早期定位来源。临时路径只保留为来源记录，不是验收依赖。新JSON的 `reproduction` 提供独立校验与x86-32反汇编步骤；审查者可直接用归档hex，不需临时ELF/ASM。窗口为 AddMyPocketItem `[0x80a3ff0,0x80a40cf)`、`[0x80a4121,0x80a41e6)`，AddMyStoreItem `[0x80a41f0,0x80a4342)`、`[0x80a446a,0x80a44f7)`。本次仅补齐必要原始证据，没有扩展到全区域研究：

- `AddMyStoreItem` 080a41f0：080a4222–4245 读取 maxCnt，零配置转单件非堆叠；080a4247–4272 取得物品仓库容量；080a42a2–42de 升序跳过空槽、不同ID和不足容量的堆，首完整容纳者在080a42f6–42ff加量；080a448b–44da 无合适堆时从0找首空并复制源记录。
- `AddMyPocketItem` 080a3ff0：080a401f–404b 同样读取 maxCnt；080a4080–40b3 升序扫描80槽并检查同ID和完整数量；080a41a9–41b3 加量；080a4158–418f 无合适堆后从0找首空。
- 上述两个同 ID 分支没有比较附加字段，因此本模型保守拒绝非普通同 ID，不能把原ID匹配解释成特殊属性相容性。080a42e0–42f1、080a40b9–40ca 在不足容量且物品类型字节为0x3c时返回-2，不继续普通扫描；080a430e–431b、080a4121–412e 在duration_type2进入时效处理。调用方可信 profile 必须排除这两类，不扩大本任务范围。
- `Store_Item` 取出前080a9077–907e检查背包已用槽是否>79，跳080a929e先回F8/05/04；T460已有完整源码字节与拒绝合同，不另复制一份。原请求无目标槽，源变化/目的变化顺序与接收屏障仍沿 T460/T464。

复用 inventory_transfer 的“普通字段全零、精确数量与字段”策略，但不复用其83协议或客户端选择目标；仓库目标选择由上述原服务器规则决定。

## 离线验证与未验证边界

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage*.py'`：291项通过，其中旧 transfer 19项、新 stack 17项。新增覆盖两方向/两顺序/部分和整堆/新槽和已有堆、按槽序的多个同ID候选、容量不足跳过与首空、禁止拆散数量、满仓可合/满背包先拒、容量外堆不参与、同ID各附加字段及超限拒开、数量字段守恒、所有非目标资产变化、单证/重复/回退/二次变更、已知未知拒绝、屏障旧事件、详情和快照不得确认、终态迟到、输入输出及事件别名隔离。`git diff --check` 通过。

补充归档验证：4窗hex长度、VA跨度、逐窗SHA256均一致，并逐窗与已核验原ELF的file_offset内容相等；T460复用Store_Item的范围、摘要、hex内容也一致。此轮只改证据和文档，不重复已通过的运行代码测试。

尚未验证：当前8115或其他物品实时资格、正常网页数量入口、生产会话调用、真实存取/拒绝、关闭重开、持久化及断线恢复。由 root 后续独占实服完成；本纯模型测试不声称SQL或交易因果证明。无网络/API/SQL/实服/进程检查/credentials/cache 操作，无公共文件或 T488/T489 文件修改。

全部独有产物保存在本任务四个跟踪文件，必要原始证据已归档，没有仅留在 worktree var 或临时目录的材料。提交后停止写入，不自行清理。里程碑集成验收后由 root 核对 cherry-pick 补丁等价或实际集成记录、无未保存成果和活跃使用，再清理本任务工作树与临时分支。
