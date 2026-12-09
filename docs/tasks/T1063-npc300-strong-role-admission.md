# T1063 · 强自有角色 NPC300 有限准入审查

2026-12-10；只读基线 `09b33b4691f2ad26cb8418dd5bac8da9e9037a03`。本任务只写此 `/private/tmp` 报告；未实施、未创建工作树、未改源码/缓存/分支/服务，未访问 HTTP/SSH/凭据或任何进程。没有读正在写入的日志，也未读取约 200MB 的 T1060 actual01 报告；死亡事实沿 CURRENT 及 root 已核结论引用。本文不是实服操作授权，也不是路线成功证明。

## 判定

**slot0/arlen1707 可以进入“有限参数适配＋正常召回准备”的审查，但当前 T1060 驱动不能原样换名字后运行。** Lv200 满足已核 NPC283 的 `<201` 条件；NPC300 原 1/2/12/32 链未见额外角色等级、角色种类、宠物数量/出战门槛。六口袋宠、固定 slot2、只发主人移动都是 T1060 本次驱动/根外壳范围，不能升级成原协议规则。

**slot0 历史上携带通行物 940，故不能承诺强角色能得到 12→32 或新领取 165。** T1052 原 fresh 与恢复均为 pocket 槽0/item940×1，属于 T1053 原11项通行物之一。fresh 当前资产必须重新观察，最终仍只由当前 choice2 的真实 A7 分支裁决；若 pass，则正常核相应165/167变化或零变化，并保持22禁用，刷新/恢复/返回按合同独立验收。不得为得到 no_pass 丢弃、转存、消耗通行物、伪造12或直接发送32。

推荐最小范围：先在正常安全起图核定当前 slot0 身份、全部八宠与口袋容量；若仍是三活动五口袋且各源支持普通召回，root 可另立有界三次正常召回准备。准备证据完整、正常结束并经 fresh 新入图核同后，以**八只口袋宠、零活动宠**复用 T1060 正常路线与300服务。不要为此扩展战斗、回血、宠物辅助、116、沃普或全局保存修复。

强角色 HP 更高只支持选角候选，不证明113北上安全。保持发现伤害/死亡/非预期资产变化即停；不能把 slot2 死亡算 NPC 功能通过，也不能以高等级豁免现有保护门。

## T1052 slot0 的实际历史前像

来源：`docs/evidence/t1052-actual01/report.json.gz`、`packets.ndjson.gz` 与独审 `independent-review/review.md`。本次独立读取压缩原件：epoch732 `quick_item_fresh`、epoch733 `root_failed_current` 各八份原67，均为120B，逐条原文与对应快照匹配、SHA与 raw_hash 匹配。它们是历史732/733事实，不代替本次 fresh。

- 主人 slot0/arlen1707/type0/Lv200；map003；HP39543/max39543，MP915/max915；GP4169084835；quests 为 `{'169':1}`，165/167缺失。
- **三只活动宠＝主人外另三成员，总计四个可移动演员**。不能将“三成员历史”误写为主人加两宠：T1052原快照明确有0:0、0:1、0:2三个出战槽。

|历史地址|resource / Lv / variant|HP / maxHP（fresh）|装备|
|---|---|---|---|
|0:0|543 / 200 / 0|13056 / 65535|3槽，3709×3，duration35056×3|
|0:1|2035 / 200 / 0|65535 / 65535|3槽，全部空|
|0:2|2034 / 200 / 0|65535 / 65535|3槽，全部空|
|1:1|543 / 200 / 0|8848 / 65535|3槽，3709×3，duration35823×3|
|1:2|543 / 200 / 0|6208 / 65535|3槽，3709×3，duration35822×3|
|1:3|419 / 106 / 1|5006 / 5006|0开放槽，装备全空|
|1:4|419 / 106 / 1|5382 / 5382|0开放槽，装备全空|
|1:5|1318 / 200 / 0|30813 / 30813|3槽，装备全空|

口袋20物理槽，历史占1..5，共5只、空15槽。假如本次完全同样分布且没有其它管理操作，依次收回 active0/1/2 的服务器首空目的地将是 pocket0/6/7；这是由当时当前容量推导的候选，不是可写入 API 的目标地址，也不能先认定实际收回成功。每次发送前必须重新求首空并冻结全部更早占用与 source generation。

slot2 的六宠原记录、角色资产、无装备/少timer等假设不能迁移到 slot0。角色类型同为0并不使源记录、技能、任务、通行物、GP、装备、HP/MP和宠物原记录相同。

## 真实机制与驱动限制分界

|检查|归属及处理|
|---|---|
|NPC283 choice2：057、当前唯一可见、真实open1/choice2、等级<201→111/layer254|原规则＋现正常菜单守卫。Lv200允许；当前部署/菜单/实际落点仍由 root fresh 核。原源锚见 `docs/research/return-to-ordinary-shop.md:63`；现flow `transfer_283`。|
|NPC300 113、当前唯一kind5/resource300、真实菜单、静止16格、完整任务/资产、共享互斥|现业务授权必需；不可拿配置坐标造实体或用历史菜单放行。|
|NPC300 1→2；无物才12→32，有物22禁用|原链。2可能完成165/167；32可启动/重启165。不是全部只读，也不是永远能新领取。完整任务200容量/已有1/非1边界沿T1053/当前模型。|
|slot2/1707120702、六份67、零活动宠|T1060有限样本假设，见flow `entry_proof`、`transition_proof`、`check`、`initialize`。可经合同修改作严格参数化；不能直接删检查。|
|root 外壳 lease.slot2、select.slot2、身份常量、owner-only actors|本轮所有权/预算门；root必须同时调整，不仅改flow。认证语义不能改。|
|`noactive6pets`|本次检查到的当前源码/指定归档未出现这个字面标记；实际等价限制明确存在上述四处以及 tree资产helper。它不是发现于原服务的能力名或协议字段。|
|普通召回20口袋容量、active槽0..2、服务器首空、完整53→8E→67|已有普通管理协议和现产品守卫，不能参数化成任意地址或直接搬运记录。|
|任意受伤即停止、有限路线预算140段/1800秒、283≤12段、300观察＋靠近≤32段|当前驱动审查范围，不是游戏禁止受伤或最多走这些步；本次最小方案继续保留。|

`PLAN` 使用原flags、当前metadata与 native 路径并不等于无怪伤害路径。它的可走性检查没有构成完整怪物攻击范围/仇恨/未来位置安全证明。actual01可走而遇7C死亡正说明此差异。不能仅将HP阈值放宽为“扛得住一次331”而宣称路线安全。

## 正常召回的最小准备证据

复用 `gateway/pet_recall.py`、`pet_recall_session.py` 与现正常宠物UI，**不新增召回协议**。

输入应为 root 自有当前 page/OwnedSession、fresh完整世界/原67记录、受控原RX文件及本次offset、三源的当前完整 `expected_source`、明示的每槽最多一次预算。每次 API 严格 `{epoch,request_id,active_slot,expected_source}`；不接受目的槽，不携带凭据。

准入：完整角色/宠物/技能入图，主人存活；owner生命周期同context，retired为空；源确实当前active槽、motion generation匹配；variant0/1、equipment_slots0..3受支持；至少一空口袋；无移动/战斗/拾取/物品/技能/NPC未决，共享锁与实际写前source/首空重验。宠物自身variant1或HP不是额外alive门，但这次历史三个源均variant0。

每一笔输出：冻结请求/唯一8C发送计数、53→8E→完整新67及中间实际BC/BD、纯 `PetRecall` reducer逐包重放后的confirmed收据、真实目的generation/120B/hash、前后全部资产差异及非源七宠核对。只有该收据完成后才考虑下一源；缺包/冲突/不明变化/断线不得重发或跨entry补ACK。

不能简单对比召回前后120B全等。原召回明确改变地址与代次，budget包装差异；自身时间92..99另有语义；BC/BD可以在收回时更新14项属性/协同，三件装备duration必须等于实际8E再核新67。现 `_record_matches` 已实现该有限比较，包含成长字段更新后的规则。原T270说明“111B比较”保留为早期研究；当前代码是最终依据。保留完整120B，不把允许不相等的字段丢掉。

既有 `test_pet_target_live.preparation_lifecycle/preparation_frames`、`PetRecall` 的独立回放结构可复用；其中 `preparation_intent/preparation_assets/preparation_once` 等历史业务helper固定旧1318/543、active0、pocket5与单次管理，不可原样调用来收回这三只。最小新准备组件只做有限槽序列/输入输出适配，调用既有pure/reducer，不复制认证、导航或宠管理状态机。

**准备与路线的fresh边界必须明定。** T1060 initialize要求本entry仅100/105，entry_proof要求唯一初始67集合；同entry先三次召回会留下3个8C及3份额外67，使这些守卫真实失败。不能清零计数、裁掉原日志或把新的口袋记录当原始入图记录。推荐将准备作为独立已确认阶段，root正常退出，再通过既有 OwnedSession 选择同角色建立 fresh 路线entry，核八份67及新入图资产与准备末态的映射。新增这一次正常重入必须在root预算/合同中明写；不自动resync、不在失败后继续写。另一种同entry传入完整准备证明再精确比较增量可行，但改动更多，不是本次最小建议。

准备成功后若跨entry原包/资产变化仍未分类，停在准备审查阶段，不继续导航。正常召回改变角色的活动配置应如实记录；当前范围不包含事后自动重新召出三宠的“补偿”。

## timer、HP/MP债务与资产helper复用

1. `tree_handoff_flow.asset_observation(initial,previous,state)` 是路线首选：已跨地图移除map比较、允许既有九库存timer有限正值单调下降、只允许主人有界自然回升；所有宠必须口袋，原120B全等，所有其它保护资产精确。它**没有固定六宠计数**，所以八只已经证实的口袋宠可以直接纳入。仍需检查 `validate_pet`、每次新entry原67完整集合与预期映射，不能只验证“len==8”。
2. T1052 `quickbar_member_item_flow.asset_observation` 不是可直接换用的通用路线比较器：固定arlen1707/type0、主人当前权威C==T、180秒、含药品 `item/consumed` 参数，稳定投影未移除map。它允许活动宠HP/MP单独记录，但不声明保存；不能复制它再笼统忽略所有血蓝、raw或timer。
3. T1052已核九库存timer：pocket 0/940、3/1411、4/1412、7/1050、8/4225、12/1051，各-6；owner equipment 1/9315、3/9001、11/9485，各-5。只按 `EXISTING_TIMERS` 与实际elapsed范围观察，不意味着任意duration、到期清除或精确保存时钟通过。
4. T1052活动0:0/resource543/[3709,3709,3709]三duration35056→35051是已有窄profile，raw104/110/116三个u32逐项核；原flow漏计时导致failed，修后只离线重放，未重用药。历史 pocket1:1/1:2同样三3709却原记录全等，**活动例外不能迁移成任何口袋543/3709都可减时**。
5. 三召回时以实际8E/67建立真实口袋新基线；之后是否跨新entry全raw稳定必须 fresh验证。tree helper会对任意变化停，正是当前合适边界。若新召回口袋在新entry出现时间/装备差异，先保留并独审原包/既有机制；不能把active543例外换地址后套用，也不能从96..99旧研究推断全部口袋raw都可变。
6. T1052活动0:1/0:2 MP恢复前750→新67原712→BD731，当前仍未解决；0:0 HP原67 13046→fresh13056→恢复前13066→新67 13066→BD13076。只证明这些被原包解释的观察，不证明多活动宠生命保存修复。普通召回再重入可能得到不同表现，必须各只用真实BC/BD/53/8E/67和新entry分别核，不能称召回“修复了”旧债。
7. `owner_weaken_assets`/`test_pet_target_live.check_active_assets` 已有完整活动资产/窄timer观察，但固定历史八宠布局、活动profile、地图和技能/消费语义；它们供提取已核分类规则，不能整套当本次路线验收器。保留多活动宠直接导航会增加四成员移动、活动回复、装备计时和原始活力保存范围，非最小方案。

## 最小代码归属与接口建议（未实施）

### 有限驱动参数化

归属：若root批准下一实施任务，仅 `tests/browser/npc300_guidance_flow.py`、相应unit与新任务合同；不改变gateway/UI服务语义。

建议显式冻结 `character=(slot,name)`（保留旧默认2/1707120702），以及从本次fresh已核前像得到的严格 roster/count。首批新增受控0/arlen1707、route期必须零active，禁止变为任意角色/任意宠物策略接口。至少同步修改：

- `entry_proof(rows,state,...)`：原66名字/type/完整字段绑定，所有八份原67逐条匹配，唯一完整68/43；计数参数来自本次已验证预像而不是仅从待验证after倒推。
- `transition_proof(before,after,arrival,...)`：67数量等于之前锁定完整roster数量，且新集合由entry_proof逐条验证；原B0/B1/66/68/43/69、transport/handoff、落点守卫不变。
- `check`/`initialize`：对应名字/slot及零active/完整八宠；首次只有100/105；新角色默认不得使原slot2离线用例失去严密性。
- constructor里的mode character/no_active_pets与报告文案保持一致；继续调用现 `Flow.walk/idle/raw_proof`、`PLAN`、既有gate表与NPC read/confirm流程，不另造导航/登录/retry。
- 现root `npc300_boundary`的真正attempt和公共epoch分离修复保留；不能恢复旧 `last_close.epoch==before.public_epoch` 假设。

输出维持原 `run()` 当前111终态及原报告，并新增明确 `character_profile/roster_baseline/preparation_evidence_ref` 等审计标识。分开记录300当前可见、check_passage分支、可能的ask_guidance、42、零写刷新、新43恢复、返回与正常关闭；`persistence_verified`保持false，除非另有独立对应SQL证据。

### root安全外壳与准备的归属

root拥有：lease/部署源码与272缓存绑定、fresh角色名单与身份、normal登录/选择/退出、有限三召回准备预算、raw capture offset、认证归属、实际dispatch/失败cleanup、所选SQL工具与最终验收。不得让子驱动接触凭据或独立操控服务。

可直接复用：`OwnedSession.select_owned_character(slot,name)`已经接受显式身份；归档 `auth_boundary`验证的是选角前无world认证，不固定slot2；`test_quest2_return_submit_live.auth_progress` 已有 `expected_character`（T1052实用arlen1707）。T1060 root runner调用仍省略该参数而依赖slot2默认，强角色适配时必须明确传入；这不需要复制认证实现。

root最新指示：只改文档/驱动而不改gateway时，可沿现T1052方式把仍加载09b33b46的startup与backend指纹核同，不因驱动适配无谓重启服务；该绑定仍由root持有。本任务不执行进程检查或重启。

root同时更新自己的 CHARACTER/slot/lease、完整源hash、selection guard、recovery expected_character、报告范围；若采取全召回方案，owner-only move guard可保持。阶段边界不可复用旧slot2当前context/attempt，不能在他人或旧entry发cleanup。所选165/167 SQL证据必须绑定slot0的实际角色身份，T1061对slot2的before02不能直接拿来当slot0前像。

### 适当离线验收

仅新接口与适配所需：旧slot2六宠仍通过；slot0八口袋正向；错名字/槽/少一67/重复67/额外67/错误完整raw/错count拒绝；三召回每笔完整链、首空变化、7只非源与受保护资产不变；准备后新entry完整资产；原timer窄例外与口袋timer不得串用；公共epoch≠attempt的跨图恢复；pass零后续12/32、no_pass才12/32；每个未决/伤害/死亡/不明变化停。只做离线审查与必要反例，不通过实际重演低级死亡来验证停止。

## 当前不能越过的未知

- root随后明确回报T1064恢复已根核：742零业务正常登录至057/(88,113)、HP73/MP15，XP65639保持；除XP/HPMP/地点外保护资产核同，原66/六67/68/43完整，743正常退出。实际死亡损失1661经验，不可遗漏。本任务只引用root新结论，未独立读取T1064原件；该死亡/回城事实不授予NPC300服务通过。
- slot0本次fresh起图/等级/HP、名单、八宠原文、口袋容量与通行物，仍未知。T1052是003；如果fresh仍003，应直接003→057→111→113，不为重演017段绕路；若fresh在允许列表以外，停止并另审。
- 三召回当前来源的正常收据、新口袋原文与下一次入图保持尚未实际核验；三笔不得被当作已完成。若现fresh已无active，不能重做历史召回。
- 113到300北侧的当前正常安全路径、当前怪物状态、当前300实体/实际菜单仍未知；没有一个源规则证明Lv200不会被攻击/受伤。
- slot0有物pass可能只观察到批准菜单、没有任何165/167变化（若fresh均缺失）；合法零变化不等于新领165。若fresh无物，也仍要实际12/32和42证明才能称领取。
- 本轮可做的是有限菜单/任务服务及其独立恢复，不是116、通行证获得、完整沃普任务、多活动宠保存、装备到期、Windows或所有角色通用流程验收。

## 本次可复核指纹

|文件|SHA256|
|---|---|
|docs/evidence/t1052-actual01/report.json.gz|01e9119c182c79546c1591872d607f7bdf9cf5cc2d7632e1b1b6ebb551d55134|
|docs/evidence/t1052-actual01/packets.ndjson.gz|6dad4e450500ab7ce4b032c771072894dc118abd2afa80aa6718e185cac28467|
|docs/tasks/T1053-npc165-admission.md|4ad00effdc1ef81bcd677f2d907025848df744ca709c7620ec4502841c2e45f5|
|tests/browser/npc300_guidance_flow.py|8eae1ad2ff0d30477f903a3d9f0402c4ca9997c5fbce431f080509621973a719|
|tests/browser/tree_handoff_flow.py|b5b9b2215f404e13146cc6b068e76e69220f028d83ddb62659e59c4225c6860f|
|tests/browser/quickbar_member_item_flow.py|424e0e6d6da9f8d289c9afd63f466f74b8b8574f5f093934ddf4f74ff16365c6|
|gateway/pet_recall.py|70572c37e43ddb53492009d399e4b1f4c5b410bba364a6863ae391897f5a82f9|
|gateway/pet_recall_session.py|db56c0dd11c4de60a9c5ee36e51f1380a7dfecb20234dc5ed9a717101553ab0b|

本次未执行产品测试或live脚本；完成的是现源码/合同/已有实际原包的只读审查。若root在随后更改基线，应按以上指纹与差异重核受影响接口。早期宽读取出现输出截断、一次未匹配shell glob中止；对应关键结论已通过后续精确文件/结构化原件读取核实，没有据截断或读取失败作成功结论。
