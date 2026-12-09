# T897 · 普通8593正常背包预览与跨入图反馈

基线为包含本任务提交（root派发精确SHA），T895/T896公共契约及return_scroll_profiles已提交。目标仅独立web/return-scroll-ui.js与tests/js/test_return_scroll_ui.js及本任务记录；root独占index.html/world-player.js/live.js/API/正常Chrome/总文档。禁止实服、网络/API、SQL/Chrome/凭据/配置/进程/共享缓存。新上下文独立worktree。

必读README/CURRENT、CONTRACTS顶端、T893、gateway/return_scroll_profiles.py、web/dye-item-ui.js与hero-revival-ui.js（如名不同rg定位）及既有UI测试fakeDOM。不重写框架、不假扣背包/移动/发第二次；只发一次冻结意图。

接口：window.ReturnScrollUI（同时CommonJS导出便于node测试）constructor(view)；sync(snapshot,generation)、event(event,generation)、selectSource(slot,expected?)、cancel/clear、busy getter。view有$、live以及returnScrollGate()返回空串允许或阻止文案；没有gate必须拒绝。DOM return-scroll-confirm/cancel/preview/status（view.$按既有模式），root另接背包inventory-use-return-scroll调用selectSource。无额外全局API/硬编码map/源槽。

snapshot顶部return_scroll_capabilities={profiles:[冻结profile]}和return_scroll_operation；event.kind/type沿现e.type规范，只接return_scroll_operation.operation（epoch/stream/id由本class和root共同过滤）。完整receipt见CONTRACTS，epoch是请求代，正常B0后与当前epoch不同仍可显示同一合法operation；不能用简单op.epoch===current丢掉正常结果。prior_session可选bool由adapter提供，true仅历史读，不允许转成功/重发。完整校验普通item/count/record、status/from/to/observed/evidence；确认必须transition+entry_inventory且合法to，是否source85另显示。所有输入clone、不改world和inventory。

选择只限当前完整在线存活stationary/no combat/shared gate与已核普通8593；预览显示消耗1、回服务器保存村庄、失败也可能消费、发出不可撤销；未发取消零POST。确认POST /api/inventory/use-return-scroll {epoch,request_id,source_slot,expected}，uuid由现习惯生成，expected全8字段；当前源/角色/世界/entry/能力变化撤销预览。一次flight阻连点，迟HTTP不可覆盖SSE终态/新generation/不同角色，pending/transitioning跨普通切图保留反馈（由snapshot重同步，clear不重发），新连接旧receipt只读。

反馈区分消费85已观测、正常传送新入图后态确认（可能未见85）和未确认/冲突；别说没收到85=没消费，别把恢复后资产等于after称旧操作成功。超时不自行发新84，提供同步提示即可，不复制重连框架。收到confirmed不改变背包/坐标、完成后不能重复confirm。clear隐藏preview并使旧异步回调失效，完整新snapshot可恢复当前顶层operation；不跨角色留旧结果。

必要node验证：fresh来源门禁/count1与99/字段严格/能力不符/预览取消零写、一次确认/连点、源变化、map/generation变化、正常跨epoch同receipt、85未见但正常entry_inventory确认、单证pending、旧session不可补ACK、晚HTTP/SSE优先、不同角色清理。测试检查用户动作语义，不镜像实现；提交结果和未验证边界后停止待root验收。不得写root共享文件。

## 2026-12-09 有限实现交付

基线67724600daa7e8ba3ad3266bdedb711ded1f8b2f；独立分支codex/t897-return-scroll-ui。本次仅新增web/return-scroll-ui.js、tests/js/test_return_scroll_ui.js并更新本任务。实现window/CommonJS ReturnScrollUI及sync/event/selectSource/cancel/clear/busy；按root补充暴露只读canSelectSource(slot,expected)，供正常背包入口复用严格候选校验，查询不建预览、不改变状态或发送。

仅冻结普通8593 profile与八字段源，预览说明消耗1张、回服务器保存村庄、失败可能消费、发送不可撤销。单flight和请求ID退役阻止重复确认；HTTP只作发送反馈，SSE或完整snapshot独立收据才可更新结果。正常B0后的新epoch允许原请求收据继续展示；确认需要transition+entry_inventory+合法to，区分已见source85和未见85的正常新入图后态。单证、未知、冲突不称成功、不自动重发或登录；仅提示同步当前连接。prior_session只读历史，旧HTTP不能覆盖SSE终态/新代/不同角色。

依root核实，位置证明与冻结from取live.motion.get(0)，缺此API时取克隆的snapshot.latest slot0；不拿world.player.cell入图位置冒充移动后位置。缺位置/已污染/非静止/战斗/不完整生命背包宠物技能均关闭，且returnScrollGate必须明确返回空串。root仍负责正常共享门禁、入口/HTML、live事件路由和完整入图快照；本模块不包含这些公共接线。输入能力、收据、预览及world读模型均克隆；保留只读快照world身份引用以在root事件投影后重新克隆，不修改外部世界。

检查：node tests/js/test_return_scroll_ui.js，18组离线语义测试通过。覆盖count1/99、严格字段/能力/来源/共享门禁、预览取消零POST、一次确认、动态源/位置/地图/entry/stream/角色、同图及跨epoch正常确认、缺85正常确认、单证不补ACK、历史只读、HTTP迟到/错误、clear恢复、事件ID/stream隔离、移动后from、无world切图锁保持、证据单调和重复ID防发。初次位置读取调整时测试fixture缺latest导致失败，补全实际snapshot形状后通过；未降低生产门禁。

未验证：正常Chrome入口/实服/真实消费、随机或拒绝、跨服旧85实际可见性、真实断线恢复、Windows对照均由root后续有限验收，不以离线实现冒充功能完整通过。未调用网络/API/SQL/Chrome/游戏/配置/凭据/进程/共享缓存。无独有var文件，无复制配置或生成缓存。停止待root验收和集成；里程碑由root统一安全清理工作树/临时分支。

## 根验反馈修复：无state的phase新epoch

root集成48b803ee后，正常Chrome离线脚本test_return_scroll_offline.py第9项暴露：LiveConnection先更新live.epoch，再转发无state的phase；原UI错误地先要求UI旧epoch等于事件新epoch，导致phase和后续同次回城收据都被忽略。根验初次失败保留，不将本次合成检查冒充Chrome复验。

修复仅本任务三文件：合法当前stream/epoch/id的phase先更新UI绑定epoch并失效world/preview/旧HTTP，保留未决flight、原请求epoch与character，随后可接收transitioning和正常新entry结果；无id本地phase只失效界面，不提供收据/不确认旧操作，显式错误epoch/stream或畸形id仍拒绝。相同epoch的online通知不丢弃已经同步的world。

node tests/js/test_return_scroll_ui.js现21组通过，新增真实LiveConnection无state切图调用顺序、无id本地断线/重连、phase旧id/epoch/stream拒绝三组。仍无外部操作或独有var，补丁提交后停止待root复验。
