# T1056 · NPC300有限会话适配交付（待root验收）

2026-12-10。任务基线 `d54954b2`，独立树 `/Users/jun/.codex/worktrees/t1056/lrmm-web`、分支 `codex/t1056-npc300-guidance-session`。实际读取 `/Users/jun/.codex/AGENTS.md`（空文件）、本树T1056/T1054合同、T1053/T817原证及QuestActionSession、QuestHandoffSession、SkillLearningSession、DialogSession与standalone当前投影/hook。未运行原Lua。未访问HTTP、实服、SSH、凭据，没有登录、移动、关闭服务或管理其他进程。

root验收并授权的T1054原提交 `19d3b3f1a258040f0168e382882c6ca7a0f45acb` 单独cherry-pick为 `c9f731cc`；模型本体和模型测试没有修改。最终session提交仅新增 `gateway/npc300_guidance_session.py`、`tests/unit/test_npc300_guidance_session.py`、本记录。独占 `var/t1056-checks/` 原始失败、后续日志和生成/复核辅助文件全部保留。root集成时只取本任务session提交，不重复取依赖。

## 实施结果

`NPC300GuidanceSession(QuestHandoffSession)` 沿 `init/reset/invalidate_shop_purchase`、`observe_skill_learning_dialog`、`observe_skill_learning`、`check_skill_learning_continuity` 的super链连接，保留父任务及神树行为。`npc300_guidance_action(obj)` 与 `npc300_guidance_view()` 是业务入口；事件 `npc300_guidance` 的 `state` 与view同形，包含 `candidate/operation`。HTTP字段严格为七个：`epoch/request_id/npc_key/expected_resource/revision/action/expected`，与合同FIELDS集合一致；候选去掉request_id。

只支持map113的当前kind5/resource300、实体id0..63、16格权威静止且存活角色、完整父级角色/宠/背包/技能/43前像。候选来自真实DialogSession只读请求与回复：open1的唯一2映射check_passage，已在真实当前菜单选择的read12回复唯一32映射ask_guidance；没有静态预造菜单。实体对象/cell、owner_context、角色、epoch/client/world/zone/entry/dialog对象、实际菜单对象/revision及全部保护前像冻结；已观察的变更永久撤销候选，即便随后恢复相同值。发送排队期间观察到的ABA也封为unconfirmed，最终guard不能复活它。

每个写意图复用request_lock、DialogSession和send_guarded。最终guard重检全部前像、原对象、同一flow.pending/request token、共享门，并同步调用真实模型mark_write_started一次；不重造模型、不补发、不重试。缓存最多256个ID，跨entry保留已用ID；当前同ID同意图返回原收据，异义/新epoch复用拒绝。取消、超时、传输未知和失效封unconfirmed；只恢复仍属于捕获context的zone，不会abort新client/zone。共享经济/技能门仅同步豁免当前这一个操作，其他父级任务/神树/技能/宠/仓库/移动/战斗门仍保留。

每包先由host真实投影，然后适配器核完整保护资产、当前owner及任务表，才让纯模型观察。42只允许本动作目标和原前态：check仅165/167中before=1者到2，ask仅before165!=1到1。每次只用实际该42推进预期表，不拿可能的最终表掩盖另一条未观察变化。A7依赖同一DialogSession实际received/closed收据、同一接收sequence、request/revision/choice和authoritative token；正常received要求revision精确+1，closed要求原pending确实closed并保留close产生的revision。畸形相关包原子不增加模型证据，封unconfirmed；完整新43也只能unconfirmed，不补旧ACK。

confirmed和reply_observed均释放当前等待，保存稳定结果。终态watch只监视check165/167或ask165的迟到矛盾，不改写原收据；read1/read12前、中、后均保留watch，因为这些只读动作不能合法改目标任务。下一明确NPC300写在最终guard全部通过且模型获准实际写入时才退休旧watch，因此正常下一次ask的42不会被旧check误判。新context结束旧watch；无自动继续12/32、无22编码或通用写权限扩展。

普通close只隐藏实际DialogSession，仍保留未决写与锁，关闭后真正closed A7可正常归属。reset保留未决历史prior_session，只向同角色展示；迟旧timer/recovery/HTTP不会确认或中断新entry。public persistence_verified始终false；没有新存储结论、隐藏写、奖励或持久化成功推断。

## root公共接线（本子任务未修改）

- StandaloneBridge继承项由QuestHandoffSession替换为NPC300GuidanceSession，父handoff仍在继承链；snapshot/API加view/action，HTTP路径 `/api/quests/npc300-guidance`。
- policy仅resource300的open1和普通select12；2、32仅业务接口，22保持禁用。generic300初检及实际send_guarded均加map113门。
- 现publish_dialog与投影后learning hooks已经可沿super链到本适配器；host继续过滤旧client回调。
- 在 `invalidate_npc(key)` 的通用active为空提前返回之前调用 `invalidate_npc300_guidance_npc(key)`，处理已收到A7但尚待42、窗口已关闭时NPC消失。公开未决属性为 `npc300_guidance_pending`。
- NPC300不需要handoff专用close earlyreturn。普通flow.close不会丢pending；本任务已有关闭后双证与移除用例。上述接线仍须root做实际完整MRO/dispatcher/UI集成验收。

## 离线验证

最终命令（工作目录为本树）：

```sh
PYTHONPATH=tests/unit:gateway:tools python3 -B -m unittest -v test_npc300_guidance_session test_npc300_guidance test_quest_action_session test_quest_handoff_session test_skill_learning_session
```

`var/t1056-checks/focused-06.log`：**150 tests，OK**。其中NPC300新会话30项，包含check165/167各缺失/1/2/255的16种前像及全部合法包排列、ask缺失/0/1/2/255及两种顺序、真实1→2→12→32、零任务变化、200网页容量界、重复相同42、单证/43不补证、错误42/未投影/错误或未归属A7、A7元数据/token/revision替换、资产变更必须先于模型确认、完整任务表不能提前跳到最终值、最终write floor/一次reservation、ID并发去重/256界限、关闭和取消零补发、原始未确认历史、旧zone/epoch/角色隔离、共享门、NPC移除、候选与排队期ABA、迟到watch与下一明确写边界。

测试使用真实T1054模型与真实DialogSession；有限Host只提供已经测试的父级外部就绪/资产/I/O边界，离线模拟投影，不以stub成功替代真实模型。父QuestAction/Handoff/SkillLearning原测试一起回归；尚未运行root完整Standalone、HTTP或正常页面接线，也没有实服可见性/菜单/保存证明。

保留失败：最初sandbox写文件因该独立树不在主会话writable roots被拒，未产生文件，随后以显式授权写入；记录 `initial-write-failure.txt`。`session-01.log` 是首次测试原失败，原因是有限Host缺少check_skill_idle属性，补与既有handoff测试一致的 `patch(..., create=True)` 后通过；它不涉及模型或产品模拟成功。`session-02/03/04.log`、`focused-05/06.log`均保留，没有删失败或覆盖历史。最终代码/测试/doc SHA256、范围与diff检查见独占目录交付清单。
