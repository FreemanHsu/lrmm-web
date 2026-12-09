# T1047 · 下一机制有限选择

建议下一项只做 **原 F 键对唯一已选成员直接使用普通 HP/MP 药品**，补齐现有快捷栏与成员选择之间尚未实现的一条玩家操作。最小上线范围取已核十项 zero-delay 普通药；可以实现主人及当前自有出战宠路由，但首次实服只选主人代表，避免转成宠 vitals 专项。鼠标点快捷格仍进入目标/源预览；技能 F 键仍仅选择，不自动施放。

这不是新造快捷栏、药品协议或重复普通药验收：当前产品已具备绑定、查首堆、单成员选择和主人/宠物用药，缺口恰为“按 F 的输入来源 + 当前唯一成员 → 一次原用药意图”。新增可操作单位为“数字/组恢复明确选主人 → 按所绑定 F 键一次 → 实际84与85/BD结果”，无需学习、战斗、等级成长、新地图、第二账号或新物品机制。

本次仅只读仓库，参考 HEAD `be46f46d7b98be69f953cc1f86ec0730d454d807`（主线正在继续）；未读 T1045 当前原包、runtime/凭据，未访问 HTTP/实服，未创建 worktree、修改源码或启动 agent。不根据 FEATURES 尚未更新的神树状态推断正在执行的结果。

## 为什么不选看似接近的条目

- FEATURES 双队列把“组合攻击”列欠项，但 T1032 与当前 `web/gameplay-ui.js` 已按同一个 snapshot.actors 发送并逐次核 revision；它是现功能实服验收欠项，不应再实现第二套组合攻击。
- 任务3并未因神树交接自动获得正常入口：T631/T632 已证明 NPC262 常规出生配置 map/x/y=0，并且原出生只按当前 zone 匹配。隐藏10即使变化，也不解决可见 NPC 依赖；不修改服配置或虚构入口。
- NPC300/116已有较完整 T817 原证，但116普通返回已支持区域的链不闭合，通行物来源/当前启用仍有前件。只做165咨询领取可另立后续机制，本次不抢在依赖已齐的快捷用药前面。
- skill3/7已在 T841真实施放并结束；其它已列随机、伤害收益、宠 vitals、Windows原表现均按验收队列保留，不能包装为未实现新机制。

## 已证事实与当前缺口

**原事实。** T708 `476db6–476eda`：F键按绑定物品ID从80槽取首个占用同ID源；十项普通HP/MP的原目标列均1。四个使用对象标记恰一选中时，直接 `46ce20(slot, selectedActor)`；零/多选进入目标选择。鼠标快捷格 `486e5b–486ec7` 对这类物品总是目标选择。F按下沿而非按住连发；技能 F 分支没有98发送。T743又独立闭合十项对当前自有活跃宠0..2的84分支/状态门/85与对应BD双证。满值仍消耗一件，不把满HP当拒绝条件。

**当前代码事实。** `web/quickbar-ui.js:activate/keydown` 把鼠标和F键都传给相同 `onActivate(binding)`，没有输入来源。`web/quickbar-integration.js` 的 item 分支只 `selectInventory`、打开背包并提示点使用，完全没有读取 `memberSelectionUI`。因此该直接使用路径确实尚未实现，不是文档滞后造成的假缺口。当前所有药品/F键都改直发会破坏原鼠标语义，不能这样做。

**已有依赖。** T1027/T1030/T1032提供唯一成员选择源与有代际的 snapshot；T683/T688主人普通药、T743/T745/T746宠用药的正常API/共享互斥/当前能力与保护资产机制已经存在。零延迟十项为3704、3705、8101、8127、8143、8144、8205、8344、8345、9391。原同ID首堆查找、源换槽/耗尽/补货本地绑定逻辑亦已接，不能为快捷操作跳过不合格首堆。

**仍未知。** 本次不证明当前角色持有上述任一合格源或活动宠；首次真实操作前由root fresh核。未完整复刻Windows输入焦点、原全部鼠标目标态、死亡/67后原当前选择最终顺序；沿现网页严格身份与焦点适配，不冒称原版全行为。当前延迟药主人/宠路由已有后续扩展，但本批不顺便扩大F直用白名单，避免将T708十项目标列证据泛化到全部药品。

## 可复用代码和最小改动

1. `QuickbarUI` 激活回调增加受控输入来源（F键/指针/可访问按钮）；保留绑定三字段和存储格式，不把source/actor/generation/request_id写入localStorage。只有物品F入口可进入新分流；技能、宠技能、鼠标点击及拖放保持既有入口语义。
2. `QuickbarIntegration` 增纯解析：重取当前 context/world/第一同ID源、可信profile、成员 snapshot，唯一当前actor才可直用。移动域 slot0→药品actor3，移动域slot1..3→active pet0..2，不能把移动slot直接发84。按实际 actors 集合而非mode字面判断唯一；all仅一个有效成员时也不能误认多人。none/失效身份绝不默认给主人。
3. 主人复用 `GameplayUI.consumableSelection/useStat` 与现 `/api/inventory/use-stat`；宠复用 `PetStatItemUI` 的完整源/五属性/身份冻结及 `/api/inventory/use-pet-stat`。可以提炼有限“当前明确目标一次使用”的共用方法，避免DOM模拟点击后自动确认、也不要新写fetch或新API。按F本身是明确提交动作，正常说明须预先写清“给当前唯一成员使用1件；满值也消耗”。
4. 零/多选或鼠标只进入已有明确目标预览，零POST；必须看见当前目标，不能把多选默默降为主人。将既有主人/宠预览作为可选入口即可，不必复刻完整原游标状态机。
5. 触发时冻结源八字段、owner/epoch/stream/entry、所选slot/generation以及宠resource/五属性；在任何同步重绘/源选择导致的状态变化后、派发前重核。前端一次flight与现共享经济锁共同阻止按住/重复事件并发；已发后选择改变不撤销或重发，迟HTTP不得覆盖当前世界/先到终态。后端仍使用原真实写锁/双证与不明恢复机制，不新增乐观HP或数量。

首批不需要修改原协议、journal、共享缓存、宠属性保存规则或既有药品provider；公共页面busy/清理挂点由root统一接线。若实现发现现共用方法无法在不绕过门禁下复用，再限定拆出输入/冻结适配，不重造经济session。

## 必要原证与现有验收入口

- `docs/tasks/T708-shortcut-behavior.md`：原F/鼠标区别、首堆、字段1、两页绑定；必要回查仅原EXE `476db6–476eda`、`486e5b–486ec7`、`46cd70–46cd9f` 和 `46ce20`。该文给出原 EXE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`、ASM SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`；本次未重读这些仓库外原文件，不把文档转述说成新原码复验。实施前如需固定契约，仅抽取并归档这些有限窗口，不重扫全客户端。
- `docs/evidence/t1027-control-groups/source-pins.json`、`additional-excerpts.asm`、`verify.py`，及 `docs/evidence/t986-member-selection-contract/`：四槽原顺序、原组模板和当前身份适配。
- `docs/evidence/t683-original-family/ordinary-consumables-source.json`、`profile-source-comparison.json` 与 `docs/evidence/t683-current-config-01.json`：十项既有原表/当前配置；不重复SQL。
- `docs/research/pet-stat-consumables.md`、`docs/evidence/t743-original-pet-items/pet-stat-consumables-source.json`：宠药原分支、目标映射及状态/结果边界。
- `docs/evidence/t710-root-verification.json`、`t710-quickbar-browser-06/`：正常快捷栏原页面、绑定与两页输入证据。`docs/tasks/T691-mp-consumable-live.md`、T747及相应已归档报告只复用原消费双证/恢复工具；T747宠HP回退原结论保持，绝不为新快捷入口再次消耗宠药研究保存。

## 最小交付与验收边界

离线新增纯路由/输入来源测试、正常页面少量检查：F唯一主人、F唯一宠、F零/多选、鼠标零直发、技能零直发；首堆换槽/不合格首堆不能跳过；成员换代/死亡/ready=false/同值ABA；输入框/IME/repeat/修饰键；快速连续按键、双证先于HTTP、旧epoch/stream迟响应、刷新只恢复绑定。延迟药不在首批直用范围时明确退回现预览，不失去原支持。

root完成集成后，fresh找到一项合法主人药源、明确选主人，绑定F，先用鼠标预览取消证零POST，再一次F真实84→对应BD+85、刷新零重发、正常关闭及后续原流程观察源数量；无合适源则停止，不为此自动购买/战斗/伤害/召唤。此次按F直用是新增入口验收，不声称新药品族、完整键盘复刻或完整保存。宠路由可先以严格离线覆盖交付，实际宠目标样本另列欠项，不扩大宠vitals专项。

只推荐这一项，停止继续候选研究；双队列原有未完机制和验收欠项均保留。
