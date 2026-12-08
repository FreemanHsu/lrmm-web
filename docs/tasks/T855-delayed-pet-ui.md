# T855 · 固定56项延时宠药正常 UI

状态：隔离实现与有限离线专项通过，交 root 集成及正常 Chrome/实服验收后停止。基线 `7abed9c`，任务树 `/Users/jun/.codex/worktrees/t855/lrmm-web`，分支 `codex/t855-delayed-pet-ui`。

## 改动与契约

独占改动 `web/pet-stat-item-ui.js`、既有 `tests/js/test_pet_stat_item_ui.js` 及新增 `tests/js/test_delayed_pet_stat_ui.js`。既有测试只开放夹具注入与导出，旧24组断言保持；直接执行行为不变。未改 GameplayUI/world-player、公用文档、后端、配置、缓存或默认测试入口。

UI 识别新 `ordinary-own-active-pet-stat-delayed-v1`，固定56 ID（35 HP/21 MP）逐项核 stat/amount/client_delay_ms，旧10 profile 兼容缺省或0延迟。历史及双证回执按 item 所属族识别，不依赖当前能力或间隔状态；正常新操作仍需可信当前能力。API body 不增加字段，不放开其它宠目标或不完整源记录。

仅 `view.consumableDelayRemaining(profile)` 取得共享间隔。新族0可确认，正安全整数等待，缺失/null/非法/异常关闭；旧10不依赖回调。没有读取、复制、解析或修改 `world.consumable_delay_state`，没有本地资产写入。root T856 注入 GameplayUI 同一权威锚。

选择/预览允许等待状态且零POST，展示同种物品主人/宠/跨源槽共享间隔；confirm 在 paint 后再次调用共享回调。一个本地 selected-item timer 到期重核 paint；反复绘制不推迟计时，cancel/close/clear/pagehide 及源替换清理，旧 token 不能解除新 timer。归零不POST、不确认收据、不释放 pending/unknown。原完整源/目标/主人/epoch/stream、迟到HTTP、已发送取消和恢复历史保护复用。

## 新增延时 UI 专项

`node tests/js/test_delayed_pet_stat_ui.js`：**7组通过**。固定56精确映射/35 HP21 MP，逐项错误 stat/amount/delay 拒绝；HP/MP×三出战槽一次精确POST和新profile双证；缺失/非法/异常回调；跨源槽/目标复用同一回调；确认二次重核；一个timer、恰等待边界/延长重核、取消/clear/pagehide/旧timer、零自动POST及资产不变；pending/unknown保持；旧epoch/stream/HTTP、无能力恢复历史只读。

测试仅合成 capability/DOM/计时与回调，不是 GameplayUI 接线、真实浏览器或实服证据。测试新56表来自现有可信 provider 的固定映射，另用一次只读脚本逐项比较生产 JS 表与 provider，精确相同。

## 旧宠药回归

`node tests/js/test_pet_stat_item_ui.js`：**24组通过**。保留源八字段、宠身份/属性、主人状态、共享锁、双证反序、迟到HTTP、显式拒绝、结果不明、清理/恢复历史等原断言。`git diff --check` 通过；没有运行全默认测试或新增原配置研究。

首次生产文件写入因该子树不在默认可写根而被 OS 拒绝，文件未变；随后经授权路径写入成功。首次紧随的旧24组输出属于未修改基线，不作为新实现证据；上述通过记录来自实际修改后的再执行。无测试失败或更改断言来规避错误。

## 未验边界与材料

正常页面 root 回调注入、共享主人↔宠/宠↔宠的真实时间表、后端56能力及写前门禁、正常 Chrome、真实用药/拒绝/未决/恢复均由 root T856 负责，不能称本任务已实测。T747/T751 宠HP恢复回退保持欠项；本改动不处理保存。未操作网络、浏览器、实服、配置或后台进程。

独有 `var` 材料：**无**。测试、夹具、映射及任务记录全部跟踪。`/private/tmp/t855-test-delayed.js` 和 `/private/tmp/t855-task.md` 仅为沙箱外工作树写入中转，内容已进版本库，不是独有复现证据；无需依赖它们验收或保留子树。交单后停止，清理由 root 在验收集成后统一执行。
