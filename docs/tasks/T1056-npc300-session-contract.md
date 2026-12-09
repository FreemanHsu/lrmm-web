# T1056 · NPC300有限会话适配合同

基线为本合同实际提交；模型T1054共同基线f7194d2c、模块npc300_guidance.py正待交付。必须读T1054合同、T1053/T817原证及现QuestActionSession/QuestHandoffSession，保留旧任务与神树行为。root拥有公共MRO/dispatcher/HTTP/SSE、npc_policy、正常页面与集成验收。

子任务只新增gateway/npc300_guidance_session.py、tests/unit/test_npc300_guidance_session.py、docs/tasks/T1056-npc300-session.md及独占var。class NPC300GuidanceSession(QuestHandoffSession)；不得改父类/standalone/model/shared locks文件。复用既有request_lock/send_guarded/DialogueSession/父级角色与五坐标完整快照，按现生命周期super链接，不造协议/代理请求/重试。

公开方法npc300_guidance_action(obj)、npc300_guidance_view()->{candidate,operation}；事件npc300_guidance state同view。HTTP由root接/api/quests/npc300-guidance，精确八字段epoch/request_id/npc_key/expected_resource/revision/action/expected（实际七个字段，与QuestActionSession FIELDS一致；按集合计数而非本句词数），resource=300，action=check_passage或ask_guidance，expected={quests,gold,inventory}完整前像；candidate为去request_id的同形对象。只map113/currentkind5 id0..63/16格/权威静止/存活角色/完整43及inventory，角色/epoch/client/zone/world/entry/dialog对象及NPC实体cell/owner_context/菜单revision全部冻结，任何ABA/代次/前像变化撤销候选。

普通open1、select12由root既有npc_action执行，policy仅登记这两条真实只读路径；2和32永远不能通用API发送，22永远不开放。适配器通过observe_skill_learning_dialog的super链记录真实只读request/reply与实体对象，只有原1回复的唯一选项2可给check_passage；只有本次read12回复唯一32可给ask_guidance。不能从Lua静态常量预造菜单。check_passage收到真实无物12后，正常通用12选择只沿当下flow.menu/revision；该读reply再绑定32。root会在generic300读请求初检与write guard增加map113门，不由子任务更改dispatcher。

发送：256请求缓存上限，同ID同意图返回原收据、异义拒绝、历史ID拒绝；最终send_guarded再核完整前像/原对象/flow.pending/request/lease-free公共上下文，pure.mark_write_started仅actual guard一次。锁放在check_shop_purchase_idle继承门并纳入所有父级经济/技能/宠/仓库/移动/战斗互斥， own pending只允许本事务通过。超时/transport未知/取消/断线封unconfirmed并只恢复捕获的owned zone，不自动续写/重试/丢锁。

结果：先由host真实投影，再核每包完整保护资产/当前owner/当前预期任务表，然后pure.observe才能确认。42仅允许action对应目标与正确状态，check两个任务依据before==1，ask165依据before!=1；不能用终表允许未观察的任务提前变化。A7只能由同一个DialogSession实际本请求received/closed且sequence/revision/token一致归属。43新表只能未确认，不补旧ACK。confirmed与reply_observed均可释放当前等待并保留原result，conflict/unconfirmed进入恢复不补发。保持终态目标42矛盾监视：check165/167、ask165；原稳定收据不改成第二结果，触发当前owned恢复。合法后续新业务/新只读菜单需适当结束旧watch，不能因用户明确新ask等正常操作误判旧矛盾；请明确边界并测试。

生命周期：init/reset/invalidate经super，旧代次未决保留历史prior_session且不确认新动作；同角色才展示，迟旧HTTP/zone/task不得影响新世界。普通close仅隐藏，pending不解锁；结果后正常菜单可继续read12而不自动操作。storage fault/hidden write/save不新造结论，public persistence_verified固定false。原记录只支撑已观察任务状态与文本。

离线测试须使用真实纯模型（T1054交付后由root顺序给定），覆盖两动作全部branch、双42次序、菜单链/错误NPC/移动/ABA/完整资产/实际write前变化、exact-one send、超时与同ID去重、旧zone/epoch/reset/history/同角色、终态迟矛盾与正常下一步。禁止HTTP/实服/SSH/凭据/进程/故障注入；不得碰其它agent树或主库。提交只进待验收，所有原失败与独占产物保留。
