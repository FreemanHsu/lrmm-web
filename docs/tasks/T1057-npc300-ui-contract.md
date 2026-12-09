# T1057 · NPC300正常确认组件

读取T1054/T1056当前合同、实际npc300_guidance.py、T1053/T817。仅新增web/npc300-guidance-ui.js、tests/js/test_npc300_guidance_ui.js、docs/tasks/T1057-npc300-ui.md及独占var。root接index/world-player/NpcUI/共享门，不改这些公共文件。类NPC300GuidanceUI挂window与CommonJS适配参考QuestHandoffUI。

constructor({root,live,getWorld,getState,getDialog,gate,render})，root为独占DOM容器，可在内创建标题、当前任务影响/预览、确认/取消、结果/历史/限制节点，纯textContent；live为现LiveConnection；getState取最近权威{candidate,operation}，getWorld取当前world，getDialog取当前DialogSession公共菜单；gate返回空串或阻塞理由，仅查其它面板（不得包含本组件busy）。render仅通知父面板重绘，避免paint递归。方法sync()拉取当前getters并同步/paint，event(e,stream)处理type=npc300_guidance、当前epoch/stream及有序id，preview(dialog)明确预览当前唯一candidate且dialog来源相同；cancel()仅取消未发；confirm()；clear()释放本entry临时状态、旧flightPromise不得写新state；paint()；busy getter不调用sharedgate。

候选精确6字段epoch/npc_key/expected_resource/revision/action/expected；确认POST /api/quests/npc300-guidance只加新UUID request_id得到7字段，resource300/action固定check_passage或ask_guidance。expected完整quests/gold/inventory。主人当前epoch/stream/world/entity/map113/entry与可见NPC实体cell/object、菜单唯一2或32/revision/引用、candidate完整源全部冻结；preview取消零POST，发送前最终重核，未知HTTP保flight/锁并只读refresh一次，不自动重发。所有资产/任务结果只取权威状态，禁止乐观42或invent文字。

operation为纯GuidanceIntent.public加epoch/npc_key/revision/write_started，以及可选prior_session=true；public纯字段从已集成模型精确读取，strict验证choice/action/result/branch/status/observed/原文本选项/42集合与expected的对应关系。不得把仅A7的reply_observed显示成领取成功或存档成功；显示原回复、165/167具体已确认变化/进行中/无物继续咨询。confirmed至少实际may_have_sent/write_started/正确目标42+精确A7；no_pass、pass空集合、already_active仅reply_observed。persistence_verified固定false。未知/矛盾/未确认说明同步且不重发。历史prior_session只核对，不补确认/不阻塞新的fresh候选；旧epoch、stream、事件序、旧HTTP或旧request ID不能改新世界/先到终态。

正常说明须让玩家知道choice2可能将进行中的165/167标完成、不消耗金币或通行物；ask_guidance可能启动/重新开始165（已有1只是咨询），日志>=200网页保守不支持。22保持可见原回复文本但无可执行按钮，不能生成12/32绕过真实NPC菜单。正在pending关闭仅隐藏/保持busy，不能撤销服务端已发写；恢复/刷新时由getters权威state重建当前或历史。

有限JS合成transport检查：预览取消/准确7字段、2/32各branch及错branch假成功、当前对象/代次/源/菜单漂移与同值ABA、shared gate、快速双击/SSE先HTTP/HTTP先SSE/未知刷新不重发、旧结果/新request/同epoch新world、prior_session历史、ready=false/invalidstate、完整任意u8任务表/原文本不执行HTML。无真实HTTP/实服/浏览器/凭据/进程权限；root正常页面另验。产物保留、提交只进待验收。
