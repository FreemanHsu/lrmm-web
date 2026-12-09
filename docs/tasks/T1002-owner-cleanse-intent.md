# T1002 · 主人25独立纯意图状态机

基线 `aa506124`，独占分支 `codex/t1002-cleanse-intent`。本任务只新增 `gateway/owner_cleanse_intent.py`、`tests/unit/test_owner_cleanse_intent.py` 和本文；运行日志仅在 `var/t1002`。适用祖先及本树 gateway/tests/docs 未发现 AGENTS.md。已读 CONTRACTS 当前索引、T999 report/source、T1000 review、OwnerSnatcher/PetHeal 及原45解析/reducer接口。

实现不含发送器、session/HTTP/UI接线、world修改、计时推断、重发或退款。无网络、SQL、Chrome、账号/凭据、实服、配置查询、主库及共享缓存操作；未启动服务或子代理。T1001 `owner_cleanse_profiles.validated_profile` 是显式严格依赖；本树不复制该文件。原profile只验证skill25三级40/50/60MP、8格、duration0、3000/4000/5000ms，不证明部署或fresh已学。

## 固定接口

```python
OwnerCleanse(request_id, target, before_mp, barrier, *, profile,
             expected_effects=(), effects_complete=False)
observe_owner_stats(values, seq)
observe_alarm(parsed99, seq)
observe_effect_end(event, seq, *, target)
finish('unconfirmed' | 'conflict')
public()
```

`target` 精确四键 `{kind,id,generation,resource}`：本人kind3且generation/resource均0；自有宠kind0..2且generation为1..2^53−1、resource为1..65535；id均是主人entity0..1023。调用方必须先核当前owner/epoch/entry、目标存活与同代，生命周期失效后移出观察，不能给旧45或99重新标新代。

`expected_effects` 仅接受list/tuple，元素精确 `{skill,effect}`，skill保留原u8，effect仅8/15且槽唯一，最多两项。它是写前已知毒槽的投影，绝不是完整效果表。`effects_complete` 只接受bool并固定为写前可信表的完整性；本批自宠无已证完整来源，pet + True拒绝。本人True必须由调用方先验证完整当前本人状态，不能借恢复66补旧施放证据。

`observe_effect_end` 接原45精确 `{kind,entity,action,effects}`，effects为最多255个原u8 `{skill,effect}`。传入明确的当前target投影和seq；只有投影完全匹配、wire kind/entity也匹配且action1才记录。其它目标、开始或未知action只推进watermark。root接线须先剥离其它诊断/source字段，不将主人reducer输出或66快照代替原45；自宠45独立绑定，不塞入本人reducer。

## 证据语义

- 施放只需当前主人stat11相邻精确扣费与匹配caster3/skill25/目标kind和id的99(1)，任意先后顺序；自然MP增长推进相邻基线。无毒可确认，不等25:10开始45，不读取HP或99尾。
- `status='confirmed'` 与 `cast_confirmed=True` 仅表示上述施放双证。`ended_effects_observed` 是当次写后同目标45结束对的去重集合（按effect/skill稳定排序），保留所有原对，包括25:10、9及其它自然结束，但不赋予清毒因果。
- `expected_effects_ended_observed` 只取原skill和effect均匹配写前8/15前像的交集；`expected_effects_all_ended_observed` 只有非空前像全部匹配才True。该字段与施放确认独立，既不是整个目标无毒，也不是某次施放导致结束。单独25:10、异skill同槽、9均不能匹配毒前像。
- `effect_end_causality_proven` 固定False；45无原因/request_id，可能是自然到期。`effects_complete` 永不从45提升。无`all_poison_cleared`、HP、damage或refund字段；不改变本人reducer按effect槽删除的权威规则。
- 2..8只有在无MP/成功证据矛盾时rejected，有矛盾则conflict。0、14、9及未知码unconfirmed；14之前已观察的结束和扣费全部保留，绝不推断未修改效果、退款或安全重试。
- 所有有效RX通道共享严格递增watermark，重复/乱序/屏障以前事件不能补证。同一原包只能交一个事件通道，不能以相同seq跨通道重复消费。新鲜无效输入抛ValueError且内部状态和watermark均不变；旧包直接忽略。
- confirmed不重开/降级；其后合法MP/99只推进watermark、冻结施放证据，匹配45仍可追加。rejected/conflict/unconfirmed完全隔离后续输入。session必须保存confirmed对象以观察有限的后续结束，并在原目标/epoch失效时停止归属；`finish` 不负责销毁已确认收据。

## 有限验证

读取并临时依赖并行T1001工作树中的profile，未复制或提交依赖：

```sh
PYTHONPATH=gateway:/Users/jun/.codex/worktrees/t1001/lrmm-web/gateway python3 -B -m unittest discover -s tests/unit -p test_owner_cleanse_intent.py -v
PYTHONPATH=tests/unit:gateway:/Users/jun/.codex/worktrees/t1001/lrmm-web/gateway python3 -B -m unittest test_owner_cleanse_intent test_owner_snatcher_intent test_pet_heal_intent test_skill_effects
```

专项25项通过，包括4目标×3等级×24证据顺序、256结果码×4前置证据、无毒成功、25:10非毒、8/15精确前像、原45去重、自然MP增长/非相邻净差、共享RX屏障/迟包、confirmed后结束、14保留证据、所有失败终态隔离、原子输入验证及深复制隔离。邻接有限回归合计85项通过；日志 `var/t1002/intent-tests.log`、`finite-regression.log`。初次测试文件有括号语法错误，已修复；原失败保留 `intent-tests-first-syntax-error.log`，不冒充初次通过。校验摘要和源SHA另存 `verification.json`。

本任务未验当前部署、session集成、HTTP/UI、任何真实25施放、有毒解除或无毒消费、自宠完整效果恢复、Windows或完整原表现。缺少因果与完整性证据的范围保持缺口，不能据此开放按钮或扩大目标族。有限实现提交后即停，交root独立审查和集成。
