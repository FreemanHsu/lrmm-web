# T794 · 正常背包装备附加属性UI

必读CONTRACTS顶部T792–T795、T790原机制、gateway/enchant_profiles.py、web/dye-item-ui.js与其UI tests、web/equipment-ui.js。共同基线由root分派。

独占web/equipment-enchant-ui.js、tests/js/test_equipment_enchant_ui.js、本记录。严格实现CONTRACTS global/DOM/API/public接口，仅独立模块，不改index/world-player/LiveConnection/gameplay/共用gate；root接线。正常材料/目标选择、预览消费1与目标附加属性、确认/取消、三证收据、未决读同步/历史/迟到隔离；不假改world，不按HTTP成功确认。支持875→201/5910普通记录；201当前主人可强化不等于可穿戴，UI不承诺当前可穿戴。顶层capability严格匹配；view.enchantGate排除自身busy防递归。

DOM离线测试成功/拒绝/取消/部分证据/失败未知/恢复/迟到/重复id/换代/源变更/关窗所有权，名称textContent。仅离线无Chrome/网络/秘密/缓存/实服。提交仅三独占文件、测试与边界，停止待root验收。
