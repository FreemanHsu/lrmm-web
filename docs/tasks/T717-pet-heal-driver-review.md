# T717 · 满HP自有宠治疗 driver 有限离线审查

2026-12-08；root委派一次有限审查。基线主库 HEAD `cf75321`；审查时 `tests/browser/test_pet_heal_live.py` SHA256 `531b3de88edfa05684f47e76cb08bb9832a80576d735bcec08603334c634b159`，下列行号对应该版本。只读 CURRENT、CONTRACTS 的 T709–T714、T712任务、共享OwnedSession、driver及相关session/纯解码器；没有重新调查原协议。

结论：一次发送和正常退出守卫未发现越权或自动重放阻断；但当前driver尚不能凭 `protected_assets_verified/recovery_verified` 宣称完整资产核对，执行前应关闭下列验收缺口。第二项是错误测试假设，可能把合法实际成功判为失败，不是生产协议缺陷。

## 1. 完整资产/恢复核对漏掉44，并完全排除主人MP

- `tests/browser/test_pet_heal_live.py:62,69,80,90,93` 将全部前后/恢复核对交给 `stable_assets`，随后标记资产及恢复通过。
- `tests/browser/live_owned_session.py:35–44` 未收录 `synthesis_techniques` / `synthesis_techniques_complete`；第38行明确排除主人 `stats[11]`。该helper说明需要另核HP/MP，但本driver仅核一次消费时的原BD，未另核恢复MP合法性及权威恢复值。因此完整44缺失/变化或恢复MP异常不影响pass。
- 最小纯函数复现：保持其它字段不变，将主人MP从0改65535，44第二项从0改9999且complete改false，`stable_assets(before)==stable_assets(after)` 仍为true。
- 建议只在本driver增加完整44屏障与前后/恢复完整值核对（已有 `test_learning_playable_live.py:53–56` 可复用），以及主人MP的独立有效范围、实际扣费证据和恢复权威值记录/核对。消费后可能自然恢复，不应错误要求整个恢复期间恒等 `before_mp-70`；允许的变化必须有实际权威证据，不能把未核的MP隐含列为资产通过。无需扩大为新SQL保存验收。

## 2. 原包验收只接受BD03，误拒合法BC03

- `tests/browser/test_pet_heal_live.py:45–47` 只查精确 `BD 03 0B <beforeMP-70>`；而 `gateway/pet_heal_session.py:303–326` 和 `gateway/pet_heal_intent.py:112–122` 接受已经验证的主人BC03或BD03 index11。
- 最小纯函数复现使用相同合法宠物BD HP、匹配成功99，主人MP以BC03完整14属性给出时 `actual_proofs` 抛缺证；改成BD03即通过。没有发送任何包。
- 建议使用现有主人属性解码路径，在当前epoch/本次offset范围接受严格BC03或BD03的index11精确扣70证据，保持宠物HP和匹配99独立核对；不得让宠物BD或错误actor提供主人MP。

## 已核通过的有限保障

- fresh离线网关→实际roster slot0/name/type→新入图技能6lv5/MP≥70→当前存活满HP出战宠/同generation运动对象/静止/距离≤8，无召唤或移动补前件；不足即停止。
- OwnedSession限定同origin、精确一次armed POST、fresh canonical request_id、发送前源码哈希；取消零业务写；一次98预算，失败不重发。生产session另外核精确可信profile、完整资产与位置/代际、socket写前guard及三证。
- HTTP200不代替确认；driver核confirmed目标及三布尔、当前epoch并独立读取本次追加原包。建议同时比较收据request_id与实际请求request_id/expected作为廉价归属补强，但未找到当前独占单请求下可触发的旧收据误用路径。
- 已确认后resync，恢复只允许64/69两项业务发送，检查浏览器无操作重放；`OwnedSession.close():215–224` 正常logout、offline、transport complete及零zone连接；finally再次清理为幂等owned判定，首次正常关闭未完成不能被标passed。

## 限制和停止状态

本次仅执行import与纯函数合成检查（`PYTHONDONTWRITEBYTECODE=1`），未运行全套回归、`--execute`、浏览器、游戏/API/SQL、进程/配置/缓存操作。未观察当前真实角色资产，历史arlen1707信息不能替代fresh前件。

满HP治愈不证明受伤治疗量、拒绝、随机/中断、SQL保存或Windows视觉；维持driver原限制。共享helper还严格比较全部宠物stats，若fresh宠MP未满而发生自然恢复，可能保守失败；这是前件/观察适配事项，不应重试业务或放宽服务器权威。网关PID参数只记录外部root attestation，不自行核PID；root按既有启动/端口/源码流程负责。

报告独占交付；无提交、无其它文件修改、无独有var产物。交付后停止，root决定有限修补和真实执行。

## root修补后的最终复核

root在真实登录前修补driver，复核SHA256 `1f1dc8fe429d3b88611a915079cf1954f66e301b67163807a6861cf79d2e79c9`。上文两项为初审发现，当前已处理：

- `extra_state():22–30` 增加完整44/技巧值与完整标记检查，以及主人MP严格整数、扣费后下界至max的合法范围；fresh与cast/recovery分别在73、91、102行调用。103行另记实际扣费证据对应值和恢复MP，明确允许自然回复。
- `actual_proofs():56` 接受精确5B BD03或31B BC03，BC的index11读取24:26正确；仍须同epoch、主人actor3、精确beforeMP−70，加独立目标HP/99。
- 已阅读root新增 `tests/unit/test_pet_heal_live_driver.py` 三个测试：实际代际/静止/距离/满HP、两种MP布局及错误epoch/目标/数值、44与MP边界。root报告3项通过；本审查未重复运行已通过测试。

最终结论：本次满HP自有active宠单次施放的有限driver无剩余阻断。MP范围加真实恢复快照只证明合法权威恢复状态，不证明精确MP保存、无回滚或每个自然回复增量的逐包归因；这些不能由当前范围检查推出，保持欠项。完整44覆盖已补，未扩大到SQL或受伤治疗/拒绝/未决切断验收。未要求重复研究原协议或已通过回归。最终交付停止。

最终追加核查：root已将收据request_id绑定唯一实际POST，同时精确核epoch与expected={mp,hp,max_hp,cost:70}；已直接阅读确认，最终driver SHA256 `9622a98ffea954a223a1703edab59a385b098c665b48bc734f9652aaffd8ac8d`。root报告修补后3专项通过；本审查不重复运行，无剩余阻断，停止。
