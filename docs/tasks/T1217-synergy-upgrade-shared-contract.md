# T1217 · 普通1018装备共鸣阶升级共同合同

原依据为 `docs/evidence/t1213-synergy-source/REVIEW.md` 与 source-evidence.json，原源和有限窗口由 root 核档。原名称含宠物，但实际目标是背包内装备，原C3/00，绝不增加宠物API。当前配置另由T1216固定只读设计/root核实；没有核同前不得部署该能力或实际消费。旧877首次取得/施用/恢复/所选保存全部完成，不重放。

本批能力固定 `{profile_id:'ordinary-synergy-upgrade-1018-v1',material_item:1018,target_items:[9004],quantity:1,min_level:1,max_level:24,random:true}`。源完整八字段、item1018/count1..999、其它aux全0；目标普通9004/count1/duration0、option及option_level保留原字节范围、synergy原字节值完整保持、synergy_level1..24。源/目标slot0..79，所有字段真int非bool，禁止额外字段；目标配置由现9004可信provider和T1213原type1/parts6证据限定。保留旧五enchant profile，不把kind2塞进旧kind0。

公共HTTP `POST /api/inventory/synergy-upgrade` 严格六键 `{epoch,request_id,material_slot,expected_material,target_slot,expected_target}`，共用 inventory_intent/inventory_requests/request_lock/submit_economic/历史，最多256请求及同ID同完整意图只读回取，旧entry历史不能新发。请求复用 `enchant_request(target_slot,material_slot)`，一次C3 00 target source，无数量/等级/概率/GP/宠物ID字段。无自动脱装、穿装、重试或成功循环。

纯模型新 `gateway/synergy_upgrade.py`：`synergy_capability()`；`synergy_material(record,slot)`、`synergy_target(record,slot)`；严格 `synergy_result(body)` 只4字节C4/result0|2|5|6/kind2/target0..79；`SynergyUpgrade(request_id,material_slot,material,target_slot,target,pocket)` 冻结完整背包。接口 request_id/material_slot/target_slot、public()、observe(pocket,slot=None,full=False)、observe_result(pocket,result)、finish(status)，以及 `writable(pocket)` 完整前像严类型核对。模型不做IO/时钟/投影/重发。

public 精确字段沿旧模型形状：kind=`synergy_upgrade_item`、request_id、profile_id、material_slot/material、target_slot/target、status、expected_after={material,target}、observed={material,target,result}；material预期恰减1或清槽，target在结果前为null，收到合法0/2后为原记录仅synergy_level+1/-1，拒绝5/6为原target；result为null或{result,target_slot}。其余状态值pending/confirmed/rejected/unconfirmed/conflict。结果2表示真实降阶，仍是confirmed消费收据；L1原随机阈值必过，伪result2视冲突。不得按当前阈值宣称实测概率。

确认只允许同代写前RX floor之后：匹配C4（此时两槽仍为前像）→源85恰少1→目标85仅所选升降变化；所有非目标槽完整一致。缺包、乱序、错槽、重复矛盾、外部两槽变化均不能补证；新68/新entry只能unconfirmed。5/6仅两槽及完整背包未改变时rejected。合法无关槽的重复原值不补证，任何非目标变化停止。确认前不能乐观改等级；部分结果不能靠下一68/SQL补ACK。终态处理应与当前共享操作机制一致；有限测试必须包含原非原子C4与目标变化但没有扣源。

root拥有 `gateway/standalone.py`、路由、inventory_history、web/world-player.js、web/index.html、公共接口文档及会话集成。新增 `gateway/synergy_upgrade_session.py` 也由root实施：owner/world/entry/epoch/client/zone/完整背包身份，静止存活无战斗、完整68/宠/技、全部现共享操作门。实际Connection锁下同样复核；必须加入原submit/observe/finish/history各类型分派，不能仅新增类。C4单次按kind0或2解析；错误或不属当前操作kind不能为另一模型供证，也不能忽略当前未知经济风险。

T1218子任务只拥有新synergy_upgrade.py、tests/unit/test_synergy_upgrade.py及自己的task/var，按本合同实施纯模型/严格codec/profile。T1219只拥有新web/synergy-upgrade-ui.js、tests/js/test_synergy_upgrade_ui.js及自己的task/var。UI导出window.SynergyUpgradeUI；构造view同旧EquipmentEnchantUI，但gate为synergyGate、getCapability从顶层state.synergy_upgrade_capability取固定对象；DOM前缀synergy-，material/target/select/confirm/cancel/preview/status，与旧组件相同的busy/sync/event/clear/selectMaterial/selectTarget/select/confirm/cancel调用接口。root负责新section与事件/锁/正常页面连线。

UI明确“装备共鸣阶升级”，预览完整源和目标、消耗1件、可能升一级或降一级；目标仅袋内，穿着的装备不自动操作。取消零POST；实际结果区分升阶、降阶、拒绝、未知。迟HTTP/SSE/连接代次/同ID异义/跨entry及共享锁保护复用旧组件成熟逻辑，未明保持锁与历史；不使用旧kind0收据确认，不保存资产前像为本机偏好。单次调用路径固定新URL。须使用模型真实public fixture互核，合成浏览器不是实服。

各子任务从root冻结共同基线建立codex独立树；无网络/凭据/SQL/实服/服务/共享缓存权限。短期有限交付后停止，root顺序审查集成。root未来真实流程另冻结：fresh完整前像→正常脱下9004并独立确认→取消→唯一1018→任一升/降停止→正常穿回及必要刷新/恢复→正常退出/所选保存。历史810槽6/首空21/源14×94仅候选，不是下一次操作依据；活动宠回退、原表现/Windows、实际属性收益等欠项保持。
