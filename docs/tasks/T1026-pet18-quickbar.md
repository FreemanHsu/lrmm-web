# T1026 · pet18 本人遮蔽术快捷栏

共同基线 `1cbc5655e89c20b3b56269b9920f3ac3ba5ca222`，独立工作树 `/Users/jun/.codex/worktrees/t1026/lrmm-web`，分支 `codex/t1026-pet18-quickbar`。按 root 指定有限接口，仅改 `web/quickbar-ui.js`、`web/quickbar-integration.js`、新增 `tests/js/test_pet_positive_quickbar.js`、旧宠目标快捷栏测试的一项未知技能样本及本记录。未发现适用 AGENTS；已读 README/ARCHITECTURE、CONTRACTS 顶部宠18及T708/T710/T914、T1020/T1024任务和对应实际UI/测试。

## 实现范围

快捷栏继续 version1、两页20格、F1–F10/点击/来源下拉及格间拖放，持久化仍精确 `{kind:'pet-skill',id:18,caster:0..2}`。不保存等级、代次、请求、目标、MP或技能配置，不新增宠18面板拖源DOM。已有绑定保留；只有当前同槽宠物匹配当前 capability 时才能重新使用，技能消失/收回/断线不会改绑另一宠。

18由当前 `PetPositiveUI` 提供 `available/context/current/selectCaster/gate/select`；旧15/19/20/21继续 `PetTargetUI`。来源要求同一当前完整world、snapshot ready、bound及完整技能状态；完整宠列表、唯一合法capability及当前宠身份仍由原面板严格校验。快捷激活先清两种宠UI的过期预览，再核共享busy/宿主gate；paint重入有保护。打开正常技能面板，按绑定指定caster，并在打开面板、选caster及创建预览后复核UI对象、context（serial/epoch/stream/world/map/actor/entry）、槽位和完整当前row。过期操作不能借新快照或新宠生成预览；不发请求。

18目标保持原面板固定本人kind3/当前owner entry，等级固定3；MP16、8格、5000ms共享宠CD、当前效果/存活/静止/普通攻击/共享pending等均沿原gate，不新增传输或任意目标。确认与取消仍原面板负责。

格间pet18拖放沿既有petDrag：仅内存保存UI对象、context、当前选择槽和caster/profile；MIME仍原binding/token。drop先重新gate，再检查同UI/current、同选择与相同caster/profile，最后交原严格JSON parser。断线、换宠、新快照、entry切换、收回、已发未决/其它技能选择均拒绝旧拖放。dragend、一次drop和destroy撤销拖令牌；旧绑定本身可继续解析新状态。

## 有限离线验证

`var/t1026/checks.json`记录命令/退出码，五个对应log保存结果：

- 新 `test_pet_positive_quickbar.js`：14组通过，真实 QuickbarUI + QuickbarIntegration + PetPositiveUI + PetTargetUI 在内存事件DOM组合，无镜像实现。覆盖三槽/两页/点击与F键/取消零POST、精确持久化、旧绑定新当前宠、唯一caster、capability/完整状态/MP/效果/距离/静止/CD、面板打开/最后选择中的换代、pending/unconfirmed不释放、四旧宠技互斥、悬空拖放/新快照拒绝、格式/重入与输入焦点保护。
- 原 `test_quickbar_ui.js`、`test_quickbar_integration.js` 全部通过。
- 原 `test_pet_target_quickbar.js` 8组、`test_pet_target_drag.js` 7组通过。旧严格格式样本把18换成仍未知的17，因为18现在合法持久化；无18 capability仍不能激活。
- 三个新增/修改生产JS与新测试 `node --check` 通过；暂存diff空白检查在提交前完成。

初次新测试的前11组通过，重入提示断言失败：多次paint把单变量中最早“同步”提示覆盖成合法“请先确认或取消”。保留 `new-initial.log`；改成收集每次重入结果并检查至少一条同步阻断，未以删断言掩盖递归。随后补最后选择caster/context护栏和第14组，最终上述五套定向检查均通过。

本任务没有HTTP/SQL/账号/登录/浏览器/服务/配置操作，没有共享缓存或主库代码写入，没有真实18施放、效果收益、保存或Windows验收。正常Chrome、公共文档、页面验收及顺序集成由root负责；本提交仅有限代码交付待验。
