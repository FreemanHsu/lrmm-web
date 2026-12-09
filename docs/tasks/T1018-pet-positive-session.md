# T1018 · 固定宠18本人 session

基线 `a19f02cc8ca1a145d7e8a224cd7dd5a1c7646641`，独占分支 `codex/t1018-pet-positive-session`。仅新增 `gateway/pet_positive_session.py`、对应窄unit、本任务及 `var/t1018/` 证据。没有公共 sender/client/standalone、HTTP/UI、生产配置或其它文件修改；没有实服、账号、SQL、网络、进程、缓存操作。

## 接口与当前许可

`PetPositiveSession` 依赖 host 已有 `PetTargetSession`、`OwnerPetSession`、`SkillEffectSession` 及共享 idle hooks。初始化顺序：`init_pet_target()`、`init_owner_pet_session()`、`init_skill_effects()` 完成后 `init_pet_positive()`；各方法都只调用一次。

`_pet_positive_profile(caster)` 默认 **None**。host 只有在独立当前配置许可成立时才能覆盖返回精确 `pet_positive_skill.profile(caster)`；session 用 strict_equal 与固定原 profile 核对，不能只因资源278出现而开放。该模式沿 standalone 现有 `_..._profile` provider；此基线 pet_target 自身仍使用静态负向 profile，不把它扩为任意技能 provider。当前数据库核对由root T1015持有，此提交不重新读取配置。

公开接口：

- `pet_positive_capability_view()` 返回 `{casters:[{caster,profile,cooldown_until}]}`。候选依已接受宠生命周期、当前完整快照、正向许可及当前owner完整效果。候选不是一次施放的就绪承诺：MP、目标本人、空槽、距离、静止、共享锁、CD均在提交及实际写前重核。
- `pet_positive_operation_view()` 返回纯 `PetPositiveCast.public()` 全部字段，增加 `epoch,started_ms,write_started_ms,cooldown_until`，旧上下文加 `prior_session:true`；没有其它字段。当前角色名不符时返回None。`target.entry_generation` 严格来自host `self.entry_generation`；root新增顶层snapshot `entry_generation`给UI，不能取宠generation。
- `check_pet_positive_idle()`、`async cast_pet_positive(obj)`；HTTP精确body沿T1015，无identity/包/任意kind/skill参数。
- 事件 `pet_positive_operation{operation}` 与 `pet_positive_state{capabilities,operation}`，只在公开内容变化时发布独立副本。

`started_ms` 是固定预约时间；预约时 `write_started_ms=None,cooldown_until=0`。sender最终同步回调才采实际 `write_started_ms`，重建实际MP前像及统一RX屏障，并向共享 `_pet_target_cooldowns` 写入实际时间+5000。排队自然MP恢复允许更新 `expected.mp`；预约时间不改，写后前像不改。`guard`本身不登记CD、不更新意图，可重复调用。

窄发送接口为 `await client.send_pet_positive(owner_entity,caster_slot,guard=callable,on_write_started=callable)`。最终连接锁内完成当前私有identity绑定校验及guard后，必须同步调用 `on_write_started()`，之后无await间隙进入writer.write。成功回调返回None；失效抛ProtocolError且不得write。回调自己再核guard。sender异常脱敏由root实现，session从不接触身份/编码包。root后续sender提交 `e3369bc7` 未并入本独占树，离线harness通过现有真实 `_send_self_skill_guarded`/`Connection` 最终guard组合验证同一回调契约。

## host精确接线顺序

1. 非online phase切换：调用 `pet_positive_phase(phase)`，随后沿既有host撤销ready、owner/effect context及更新entry generation。未完成意图封为unconfirmed、历史加prior；已完成事实不翻写。
2. 实际66创建新world/player/latest及generation后，先 `reset_owner_pet_entry()` 与 `reset_skill_effect_entry()`，再现有 `pet_target_entry()`（唯一负责清共享CD/attack_history），最后 `pet_positive_entry()`。新66只恢复当前状态，不能补旧三证。
3. 每个接收包先沿host递增统一 `skill_rx_seq`。BC/BD先保留before lifecycle、运行既有owner权威归约，确认 `after.last_sequence==skill_rx_seq` 已被接受后调用 `observe_pet_positive_owner(body,before,after)`；可紧随原 `observe_pet_target_owner`。session重放copy(before)核对after和当前owner_pets，未接受/伪造的属性不能补MP。
4. 45先运行 `observe_skill_effect_state(body)`，再 `observe_pet_positive_effect(body)`，然后其它普通continuity。observer用前次已观察effect state纯归约该45，对比当前权威state；本类不修改effects。既有怪15观察可保留其原位置，它不提供18证据。
5. 99解包分派时调用 `observe_pet_positive_alarm(body)`。不从9A、主人MP或99尾补证；foreign/stale通道不补证，重复/旧host回调在归约真实性校验之前忽略，纯模型仍自有严格统一水位。
6. 严格7B/7C解析成功、普通战斗归约之前，调用现有 `pet_target_combat(source)` 和 `pet_positive_combat(source)`；前者维护共享宠普通攻击历史，后者封存pending归属。成功发出自己宠普通攻击时仍调用 `pet_target_attack(slot)`，随后 `check_pet_positive_continuity()`；不能省略这次检查。已confirmed receipt不受后续战斗翻写。
7. 每包权威归约与上述observer之后调用 `check_pet_positive_continuity()`。完整68及其余ready门建立后，在现有 `pet_target_ready()` 后调用 `pet_positive_ready()`，用于解除旧会话uncertain锁及发布候选。
8. root将 `check_pet_positive_idle()` 加入所有现有共享技能/资产/移动/战斗门（尤其 `check_skill_idle`、`check_shop_idle` 及旧单独pet_target gate）。本类调用 `_pet_target_other_idle()`，其内部check_skill/check_shop由本操作guard owner仅跳过自己的锁，旧pending仍阻塞。
9. 本入口拒绝 `_pet_target_requests` 或 `skill_requests` 中已有ID。root在旧pet_target及其它技能提交入口对 `_pet_positive_requests` 做反向ID排他；仅接idle门不能阻止已终态后跨家族重用编号。请求体同语义/同上下文重投只返回同一收据，旧会话或改语义ID拒绝。

## 资格与证据边界

复用 `_pet_target_context/current/complete/cd_key` 与共享 `_pet_target_cooldowns/_pet_target_attack_history`；不调用其硬编码负向 `_pet_target_pet`，只在新模块窄核固定278/35/variant0。需要online/ready/loaded/68、完整pets/skills、当前accepted PetLifecycle及一致公开投影、14项严格u16 stats/current、宠HP>0、owner完整stats存活、owner id0..1023、双方权威静止格与距离≤8；写前MP≥16、effect5完整且空、当前profile及所有业务锁。宠代际/原身份/owner context/角色/坐标/技能/配置/最大MP冻结并连续重核。

写后**不要求effect5空**，允许本次18仍占槽或已结束；其它skill占5失去pending归属。三证与结果完全交给既有 `PetPositiveCast`，session不重复推导。owner45结束沿既有effect slot删除，即便携带skill7也删5；开始→99(1)→结束→迟MP可confirmed历史receipt，但当前效果维持空，不按6000ms预测或恢复。所有HP/MP/effects写入只来自host既有reducer。

超时、来源污染、换代或上下文变动封存unconfirmed；同上下文最多一次触发既有断线恢复流程。新entry/ready可以解除操作锁，旧receipt保持prior、旧ID不得重发。写前失效无CD/无write；写已开始而transport失败保留实写CD和未决，不退款、不重试。

## 离线验证

- `python3 -B tests/unit/test_pet_positive_session.py -v`：最终19项通过。包含三槽×三证六排列、严格请求/provider默认拒绝、foreign/stale/矛盾/未知结果、初始空槽、29类queued invalidation、写guard多次调用零CD、预约与实写时间不同、自然MP恢复、共享CD及攻击历史、生成更换、伪造BC/45归约拒绝、owner slot结束/lateMP、发送取消/超时/缺callback、回复超时/换角色恢复不重发、公开副本及无私有字段。
- 首轮17项中1项测试断言误审harness全部历史事件，把已有owner_pets的合成record_hex误算入新正向public；实现未泄漏。修正为只审pet_positive事件后通过，原失败完整保留 `var/t1018/session-initial.log`。之后增加旧host回调门与两项边界检查，最终结果见 `session-final.log`。
- 原 `test_pet_target_session.py` 20项、`test_skill_effect_session.py` 5项、`test_pet_positive_skill.py` 24项通过。各日志保存于 `var/t1018/related-*.log`。未跑默认全套或浏览器/生产测试。
- `git diff --cached --check`；源文件及引用依赖SHA、命令/退出码见 `var/t1018/checks.json`。

本提交仅离线session。root继续实际公共sender/standalone/HTTP/UI与双向锁/ID接线并验证；当前配置许可、真实slot2成长/复活/召唤、一次18施放及恢复验收属于root。自宠/另一宠目标、覆盖/抵消、收益/持续时长/原视听/Windows仍欠。有限提交交付后停止，无任何实服授权。
