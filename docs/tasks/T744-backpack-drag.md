# T744 · 正常背包拖放预览

状态：已分派，待验收。共同基线3dc4aaa，隔离codex/t744-backpack-drag，树/Users/jun/.codex/worktrees/t744/lrmm-web。
目标：正常背包增加拖至空槽的整堆移动预览，以及已有3704拆分/合并、普通单件交换的拖放入口；drop绝不发请求，沿用已有显式确认与权威结果。不得增加未经协议验证的物品类别。保持点击/键盘/手机现有可用入口。
必读README、ARCHITECTURE、CURRENT、CONTRACTS背包/共享锁、T005/T102/T106/T108/T633/T634、docs/research/inventory-split-merge.md、web/gameplay-ui.js、inventory-transfer-ui.js、world-player.js对应初始化/门禁、tests/js/test_inventory_ui.js和test_inventory_transfer_ui.js。
已确认：背包移动、3704拆合、普通单件交换各有既有协议与经济证据；仅入口改动复用，不重新研究所有药物。拖放需记录epoch/stream/generation与完整源/目标快照，期间更新/新entry/锁/关闭/取消不得留下可发送旧预览；不可信外部DataTransfer不能制造动作；取消零POST。无网络请求/扣量乐观状态。
独占范围：新增web/inventory-drag-ui.js、tests/js/test_inventory_drag_ui.js、本任务；可最小改web/gameplay-ui.js、web/inventory-transfer-ui.js暴露受守卫预览方法，先告知root接口。不得改world-player.js、index.html、scripts/test.sh、共享契约/总状态（root接线）。不得改网关或任何生成缓存。
交付可操作组件和有意义离线测试（合法/非法目标、拖后状态变化、跨entry、共享锁、重复drop、取消、拖出/关闭），说明root接线调用及原版交互差异。不强制协议立即执行语义，明确web保留确认。无真实Chrome/API/SQL/进程/登录/配置/共享缓存/原目录修改。提交+测试+未验界限，停止树并列独有var，root待验收后清理。

## 独立交付 · 2026-12-09

状态：有限组件及离线测试已交付，待root接线与验收；实际树基线7ea8ef0（任务单与3dc4aaa同生产代码）。只改本任务、新`web/inventory-drag-ui.js`及`tests/js/test_inventory_drag_ui.js`，并最小扩展`gameplay-ui.js`和`inventory-transfer-ui.js`预览接口。没有改网关、协议、world-player、index、总状态、资源或缓存。

正常拖到空槽进入整堆移动预览；Shift拖普通3704到空槽进入空数量的拆分预览；拖到兼容普通3704堆进入空数量合并预览；两个不同item的普通永久单件进入数量1交换预览。合法性复用既有普通3704与单件范围，不开放同item单件交换、特殊属性或时效拆合。drop零POST，只有原确认按钮发既有`/api/inventory/move`或`/api/inventory/transfer`，没有乐观改量。Shift是网页显式适配，不能据此声称原Windows左右Shift、键盘布局或视觉已验；原普通合堆自动min数量也未被冒充实现，网页保留用户输入与确认。

拖起捕获epoch、stream、组件generation、world引用、两既有UI generation和完整八字段背包副本；目标选定时检查源/目标完整前像，两UI投影必须一致。拖动中任意背包事件作废本次手势，防目的槽改后又恢复复活旧拖动；已打开预览只在相关前像、上下文或共享门禁变化时失效。锁解除不会复活旧预览。隐藏、close、clear、Esc及取消只撤自己的未发送选择，按guard身份保护后来普通点击选择与已发送receipt/flight。

一次性MIME token仅绑定当前本地手势，不解析外部slot/item JSON；不可信载体、重复drop、无当前drag、同槽或不合法目标均不生成操作。正常点击/现有select/数量输入仍可用；不依赖原拖放替代触屏操作。

## root接线约定

在原脚本后加载`inventory-drag-ui.js`；新源文件被现有web忽略规则覆盖，本交付定向force-add，root可将`!web/inventory-drag-ui.js`加入公共.gitignore白名单。实例在两个原UI与共享门禁已准备好后创建：

```js
window.inventoryDragUI=new window.InventoryDragUI({
 live,
 gameplay:window.gameplay,
 transfer:window.inventoryTransferUI,
 element:el('bag-grid'),
 panel:el('bag-panel'),
 gate:()=>allocationSharedGate(),
 onPreview:mode=>{ /* 可聚焦原确认按钮或数量框，不提交 */ }
});
```

`gate`必需，返回空串才允许预览；应复用包括移动/战斗/NPC/商店/资产及其它UI未决状态的共享门禁，不把本组件preview当busy递归反馈。实例不拥有经济锁；确认仍交原UI持锁。

- 原`gameplay.sync(world)`和`inventoryTransferUI.sync(state)`完成后调用`inventoryDragUI.sync(state)`，state需`{epoch,ready:true,world,last_event_id}`，两UI与组件共享同一world引用。新快照清旧选择，不恢复旧拖放。
- 按当前验证来源转发`event(e)`，在原两UI处理之后；共享paint链及quickbar paint之后调用`inventoryDragUI.paint()`。组件的guard也在原UI paint/确认时独立复核，不仅靠接收事件。
- 面板关闭/收起即时调用`close()`，断线可`clear()`；销毁调用`destroy()`清监听。close不撤已发送请求。原「取消选择」按钮无需新协议接线。
- 拖动使用`InventoryDragUI.MIME`（`application/x-lrmm-inventory-preview`）；`inventoryDragUI.isDrag(e)`只识别当前本地活动手势及该MIME。bag-grid冒泡dragstart先设置，document quickbar监听随后执行。root应让QuickbarIntegration对已识别的背包拖动保留`effectAllowed='copyMove'`，不因物品不可绑快捷栏就preventDefault；可绑定的药品仍写原quickslot MIME，原快捷栏drop继续copy。不能stopPropagation或删除原MIME。shared paint最后运行本组件，避免quickbar将普通装备的draggable改回false。
- 已暴露`GameplayUI.previewInventoryMove(source,target,expectedSource,guard)`/`cancelInventoryPreview()`/`confirmInventoryMove()`及`InventoryTransferUI.previewTransfer(source,target,expectedSource,expectedTarget,guard)`；组件传入的guard绑定不可变前像并由组件撤销。只有原按钮明确确认才消耗guard并进入原发送逻辑。root无需自行构造请求或修改经济receipt。
- 原提示区已显示预览；建议背包说明明确「拖到空槽预览整堆移动；Shift拖普通3704拆分；拖到兼容堆或普通单件预览合并／交换，仍需确认」，而非宣称drop已完成移动。

## 离线验证与界限

`node tests/js/test_inventory_drag_ui.js`：18组通过，使用真实GameplayUI/InventoryTransferUI和共享paint顺序，fake DOM模拟原按钮和拖放事件。覆盖整堆/拆分/合并/交换合法入口、空数量、精确既有请求体、零乐观状态、非法目标/记录/外来载体、重复drop、源目标所有字段变化、拖后改回、epoch/stream/world/两UI generation、快照屏障、共享锁即时及确认前复核、锁后改变目标不复活、取消/关闭/Esc/隐藏/dragend/销毁、已发送收据与后续普通选择保护、旧事件及点击入口。

`node tests/js/test_inventory_transfer_ui.js`：42组通过。`node tests/js/test_inventory_ui.js`通过。`node tests/js/test_quickbar_integration.js`和`test_quickbar_ui.js`通过；这是原快捷栏回归，不等于root尚未实现的双MIME协同已验。

三个生产JS的`node --check`、新增测试语法与`git diff --check`通过。首轮新增测试的锁fixture缺少request_id，触发现有transfer对真实收据形状的假设；已按真实收据补request_id后通过，没有修改旧锁模型或把fixture错误扩成协议研究。未跑全默认（无新协议或后端改动），未操作Chrome/网络/API/SQL/进程/凭据/原目录；Node fake DOM不是浏览器、实服、原Windows、触屏或经济恢复证明。root接线后的真实浏览器拖动/双MIME/收起与布局可访问性仍待验；经济和异常恢复复用既有可靠证据，未重新声称实服完成。

交付后停止本树写入；本任务未创建var、缓存或独有临时产物。root在里程碑验收并集成后按补丁等价/实际集成记录、clean含ignored与独有成果检查清理任务树/分支；不推送、不改变main。

## root集成验收

ed392d1→076b8cb已根审集成。root已接正常页sync/event/pagehide/disconnect、共享paint末尾、面板show/close同步生命周期及Quickbar双MIME。正常非药品不再被快捷栏监听取消，可绑药品保留copyMove与两类载体，未阻止快捷栏自身copy绑定。新增JS进入默认检查；18拖放组、42转移与旧背包/快捷栏/壳专项通过，全部默认JS/缓存10.081s通过。

Chrome离线01/02第一次普通拖放通过但第二Shift操作根本没有dragstart；失败快照保留，未改变生产判断。驱动复用既有逐段鼠标native手势后03通过18项，04补明确合成截图标签也通过18项/142静态GET/零API；旧快捷栏完整16项/284静态GET通过。原经济结果复用，不冒称新真实消费或Windows/touch拖放；Shift拆分和二次确认是网页适配。whole/swap/mobile已归档，交换截图根目检可见完整两槽、确认和数量1。
