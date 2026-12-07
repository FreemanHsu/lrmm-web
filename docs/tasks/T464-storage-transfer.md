# T464 仓库物品纯双域确认

2026-12-07；独立 `codex/t464-storage-transfer`，基线 `c0575d5`。仅新增 `gateway/storage_transfer.py`、`tests/unit/test_storage_transfer.py` 和本记录。复用 CONTRACTS 仓库段、T459/T460 原规则与 T462/T463 完整记录模型，不追加原文件研究。本交付停止写入等待 root 验收集成，未开放网络入口，未实服验收。

## 接口与范围

`StorageTransfer(request_id, direction, source_slot, quantity, pocket, stored, capacity, barrier)`；direction 为 deposit/withdraw，两个 map 是字符串规范槽键和完整八字段记录，非空 item/count 为 1..65535，拒绝 bool、缺字段、额外字段、别名键及物理越界。背包物理 0..79，仓库物理 0..59；仓库容量 1..60，既有容量外物品仍保留，取源必须在容量内。目的仓库新槽必须在容量内，目的背包新槽在 0..79。目的域无任何同 item ID 记录且有可用空槽才创建；不推测同 ID 堆叠属性算法。源 duration 必须 0，其他属性允许原值但转移必须逐字段一致。quantity 为 1..源 count。源完整 before-image 及双域完整前像深拷贝保存。

`public()` 精确包含 kind=storage_item、request_id、direction、source_slot、quantity、item（物品 ID）、expected_source（完整不变源记录）、status、source_observed、destination_observed、target_slot（初 null）；收到拒绝后另含 raw_result。返回值深拷贝。

`observe(domain, records, changed_slot, mode, sequence)` 只接已应用生产 85/F8-05 的完整当前域，domain 为 pocket/store。pending 返回 None，终态返回状态字符串。仅接受 mode0/1，store mode7 特殊清除保守 conflict；详情 mode8 及未知 mode 抛 ValueError，不能补 ACK。普通 mode 必须与指定槽在已应用 map 中的存在性一致。

发送屏障后的源必须精确减量或整堆清空，目的必须新增唯一服务器选择的合法空槽，数量和原属性精确匹配；两个域可任意先后，两证齐才 confirmed。changed_slot 必须就是相应实际变更槽；所有其他记录（含 duration）不变。净数量守恒由两侧精确后像保证，不指定/预测目的槽。相同前像 refresh 不增加证据；已见后像允许相同重复，回退、第二槽、属性或数量异常均 conflict。记录/元数据格式不合法抛 ValueError 且不累计证据，调用方负责关闭并恢复，不重发。

`sequence <= barrier` 直接忽略，允许忽略旧 malformed 数据；序号必须非负精确 int。模型不自行处理全局收包排序；调用方顺序转交同 owner 的生产事件。终态对迟到、重复及 malformed 事件全部锁存。

`observe_refusal(raw_result, sequence)` 仅供唯一 pending 的 F8/05 拒绝：审核码 2/3/4/5/10/11 且无任何变更证据时 rejected，保留原码而不夸大唯一原因；未知合法 byte 在无变更时 unconfirmed；任一部分证据后任何拒绝均 conflict。非 byte 抛 ValueError。`finish(status)` 只允许 unconfirmed/conflict，不允许外部强制成功或拒绝；超时、断线先收束，恢复快照不补旧 ACK、不重发。

## 调用方与验收边界

root 会话负责原物品可存标记、完整仓库目录及详情、背包完整性、角色/NPC/epoch/代际、唯一 pending、共享资产锁、实际写锁屏障和真实单次发送。无服务器事务 ID，因此确认只称隔离窗口内观察后置条件，不证明因果归属、SQL serial 或持久化。纯模型不发包、不写 world、不伪造资格；后续正常玩家入口、实服存取、关闭重开/重登及单边中断恢复仍须 root 完成。

## 离线验证与清理材料

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage*.py'`：全部 50 项测试通过，其中本任务 19 项。覆盖两方向、两顺序、部分/整堆、所有合法空目标槽、源物理端点及 u16 数量、属性保全、其他资产/回退/第二变更、同 ID 拒开、时效、容量和物理界限、全部已知及未知拒绝、partial 拒绝、旧序号、迟到终态及输入/输出别名隔离。

无网络/API/SQL/账号/进程/cache 操作，无原资料及公共文件修改。所有独有产物均是上述三个跟踪文件，无仅留 worktree var 的材料；里程碑集成验收后可按主协作规则核对补丁等价和干净状态，再清理任务 worktree/分支。
