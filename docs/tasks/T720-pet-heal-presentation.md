# T720 · 固定角色治愈自有宠物表现组件

2026-12-08；实现基线 `9b8a785`，独立树 `/Users/jun/.codex/worktrees/t720/lrmm-web`、分支 `codex/t720-pet-heal-presentation`。交付仅本组件、最小共用启动提取、专项与本记录。root 负责公共接线、正常页面及最终验收；这里不将纯合成离线通过标作实服或完整原版表现验收。

## 实现范围与依据

复用 T716 已通过的业务三证与恢复事实、T719 已确认的原角色朝向/宠物 action2/ef140/0095 契约，不重新调查原资产。`SelfHealPresentation.observe()` 原 self_heal/6/lv5/confirmed/context 条件原样保留，仅将随后请求去重、时间初始化和播放体提为 `_startVisual(requestId, context)`；原 RGB565、tick、姿态计时与音频代码未改。

新增 `window.PetHealPresentation extends SelfHealPresentation`，使用同一已核 pack。首批仅资源 2035 的 21 步和 2034 的 13 步，均每步 50ms；其它资源整体拒绝，不显示部分效果后冒称完整目标动作。没有 combat/伤害事件，没有改写角色、宠物、HP/MP 或其它权威业务状态，也不发送任何请求。

## root 接线 API

- 构造与原自疗相同：`new PetHealPresentation(pack, {now, audioFactory, baseUrl})`。必须先加载 selfheal-presentation.js，再加载 pet-heal-presentation.js；沿用 `reset(context)`、`setSoundEnabled`、`setVolume`、`destroy`。声音默认关闭。
- `observe(operation, context, binding) -> boolean`：只接受当前 context 同对象引用、相同整数 epoch、非 prior_session、pet_heal/6/lv5/confirmed、三项 observed 严格 true、raw_result 严格 1；原 request_id 去重和每 context 256 个上限继续复用。snapshot/HTTP/历史不得调用 observe，snapshot 仅 reset。
- `binding = {slot, generation, resource, actor, ownerCell, targetCell, targetDirection, targetSteps}`：slot 0..2、generation 正安全整数；actor 是当前渲染对象引用，serverSlot 必须 slot+1、actor.generation 精确匹配。actor 没有 resource 字段；root 必须从当前 `world.pets['0:'+slot]` 与唯一 sim actor 可信匹配后提供 resource。操作 target 的 slot/generation/resource 也必须逐项匹配。两 cell 均 `{x,y}` 原 0..255 整数格；targetDirection 为 0..7，targetSteps 必须 2035=21 或 2034=13。root 同时核当前资源 clip 的八方向 action2 完整步数和每步 50ms。
- `casterPose()`（`pose()` 同义）返回 `{action:3, direction, step}` 或 null；方向在启动时按 T719 九格格差表冻结，20 步 50/25ms 交替、750ms结束。`cancelPose()` 仅取消本次角色姿态。
- `targetPose(actor, generation, resource)` 返回 `{action:2, direction:初始宠物方向, step}` 或 null；只对同对象、同 serverSlot、同 generation/resource 有效。完整 21/13 步在 1050/650ms 结束，不循环。`cancelTargetPose()` 仅取消本次宠物姿态；root 在目标移动、新动作或死亡时调用，死亡动作绝不能被 override。
- `drawTarget(ctx, actor, camera, generation, resource)` 只给匹配目标绘制，使用 actor 当前 pos 的脚点加原 AN anchor 减 camera；root 必须在该宠物本体之后、同一正常 Y 排序分支内调用，尤其在 GameplayUI.pet 成功 return 前。ef140 不随施法方向旋转；沿原 25ms tick，2050ms reset frame0，2075ms移除。
- `retainTarget(binding|null)`：root 每帧及目标生命周期变化时用可信新查询维护。仅核 actor 引用、slot/generation/resource，位置或方向变化不清附着。移除/换代/资源变化立即清本实例及相关声音，恢复旧 binding 不会重放。已播声音在正常姿态/视觉结束后继续完整播放；目标移除时停止已播声音是明确的网页清理选择，不声称已证原声卡行为。待播声音和迟到 play/onplaying 继续复用原清理保护。

新 context/地图/流重置、非 online、pagehide 等由 root 调用 reset；同 context reset 保留 seen、防重播。连续新施放有自己的时间相位；旧声音仍按自己的截止时间清理。root 的 context 实际为 `{world, epoch, generation}`；本组件不假设 stream 字段名，world/ready/流代际由 root 提供可信 context 并在失效时 reset。

## 有限离线验证

`node tests/js/test_pet_heal_presentation.js`：13 组通过。纯合成 1pixel pack + fake audio，无外部资源依赖：九格方向；两个资源完整不同步长；750/650/1050/2075ms独立边界；对象/槽位/代际/资源拒绝；三证/raw1/epoch/context/重复/未确认零播放；跟随脚点及 camera；换代不转移；两个 pose 分别取消；快照/reset/旧记录不重播；音频一次、正常独立寿命、移除/epoch/迟到回调和旧待播截止。

`node tests/js/test_selfheal_presentation.js`：原 16 组全部通过，包含原姿态、tick、RGB565 和音频回归；没有新增重复像素全量测试。`git diff --check` 通过。没有运行全项目默认测试、构建、缓存生成、浏览器、实服/网络/SQL/凭据或进程操作。

代码 SHA256：

| 文件 | SHA256 |
|---|---|
| web/selfheal-presentation.js | f7e35c56a696fe21dce10fa1ec36d5f0eef6965f032ce089a0ac616f6a1b3330 |
| web/pet-heal-presentation.js | 531dca733d6878e6a03e5536c5b3595fffe1cb4f6e43c568dc65696262d10d17 |
| tests/js/test_pet_heal_presentation.js | 8be89cfe38a0b7fe64fdc438a9515230812db0f437e2eefc5b1e877a19b70565 |

## 验收边界与清理

本单没有正常页面或新实服验证；root 后续可复用 T716 实际快照/三证进行正常 Chrome 离线回放，不必为了研究重发经济操作。Windows 原版逐帧/音频对照、实际收包与 native99 触发时差、动态 speed、目标死亡时原光效是否立即消失及其它资源 INA 声音仍是欠项。组件不声称这些已完成。

只改约定四文件；新 web 文件受现有 ignore 规则影响时仅对该文件 `git add -f`，不改 .gitignore。无 var 目录、构建产物或独有未归档材料；必要实现与可复现专项都已进入提交。交付后停止，由 root 验收集成，再按每里程碑规则核补丁等价和无未保存成果后清理分支/工作树。

## root接线与正常页验证

原d823a92→0ce5795已集成。root绑定当前world.pets+sim actor对象/代际/资源，首批2035/2034八方向action2步数与50ms均核；角色pose按目标格方向、宠物pose显式frame且死亡优先，目标光效在真实pet绘制早退前绘制，按原Y排序；phase/快照/pagehide清理，移动分别取消姿态。正常Chrome03用T716实际state/receipt加显式合成时钟/移动，18项通过；原0095实际decoded/playing，未人耳/Windows测量；root目视截图。

01回放pending夹具错误继承已确认HP/MP，触发正常只读恢复而非视觉；修正三证false。02未区分角色es017既有效果的Canvas读取，移动像素检查误计；改只捕获drawTarget的读取。03通过，产品没有为两次夹具失败放宽任何确认或像素规则。报告01–03保留。

root另外target sprite有限检查通过，原selfheal16组/新13组通过。全默认JS前后段回归曾因旧VM局部提取fixture缺新增petHeal/Target变量、actorDraw按单行截取而失败；仅更新fixture依赖和完整函数边界，原断言保留。未为低风险视觉重复Python经济或实服施法。
