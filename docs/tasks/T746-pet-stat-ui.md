# T746 · 正常背包选择自有宠用药组件

状态实施中。共同基线076b8cb（后续文档任务commit同生产），独立codex/t746-pet-stat-ui /Users/jun/.codex/worktrees/t746/lrmm-web。必读CURRENT、CONTRACTS经济/宠身份/恢复、T743 research与纯模型、T745完整公共API约定、web/inventory-transfer-ui.js、pet-heal-ui.js、gameplay-ui.js和相关JS测试。
目标：独立PetStatItemUI组件，正常背包选固定十项支持药品→当前自有出战宠→数量1/效果/满值仍消耗预览→取消零POST/一次确认/服务器双证结果。不能将宠物核心或口袋宠当普通目标。UI状态必须来自world.pet_consumable_capabilities、world.inventory、world.pets当前owner lifecycle；不猜ID类别、不从HTTP成功认消费。
API固定见T745：/api/inventory/use-pet-stat，body epoch/request_id/source_slot/expected/target/expected_pet；target{slot,generation,resource}活跃0..2，expected_pet五字段。receipt T743 pure public kind use_pet_stat放共享inventory_operation；旧inventory_previous只读，不倒填当前ACK。root会接gate()避自引用、sync(snapshot,stream)、event(e)、clear/close与共享paint。发送前完整源/目标/owner/epoch/stream/准备快照再次核，迟到HTTP/SSE隔离，未决只读refresh，绝无自动重发/乐观库存或宠属性。
独占：新web/pet-stat-item-ui.js、tests/js/test_pet_stat_item_ui.js、本任务；可新增UI模板纯函数由root插入，但不得改index/world-player/gameplay/其它共享UI/网关/总文档。先报root构造器和DOM id约定。普通HP0/status0按原有限规则允许，不改玩法；未知/死宠/未召唤/换代必须阻断。共享门禁root提供，仅检查他人不递归自身busy。
专项覆盖正常HP/MP、取消、双证权威、HTTP/SSE先后、源/宠全字段/代际/owner/epoch/stream改变、重复ID/迟到/拒绝/不明/重登历史、full值、HP0、锁和安全文本；只synthetic。无网络/API/SQL/Chrome/进程/凭据/配置/共享缓存/旧目录。提交、测试、root接线说明、未验范围、unique var，停止树；只能待验收。

## 独立交付 · 待root验收

实际实施基线 `d0d955d`，不是任务初版的076b8cb。仅新增 `web/pet-stat-item-ui.js`、`tests/js/test_pet_stat_item_ui.js` 并更新本任务；未修改公共入口、共享UI或网关。root接线与实际浏览器/实服仍未验，不能标完整完成。

### root接线

构造 `new PetStatItemUI({live, gate:()=>string, $?:id=>element})`。`live`使用现有ready、epoch、generation、post(path,body)、refresh()。`gate`只有空字符串表示可用，缺失或其它值均阻断；root只检查**其它**组件及共有业务门禁，不能回查本组件busy造成自引用。busy是纯局部getter，包含未取消的源选择、预览和所有未确认请求。

根页面需新增以下语义DOM，均使用 `pet-stat-item-` 前缀：

|suffix|元素|用途|
|---|---|---|
|source|select|当前普通十项药品背包槽|
|target|select|当前自有出战槽0..2|
|select|button type=button|预览用药|
|confirm|button type=button|确认使用1件|
|cancel|button type=button|取消选择|
|preview|p或div|源数量、宠物、属性与满值仍消耗提示|
|status|p或div，建议aria-live=polite|当前结果与历史核对提示|

正常背包桥接调用 `selectSource(slot, expected?)`：expected若提供必须完整八字段相同，失败false且不发送。选宠可通过下拉或 `selectTarget(slot)`；`select()`生成预览，`confirm()`才一次POST。数量固定1且不另传quantity。`cancel()`/`close()`仅取消选择，不能解除已发送请求锁。所有公开选择方法返回是否接受；`confirm()`异步返回false（未提交）或true（已尝试提交）。

生命周期：完整状态调用 `sync(snapshot, stream=live.generation)`；每个当前事件在root已将权威背包、主人及owner_pets归约到同一world后调用 `event(e, stream)`；公共paint调用 `paint()`；断线/换图/清理调用 `clear()`；关闭面板调用 `close()`。不得在事件前让组件猜算或单独归约宠物。`event`要求外层当前epoch、单调整数id与当前stream；旧HTTP也绑定原world/map/owner/serial/epoch/stream。无论HTTP声称什么结果，只有合法当前inventory_operation双证可确认。

能力只读 `world.pet_consumable_capabilities.profiles`，十个已研究ID与stat/amount/profile_id固定校验，不根据名字或普通type推断。源来自 `world.inventory.pocket` 八字段零附加记录；目标来自 `world.pets['0:'+slot]`，storage0、当前generation/resource、stats_current和完整14项stats。T745/root补充：宠物variant为原状态byte；只有variant0可用，status别名若存在必须严格同值，否则拒绝。完整67缺status别名也能使用，不等待额外6E。status0/HP0允许，满HP/MP及MP0/maxMP0允许；死宠、未知、口袋、缺属性或换代拒绝。主人沿完整正HP/MP与正常状态门禁，初始66缺status允许，显式未知/死亡状态拒绝；预览冻结status存在性和完整stats。

receipt严格T743 pure公共字段，epoch可选且若有须相符；未知附加字段拒绝。confirmed必须observed.source和observed.stat均true且value合法，收到单证先保持pending并只refresh一次。rejected不是原宠药协议ACK，本组件不会将伪造rejected receipt当已拒绝；仅没有任何服务器receipt前的明确gateway `serverRejected`可释放本地发送保护。已收到pending时发生HTTP拒绝也只读取状态。confirmed/unconfirmed/conflict终态锁存；请求ID已使用不得再发；迟到或重复receipt不能覆盖新意图。

`inventory_previous`仅严格 `{original_epoch, prior_session:true, operation}`，旧epoch的unconfirmed/conflict作核对提示；不能借当前恢复数值补ACK。当前快照缺少receipt、不完整world或同epoch换stream不会丢弃尚未解决请求。真实owner/map/epoch换代退休旧请求，旧HTTP/SSE不能附到新角色。组件只写自己的UI状态，不写背包或宠属性，绝不重发经济请求。

### 离线验证

- `node tests/js/test_pet_stat_item_ui.js`：24组通过。十项×三目标预览/取消，HP/MP一次body，双证两序与单证，满值/HP0/MP0，八源字段/五宠字段/代际与owner变化，准备快照失效，完整67 variant-only及别名矛盾，HTTP/SSE先后与迟到、重复ID/单调事件、未知/冲突/网关明确拒绝、同epoch缺receipt/不完整refresh/新stream、新epoch历史不补ACK、安全文本与关闭保护。
- `node tests/js/test_pet_heal_ui.js`：20组通过，复用既有技能组件验证。
- `node tests/js/test_inventory_transfer_ui.js`：42组通过。
- `node tests/js/test_stat_item_ui.js`：既有主人普通药品专项通过。
- `git diff --check`通过；未做全量默认测试。全部为离线Node/synthetic，不等于浏览器、真实API、原Windows或实服使用/恢复/保存/拒绝/随机结果验收。

没有新增或使用var唯一产物，测试输出在本次工具记录；没有网络/API/SQL/Chrome、运行服务、配置/凭据读取、共享缓存或旧工作树操作。提交后停止本树，等待root验收集成与里程碑安全清理。
