# T445 · 固定回避术 self 会话

基线 `bfa2ffd`，分支 `codex/t445-self-evasion-session`。本任务仅新增 `gateway/self_evasion_session.py`、`tests/unit/test_self_evasion_session.py` 和本记录。未改生产 dispatcher、GameClient、API、UI 或公共文件；没有 HTTP、SQL、账号、网络、实服、进程、真实 journal 或共享 cache 操作。root 负责集成正常入口和实服验收，本交付不能标为施放、自然结束或保存恢复的实服成功。

## 接口及交付行为

`SelfEvasionSession(SkillSession)` 提供 `cast_self_evasion(obj)`、`observe_evasion_effect(parsed45)`、`check_evasion_continuity()`、`evasion_capability_view()` 和内部 `_evasion_profile()`。默认 profile 为 None，host 提供已核实的 T442 精确配置 `{skill:1,level:1,target:'self',mp_cost:7,effect:1,cooldown_ms:5000,duration_ms:3000}`。capability 仅包含 skill/level/target/mp_cost/cooldown_ms 的副本；不表示已学会。

POST 对象精确为 epoch/request_id/expected，expected 精确 skill1、level1、当前整数 MP。复用唯一 `skill_intent`、`skill_context`、`skill_requests` 和 `world.skill_operation`，最多 256 个收据，无逐出。`_evasion_requests` 只是同一 ID 的语义/角色核对元数据，不另建发送锁或独立请求空间。并发相同 ID 同语义返回原收据；同 ID 不同 MP 或跨治疗/回避术拒绝。上一条回避术历史 ID 不能用于新发送。

公开收据仅沿 `SelfEvasion.public()` 加共同 `epoch/started_ms`；三观察位为 mp_observed/success_observed/effect_observed，expected 为 mp/cost/effect，raw_result 仅原数字。无 entity、私有身份、profile、预测 MP 或效果剩余时间。实际 GameClient 写锁 guard 执行时更新 `started_ms` 和 RX barrier；排队阶段收包不能充作施放证据。

完整资产门禁复用 host 的 `_skill_allocation_ready()`，要求当前 entry/client/world/zone/owner_pet、完整技能/SP/物品/GP/宠物和对应玩家身份一致；另检查 alive/合法全 stats/足够 MP、已学1级回避术、完整本人效果、共享资产/NPC/移动/战斗未决门禁。写锁内重新核对整份角色、技能、资产、宠物生命周期、地图、效果和可信 profile 前像，不仅核对所选技能。完整66的效果列表按原槽覆盖语义核对，允许原始非排序/重复槽，不误拒原完整快照。

`send_self_evasion_guarded(entity, guard)` 由 root 实现，不能借治疗发送器。只有实际本人 MP 精确减7、匹配99成功和本人45 effect1/skill1开始三证才 confirmed，不等 HP。三证各顺序均支持；若已见实际开始后服务器45结束先到，开始证据仍保留，当前效果按结束删除。结束按 effect 槽，不比较旧 skill；没有本地三秒效果结束任务。duration_ms 仅用于核对内部固定 profile，不合成剩余时间。

99成功使用实际写时刻加5000ms更新现有共享技能冷却，原 heal 继续走原4000ms路径；两技能不能并发。未知结果保留数字，按纯模型 unconfirmed/conflict 恢复，不复制治疗结果码的 rejected 分类。每包末连续性核对可发现未观察的角色/技能/资产变化；本人 BC/BD stats 和45效果变化由各观察器按实际事件重演，未归属变化保守 conflict。恢复只 abort 当前自有 zone，不发重试、退款或补偿。

发送与结果期限各3秒。已确认收据先于迟到 drain 异常/HTTP返回/旧timer，不降级；取消或未知先保存收据再同步。失效/换图保留最新未知，同角色重入展示 prior_session，另一角色隐藏旧回避术收据；完整66只恢复当前效果，不补旧99或45 ACK。旧上下文回调不得写新 world 或 abort 替换连接。

## root 接线

- Standalone 的 `SkillSession` 基类替换为 `SelfEvasionSession`，提供 `_evasion_profile`，维持原 init/reset/invalidate 生命周期。
- `/api/skill/self-evasion` 调 `cast_self_evasion`；snapshot 顶层加入 `evasion_capability`，收据继续共用 skill_operation SSE/world 字段。
- 实际45先 `event=observe_skill_effect_state(body)` 完成权威归约，再 `observe_evasion_effect(event)`；每包成功投影后调用 `check_evasion_continuity()`。
- 原本人 BC/BD 的 `observe_skill_stats` 与99的 `observe_skill_alarm` 调用不变，由新子类按当前唯一 intent 路由；原治疗全部行为保留。
- 66按既有完整尾表先 reset 会话和 effects；恢复表绝不喂入 evasion 的开始观察器。初次 reset_skill_entry 早于 owner reset，新操作只在完整 ready 后读取 owner。

## 离线验证

- `python3 -B -m unittest discover -s tests/unit -p test_self_evasion_session.py -q`：64项通过，其中37项新回避术边界和27项原 self-heal 回归；旧治疗测试完整继承并在新子类上运行。
- `test_self_evasion_intent.py`：7项通过；`test_skill_effect*.py`：22项通过；`test_skill_session.py`：8项通过。合计101项。
- 覆盖六种三证顺序、不需要HP、每种缺证、结束早于剩余ACK、自然结束按槽、无本地到期、5秒与旧4秒共享门禁、唯一ID/256边界/跨技能ID、严格输入/内部配置、实际 Connection 锁前像重验与接收序号、迟到成功不降级、超时/取消、同角色恢复/异角色隔离、66不能补ACK、旧timer/替换zone/owner不污染。
- 测试使用已有历史 entry fixture、合成 BD/BC/99/45 和假 writer，真实 Connection 锁只处理合成无私密 payload。所有 RUNTIME/WEB 在临时目录隔离，未读取真实 journals。

必要材料全部为跟踪文件，无仅留在 worktree var 的产物。提交后停止写入；root 验收集成并核对补丁等价、无活跃使用和独有成果后，可在本里程碑清理本工作树及任务分支，不改变 main 或对外推送。
