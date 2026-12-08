# T694 · 角色自用持续效果族会话

基线 `7034acb12f49b27319096ecd164565c559caea0d`，隔离分支 `codex/t694-self-effect-session`。仅离线实现和合成测试；未联网、运行实服/API/SQL/Chrome、改配置或共享缓存。主集成、provider、HTTP/state、正常UI由root负责。原件及机制依据复用T692，不重启已完成研究。

## 交付与最小接线

在原 `SelfEvasionSession` 内参数化既有三证模型、快照、写锁guard和收据历史；没有第二套并行session。原 `SelfEvasion` 纯模型、`cast_self_evasion`、`kind=self_evasion`、旧capability和旧sender均保持；旧治愈术、1lv1共享冷却和旧回避视觉诊断保留。

- `cast_self_effect(obj)` 严格接受 `{epoch,request_id,expected:{skill,level,mp}}`；返回同一 `world.skill_operation` / SSE `skill_operation` 形状，`kind=self_effect`、实际skill/level、`target=self`。不接受客户端profile、target、entity、cost或identity。原三证布尔与expected的mp/cost/effect结构保持。
- `_self_effect_profile(skill,level)` 默认None，root覆写为内部可信provider，返回T692 `session_parameters()` 的精确七字段。每次发送前、实际写锁内及等待结果时严格与原族候选匹配。原表候选本身不是权限；不能用此模块替代当前配置核对。
- `self_effect_capability_view()` 返回 `{profiles:[{skill,level,target,mp_cost,effect,cooldown_ms,duration_ms},...]}`，仅列provider严格批准的候选，按skill/level排序，新副本；未开放时为空数组。root计划snapshot键 `self_effect_capabilities`。能力列表不表示角色已学会；当前完整技能表须有精确等级。
- HTTP建议 `POST /api/skill/self-effect` 仅转发上述方法。沿现有 `observe_skill_stats`、`observe_skill_alarm`、`observe_evasion_effect`、`check_evasion_continuity` 和完整66 reset 接线即可；这些旧名方法现在同时处理新kind，不再喂第二次观察。无需新增MRO基类。
- `GameClient.send_self_effect_guarded(entity_id,skill,guard)` 只编码1/2/3/7、自身角色3目标3；五字节identity仍仅由GameClient当前已绑定zone读取。复用实际Connection锁、close/handoff隔离、取消与异常去敏；只允许内部session调用。skill7编码7，匹配effect5，二者不混淆。
- 新kind不触发旧 `self_evasion_visual`，不虚构新技能原动画/音效支持。root正常UI显示能力与服务器状态，不按duration倒计时结束。

## 守卫与范围

保留唯一skill_intent、request_lock、单entry256请求、同ID同语义不重发、kind间ID冲突、旧epoch/角色/entry/client/world/zone/owner宠物隔离。共享资产/NPC/移动/战斗门禁、完整前像、真实写时RXfloor及相邻权威MP增长修复均沿既有实现。私有 `mp_evidence` 不投影到HTTP。

新入口额外要求当前完整效果（来自66并经当前45归约）中目标effect槽为空；写锁内再次核。任何技能占同槽均阻止，不用冷却/持续时长本地推断空槽；skill7lv1的3300ms持续与3000ms冷却尤其不能互换。匹配自身skill的99成功、相邻绝对MP精确下降cost、当前45同skill/effect开始三证齐全才confirmed。未知/拒绝不套治愈术拒绝表，不退款，不重发；恢复66仅提供当前效果，旧收据仍未确认。

按root明确兼容决定，旧固定 `cast_self_evasion` 不额外改变占槽规则；新正常入口采用保守规则。旧入口的既有1lv1行为及测试未放松。新族同槽替换/续期仍未支持，不以旧入口存在宣称它已完成。

## 验证

`docs/evidence/t694-self-effect-session.json` 保存命令、覆盖、失败说明与最终源码指纹。

- 8个相关模块专项：162项通过（2.079s），包含旧回避/治愈会话70项、原纯模型、skill codec、GameClient身份生命周期、效果归约，以及新增族测试。没有跑全默认。
- 随后加强完整66恢复测试并保留旧纯模型具体类型，重跑受影响 `test_self_effect_session`、`test_self_evasion_session`、`test_self_evasion_intent`：98项通过（1.993s）。其余未改文件沿前次结果。
- 新增25项测试包含24配置×六三证顺序、24配置实际会话/选择/cost/cooldown路由、占槽及写锁竞态、准确等级与可信profile重验、错误skill/effect、旧RX/epoch/character、当前66不补ACK、私有identity隔离、真实Connection锁、取消、异常去敏和迟drain不降级。
- 新测试首轮18项中1项失败：冷却用例的合成技能表遗漏已学治愈术，产品先正确拒绝未学。补齐fixture必要前件后通过，未改产品门禁或测试预期，旧测试文件未修改。
- `git diff --check`通过。

当前配置及实服成功/拒绝/自然效果结束/恢复/原表现仍需root在正常流程验收。合成完整66测试不等于实际重新登录；未声称24等级均已可玩或已完整验收。

## 停工与清理

全部必要产物为本次Git文件，没有独有var或运行中进程。有限实现提交后停止写入，等待root核查/集成及本里程碑清理。保留历史证据；不改main或对外推送。
