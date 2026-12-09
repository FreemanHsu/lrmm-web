# T905 · 已实现宠技的正常快捷栏入口

共同基线为本记录提交。目标：把已实现宠20/lv2接入现有F1–F10/两页快捷栏，玩家无需反复滚到长技能面板选宠。只复用PetTargetUI选择/门禁/预览，快捷栏不发请求、不自动确认。必读web/quickbar-ui.js、quickbar-integration.js、pet-target-ui.js、tests/js/test_quickbar_ui.js、test_quickbar_integration.js、test_pet_target_ui.js、docs/research/t894-pet-skill-entry.md中原h008支持装备宠1/2/3的结论，CONTRACTS顶部T899。root已357d7348有限验收一次真实随机失败0、MP不变、收回/恢复/重登；成功等欠项不影响本次显示入口开发。

冻结本地接口：旧绑定{kind:'skill'|'item',id,caster:0}保持。新增{kind:'pet-skill',id:20,caster:0..2}代表出战位置，不是永久宠身份。保留v1旧合法绑定；严格字段/类型/重复键/污染拒绝仍适用，未知pet-skill和bool caster拒绝。存储不写epoch/generation/怪目标，不凭持久缓存赋予技能。当前cap/完整宠记录生成来源，标签“出战槽N · 当前名 · 虚弱术2级”，离线/缺宠/不合资格时既有绑定保留但不可用，不受主人clearSkills或SP变化清除，不偷换到另一槽。

激活只用当前PetTargetUI.available、selectCaster(slot)、gate、select及现有正常技能面板open(true)；必须复核当前连接身份、选中槽的当前generation/profile，未知怪只打开面板并提示选择，不造目标或绕门禁，不借主人CD，也不触发POST。替换同槽宠后新的用户点击可重新预览该槽当前合资格宠；旧预览仍由现有generation守卫失效。发送中/其它操作共享锁照旧，迟激活和跨角色存储不能串用。现有主人技能/物品拖放不变；本次宠技能先正常绑定来源下拉与F键/点击入口，原宠技能拖放单列欠项，不假称全原h008。

修改范围仅web/quickbar-ui.js、web/quickbar-integration.js、新tests/js/test_pet_target_quickbar.js及本任务记录。不要改公共world-player/index/contract/current/cache/config，不做网络/Chrome/API/SQL/游戏，不读凭据。若需要公共接口变化先报root，不自行扩大。独立树无缓存不误报产品回归。

验证：旧quickbar UI/integration与新有意义合成测试，覆盖正常绑定/持久化/两页/选择当前宠预览无POST、同槽换宠/旧代失效、主人0不串宠0、冷却按宠、无宠/资格丢失、主人技能清空不删除宠绑定、错误payload拒绝。可复用现有测试harness，不为低风险显示再做经济验证或重复施法。root正常Chrome核后才有限验收。交付独立commit、检查结果及未验证边界，停止待root清理；任务约15分钟收束。

## 实施与有限本地验收（2026-12-09）

已接入正常来源下拉、两页 F1–F10 和点击入口。新绑定严格为 `{kind:'pet-skill',id:20,caster:0..2}`；v1 旧主人技能/物品合法绑定继续读取，不保存宠身份、代际、目标或能力。标签来自当前 PetTargetUI 已校验能力及完整当前宠记录。缺宠/不合资格/离线保留槽绑定并显示暂不可用；主人空技能表或清技能只删除 `kind:'skill'`，宠绑定不随主人 SP/技能变化删除。

激活复用现有技能面板 `open(true)`、PetTargetUI 的 available/selectCaster/gate/select，重核同连接/同世界和该槽当前完整能力行；过期预览先由原 paint/previewValid 失效，不绕开发送中及共享锁。未知怪只打开正常面板并提示选择；当前可用怪只产生预览，无确认或 POST。主人与宠 caster0 通过 kind 隔离；冷却和 MP 仍由原 PetTargetUI 按当前宠判断。原主人技能/物品来源拖放不变；尚未实现从原宠技能面板拖入快捷栏，保留欠项，不声称全原 h008。

本地检查通过：

- `node tests/js/test_quickbar_ui.js`
- `node tests/js/test_quickbar_integration.js`
- `node tests/js/test_pet_target_quickbar.js`：8 组有限合成测试，直接加载三个真实 UI 模块，复用既有小 DOM harness 模式；覆盖正常下拉绑定/持久化/两页/点击、无目标、同槽新代际与旧预览失效、主人与宠隔离、主人清技能、每宠 CD/共享锁/发送中、离线/资格丢失、迟连接/角色存储以及畸形绑定/重复 JSON 键/污染字段拒绝。全过程零 POST。
- `git diff --check`

未执行 Chrome、API、SQL、网络或实服；正常 Chrome 有限验收由 root 后续执行。未新增共享接口、持久驱动或经济验证。没有独有 var 证据需保留；源码、专项测试与本记录均随提交归档。任务树提交后停止，待 root 验收集成及里程碑安全清理。

root审查0aaf2012→74ac6938顺序集成；旧quickbar两组与新增8组root通过。正常Chrome16项含两页F1当前槽预览/取消零POST与原14宠技状态检查，4.190秒/无错误，证据evidence/t905-pet20-quickbar。只读本地交互有限验收，无新实服；原宠技能面板拖放仍欠。当前T906/907继续资源/表现，T905停止树待本批一并安全清理。

2026-12-09 root有限验收：见evidence/t907-pet20-visual/result.json。对应原证、快捷栏、原资源或表现子范围已集成并核实际代码/正常Chrome；不代表真实1/14或Windows完成。执行者已停止，必要var归档后进入本里程碑安全清理。
