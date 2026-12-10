# T1467 主人强击术 2 → 当前自有活动宠：有限接口复用审查

结论：新增固定 2/lv7 的独立主人→宠意图、会话和 I 面板选择块，沿现 `PetHealSession` 的主人业务锁、生命周期与发送结构。不要扩原 `SelfEffect` 的 self 语义，也不要改 `PetPositiveSession` 的宠物 caster/MP/CD。现有 543 仅为 root 下一次 fresh 样本候选，本审查未读取当前账号、未召唤、未施放。

只写 var/t1467；全部源码只读，未导入会话、执行根外壳或连接任何服务。来源 SHA 与定义行号分别在 source-sha256.json / source-lines.json。T1466 原包/效果结论来自该 agent 和 root 的本轮协调消息，现已读取 var/t1466/REVIEW.md、source-evidence.json 与 source-pins.json，指纹附录绑定本次读到版本；本文不替代原程序审查或新功能合同。

## 已证复用和必须分开的语义

- `self_effect_profiles.py:6` 引 T697 当前配置，`skill_family_profiles.py:14–28,46–65` 的 2/lv7 是 MP60、距离8、持续4500ms、CD4500ms、effect2、双方 t1110000 mask。现 provider/session_parameters 的 target 明确 self；不能改 target 字符串后直接当作新能力。新固定 provider 需显式绑定 T1466 关系2/请求原证和现已核配置来源，由 root 决定当前证据足够性。
- T1466 已核 `98 03 02 targetSlot ownerEntityLE private5`；99 caster3/target0..2/owner 10bit/skill2，尾值不读。当前 `skill_cast.py:99` 已按 packed caster3/target3/id10 解 99，不能因其他主人身份模型有13bit就扩大本请求可相关域。
- T1466 已核 start45 只 target-kind3；宠 ApplySkillEffectiveTime 更新内存槽/旧 expiry 比较，没有 SetAsyncSTS/立即 BC 发送。故成功只可名为 `result_observed`：写后主人相邻 MP 扣60 + 同操作匹配99(1)，`effect_observed=false`。不等待宠45、宠BC或宠MP，不建持续效果表、不播倒计时，不以恢复67补旧ACK。
- `self_evasion_intent.py:14,76,108,132` 的 SelfEffect 强制 MP/99/45 三证和 target=self，不可继承后只改 target。它的相邻 MP 更新、最大MP恒定、自然上升不当消费、第二次下降冲突，可在独立模型复用原则。
- `pet_positive_skill.py:263–305` 的 self/other 是宠 MP+99→result_observed，可借终态命名，但 caster 固定18/3、MP16；`pet_positive_session.py:55,145,450` 使用宠资源278/lv35和 per-pet cooldown。不能作为主人2发送入口。
- 最近结构是 `pet_heal_session.py:24,93,110,135,204,348`：当前主人 + 自有活动宠，真实 owner_pets 前后像，主人共享 skill_intent/requests/CD。治愈的 HP 必须增加/仅HPMP变化等证据规则不照搬到强击。

## 建议冻结接口（名称为建议，不是已实现）

新增 `gateway/owner_pet_positive_intent.py`：`OwnerPetPositive`，固定 skill2/level7；`public()` 保持独立 kind=`owner_pet_positive`，明确 target、expected MP/cost、mp_observed、result_observed、effect_observed=false、原 raw_result 和 status。只有双证到齐为 result_observed；未知、部分、冲突不重发。按 root 本批边界，非1统一保守 unconfirmed 或 conflict（取决于成功/消费前缀或矛盾），不新增 clean rejected/failed/resisted 分类，不能借宠18旧枚举。公共日期/序号/归属字段由 session 补，必要证据序号明确是实际 RX 不是 raw 行序。

新增 `gateway/owner_pet_positive_session.py`：`OwnerPetPositiveSession(PetHealSession)`，供 root 将目前 `FireballSession(PetHealSession)` 的基类/导入接到新层（`fireball_session.py:12,21`）。不改旧 SelfEffect/PetHeal 原 contract。建议方法 `cast_owner_pet_positive`、`owner_pet_positive_capability_view`、`observe_owner_pet_positive_owner`、`check_owner_pet_positive_continuity`；覆盖 init/reset/finish_skill/check_skill_idle/observe_skill_stats/observe_skill_alarm 时仅处理自身 active operation，否则逐层 super。

API 建议 `/api/skill/owner-pet-positive`，严格四键：

```
{epoch, request_id,
 expected: {skill: 2, level: 7, mp: <当前主人MP>},
 target: {kind: <活动槽0..2>, id: <当前主人entity>, entry_generation,
          generation: <此槽当前PetLifecycle代次>, resource, level}}
```

六字段目标形状直接借 `pet_positive_session.py:110` / other UI；不接收私有uid、caster实体、MP成本或任意技能。完整当前投影、原 source/origin 与 owner_context 内部保留；不要将 origin pocket地址伪装成 current active67。resource/level/generation 从当前 record 和 world 两边核同；543 不硬编码成 wire ID。目标资源禁止位0x80的字段映射仍未闭合，不能声称所有资源可用；服务端保留目标/射线拒绝权，首个真实543仍需 fresh 存活/current完整/静止前像。

`gateway/owner_pet_positive_codec.py` 可仅一个固定 request encoder；`GameClient.send_owner_pet_positive_guarded(entity_id, target_slot, *, guard, on_write_started)` 借 `client.py:480` 的 `_send_self_skill_guarded`，固定 skill2/caster3，不允许外部任意target身份。owner entity按99可相关10bit门；私有5字节从同 zone 私有identity取得，不进HTTP或报告。

## 预约、实际写锁与回包的最小要求

1. `async with request_lock` 内先验证全请求、同ID严格缓存/历史规则、256请求上限及 shared idle，再保存完整 frozen。使用现 `skill_requests`，新入口同锁内拒宠 target/positive ID；旧技能复用新ID也须在各实际锁内缓存类型检查，不能只靠 `Standalone.api_post:1401` 在 await 前做一次跨缓存检查。新层覆盖旧 self-heal 返回类型/旧 self-effect缓存类型语义应保留。
2. 完整前像借 `_skill_allocation_ready:140` + `_evasion_snapshot:119` 的角色/库存/GP/SP/skills/pets/owner effects屏障；不要调用 `_pet_heal_snapshot` 而引入 skill6/lv5、70MP或目标HP需治疗门。保持自用effect状态一致，但不能要求目标宠 effect2 已知为空——目前并无这种可信投影。
3. 两处同等 selection：预约时、`Connection` 实际写锁 guard 内。核 epoch/client/world/zone对象、entry_generation、owner_pet_context、角色slot/name/type/entity、唯一2lv7、主人 expected MP、可信profile、目标六字段/完整current stats/存活、owner&pet权威cell==target、generation、position_valid、非requires_resync、motion_proof/无攻击污染、8格、shared CD、业务锁。目标撤回/换代/死亡、主人MP或任一前像变化时零写；不做自动接近。
4. 复用 `client.py:480–495` 的私有identity与socket双捕获，在无await实际write callback重新核完整guard并建立 RX floor/真实started_ms。queued reservation不是消费或CD。CD使用主人 `skill_cooldown_until`，不写 `_pet_target_cooldowns`。建议真正write_started即保守占4500ms；失败不推断退款/安全重发。CD何时原结果分类确认按新合同定，但必须实际写时基而非预览时间。
5. 新 pending 使用同一 `skill_intent`，可借现 `check_skill_idle` 与 `check_shop_idle`双向门（standalone.py:154–159）。写前检查不得递归拒绝自身预约：selection业务门只排其它操作，不能再次无区别 check_skill_idle；若用guard_owner例外，应 try/finally恢复且只允许自身 operation。
6. 主人 stats由 standalone.py:838/871 正常投影后进 observe_skill_stats；99经:816–819到 observe_skill_alarm；owner宠前后像用:323–334现成功reducer钩子；每包末尾:905–906连续性。两证仅接受 write_started 且 RX>floor、当前context，按相邻MP而非净额60；另一宠/宠MP/owner45不能补证。宠BC/BD须真实 reducer replay与full before/after一致；不将任意全stats变化称强击效果。67/68/6E/撤回/换代与不明变化按既有生命周期终结，不能继续关联旧target。
7. 正常自然回复与目标变化必须分开：允许已证自然HP/MP原包更新连续前像，但不能消耗目标MP；owner maxMP和其它受保护字段不随意归一。终态 result_observed 不是持续状态；之后正常投影不应被已结束intent冻结。timeout/断线/partial/conflict封存历史，保持未决门并只对自身旧zone启动自动恢复；新entry不能把旧操作升级，也不能被旧timer/回调中断。新角色不投影旧历史。

## 正常 I 界面和公共接线归属

建议独立 `web/owner-pet-positive-ui.js`，I面板内固定“强击术→自有出战宠”选择/预览/确认/取消。以 PetHealUI 的当前目标列表/position/MP预览为骨架（pet-heal-ui.js:39–74），以 PetPositiveOther 的六字段/entry隔离/late receipt规则补足（pet-positive-ui.js:91–177）。preview不POST；确认重新gate+previewValid后唯一UUID/唯一POST；不预扣MP、不更新宠stats、不造effect45；result_observed文字明确“主人MP与施放回复已观察；宠持续效果未由协议确认”。终态HTTP/SSE不能倒退，旧generation/epoch/slot replacement不能挂成功，取消不撤已发送。

root拥有共享 `client.py` sender、`fireball_session.py` MRO、`standalone.py` provider/capability/API/钩子/连续性、`web/index.html`正常面板、`world-player.js` init/hydrate/event/clear/busy gate/actionUIs与 source/cache。沿 `world.skill_operation` + 现 `skill_operation` SSE即可，`live-connection.js:179,225`已有该事件，不必制造第二套公共事件管线。新 capability用独立字段（建议owner_pet_positive_capability），不得扩大 self_effect_capabilities.target。

尤其共享页面锁要双向：现 world-player.js:824–887许多技能/道具gate显式列busy UI，906后actionUIs也须纳入新UI；新的gate排除自己但覆盖原动作，避免自递归。主人普通移动/技能/I分配/物品/宠召回等均不能绕过待确认/未决门。

快捷栏 `quickbar-integration.js:192–250` 当前 skill2最终进入 SelfEvasionUI→self；本次保留这一旧行为。I新增显式目标入口即足够，不以“当前成员”隐式改2的快捷栏目标。若未来需要快捷入口，只导航新I区块让玩家明确选宠并确认，属于另行冻结范围；本次不造driver栈或第二套快捷栏绑定。

## 最少有意义验证与交付划分

- 纯model/codec：实际owner60相邻下降与匹配99两顺序；自然回复不算扣款、宠MP/错owner/错target/旧RX无证；未知结果/第二次下降/partial不误confirmed；五字节私有identity不接受HTTP。
- session真实Connection：两个同request_lock排队请求ID/容量竞争；实际write排队期间target同slot换代、ownerMP变化、撤回/死亡、位置/CD/profile变化全部零98；共用owner技能与宠技能双向锁；旧timer不能封新entry；恢复不能补旧ACK。
- UI真实public：单I预览取消0POST、一次确认、目标换代与MP变更撤销、晚HTTP不降级、刷新不重发；旧self2快捷栏/自用三证维持。
- 默认无需新正常实服driver；未来root在现OwnedSession/技能面板路径增加一段固定single-action流程，fresh历史543、全资产前后与完整raw单独审计。正常恢复/退出仍由root掌管。此报告没有实服、持续效果、收益或保存结论。

## T1466 对齐附录

T1466 原证档案已核37窗口与T697唯一完整33列，其报告进一步明确：宠效果分支没有即时属性发送；保持非vital/synergy严格一致，真实不明变化停止并保存原包；原67没有宠effect表。T1467按此保留双证result_observed而不新增原效果状态/expiry/攻击强度模型。T1466原档案与检查逐项来源见其source-evidence/source-pins；本审查没有再认证EXE/ELF或执行新的原反汇编。

最终 T1466 REVIEW SHA `fbeeecf1a51cf369975d748e01599eac9f044d693a8aedc3d0d22403644df41e`，source-evidence SHA `9bc16f0297c909ea010f1b5752b82707263cde418ddc0d6ac2ffd5aafcc5c630`。10项静态接口检查通过（checks-01.json），没有运行新功能或实服测试；无原检查失败需要覆盖。代码未实现，剩余由 root 冻结共同合同及实际 fresh 前提。
