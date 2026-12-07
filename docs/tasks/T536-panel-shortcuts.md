# T536 背包与宠物面板快捷入口

root有限实现，基线4628faa。复用research/feature-audit.md原help/h008的U背包与research/pet-summon-storage.md原h004的T宠物入口证据，不重开硬件按键研究。play-shell在已有Y旁接U/T，打开/收起现有完整背包与宠物操作面板；不新增游戏请求、不取消或清除pending操作，不接管I技能键。输入框、select、contenteditable、IME组合、组合修饰、repeat及已消费事件全部保持原焦点；大写键可用。工具栏标记U/T，收起通知与原按钮一致。

现有play-shell测试补两键焦点/原handler不调用/未决文案保持/未知Q与I不消费，执行node tests/js/test_play_shell.js。纯本地展示；未声称Windows硬件焦点完全一致、实际Chrome按键或新的实服操作验收。完整原版快捷键/数字选宠/快捷栏范围保留FEATURES H07/H05。
