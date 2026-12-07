# T564 — NPC210 任务1有限会话适配

基线 `8e61084`（含已审 `057c5db` QuestActionIntent），隔离工作树 `/Users/jun/.codex/worktrees/t564/lrmm-web`、分支 `codex/t564-quest-action-session`。仅新增 `gateway/quest_action_session.py`、`tests/unit/test_quest_action_session.py` 和本文。复用 CURRENT、CONTRACTS 末任务1契约、T558 固定原 Lua/有限证据与现有 DialogSession/技能学习会话，不重新读取服务器镜像或扩大研究。

本次只做离线合成会话验证，没有游戏、网络、Chrome、SQL、凭据、registry、共享缓存或运行中服务操作。尚未集成 Standalone、HTTP、UI，也不声称真实任务/保存/随机掉落验证完成。

## 交付与行为

`QuestActionSession(SkillLearningSession)` 提供 `quest_action_view() -> {candidate, operation}`、异步 `quest_action(obj)`。obj 恰为 epoch/request_id/npc_key/expected_resource/revision/action/expected；resource210、map057、quest1、accept→6 或 submit→12。expected 恰为完整 quests/gold/inventory，由原纯模型继续严格校验。缺珠不在客户端禁止提交，精确原拒绝 A7 且完整前态保持才 rejected；金币和三珠保持，原 3000GP 文案完全交由模型匹配，不预测或补资产。

候选必须来自当前完整43/完整角色宠物技能背包屏障、真实只读请求与 DialogSession 接收通知、同一 menu 对象/revision、同一当前可见 NPC 对象及位置、原 reported_near 范围。1–5读请求的 pending/received通知冻结其NPC对象，不能把后来同索引同资源的新实体冒充旧菜单的来源。菜单必须有唯一6或12；任务前态与菜单分支不符时不提供候选。

所有写请求沿既有 request_lock。256个意图缓存**跨该 Bridge 的重新入图保留**，以免仅保留最后历史收据而遗失更早已发送编号；缓存内同ID同完整意图只回收据，不发包，任何不同意图/角色拒绝。旧epoch本身仍先被拒绝。256是该Bridge有限操作总上限，重入不清空已使用ID。只显示最后当前/同slot/name/type历史收据，旧角色不会显示到新角色。

写前 guard在真实 send_guarded调用内重验 epoch/client/world/zone/entry_generation、flow对象、owner context、完整所有资产、NPC对象/位置、revision/pending与共享门禁；guard只可成功一次，成功时才锁定 RX floor并置write_started。最多一次A6，无自动重发、补偿或choice0。尚未写出的关闭使guard失败；已写出的close只隐藏窗口，DialogSession.pending.closed和任务锁继续保留，匹配closed结果也可以作为真实A7归属。

A7归属需本次packet的skill_rx_seq、flow.requests权威结果对象身份及其冻结内容、UUID/NPC/resource/choice/requested_revision同时匹配；hook只记录此绑定，收到原packet尾部才交纯模型。42先由现有QuestSession归约，本适配器核实际world完整表只发生目标变化，非目标表/金币/背包/完整角色/六宠/skills/SP/map保持，再调用model.observe。第二证据即将确认时仍先核所有资产；单42只留日志观察，任意43不能补旧ACK。未知/漂移/超时/可能已发送的错误均封conflict或unconfirmed，仅中断仍属于自己的捕获zone以重同步。

## 门禁与迟到结果生命周期

`check_shop_purchase_idle()` 先super保留全部既有学习/加点/成长/装备/买卖门禁，再拒绝quest pending/uncertain。现有 `Standalone.check_shop_idle`、`ShopSession.check_shop_idle`（包括显式类调用）、仓库 `check_storage_shared_idle` 的super路径会动态落到该方法；因此移动/战斗/背包/拾取/技能/宠物/商店/仓库入口继续共用原门禁。任务自身验证走super旧门禁、原 `_learning_other_idle(operation)` 和 `check_storage_idle()`，不递归拦截自身reservation；写前和每个归约后的连续性均再次核对。

confirmed/rejected释放任务reservation并保留同context/owner的轻量目标42监视。正常后续拾取、移动或其它资产变化不永久冻结；迟到目标42与该终态观察矛盾时保留已归约的新权威world，保留稳定旧收据，并触发该捕获zone恢复。reset/invalidate撤销监视；新完成任务替换监视。旧timeout、旧context和旧owner不能影响新操作。phase撤owner readiness后仍封旧pending并在其原world保留收据；新entry只能以同slot/name/type展示prior_session，43不重写原status。

## root 精确接线

1. `gateway/standalone.py` 的import与 `StandaloneBridge` MRO原 `SkillLearningSession` 位置替换为 `QuestActionSession`；不保留两个重复父类。现有init/reset/invalidate_shop_purchase自动走本类super链。
2. **不新增packet或dialog调用。** 现有 `publish_dialog(result)` 的 `observe_skill_learning_dialog(result)` 与packet末尾 `observe_skill_learning(body, skill_rx_seq)`、`check_skill_learning_continuity()` 已被本类覆盖并先super正确委派，再调用明确的quest职责方法。原QuestSession 42/43先归约、原DialogSession A7先receive的顺序保持。旧client过滤仍是现有dispatcher职责。
3. 正常state发布 `quest_action=self.quest_action_view()`；本模块发SSE事件 `quest_action`，payload为 `state={candidate,operation}`（emit由host加epoch）。与web按冻结接口接线。
4. 新 `POST /api/quests/action` 调用 `await self.quest_action(obj)`；正常NPC210策略仅开放read1–5，普通 `/api/npc/select` 必须继续禁止6/12，写动作只走此新API。
5. 关闭前预览由UI撤销；发送后正常NPCclose沿既有request_id与pending.closed，不清任务reservation、不发送choice0。root做真实Standalone公共门禁/packet顺序和HTTP/UI集成验证；本测试的有限host没有冒充这些真实链路。

## 离线验证与边界

执行 `python3 -W error -m unittest discover -s tests/unit -p test_quest_action_session.py -v`：22 tests通过（0.077s），无skip、无警告。覆盖接受双顺序、提交原拒绝/成功、全资产漂移先于最终model观察、同ID并发去重和不同ID互斥、256上限、跨入图旧ID、五坐标及flow/NPC对象/仓库guard竞态、写屏障和一次guard、A7结果对象/UUID/choice/revision、关闭前零写/关闭后保锁、发送前取消、发送错误、单42超时、43不补证、旧timer/角色隔离、迟到42保留权威状态及super通知委派。

有限Fake host使用真实DialogSession、QuestActionIntent、npc及quest解析；已有完整资产准备屏障和上层门禁以明确有限边界stub供应。未导入Standalone或历史driver，不复制数百历史hash检查，不重做codec测试。完整角色/宠物连续性采用严格前态冻结；实际服务器若有自然生命/非资产投影更新，应由root用真实证据裁决，不能凭此离线测试擅自放宽。尚未验证部署菜单、原服隐藏switch、真实A7/42、自然三珠获取、真实恢复/保存。

本树无独有必要var产物，必要复现材料均在三个提交文件内。任务验收集成后停工，供root按用户要求在里程碑核对补丁等价/无未保存成果后清理该工作树和临时分支；不自行触碰活跃实服或主分支。
