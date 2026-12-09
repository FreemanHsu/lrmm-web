# T909 · 正常宠技面板拖入快捷栏

共同基线为含本任务root提交，派发精确SHA。T905已实现kind=pet-skill/id20/caster0..2持久绑定、两页激活只预览，当前缺正常宠技面板拖出入口。直接复用QuickbarIntegration dragPayload/drop来源机制和当前PetTargetUI.available，不另立协议或持久模型。

必读README/CURRENT、CONTRACTS、T905任务及web/quickbar-ui.js、quickbar-integration.js、pet-target-ui.js、tests/js/test_pet_target_quickbar.js、旧快捷栏测试。目标：玩家选择当前出战槽后，从明确可拖动的虚弱术入口拖至任意页槽，保存相同绑定；拖动/放下零施法POST，激活仍预览/取消/确认。拖动开始/放下重核当前资格和shared gate；召回/换代/切角/离线/目标选择不允许旧预览/旧资产执行。拖入快捷栏只绑定槽语义，不把旧代际或目标持久化。鼠标可用且保留键盘/现下拉方式。

允许仅web/quickbar-integration.js、web/pet-target-ui.js、新增tests/js/test_pet_target_drag.js及本task；必要DOM由现pet-target-ui.paint维护，禁止改index/world-player/CURRENT/FEATURES/CONTRACTS/服务端。公共接口若需要先给root，不同时修改。独立worktree无配置/缓存，不因缺资源作回归判断。合成测试有意义覆盖旧拖包/无效资格/正常两页/零POST；旧quickbar和pet_target_ui相关回归。无网络/Chrome/API/SQL/游戏/进程/共享缓存/原目录写入。交付commit、测试、未验边界及独有var清单后停止；root正常Chrome有限验收，不要求新经济操作。


## 实施与本地检查（2026-12-09，尚待 root 正常 Chrome 验收）

PetTargetUI.paint 在原预览按钮前维护独立“出战槽 N · 虚弱术2级 · 拖入快捷栏”来源。原预览按钮无目标时禁用，故不复用其 disabled 状态承载拖动；新来源允许先绑定后选怪，保留原点击/键盘预览和快捷栏下拉绑定。DOM 仅在现面板中插入一次，不改 index/world-player。

QuickbarIntegration 仅包装当前实例 dragPayload/drop，不改 QuickbarUI prototype 或公共接口。面板来源及快捷栏内部宠技能拖动都记录一次内存中的连接/世界/选择槽/caster/profile 快照，开始与放下检查现 available 和 shared gate。缺快照、拖动结束、已消费的拖包、召回/换代/切角/连接变化、资格丢失或新预览均拒绝；dragend/destroy 清理快照。仍使用原 MIME 和 {binding,token}，持久仅 {kind:'pet-skill',id:20,caster:0..2}，不保存代际或目标；之后新点击可按同槽新宠预览。拖动与放下不会选择目标、确认或 POST。

本地检查通过：

- node tests/js/test_pet_target_drag.js：7 组，加载三个真实模块及事件 DOM；正常面板/两页/持久恢复、无目标绑定、后来激活与取消、资格和共享锁、旧拖包换代/召回/离线/切角/新预览、快捷栏内部拖动、dragend/destroy/重复放下、严格原 parser 和主人技能回归；全过程零 POST。
- node tests/js/test_pet_target_quickbar.js：原 8 组通过。
- node tests/js/test_pet_target_ui.js：原 21 组通过。
- node tests/js/test_quickbar_integration.js、node tests/js/test_quickbar_ui.js：通过。
- git diff --check：通过。

初次沙箱写入因隔离树不在 writable roots 被拒，未改文件；随后仅对分配树授权文件走 require_escalated 写入成功。没有网络/API/SQL/游戏/Chrome/进程/配置/共享缓存/原目录写入；未生成独有 var 产物。未进行浏览器原生拖放与正式页面布局验收，亦不新增实服施放/经济/恢复结论；root 后续检查正常 Chrome。本子任务提交后停止等待 root 审查、集成和里程碑清理，不将本地合成通过称作完整验收。

Root已15a6f8c3集成，7组新JS及正常Chrome原生鼠标7项通过，见evidence/t909-pet-drag-root；原drag_to未触发事件的失败保留，不是产品修复。无实服操作。待本批归档后清理。
