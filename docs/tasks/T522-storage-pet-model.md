# T522 仓库宠物独立记录与存取双证纯模型

2026-12-08；基线 `27efd2e`，任务分支 `codex/t522-storage-pet-model`，工作树 `/Users/jun/.codex/worktrees/t522/lrmm-web`。仅修改 `gateway/storage.py`，新增 `gateway/storage_pet.py`、`tests/unit/test_storage_pet.py` 和本文。依据 CONTRACTS 末尾 root 冻结的 T519/T522 接口及 T519 原契约/证据 JSON；复用原 `entry.pet_entry` 和 `pet_view` 字段偏移，未重新研究全历史、原二进制或查询配置。

## 实现

`storage_pet_request(npc, action, slot)` 恰为 `F7 npc 06 action slot` 五字节，严格整数与范围，存入口袋源 0..19、取回/详情物理库源 0..59。没有目标槽、数量或 serial 参数。现有 F8 opaque record parser 未更改。

`decode_storage_pet` 独立解码严格 240 个小写十六进制字符，接受原 storage1/口袋与 storage2/仓库地址，完整保留 120B、SHA256、NUL 前名字原字节及全部未命名字节。名字解码失败保留 name_hex，name 为 None。不修改 `entry.pet_entry`、不产生 owner generation/provenance。stats、装备 item/duration 是独立新列表。

`matches_summary` 只接受完整一致的独立 storage2 解码结果，比较 slot/resource/name_hex/level/sex/variant 与 record91 对 raw52；畸形或不符返回 False。存入 F80701 的内源 record 不能混用为仓库详情。raw53/raw54 不由 record 推导、不填零，也不声称已经详情重复验证；目录原值仍由调用者保留。

`StoragePetTransfer` 按冻结接口建立不可变源原文与预期首空槽。存入要求口袋原源原文完全一致、已存数量小于容量，目标扫描 60 物理槽；取回源须在 stored_slots，目标扫描 20 口袋槽。源域边界独立于购买容量，库槽59在容量1且存在时允许取回。普通无装备前置字段检查保留；variant1、零等级不附加拒绝。实际 duration_type/restrict profile 仍由未来会话可信 provider 审核，record92 不充作时效资格证明。

存入只接受 F80701 外槽为预期库槽且内 record120 完全等于口袋源，加真实91清精确源槽；取回只接受真实67到首空口袋、118个非地址字节完全等于仓库源，加 F80700 清精确库槽。支持两证逆序；不伪造目标 record，不将详情/目录/重入用作 ACK。两观察共享严格递增接收序号，屏障前、重复或旧序号不推进。合法已知2..6拒绝只在零证据时 rejected，部分证据后 conflict；未知拒绝保留 raw_result 为 unconfirmed，部分证据后 conflict。终态锁存；finish 仅支持 unconfirmed/conflict。

畸形观察沿既有 gold 模型惯例抛 ValueError，原状态与接收序号不变；调用者必须终结恢复而非重发。合法却错误的方向/槽/原文是 conflict。`public()` 返回独立快照与原源、目标、两证标志、原码、状态和原因。

## 离线验证

全部测试采用合成记录，未载入凭据或创建真实游戏请求。

- 新增16项 `test_storage_pet.py` 通过：外库0/内口袋5、首空物理槽、库源59与capacity1、同resource不同原文、详情与owner域隔离、坏名字、装备偏移、两方向/逆序双证、单证/旧序号/重复、任意时间原字节差异、错误槽/方向、2..6及未知拒绝、部分证据后拒绝、终态锁存、公有返回隔离、截断/多尾/metadata布尔及浮点拒绝。
- `python3 -B -m unittest discover -s tests/unit -p 'test_storage*.py'`：615项通过，包含上述16项；执行耗时16.254秒。
- `python3 -B -m unittest discover -s tests/unit -p test_entry.py`：8项通过，确认既有owner入口未放宽。
- 最后对摘要列表元素类型补强后重新运行16项宠物专项通过；`git diff --check` 通过。

## 未验范围及交接

没有 API/SQL/游戏动作、网关启动、服务进程或缓存操作，没有旧项目写入。上述纯离线结果不代表实服存取、真实字节相等、地图移动、刷新/断线恢复、SQL保存、跨角色共享或Windows视觉已验收。严格原文可能在首个实服样本发现92..99等差异；应保留原证据交root有界核实，不擅自忽略字段、不补ACK或盲重发。

全资产前像、真实owner归约后列表连续性、epoch/NPC/session身份、共享锁、超时/断线和历史收据由下一会话承担。模型不写 world/state/lifecycle；root后续将本模块接入既有地图仓库、正常宠物tab及真实反馈/恢复闭环，已有可靠移动与仓库证据复用。本任务不更改公共会话、状态、前端或当前持久规则。

交付commit后停工，等待root验收和集成。当前任务树/分支保留：尚待主验及集成，无 `var` 独有产物；里程碑验收后由root核集成补丁等价、所有tracked/untracked/ignored成果归档，再按既有规则统一清理。没有删除树/分支、推送或改变main推进方式。
