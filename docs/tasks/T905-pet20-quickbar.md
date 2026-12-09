# T905 · 已实现宠技的正常快捷栏入口

共同基线为本记录提交。目标：把已实现宠20/lv2接入现有F1–F10/两页快捷栏，玩家无需反复滚到长技能面板选宠。只复用PetTargetUI选择/门禁/预览，快捷栏不发请求、不自动确认。必读web/quickbar-ui.js、quickbar-integration.js、pet-target-ui.js、tests/js/test_quickbar_ui.js、test_quickbar_integration.js、test_pet_target_ui.js、docs/research/t894-pet-skill-entry.md中原h008支持装备宠1/2/3的结论，CONTRACTS顶部T899。root已357d7348有限验收一次真实随机失败0、MP不变、收回/恢复/重登；成功等欠项不影响本次显示入口开发。

冻结本地接口：旧绑定{kind:'skill'|'item',id,caster:0}保持。新增{kind:'pet-skill',id:20,caster:0..2}代表出战位置，不是永久宠身份。保留v1旧合法绑定；严格字段/类型/重复键/污染拒绝仍适用，未知pet-skill和bool caster拒绝。存储不写epoch/generation/怪目标，不凭持久缓存赋予技能。当前cap/完整宠记录生成来源，标签“出战槽N · 当前名 · 虚弱术2级”，离线/缺宠/不合资格时既有绑定保留但不可用，不受主人clearSkills或SP变化清除，不偷换到另一槽。

激活只用当前PetTargetUI.available、selectCaster(slot)、gate、select及现有正常技能面板open(true)；必须复核当前连接身份、选中槽的当前generation/profile，未知怪只打开面板并提示选择，不造目标或绕门禁，不借主人CD，也不触发POST。替换同槽宠后新的用户点击可重新预览该槽当前合资格宠；旧预览仍由现有generation守卫失效。发送中/其它操作共享锁照旧，迟激活和跨角色存储不能串用。现有主人技能/物品拖放不变；本次宠技能先正常绑定来源下拉与F键/点击入口，原宠技能拖放单列欠项，不假称全原h008。

修改范围仅web/quickbar-ui.js、web/quickbar-integration.js、新tests/js/test_pet_target_quickbar.js及本任务记录。不要改公共world-player/index/contract/current/cache/config，不做网络/Chrome/API/SQL/游戏，不读凭据。若需要公共接口变化先报root，不自行扩大。独立树无缓存不误报产品回归。

验证：旧quickbar UI/integration与新有意义合成测试，覆盖正常绑定/持久化/两页/选择当前宠预览无POST、同槽换宠/旧代失效、主人0不串宠0、冷却按宠、无宠/资格丢失、主人技能清空不删除宠绑定、错误payload拒绝。可复用现有测试harness，不为低风险显示再做经济验证或重复施法。root正常Chrome核后才有限验收。交付独立commit、检查结果及未验证边界，停止待root清理；任务约15分钟收束。
