# T1271 · 普通878正常强化页面

必读T1266/T1269、T1263/T1264原证、当前EquipmentEnchantUI及旧877有限实现。追加精确第六固定profile878/option8/1，顺序875/311/319/876/877/878，保持旧legacy单875及2/3/4/5前缀。未知、重复、乱序、类型/字段/target不符不能开放。继续正常背包材料/目标选择、预览、取消及确认，不增新面板或入口。

仅拥有web/equipment-enchant-ui.js、tests/js/test_equipment_enchant_ui.js（若实际文件名不同先以rg定位）、必要新增同类纯UI测试/fixture、docs/tasks/T1271-refined-strength-ui.md、var/t1271。不得改后端、共享宿主/API/锁/正常browser driver、共享缓存或公共文档。与T1270独立，只依T1266固定公共profile，不需要等待backend工作树。

普通878材料count1..999、目标仅普通201/5910，预期8/1来自可信profile；固定材料2/3/4不能显示成功。完整前像/代次/当前owner/共享busy/确认callback后的最后检查及旧历史锁维持。源或能力撤销、材料切换、取消零POST、旧HTTP/晚收据不能恢复失效选择；显示实际服务器状态，不造数量/属性，不推断力量收益。

验证使用现纯JS harness，覆盖六能力及旧前缀、878两普通目标/末件和多件、确认/clean拒绝/缺证/冲突、错option与固定结果2/3/4、跨材料/取消/撤销/迟到；旧全部UI检查保留。没有后端时可按既有模型对象形状合成有限fixture，必须标离线，root之后用真实模型及正常页面验证。不得HTTP/SQL/凭据/服务/浏览器或实服。一个有限提交，停止待root顺序集成。
