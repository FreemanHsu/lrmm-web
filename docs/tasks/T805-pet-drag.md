# T805 · 正常宠物口袋拖放预览

2026-12-09，有限离线实现交付；root接线与正常Chrome验收待完成。隔离树 `/Users/jun/.codex/worktrees/t805/lrmm-web`，分支 `codex/t805-pet-drag`，基线 `6126c28`。只修改 `web/pet-ui.js`、`web/gameplay-ui.js`，新增 `tests/js/test_pet_pocket_drag.js` 与本记录；没有新script、协议、网关、资源或共享文档改动。

## 原版入口复核

已读CURRENT、CONTRACTS宠物移动段、T103/T290/T744及对应研究/生产JS/相关JS测试。T103记录指向的原反汇编 `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` 本轮只读SHA256为 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`，与T103相同。

本轮有限复核 `0048b475–0048b5f7`：拖动活动与type检查后，type9走8C召回；type0才进入口袋格坐标计算。`48b4d9–48b529`按37px/5列求目标，目标须<20；`48b531–48b539`拒绝同源目标；源和目标busy检查后，`48b5b4/48b5d0/48b5de–48b5f7`组装83、01、拖动源槽与目标槽。该分支与T103已证83/type1整只移动/交换契约一致，足以支持本次口袋→口袋手势，没有扩展成出战/仓库拖放。网页仍保留显式预览确认，不声称原Windows也是二次确认。

## 实现与边界

复用正式 `pet-pocket-grid` 的20格，包括空格，不复制临时宠物列表。原核心按钮点击详情、下拉/键盘选择、召唤/收回/移动确认入口保留。拖到空槽显示整只移动，拖到占用槽显示双方完整名称及槽号；HP0可管理、派生记录和不可区分交换等范围完全沿用 `PetUI.moveSupported/movePair`。

`PetUI.configurePocketDrag`启用native drag；一次性随机token使用 `application/x-lrmm-pet-pocket-preview`。不解析外部slot/item JSON，没有当前本地手势或token不符即拒绝，drop一次性消耗手势。跨标签/其它实例、外部载体、同槽、非本grid目标、畸形槽拒绝。

拖起冻结epoch、stream、world引用、map、PetUI选择代、GameplayUI代和完整宠物前像；源/目标generation包含在完整深拷贝记录中。拖动期间任意owner_pets/pet_snapshot事件作废手势；完整记录、连接、map、代际和共享门禁在drop与确认再次检查。drop之后相关源或目标变化永久取消未发预览；不相关宠物变化可以保留已选且前像仍匹配的预览。锁被观察后解除不会复活旧预览。

输入框/选择框/可编辑区域焦点冲突，以及现有普通宠物选择，阻止新拖动。共享gate由root现有统一门禁注入且必需；缺gate关闭入口。同步、非online、clear、面板隐藏/收起、Esc和取消废弃未发送拖动；原生dragend取消悬空手势，成功drop保留预览。发送仍且仅经既有 `PetUI.submit('pet_pocket_move')` 六字段请求，不乐观修改宠物、不重发、不撤销flight/receipt。旧HTTP不能清后来普通选择；取消/close只撤自己未发预览。

## root接线

不需要新script或gitignore白名单。必须在既有统一门禁已初始化后调用一次：

```js
window.petUI.configurePocketDrag({
  gate:()=>window.worldPreview.selfEvasionGate(),
  onPreview:()=>{
    el('pet-move-panel').scrollIntoView({block:'nearest'});
    el('pet-move-confirm').focus({preventScroll:true});
  }
});
```

这里复用selfEvasionGate包含现有移动/战斗/NPC/商店/经济/其它技能预览门禁；PetUI内部再检查自己的gate。拖放预览本身不注册成新的busy拥有者，避免递归堵住确认。

- `pets-panel`显式show时调用 `window.petUI?.paintPocketDrag()`；隐藏状态下原native cells的draggable为false，需要show重画。
- `pets-panel`收起与pagehide调用 `window.petUI?.closePocketDrag()`；只清本入口未发选择，已发送经济锁保持。
- 已有PetUI的sync/event/clear分发继续用即可，不新加组件分发；GameplayUI.petPocket重建20格后自动更新draggable。原共享paint顺序（PetUI先于GameplayUI）可保持。
- 默认相关JS检查加入 `node tests/js/test_pet_pocket_drag.js`。root统一改index/world-player/壳接线/scripts-test及总记录；本任务未触碰这些文件。

## 离线检查

- 新 `test_pet_pocket_drag.js` 19组通过：正式20格、空移/交换、唯一确认六字段、零乐观资产变化、嵌套图标拖动、空源/不支持/同槽/外格、跨实例与伪造token、重复drop、源和占用目标所有字段及嵌套值、变更后恢复、确认前无paint变更、两UI代际/map/world/epoch/stream、完整入图/移动/战斗/共享未决和输入焦点、取消/隐藏/Esc/dragend/销毁、替换拖动后放弃的预览控件、既有键盘/按钮选择、已发送flight/receipt保持和晚HTTP。
- 原 `test_pet_pocket_move_ui.js` 15组、`test_pet_pocket_move_review.js` 17组、`test_pet_ui_review.js` 15组、`test_pet_recall_ui.js` 16组、`test_pet_recall_review.js` 7组、`test_inventory_drag_ui.js` 18组均通过。
- 原 `test_pet_ui.js`、`test_owner_pet_review_regressions.js`、`test_owner_pet_presentation.js`、`test_pet_actor_slots.js`通过。
- 两生产JS及新增测试 `node --check`、`git diff --check`通过。没有失败测试被隐藏或以缺生成缓存当回归；未运行无关默认后端全套。

这些是合成DOM/transport离线证据，不是Chrome、原Windows、触屏或新的真实经济/恢复验收。正常Chrome拖动、显示/焦点/滚动与壳生命周期由root接线后验收；真实移动/交换沿原已验经济证据复用，未重新声明拒绝、随机/时效或异常切点完整验收。本任务未访问浏览器、真实游戏/API/网关/SQL/配置/凭据，也没有运行进程或新增缓存。

交付后代理停止，无独有var产物。验收与补丁集成后可按里程碑规则清理任务树/临时分支。

root集成46f615f→d14fbc6并接正常面板显示/隐藏/pagehide、共享gate；19组拖放与21项正常Chrome检查通过，预览截图已根目检，见T812及evidence/t812-pet-drag-browser-01。未新增实服宠物移动，沿用既有协议经济实测，不将本次合成结果当真实资产。
