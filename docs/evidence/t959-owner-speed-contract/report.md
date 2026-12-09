# T959 · 28 速攻术本人分支的有限契约

基线 `b19ba5c3320144fe1df6bf3a73b7d14f85bfd095`；2026-12-09。只读研究，无产品实现、无 SQL、无游戏连接、无浏览器或服务器变更。root 已将最初 23/24 研究改为四项快速筛选，再明确选定 **28 速攻术本人分支**。23/24 普通目标不可用的既有结论直接引用主库 `docs/research/t933-owner-poison-contract.md`，本交付不重复其毒伤研究。

**结论：28 可作为普通单账号下一机制，复用公共 self-effect 的发送、共享锁/CD 和 MP/99/45 三证流程；不能无差别加入原 1/2/3/7 配置族。** 它的 `positiveEffect=2`，效果槽13，并与槽12冰封相互抵消；首批应限定本人、完整效果快照中12与13均为空。三等级原配置均已提取，当前已学历史为28lv3/allocated63，新的施放只能用 fresh 完整唯一已学行、当前 MP 和当前效果前像授权。

## 四项快速筛选

原四表 SHA 与既有 T894/T949 pin 核同，Property 原块完整解码；普通/PK mask 字符按原 GetBattleRelation 索引0..6读取。

|技能|maxLevel|Property offset|普通 / PK mask|effect / positiveEffect|目标判断|
|---|---:|---:|---|---|---|
|26 荆棘术|2|1128|t0000001 / t0001111|11 / 2|普通怪关系6可选；本人0、自宠1..2不可选|
|27 冰封术|3|1172|t0000001 / t0001111|12 / 2|同26；未展开其施放实现|
|28 速攻术|3|1216|t1111110 / t1111110|13 / 2|本人0、自宠1..2可选，普通怪6不可选；本批只取本人|
|29 急行术|2|1260|t1111110 / t1111110|14 / 2|同28；移动相关，未选作本批机制|

四项虽在 skill_allocation_profiles 中，那里仅证明已知分配门槛。当前施放 self family 固定1/2/3/7，monster family 固定4/9/10，均未覆盖这四项。原关系3..5还允许其他角色阵营关系，不在本交付授权范围。选择本人28不依赖第二账号。

## 原配置、已学与精确范围

28 Property 全字段：`skillIndex=28, name=速攻术, targetClass=t1111110, pkTargetClass=t1111110, targetRangeClass=0, positiveEffect=2, effectIndex=13, effectingStat=0, maxLevel=3, upgradeType=3, rquireUpdateType=0, learningGold=10000, learningSP=0`。

|级|Data offset|MP|最大距离 / 范围|累计SP|名义持续 ms|共享CD ms|
|---:|---:|---:|---|---:|---:|---:|
|1|2128|50|8 / 0|18|240000|15000|
|2|2144|60|8 / 0|39|360000|20000|
|3|2160|70|8 / 0|63|480000|25000|

每行16B，独立按 `<6BHII` 解码；不是五级，也不能从最高级推算低级。requireSP 是累计分配门槛，不是施放消耗；已学最高级无需再次学习/分配。目标本人距离为0；仍保留正常已鉴权、角色存活、动作允许、完整4A/66/资产屏障、共同 pending/写锁/冷却。

`T928 actual02 steps[11].state.world.skills` 在 epoch539 的完整历史列表中恰一行 `{skill:28,level:3,allocated_sp:63}`。这不是当前连接许可。本任务无 fresh 连接；root 新流程应核当前完整唯一28行仍为lv3/63，配置已核且 MP≥70、槽12和13均空才启用。若 fresh 等级改变，只能使用对应已核级，不强制历史等级或私自升级。

客户端原 skillinfo.sct 同时确认名称与描述“使对方在一定时间内的攻击速度提高”，三等级表现脚本290/291/292。本任务不提取这些资源、不借用1/7/9/10表现，原音画与Windows动画节奏仍未验证。

## 请求、结果与三条独立证据

本人请求严格11B：`98 03 1c 03 <ownEntity:u16LE> <ownUID:u32LE> <ownCharacterSlot:u8>`。没有level、duration、effect、坐标字段。`1c` 是28。目标ID首批限制0..1023，因为99只含10位目标ID。尾5B来自同一已鉴权 GameClient 的当前选角私有身份、与其当前 zone 绑定；不是怪物零尾，不接受 HTTP 指定 UID、slot、raw 或任意目标。不记录该真实请求的私有尾。

本人可以直接沿现 `/api/skill/self-effect` 的精确形状：`{epoch,request_id,expected:{skill:28,level:3,mp:<fresh>}}`。固定本人；UI/F1只进入预览，取消零98，唯一确认才送一次。协议发送仍由共享 guard 在真正写入前再次核前像。允许字段不得自动扩大至任意skill或target。

|证据|确认什么|不能确认什么|
|---|---|---|
|相邻本人 BD/BC stat11 下降当前级成本（lv3为70）|扣MP已观察；自然回复先更新基准，不能用净差凑成本|不能单独证明28成功或效果生效|
|匹配99：caster3、target3/本entity、skill28、result1|该次技能处理成功|无level/request_id；不能证明效果已覆盖、剩余时长、攻击间隔或伤害|
|同代本人45 action0，最终槽13行是28|目标效果槽开始/替换已观察|无caster/level/duration；必须结合当前唯一意图，不能由历史snapshot补证|
|同代本人45 action1 槽13|服务器结束已观察（正常对28/13）|不撤销施放收据，不退款，不要求等满8分钟才把收据完成|
|新66完整效果尾含28/13或不含|新连接当前效果状态|不是旧pending的99/MP/开始45，不补确认、不重发|
|9A广播|远端收到施法事件；level有字段|不是本人pending的ACK；自身被广播排除时不应等待它|

推荐收据继续现 `kind=self_effect,skill=28,target=self` 与三布尔 `mp_observed/success_observed/effect_observed`；**三者齐全才 confirmed**。MP+99可分别显示“扣费/处理已观察”，不能把缺开始45的动作显示成“速攻已生效”。状态显示独立取 SelfSkillEffects；结束先到、迟到MP后才齐三证，只完成历史收据，不重开状态。

99严格8B：`99 packed:u16 result:u8 skill:u16 opaque:u16`；9A严格11B。其尾不得当伤害、剩余冷却或速度值；28无即时damage/positive函数覆盖，默认负值被共同公式归零。不给角色或目标本地加减HP。结果0可能已写共享CD，14可能扣MP而无效果；非1沿现self family的保守 unconfirmed/conflict 和恢复策略，不推定退款、不自动重试。基础成功函数100不等于屏蔽公共随机/目标修正的必成承诺。

## 真正效果：攻击间隔，与移动分开

有限窗口闭合：28 success dispatch `0804d488` → `0804dfd0`；effect dispatch `0804d73a` → `GetEffectValueByBooster@0804e320`。常量 `08127bbc` 精确float32为 `0.10000000149011612`，公式是该常量×(level+1)，存储float后 lv1/2/3约0.2/0.3/0.4。

`XHERO::Refresh@080b279d–080b27e1 / 080b2b94–080b2c19` 在本人 effect13 活跃时，把基础间隔经 CallPESkill 的乘法截断，再交 `AttackSpeedAddValue@080798f0`，结果写到本人 `+0x1d798`。后续 `ComAttack@080aef48–080aefc2` 取该间隔，再应用effect7（束缚），与服务器当前tick−上次攻击tick比较。它调整**服务器普通攻击等待间隔**，不是技能共享CD或移动插值时钟。

只作解释的局部精确关系：令B为该段读入的基础间隔、C为装备修正后的当前间隔、V为 `trunc(B×存储ratio)`，函数使用整数除法得到 `floor(100B / (100 + trunc(100(B-C)/C) + trunc(100V/B)))`（本段有效正值域）。没有其它修正时约 B/(1+ratio)，lv3约 B/1.4；不能说“间隔减少40%”，也不能向网页写预测攻击速度或承诺实际提升百分比。此局部公式不构成全战斗公式复现。

移动的独立证据：Refresh `080b27e1–080b2870` 从独立字段生成 `+0x1aed9`；effect14在 `080b2abf–080b2b29` 更新这个移动字段；Move `080a2091` 使用它，BC完整属性尾也发送此移动字段。28 effect13分支只写 `+0x1d798`，没有改移动字段。本限定原路径支持“不因28修改移动速度”；原攻击动画的帧频/表现仍应沿真实攻击包和原资源，不把网络攻击频率等同动画播放速率。

## 必须区别于旧self family的12/13互斥

`ApplySkillEffectiveTime@0807adc0` 对本人effect13跳 `0807aee2`。若本人效果12 active，它把12和13的expiry设为当前服务器tick并返回false，不把28刷新成8分钟；反向effect12在 `0807af1f` 对13做同类处理。清active和结束45由后续服务器到期处理完成，不由客户端立即假造。这里的对象地址相差 `XHERO` 子对象+0x6c：wrapper绝对12/13 active为+0x18a88/+0x18a98，对应XHERO内+0x18a1c/+0x18a2c，不能误认成别的槽。

普通同槽覆盖还有共同规则：原expiry晚于候选expiry则返回false，可能有99成功却不发开始45。**首批双槽门禁：fresh complete66/同代45更新后的当前效果状态中，任何skill占槽12或13都拒绝本地发送；不能只排“skill27”或只排13。** 这属于首批不覆盖/不抵消的保守范围，不声称原服务器禁止全部覆盖或解冰封玩法。该范围以外的抵消/刷新单独保留，不在这批偷偷开放。

`positiveEffect=2` 必须在原配置核验中按数值2检查，不能让现 `SelfTimedEffectProfile.configuration()` 的硬编码1把它冒充旧族。当前 verified provider `self_effect_profiles.profile()` 会返回其 original_profile 能识别的所有候选；**只扩 original_profile 会意外把未核28标为已核**，必须增加独立28可信provider并在当前配置未核时返回None。

## 共享接线的最小变更清单（本任务未实现）

1. 独立 `owner_speed_profiles` 候选：明确28三级、positive2/effect13、blocked_effect_slots=(12,13)、本人；当前配置核同后才新增独立 verified provider。旧1/2/3/7参数、positive1及其已核pin保持各自来源。
2. 公共自用族使用显式固定1/2/3/7/28的候选选择器，允许共享self_effect收据；每族配置校验与禁占槽分派必须精确。`SelfEffect` 当前构造门禁依赖旧 original_profile；`SelfEvasionSession._self_effect_verified_profile`、cap枚举、selection/写guard、effect_slot_available、standalone provider需要同时接新候选。不要复制一整套 session，不改 monster_stun_session/MonsterSkillObservations 去容纳本人。
3. `skill_cast.self_effect_request` 的发送白名单明确增加28；`GameClient.send_self_effect_guarded` 及 `_send_self_skill_guarded` 私有本人身份/zone guard可复用。HTTP目标仍不可指定，未知ID拒绝。
4. shared `SkillEffectSession` / `SelfSkillEffects` 已按raw skill/effect解45和66，28/13不需要新包格式；继续当前epoch/client/world/zone、entry_generation、角色身份与写后RX屏障。旧连接、换角、换图/重入、同entity ID复用必须先关闭旧pending。不得把旧包标成新代来补证；重复路由只消费一次，终态锁存。
5. `web/self-evasion-ui.js` 的固定family/max/effect、cap最大24→27、收据白名单、双槽门禁需新增28；继续正常I/F1、同一个 `/api/skill/self-effect`、busy共享与本地预览取消。正常文案列MP70/共享CD25秒/名义8分钟，当前active/结束只来自服务器；不显示自推剩余时间。其余快捷栏可用性白名单由root按现路由显式接28。
6. 28专项离线验证至少覆盖：三级配置/positive2/未核禁用、本人身份不接受HTTP注入、槽12或13被任何skill占用拒绝、相邻MP自然回复及三证各顺序、缺45不能confirmed、错误skill/effect/entity/旧epoch不配证、先结束后迟MP不重开、66恢复只改状态不补旧ACK、共享pending/CD与1/7/9/10互斥、取消零98/未知结果不重发。无需为有限扩展另造whole驱动。

## 当前配置只读查询与有限验收顺序

`source.json.deployment_query` 已给可直接审阅的完整固定 SELECT，**未执行**。它只连接 `S_Data.s_SkillData` 的skill28全部等级与唯一 `s_SkillProperty`，返回25整数列；两mask按长度8及BINARY相等检查，NULL变−1，每级唯一COUNT1、Property COUNT1、Data总COUNT3；ORDER BY level、LIMIT4保留溢出哨兵。必须正好三行且全部精确等于其中expected，不能用LIMIT3掩盖额外等级。没有账号/凭据/存档写入查询。原学习价格字段随Property一起核，当前已学不触发学习付款。配置SELECT不证明进程已加载、fresh已学或实服。

root之后的最短正常流程：独占账号fresh完整已学/66效果/HPMP/受保护资产→本人28lv3预览并取消→再次预览唯一98→核MP70+99(1)+45(28,13)开始→同连接界面硬刷新，零重发，状态与三证历史保持→可做独立新连接恢复，仅核新66当时的效果槽和受保护资产，旧收据不补证。

8分钟仅是名义持续，不要求主线阻塞等待完整时长；三证完成就释放业务pending，效果状态可留给随后同代自然到期45观察。若退出/换图先发生，记录新66实际存在/缺失即可，不能称已观察自然结束或已证明跨退出持久化。真实45结束、长时表现、退出存储/恢复、0/14/抵消/覆盖、攻击节奏实测分别留欠项；首次验收不额外攻击或再施放来凑样本。

## 可复现证据与交付状态

四个交付文件均位于 `/tmp/t959-owner-speed-contract/`：report.md、source.json、probe.py、manifest.json。source含四项Property原块、28三个Data原块、31个限定PE/ELF窗口、原脚本28单行、历史28单行、引用SHA与未执行查询；不含真实98、账号私有身份或凭据。probe只读取原固定PE/ELF/已有反汇编、原只读镜像中的四个技能表，不重新生成全库反汇编。

原客户端PE SHA：`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。
原服务ELF SHA：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。
原客户端asm SHA：`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。
原服务asm SHA：`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

运行 `python3 -B /tmp/t959-owner-speed-contract/probe.py` 验证归档；`--sources`重建原源JSON，需与source.json逐字相等。默认probe也用既有codec验证256个合成99结果、28/13开始/结束与66恢复，均标合成，不冒充28模型或实服通过。manifest记录最终核验与各交付SHA；到此研究收束，不扩其它技能。
