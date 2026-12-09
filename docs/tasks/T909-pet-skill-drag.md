# T909 · 正常宠技面板拖入快捷栏

共同基线为含本任务root提交，派发精确SHA。T905已实现kind=pet-skill/id20/caster0..2持久绑定、两页激活只预览，当前缺正常宠技面板拖出入口。直接复用QuickbarIntegration dragPayload/drop来源机制和当前PetTargetUI.available，不另立协议或持久模型。

必读README/CURRENT、CONTRACTS、T905任务及web/quickbar-ui.js、quickbar-integration.js、pet-target-ui.js、tests/js/test_pet_target_quickbar.js、旧快捷栏测试。目标：玩家选择当前出战槽后，从明确可拖动的虚弱术入口拖至任意页槽，保存相同绑定；拖动/放下零施法POST，激活仍预览/取消/确认。拖动开始/放下重核当前资格和shared gate；召回/换代/切角/离线/目标选择不允许旧预览/旧资产执行。拖入快捷栏只绑定槽语义，不把旧代际或目标持久化。鼠标可用且保留键盘/现下拉方式。

允许仅web/quickbar-integration.js、web/pet-target-ui.js、新增tests/js/test_pet_target_drag.js及本task；必要DOM由现pet-target-ui.paint维护，禁止改index/world-player/CURRENT/FEATURES/CONTRACTS/服务端。公共接口若需要先给root，不同时修改。独立worktree无配置/缓存，不因缺资源作回归判断。合成测试有意义覆盖旧拖包/无效资格/正常两页/零POST；旧quickbar和pet_target_ui相关回归。无网络/Chrome/API/SQL/游戏/进程/共享缓存/原目录写入。交付commit、测试、未验边界及独有var清单后停止；root正常Chrome有限验收，不要求新经济操作。
