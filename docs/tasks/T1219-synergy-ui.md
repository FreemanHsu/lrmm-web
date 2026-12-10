# T1219 · 普通1018装备共鸣阶升级正常组件

依据 T1217 共同合同及 T1213 原机制证据，仅新增 `web/synergy-upgrade-ui.js` 和 `tests/js/test_synergy_upgrade_ui.js`。旧 EquipmentEnchantUI、HTTP/会话/公共 HTML/CSS/world-player 等均未修改。组件面向普通1018对袋内9004，不是宠物用药，也不自动脱下或穿回装备。

接口导出 `window.SynergyUpgradeUI`（另 CommonJS 导出便于有限 Node 验证）。构造参数沿旧组件 `view.live`、可选 `view.$`；共享 gate 改为 `view.synergyGate()`，空字符串才允许，缺失或其它返回值都拒绝。root 必须注入只读其它操作/运动资格的门，不从包含自身 busy 的聚合门绕回本组件。七 DOM 节点固定 `synergy-material/target/select/confirm/cancel/preview/status`；两个 select 值是十进制背包槽字符串。复用 busy、sync(state, stream?)、event(event, stream?)、clear、selectMaterial、selectTarget、select、confirm、cancel；提供 getCapability、validOperation/applyOperation 供同层检查。无新事件系统。

能力只取顶层 `state.synergy_upgrade_capability` 的精确七键对象；源完整八字段1018/count1..999/所有aux0，目标完整八字段9004/count1/duration0、option/option_level/synergy为原字节值、synergy_level1..24。不读取旧 enchant 能力 fallback 或旧 kind0 收据。预览显示两个完整记录、消费1件以及升/降阶风险；L1按原规则说明本阶不会降阶，但仍须服务器完整确认。结果明确升阶、降阶、拒绝提示5/6、未明/冲突，不宣称实测概率或属性收益。

正常 state 最低准入沿旧组件完整 inventory.pocket/equipment、pets_snapshot_complete/skills_snapshot_complete、在线 ready/live.ready，再明确要求正 safe integer entry_generation、当前主人 name/type/entity_id、正常生存状态。冻结 epoch、stream、entry、owner、map 与完整两个源；选定后任何变化均撤销预览。确认后按六键唯一请求发 `/api/inventory/synergy-upgrade`。随机ID生成后及本地 flight 建立后再次检查；最终门仅跳过自己的 flight，仍调用 root 的共享门并检查完整预览。已知本地门拒绝零 POST并释放本地预约。root负责实时 motion_proof/non-tainted/position_valid/cell==target 与最终后端锁下资格；组件不缓存旧位置或另造运动推算。

只接受 `synergy_upgrade_item` 的精确 public 形状，结果、源、目标观察必须是有序前缀。实际C4先来仍 pending，不乐观改库存或等级；confirmed必须真实0/2结果及两槽观察齐全。5/6只有零资产观察才rejected。错误槽/L1伪2等诊断保留真实result、null目标后像及conflict；不会捏造合法降阶。已有实际首结果不可被后来的矛盾替换，终态和已确认前缀不回退。同ID异义、旧请求、旧epoch/stream/entry/角色与较早event全部隔离；HTTP只作传输完成/刷新触发，不作为经济确认。未明请求保持busy，自动刷新最多一次，不重发。新entry的原三键 inventory_previous 只读显示未明历史，不用新68或当前看似相符的资产补旧ACK。

有限验证：16组独立 Node 场景，另1组真实模型 fixture跨核，共17组通过。范围含七节点/安全textContent、完整字段/边界、全部能力键、取消零POST、末次共享门与同步变化、唯一精确请求、升/降和拒绝、非原子未扣源、不明/冲突、旧kind隔离、迟HTTP/SSE、同ID异义、同epoch新entry/角色、刷新历史。实际模型 T1218 `da2f83a62fff4e27e8b065fe47d7c88bc86186b8`，源SHA `aa9954315e1d948dae459e59ab061aa20abf168a49fcaf6835768bb62a9947b9`；十类17份真实public，fixture SHA `5c0ea79cd8a72a492b406fa1c06df0cfe54d696250263b9843de05921f117fc2`，逐份验证接纳与终态单调。全部为纯模型/合成正常页数据，不是实服施用或效果证据。

`var/t1219/tests-01.log` 保留第一次测试失败：phase之后测试复用了早于已观察事件的snapshot，组件正确拒绝，测试随后误读不存在请求。改用新snapshot事件编号后 tests-02通过；该轮外层shell又误用只读status变量，已记 inspection-notes，不将其称产品问题。最终 tests-03由Python保留Node实际exit code。本地写树初次 sandbox范围拒绝也如实记录；经授权仅写独占范围后继续。model-source.json、source/产物SHA、原日志均独占保留。

未执行网络、HTTP、浏览器、账号/SQL、服务或共享缓存操作。正常页面公共连线、配置核同、后端真实动作/未知恢复、真实升降和所选保存由root分别验收；全局活动宠HP/MP回退、原Windows完整体验与实际共鸣效果仍未解决。交付后停止，待root审查。
