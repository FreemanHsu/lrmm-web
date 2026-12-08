# T794 · 正常背包装备附加属性UI

必读CONTRACTS顶部T792–T795、T790原机制、gateway/enchant_profiles.py、web/dye-item-ui.js与其UI tests、web/equipment-ui.js。共同基线由root分派。

独占web/equipment-enchant-ui.js、tests/js/test_equipment_enchant_ui.js、本记录。严格实现CONTRACTS global/DOM/API/public接口，仅独立模块，不改index/world-player/LiveConnection/gameplay/共用gate；root接线。正常材料/目标选择、预览消费1与目标附加属性、确认/取消、三证收据、未决读同步/历史/迟到隔离；不假改world，不按HTTP成功确认。支持875→201/5910普通记录；201当前主人可强化不等于可穿戴，UI不承诺当前可穿戴。顶层capability严格匹配；view.enchantGate排除自身busy防递归。

DOM离线测试成功/拒绝/取消/部分证据/失败未知/恢复/迟到/重复id/换代/源变更/关窗所有权，名称textContent。仅离线无Chrome/网络/秘密/缓存/实服。提交仅三独占文件、测试与边界，停止待root验收。


## 交付 · 2026-12-09

共同基线 `2ab4e92`，隔离分支 `codex/t794-enchant-ui`。独立模块与离线DOM测试完成，待root接线验收；仅修改本任务及两独占源文件。没有Chrome、实服、网络、秘密、配置或共享缓存操作。

- `EquipmentEnchantUI(view)` 提供契约的sync/event/clear/close/cancel/busy/selectMaterial/selectTarget/select，以及confirm。材料、目标select与预览/确认/取消按钮均正常绑定；材料背包入口调用selectMaterial，随后选择目标并点击预览。名称仅textContent，消费固定1，显示原规则固定成功及服务器结果约束；201明确不等于当前角色可穿戴。
- 顶层 `enchant_capability` 精确七字段与目标列表校验；普通材料875完整八字段/count1..999、目标201/5910完整八字段/count1/五附加零。两完整前像与epoch/request_id一次POST `/api/inventory/enchant`，不修改world。
- 当前收据只允许严格匹配意图；confirmed必须材料85、目标85和本目标成功C4三证。rejected无资产证据且C4拒绝才释放，conflict保留实际错目标或矛盾C4诊断。缺证/未知保持所有权、至多一次只读refresh，不重发；fullsnapshot不能补ACK。终态锁定，旧ID/epoch/stream/owner及迟到HTTP隔离；关窗不释放已发送请求。
- root须提供七个DOM节点 `enchant-material/target/select/confirm/cancel/preview/status`，顶层能力与world.inventory_operation/inventory_previous，并先投影权威85再event。`view.enchantGate()` 排除本UI的busy；外部共享gate可读取本UI.busy。本任务未改公共接线、页面、白名单或构建清单；新web源文件按现有忽略规则force-add，仅此文件。

验证：`node --check web/equipment-enchant-ui.js`、`node tests/js/test_equipment_enchant_ui.js`（21组通过，包含三证6种到达顺序）、`git diff --check`通过。测试包括普通两目标/单件与999堆、取消零请求、完整意图且不改world、严格能力和双源、共享门禁、换代/死亡/源与能力变化、拒绝/冲突/单证/HTTP非确认、未知及恢复、只读历史、迟到/重复ID、关窗保锁和安全名称。未宣称浏览器、真实消费、拒绝恢复、保存或穿戴验证完成。初次工具使用python不可用，改python3；隔离worktree写入需沙箱提权后正常完成，与产品行为无关。
