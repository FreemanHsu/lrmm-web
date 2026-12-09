# T914 · 宠15/21正常技能面板与快捷操作

共同基线为含本task与顶部公共契约root提交，派发精确SHA。T908原源和T912两行27列当前配置已核；T909拖放已15a6f8c3集成且root正常鼠标离线7项通过。只界面有限任务，不依赖T913未提交代码。

必读T912/T913、CONTRACTS顶部、web/pet-target-ui.js、quickbar-ui.js、quickbar-integration.js、相关UI/quickbar/drag测试。参数化现正常入口而非复制新面板：269/208Lv16 variant0→20lv2/10MP保持；327Lv38 variant1→15lv3/16MP、341Lv38 variant1→21lv3/16MP。profile_id own-pet15-level3-v1/own-pet21-level3-v1，其余公开字段格式完全同20；每宠CD5000距8。无任意skill/等级资格，精确比对caps/receipt/API expected；当前槽换宠既有binding id不匹配时不可借新技能执行。

允许web/pet-target-ui.js、quickbar-ui.js、quickbar-integration.js、相关既有JS测试及新tests/js/test_pet_debuff_ui.js、本task；禁止world-player/index/服务端/公共文档/缓存配置。root负责public event钩子和index标题初值。动态按钮/预览/来源/拖放/F键/结果文案取当前已核profile，不残留新技能被称20/10MP/虚弱术。只有20可触发现pet-target-presentation（root控制），15/21不借播。

15读取当前同代monster.pet_skill_observations，独立shape见T913；显示“服务器报告昏迷活动/结束，其他状态未知”，不倒计时、不本地停止目标，不用观察解锁未决请求。缺字段未知。15/21/20正常预览取消/一次确认、旧HTTP/SSE/失效身份、快捷绑定槽语义、原生drag资格保持，复用共享锁。测试覆盖至少两新profile、16MP/expected错配、variant0/1限制、同槽换技能旧binding不可用、15与主人4观察隔离、旧20及拖放回归。

无网络/Chrome/API/SQL/游戏/进程/配置/原资料/共享缓存操作权。交commit、检查结果、独有var与未验证边界后停止，root审实际代码/正常Chrome/实服有限流程；不将合成标验收。

## 交付 · 2026-12-09（待root集成验收）

基线ce30b6450a9ff1fcebd34ff4629905491ad675b9。只改pet-target-ui、quickbar-ui、quickbar-integration与授权JS测试/本task；未依赖T913未提交代码。固定profile按resource/current level核，再逐字段核能力、收据及API expected；327/341仅variant1，旧269/208仅variant0。两新技能16MP、8格、每宠5秒，当前profile动态驱动按钮/预览/来源/拖放/F键/结果文字。快捷栏本地格式不变，15/20/21三编号与出战槽共同定位；同槽换成另一技能时旧binding保留为不可用，拖放也复核profile与代。

15仅读取当前epoch/目标同代、严格shape的pet_skill_observations；活动/结束均标“其他状态未知”。缺失或错误状态显示未知，与主人4独立，不倒计时/不改目标/不解锁未决请求/不补MP或ACK。未改表现模块，root仍负责公共观察事件接线、index初值及仅20播放表现的过滤。

本地验证分别独立Node进程exit0：
- tests/js/test_pet_debuff_ui.js：8组，包括两新profile/16MP边界/expected错配、variant/等级限制、两页来源与原生drag事件/F键、旧绑定换技能阻止、15与主人4观察隔离且晚MP不重开、旧HTTP/SSE/epoch隔离。
- tests/js/test_pet_target_ui.js：21项；test_pet_target_quickbar.js：8项；test_pet_target_drag.js：7项。
- tests/js/test_quickbar_ui.js、test_quickbar_integration.js：既有全部断言通过；git diff --check通过。

旧快捷测试最初将21作为未知编号，因本任务新增合法21而在持久化拒绝断言失败；未知样本改为仍未支持的18，不放松错误格式或当前资格校验。原T909正常Chrome7项复用，未重做。此次为合成DOM/模拟传输验证，不是正常Chrome、服务端集成、真实施放、恢复或资产验收；上述root边界仍待。无网络/API/SQL/Chrome/游戏/进程/配置/缓存/原资料操作，无独有var产物（本树无var目录）。提交后停止，保留工作树供root验收/集成及里程碑清理。
