# 当前有效接口索引 · 2026-12-16 游戏世界与任务

[F09](evidence/client-phase-9/quest-review.md#L471) 145 和 146 分别对应箱子 4423、果实 4426。两者均可能请求结束 145 和发放 8000 经验。S4、S6 应按本人交付记录核对扣除和奖励。

[F13 选择与确认](evidence/client-phase-8/skills.md#L646) 网页逐一比较主人、施法宠、怪物的 `motion_revision`。缺省和 0 有别，不能以坐标相同推断位置报告未变。未新增网络字段。S2、S3、S5、S6 仍需在服务端确认当前实体、位置、技能及消耗。

[F03、F13](evidence/client-phase-7/stage-acceptance.md#L707) 手动靠近只派发选中成员的移动。普通目标格不能保证每段都避开出口。S2、S3 逐个核成员的代次、位置和经过格，拒绝后不转成攻击或整队移动。

[F13 选怪提示](evidence/client-phase-8/skills.md#L597) 例如施法宠（179，92）与静止飞天猪（167，88）相距 12 格。取两轴差的最大值，距离相同时选较小实例号。名称和格子只供查看，S6 施法仍须以当前代次和位置另行校验。

[东海岸](evidence/client-phase-9/stage-acceptance.md#L1243) 先进入视野的宠物缺 owner_entry_generation 时，后到同号主人不补绑。zone_connections 按当前连接对象累计，包含换区。神树路线和选怪提示均未新增操作或协议。

[F03 当前格](evidence/client-phase-9/travel.md#L133) 碰撞投影须与地图、宽高、连接及入图代次一致。观察行走阻挡位时使用 x × 高度 + y。部分网格没有阻挡报告仍不保证可走。S2 要区分到达与后续占位，S4 独立核对扣费。

[九 BN](evidence/client-phase-9/stage-acceptance.md#L1167) 普通卷轴要求 position_valid 严格为真，position_requires_resync 如有须为假。motion_revision 可以缺省，有值须为非负安全整数。各端独立验证当前主人记录，未增加网络字段。

[八 BL](evidence/client-phase-8/stage-acceptance.md#L704) movingPost 表示仍在提交，结束后若 movementUncertain 仍在，四槽等待集合为空也不能授权同会话核位或装备变更。位置报告、宠物当前属性和移动 HTTP 回应各自核对。

[十 AX](evidence/client-phase-10/stage-acceptance.md#L949) 聊天和社交共用 movementReason，空串只解除移动限制。好友、名单和公会操作仍各自验证当前角色、修订与权限。离开页面不保存草稿。连接未收到移动 HTTP 结果时，即使四个位置事件齐全，也不得重试或靠同会话刷新解除保护。

[七 AP–AR](evidence/client-phase-7/moving-peer.md) 远端看到移动不保证发起端已收到全队回执。组队目标沿用 key、name、entry_generation，同代移动后再次检查当前权限。交换需要重选。SocialUI 的可选 movementReason 回调返回空串或阻塞原因，作用于组队和交易，不能确认或解除既有未决。未新增服务端接口。

[八 BJ](evidence/client-phase-8/gate-ready.md) 本地 ready 事件仅唤起已观察到 transitioning 的旧步行检查。不能代替移动回执、解除资产未决或授权下一段。epoch 与入图代次各递增一、目标地图和本人一致、移动资格与碰撞同图后才报告抵达。 八 BK 中整队目标四槽，仅两槽目标改变。普通整队步行只等变化槽，旧图的成员移除、移动与投递不能消除本图等待。

[八 BF](evidence/client-phase-8/pet-vitals.md#L40) 已就绪快照中的 world.pet_roster_entry_generation 与 entry_generation 一致时启用绑定。owner_pets、wire_update、update 必须携带匹配的 epoch、entry_generation。仅旧格式未绑定快照兼容无标记事件。入图代次不跨端比较，原服游戏封包不变。

[七 AN](evidence/client-phase-7/combat.md#L78) 观察者本地的 entry_generation 不能跨人关联。目标重新出现后，对无可靠绑定的旧伤害标记 target_unresolved，死亡状态已确认时也不能重扣。S3、S5 需另给服务端怪物实例或等价证据。

[W11](evidence/client-phase-9/stage-acceptance.md#L1104) 通行投影仍要求每格一字节 flags、两字节 metadata，规范 Base64。客户端不接受缺尾、错误补位、错误代次或部分覆盖。地图载入失败不表示服务端未切图。

[九 BJ、BK](evidence/client-phase-9/quest-review.md#L423) 271 的 `inquiry_choices` 仅适用于本次 `request_id`、`revision`、`speaker_generation` 和完整有序菜单。样例为 111 的 271 首页允许 [2]，下一页 [12]，第三页无可提交项。S6 与 S8 需独立提供任务版本、材料差额和计时依据。281 沿用单程 `fare_candidate` 结构，角色、联系人与菜单绑定在网关复验，确认前再核余额、戒指、地点。本人看到 `charged`、`landed`、`ring_unchanged` 对应的结果。历史 `confirmed` 不授权新行程。

[合成助手](evidence/client-phase-8/advanced.md#L92) open 和 query 严格为 true。网页保存本次助手选择的地图、连接和实体代次，缺代次的旧版本只认同一对象。打开请求字段不变，未增加改名和卖宠动作。

[5F 的收件端](evidence/client-phase-7/combat.md#L44) 按原件战斗记录的更新时间选择。drop_sound 只带物品和核心两项结果，不能驱动分配、拾取或任务进度。

[会长转让](evidence/client-phase-10/guild-research.md#L196) 仅 transfer.status 为 accept 时返回 local_answer_until_ms 正整数，单位为网关单调时钟毫秒。核对和确认须原样带回，等于截止即过期。原服协议不变。S7 另需明确邀请编号与查询。

[角色编号](evidence/client-phase-7/trade.md#L274) 原服交易 peer 为 key、name、entry_generation。角色 9 的 key 为 `3:9`，其编号必须与世界对象一致。交易按 0–1023 校验，组队移动角色可达 8191。没有增加请求字段。

[群疗样本](evidence/client-phase-8/skills.md#L516) 本人 skill_operation 收到 mp_observed=true、area_observed=false 时仍是 pending。后续 confirmed 只有一行，名义 81，净增零。HTTP 成功不结束等待，3500 ms 为本地只读兜底，无新协议或重试。

[群体旁观](evidence/client-phase-8/skills.md#L496) skill_area_broadcast 复用可见施法者和中心的双代次绑定。仅传施法标签所需的 skill、level、raw_result 与双方标识，不附逐目标名单、数值、请求号和截止时间。中心可能不在名单内。

[主人冷却](evidence/client-phase-8/skills.md#L463) 由当前网关 skill_cooldown_until 和 bridgeNow 计算。skill_operation 的 request_id 不能为空，operation.epoch 应与事件代次一致。问题事件不覆盖旧收据和截止。历史结果不能解锁当前请求。换技能不以新技能配置重算。

[市场权限](evidence/client-phase-10/events.md#L471)不由 ordinary_shop 授予。1562 与 90 混用时不发目录请求。原版 P27 买家窗的容量检查不决定服务端上架数、锁价或结算。

[圣物](evidence/client-phase-9/quest-review.md#L379)读取本人 quests 和 inventory.pocket。背包以 0–79 为槽号，键、slot 一致，每件数量为 1。只在三类齐全时提示脚本可能扣除的件数。示例为 178 两件、179 一件、180 两件，未产生交付意图或结算事件。S4、S6 的资格、资产版本、实际扣除和发奖各由服务确认。

[群体昏迷](evidence/client-phase-8/skills.md#L452) results 的怪物编号依区域结果取 13 位。只有在提交前可见且资源、代次仍一致时绑定。owner 控制的中心继续限 10 位，不能把副目标编号截断后用于另一次施法。

[八 AW、AX](evidence/client-phase-8/skills.md#L426)沿用 area_stun 与 area_damage 的结果行。仅本次 confirmed、已见耗魔与范围回执、总结果 1 时才绘制绑定目标的 14。爆裂火焰另要求 value 为 0 且 damage_applied 为 false。展示不更新 HP、效果状态或冷却。

[原服收件端](evidence/client-phase-7/party.md#L216) party.invitation 增加 peer_entry_generation，来自当时可见的邀请人。与本人 entry_generation、本地票号及 local_answer_until_ms 分开。答复不增加字段，仍只提交原绑定的 invitation_id，网关在写前重查身份。更新旧页面与网关时须成对更新。

[八 AV](evidence/client-phase-8/skills.md#L410) 原服本人 combat 可附 counter_context，只有正整数 entry_generation。它说明收到伤害结果时反击术仍在效果表，且结果格式与反击相容。不得据此认定反伤或确认普攻。公开战斗消息不附此字段。

[技能 3](evidence/client-phase-8/skills.md#L391)本人须同连接同请求，扣魔、成功和效果 3 开始三者齐，结果 1。旁观须公开来源与目标均为同一当前人物，等级 1 至 5，结果 1。动作结束不会清除服务器效果。

[七 AH、AI](evidence/client-phase-7/trade.md#L198) 旧终态按内容存档，仅活动文件决定恢复。当前交易缺任一端授权或会话未就绪时，锁定视图为 `{status:"unconfirmed", locked:true, peer:null, request_id:null, allowed:[]}`，两份报价为空，省略差额、前像比较和迟到证据。无外部文件接口。

[九 BD](evidence/client-phase-9/quest-review.md#L306) 马吉利塔蓝祭祀示例 `215 → {open:true, choices:[]}`。只按附近当次人物实例打开，对话仅本人可见。收到 2–6 五档文本不授予操作权限。关闭或对象换代后不延续会话。S6 需另交付资格和扣宠回执。

[八 AT](evidence/client-phase-8/skills.md#L378) 对怪技能的主人来源上限 8191，向怪物施法的目标仍限 1023。不能用 99 的目标字段代替本次主人的完整身份。自身作为目标时仍使用各技能原有上限。

[七 AG](evidence/client-phase-7/chat.md#L103) 新普通收件的 chat_state 可带 speaker.message 对应末条序号，speaker.generation 为本人 0 或远端当前正代次。缺标记、缺单调毫秒 bridge_ms、重复或满 5 秒不新建气泡。标记不进入快照。

[普通表情](evidence/client-phase-7/chat.md#L76) 复用普通频道。只有 @a 至 @o 的完整小写短码带图案。收到自己的区域回显也不能确认其他人收到。

**双出口**　`DailyRoute.edge(map,destination,alternate=false)` 只选择本段，缺对应门返回空。`landingMatches(edge,map,cell)` 比较新图和入图格，调用方还须核身份、碰撞和代次。未知停止，不改发送格式，不重试。见[九 BA、BB](evidence/client-phase-9/stage-acceptance.md#L998)。

**公会交接（专用，[十 AZ 实测](evidence/client-phase-10/events.md#L501)）**　沿用 `/api/guild/store`。仅当前会员的 `guild_members` 可给出 `vault_item` 为 reserve、give 或 take 和对方 `vault_peer`。请求只含 epoch、entry_generation、revision、action、token。首次 token 为空，私有预览返回 token、action、slot、count、peer。对象、金额、数量和仓位均不从网页提交。准备确认返回 reserved，双回执为 relogin，清单不符为 mismatch。另次本人查看的 `guild_delivery_check` 依次为 stored、received、reviewed、delivered。会长收到 reviewed 仍冻结，会员完成后会长以 check 独立重登，原名单查询可返回仅限本人本次的 `guild_members.vault_reconciled=true`。该标志只作展示，名单失效时撤下。公开状态不得含私有令牌、背包、进度文件或清单。见[七步样例](evidence/client-phase-10/events.md#L423)。

[兑换资格](evidence/client-phase-8/advanced.md#L69)的脱敏样例为人物 33 级、地图 057、资源 981、等级要求 150、可选项为空。742 同样限首屏。原服发起与关闭走现有 NPC 对话，能力 open 为 true、choices 为空。高等级答复即便有分类也不能提交。S5 待核资格、费用和宠物实例。

[宠技](evidence/client-phase-8/skills.md#L367)的主人来源为 13 位，结果怪物目标为 10 位。移动入场可见怪物用 13 位，不能由[任务簿可见数](evidence/client-phase-9/quest-review.md#L296)推断可攻击。组队与公会本地截止不产生拒绝回执。[入会答复](evidence/client-phase-10/guild-research.md#L185)的发送进度与当前名单分开，未新增接口。

[交易迟到回执](evidence/client-phase-7/trade.md#L187)中的 late_evidence 只随本人原交易出现，断开后不跨连接恢复，不改变未决。[怪物普攻](evidence/client-phase-8/skills.md#L356)中可选 incoming_miss 仅在原连接和本次入图有效。例 `{"entry_generation":9,"evasion_observed":true}` 表示未命中且收包时观察到回避术，不能据此结算免伤。[组队](evidence/client-phase-7/party.md#L172)无编号通知不能代替新名单。任务簿和节日提示不新增请求。

[十 AI 至 AK](evidence/client-phase-10/events.md#L337) 沿用 POST `/api/guild/store` 的 epoch、entry_generation、revision。原查询不加字段。仅匹配的会长在 vault_item 为 deposit 或 withdraw 时可传同名 action 和 token。首次 token 为 null，guild_store_preview 返回短期 token、action、slot、count。确认只回传 action 和票，不传格位、数量或角色。guild_store_result 为 mismatch 表示清单不符且未发物品请求，relogin 表示两份更新到达。独立重登查看后 guild_store_check 才可能是 stored 或 returned。后两种结果只给请求人，均不向公会频道广播。缺结果不得推断成功或重试。

[七 Y](evidence/client-phase-7/trade.md#L177) 的 player_trade.asset_changes 可选。仅本人在重进入图、已就绪、无当前对端且有未决前像时附加。gold_delta 是本端当前金币减确认前金币，pocket_changes 与 equipment_changes 是内容变化的格数。例 `{"gold_delta":9,"pocket_changes":1,"equipment_changes":0}` 保持 unconfirmed、locked，allowed 为空。缺失时不推断数值。另一角色不见差额，S5、S7 另核服务端交易号及双方终态。

[九 AS](evidence/client-phase-9/quest-review.md#L249) 不增加端点。143 的 observed.pet 与 expected.source 相同，139 和 144 记录 storage、slot、resource、level、variant、raw_hash。七 X 沿用 expected_item 和 expected_gold。十 AH 不用实体移除事件改写 invite_uncertain。

[宠物自施](evidence/client-phase-8/skills.md#L266) 沿用 pet_positive_self。结果样例为 status=result_observed、mp_observed=true、raw_result=1、effect_observed=false。本人实时事件 pet_effect_end 带 epoch、entry_generation、owner_id、slot、pet_generation、skill=18、effect=5。槽位从零起算，身份只在当前入场有效。原服结束事件缺请求号和开始时间，不更新效果、冷却或历史结果，不转发给旁观。S6 待核生效区间及请求关联。

[普通任务重启](evidence/client-phase-9/quest-review.md#L235)沿用 quest_action。prior_session 为真表示历史记录。write_started 为真时可能已经发送，不能推导已送达。跨进程 pending 转为 unconfirmed，observed 只保留原操作的观察。新快照不补写旧结果。S6 需独立确认请求归属和状态。回避术的旁观广播缺少可信代次时不播放，不影响本人判定。

[七 V 至十 AF](evidence/client-7-10-review.md)没有新增接口。交易操作重核 peer 的 key、name 和 entry_generation。公会频道同一 revision 不能改变当前角色的职级。群疗按 kind、id、generation、resource 逐行核对，value 不能当作实际 HP 增量。旁观 skill_broadcast 不替代本人 skill_operation。任务记录 146 与 145 的冲突仅属 1707，S6 需按实际交付对象关联结算。

[七 U、九 AO、十 AE](evidence/client-7-10-review.md) 未增加接口。sent_unconfirmed 表示已提交但尚未确认，unconfirmed 表示发送结果未明。公会旧控件须重核 owner、会号、rank、名单 revision 与入图代次。配置掉落与当前背包、地面分开。

[八 AE](evidence/client-phase-8/skills.md#L174) 复用 pet_positive_other。目标取 kind、id、entry_generation、generation、resource、level，施法宠另核槽位与代次。本人用 result_observed 与施法宠 16 MP 消耗，目标效果仍未知。附近 9A 不充当本人结果，历史 prior_session 不触发动画。S5、S6 待联调。

[九 AN](evidence/client-phase-9/quest-review.md#L136) 复用 quests_state、inventory_delta、entity、drop 及移除事件。例为任务 121 状态 1，背包 9，地面 1 堆，日志进度仍 9/10。私有包更新到 10 后移除来源提示，仍待完成更新。S6 独立击杀进度需另有权威字段。[七 T](evidence/client-phase-7/party.md#L120) 复用 party_state 和答复时的 invitation_id。后到邀请不延长本地期限。S7 须为不同邀请提供各自的编号和结果。均无新增请求。

[十 AD](evidence/client-phase-10/events.md#L265) 沿用 `POST /api/guild/store`，入参 epoch、entry_generation、revision。仅对当前查询者的有效非空同步回复增加可选顶层 `guild_store_contents`。合成示例为 `{"pets":[{"slot":0,"resource":278,"level":35}],"items":[{"slot":3,"item":5917,"count":1}]}`。两组槽号分别在 0–19 内唯一，level 为基础等级。明细不进状态、事件或持久记录。只在两组长度与 `guild_members.vault.counts` 相符时展示。未知计数不能按零格处理。closed 表示请求归还已发出。S7、S8 需核对会籍变动、名单版本、租用期限及独立归还确认。

[八 AB](evidence/client-phase-8/skills.md) 沿用 skill_broadcast，不新增请求。当前同图、来源为 35 级 278、目标为同一迪特主人、双方出现代次匹配且技能 18 三级、raw_result 为 1 才进入旁观特效。公开事件只用于呈现。本人仍需独立的结果、耗魔及效果证据。S3、S5、S6 需分别提供绑定和回执，不能向旁观者分发本人操作内容。

[七 S](evidence/client-phase-7/party.md)与[十 AC](evidence/client-phase-10/guild-research.md)新增收件端可选整数 `party.invitation.local_answer_until_ms`、`guild_invite.local_answer_until_ms`，后者只在 decline。与 bridge_ms 同一单调时基，不是原服有效期。无字段的旧适配器按显式事件处理。提交仍校验原邀请与代次。自研服保留自己的票据及时间源。

[九 AM](evidence/client-phase-9/travel.md)中五位传送人的 npc_session.dialog 可有 `region_menu`，如 `{"map":"057","level":33,"generation":21,"choices":[2]}`。generation 指对话人物出现代次。无此字段时这五位的传送相关选择禁用，关闭仍可用。选项请求、回执和落点对账格式不变。

[F15 并发占用](evidence/client-phase-7/trade.md)沿用 player_trade 的 peer、revision、allowed 与两份报价。空报价不开放 ready。甲丁 open 时戊邀甲，戊只收到本人 rejected，原配对版本不变。AA 05 不能区分忙碌和主动拒绝。S7 独立验证单会话排他与可见范围。

[十 AB](evidence/client-phase-10/guild-research.md) 未新增 HTTP 接口。原服独立网关可以用 LRMM_GUILD_AUDIENCE 和 LRMM_GUILD_CHANNEL 限定移除后的三人频道。前者只存本机，不进网页。名单刷新后再次核对会员编号、职级和角色名。guild_members 与 guild_view 必须对应同一入图、角色、会名、版本及当前职级。来源不同、名单未确认、同版本撤权后迟到的可用状态均不得恢复频道。S7 交接的是会员范围、权限与名单版本，三人限制仅用于本次原服隔离。

[七 Q](evidence/client-phase-7/chat.md)中联系人名单版本增加不能单独确认操作。同一人的邀请或答复进入 pending 后，禁止继续申请或答复。拒绝写完仅解除本次写入占用，写入中断仍待核。其他人的上线、下线和邀请与本次结果独立。

[七 P](evidence/client-phase-7/chat.md)的 contacts.known 表示已收到完整名单。无权限、等待和已知为空分开。仅在当前连接与入图内比较 contacts.revision，送出请求不证明加入好友。friends_view 是脱敏测试留档字段。S7 另核名单更新、拒绝通知和可见范围。[九 AH](evidence/client-phase-9/art.md)只读主体动作、方向和帧序，未增战斗事件。

[七 O](evidence/client-phase-7/party.md)在当前入图内按 revision 比较队伍和交易状态。队友生命、位置和等级更新可沿用名单版本。它们不确认本次操作，不能解除未知结果的限制。HTTP 只合入更高版本，已有同版事件优先。成交仍需原服终态和双方对账。

[十 Z](evidence/client-phase-10/events.md)中 `/api/guild/store` 的结果只对发起会员有效。例如同版 `{"status":"closed","counts":[0,0]}` 表示收到空清单并请求归还。频道更新不能覆盖仓库状态，仓库响应也不能回滚频道。新版名单撤权、原连接失效或结果未核实时，禁止用旧响应恢复查看权限。S7 待提供独立释放确认。

[十 AA](evidence/client-phase-10/stage-acceptance.md)沿用 `/api/npc/open`。坎布在 057、059、063 分别绑定 331、332、333，首轮仅展示给本人。无票样本只有正文，持票菜单离线验证时可选能力也为空。未接购买、扣票或转移。S2、S4、S6 待核资格和回程。

[九 AD](evidence/client-phase-9/quest-review.md)沿用任务和物品投影。示例为 169 完成、170 进行中，背包两格小玻璃瓶各一时显示两瓶。只显示给本人。S4、S6 须独立核定次数、三格验收和发放回执，不依赖网页文字。

## 十 X · 探险问路

沿用 NPC 首轮读取，返回可选能力列表为空。三处分别绑定 057 的 323、059 的 324、063 的 325。服务端返回的四个或五个目的地只读。没有新增传送、入场券、奖励接口。入场等级、活动有效期、扣费、退场和回程须由目标服另行声明。见[原服差异](evidence/client-phase-10/events.md)。

## 九 AB、AC · 职业问候与 Q 日志

首轮询问沿用 /api/npc/open 的 epoch、request_id、npc_key、npc_generation、expected_resource。原服例为简在 057 见狄默亚，导航结束后手动查看。返回正文、空选项，关闭不会提交选择。身份、位置、代次或角色失配时阻止发送，未知结果不得补发。Q 只读取本人的任务、宠物、背包快照。持有数量不证明消费，日志结束不证明发奖。S6 应分别提供能力、进度、扣款和奖励结果，另按本服规则联调。见[原服样本](evidence/client-phase-9/profession.md)。

## 八 X · 本地选怪和公开施法

选择目标只更新本页已有选中项。施法预览和确认仍走原有宠技检查。旁观沿用 skill_broadcast 的 id、epoch、entry_generation、source、target、双方实体代次、skill、level、raw_result。例如，47 级斯芬克思（资源 327）对可见怪物施放 4 级昏迷术（技能 15），结果字段 1 仅用于选择画面。主人及宠物归属、目标代次必须都能核对。缺任一绑定不画特效。禁止从旁观广播写入私人回执、扣魔、冷却、控制状态或伤害。S2、S3、S5、S6 待联调，需区分动作事件和权威结算。

## 九 Y · 悬浮石日志

沿用本人 quests_state、等级和 inventory.pocket，不增加写入接口。按物品编号累计各背包槽 count。例如红色碎片分成 1 和 2 两堆时显示 3，红色原矿另计。库存变化不改变任务状态。缺完整任务列表时不显示日志。S4、S6 待联调，独立击杀须另有可归属的原服事件。参见[材料和分层核对](evidence/client-phase-9/sky.md)。

## 十 T · 体验道具首屏

1707 的 290–294 只在地图、人物和首轮菜单完全匹配时提供 speaker_generation。普通分类仅限 2、3、4，后续 12–31 不进入通用选项。单独领取依然只核 057 的 290、指定本人、物品 897 和当前完整分类。类别共享不代表活动日程或次数共享。

[八 W](evidence/client-phase-8/stage-acceptance.md)已核一次本机浏览器响应丢失后的合成失败。confirmed 描述结算确定性，失败结果见 outcome。恢复页只展示历史，不能重新确认。原服连接中断后缺少结算的情况仍需按未决处理。

## 九 V · 问路终句和任务日志

1707 的 npc_session.dialog 可附 inquiry_route 和 speaker_generation，分别表示步行路标键和当前说话人入场代次。只有无选项、解码有效、请求和实体仍匹配、原句与已核脚本一致时才附带。缺失时只读原文。页面只打开预览，不发移动或交付请求。换图、换人或过期时重新核对。没有新增接口。

神树初次询问沿用一次性请求和重登记录。服务器日志已有 3 至 12 任一行时关闭该入口。reply_observed 仍只说明收到原句。背包合计不代表隐藏开关、完成或奖励。自研服用自己的任务状态及库存回执。[原件和回归](evidence/client-phase-9/tree-inquiry.md)。

## 八 V · 火球画面

本人仍以 skill_operation 的确认、扣魔和结果为准。旁观仅接原服已核实的 1、3 级，来源为角色、目标为怪物、raw_result 为 1，须同时绑定入图、来源与目标代次。客户端内部 casterType 来自当前角色或可见实体，不增加网络字段。旁观不得投影伤害、魔力或冷却。S6 按实际事件身份与能力接线，坐标差异保留在画面层。

## 十 S · 入会邀请的发送状态

`guild_invite.status` 新增 `invite_sending`、`invite_uncertain`。两者只显示进度并撤下按钮，均不授予会籍。写前日志只用于阻止重复请求。`sent` 与 `declined` 表示本机完成提交。原服拒绝通知无目标标识，独立核查名单后才能确认会籍。见[状态与时限](evidence/client-phase-10/guild-research.md)。

## 九 T · 野外首轮

沿用玩家打开对话意图和 /api/npc/open。仅对 035 的哨兵、131 的莫纳斯、087 的卡兰斯开放首轮。当前地图、坐标、可见实体和代次必须匹配。示例能力为 `{"open":true,"choices":[]}`。收到菜单只投影，后续选择保持禁用。关闭不发送游戏取消，切图清旧菜单。S2、S6 待联调。

## 八 U · 合成跨进程未决

- 提交仍走 `/api/pets/synthesis/execute`，原有字段不变。仅在发送锁内成功持久化前像后交给原服连接。重启后同槽、同名、同模板才能看历史。新请求不可重用已写前像的编号。每个账号单独持有运行目录。
- `pet_synthesis_service.recovery` 正常时省略。当前角色待核时只提供本人摘要，例如 `{"status":"unknown","main_slot":0,"sub_slot":1,"fee":3210,"gold_before":8210}`。未核身份或存储故障仅返回 unavailable 或 storage_error，不提供槽、余额或原记录。原服无查询终态时，不从重登余额或宠物差额推定成功、失败或未发送。
- 页面阻止预览与提交。网关保留登录、选角、退出、重同步和关闭窗口，暂停该角色的玩法写入。其他槽不能读到宠物和报价。S5 联调需有同一请求的独立结算凭据，不能将 pending 当作失败重试。

## 八 H · 单只复活及普通仓库

- 本人单只复活 /api/pets/revive/one。1–6 级只在税率字节 100 提供报价。原有报价标识、口袋格、来源、预期费用和余额约束不变。须同时确认宠物形态与金币。没有批量扩展。
- 四位仓库管理员的 pet_ids 新增 197。/api/storage/pet_detail 只读详情，/api/storage/pet 存取仍绑定窗口、版本、源格与来源记录。确认须有双向观察。再开目录核结果。未取得详情不能取回，488 不可寄存。[实测](evidence/client-phase-8/stage-acceptance.md)

## 九、十 · 旅行、职业与身份

凯利的测试在 npc_session.kelly 提供本人状态，available 的 candidate 包含 epoch、entry、npc、menu、revision、choice、slot。/api/quests/kelly 仅收 epoch、request_id 和原样 expected。通用对话禁选 52、62、82，72 仅续接本次已核实的 62 回执。pending、unknown、confirmed 分别表示已保留请求、待核、该步效果确认。interrupted 提醒出示后的对话失效。无服务端查询或原对话时不能补发。商人 57 单独提供 ordinary-8019-v1，价格、税率、任务和背包均须与本次目录相符。S6 待联调，须区分持有与消耗。

[并行接口核对](evidence/client-7-10-review.md)截至 7b444a17。新服个人页、party_version、trade_version、guild_version、team_scope 与 guild_scope 是独立契约。每次按当前连接、epoch 和 entry_generation 验证，禁止借一边的请求号或同名路径重放到另一边。下表的待联调均指本客户端分支。

|玩家意图|1707 适配和可见范围|自研接续|
|---|---|---|
|确认收费旅行|仅本人，/api/npc/fare 提交 request_id、epoch、expected。fare_state 分开报 landed、charged、ring_unchanged，任一未决不再次提交|S2、S4、S8 按报价和落点核账，避免跨入口复用收据|
|询问英雄任务|/api/quests/profession-preview 绑定 npc_key、npc_generation。本人确认 /api/quests/profession 携带 request_id、epoch、expected。profession_state 和 quests_state 对照对话、日志及实际资产。换代须重新预览|S6、S8 按角色、任务阶段与前像版本校验，不复用 1707 对话摘要|
|迪特接取毕业礼物|本人 expected_resource 269、quest 115、action accept、choice 3。只读对话两步不落接取账。单次接取需收到日志、宠物、经验与对应终页，账本隔离同账号不同角色。示例见[九 N](evidence/client-phase-9/stage-acceptance.md)|S6 用操作标识和角色版本核对奖励。出战三槽与口袋二十槽分开计算，不从任务名推定扣宠|
|回访合成能手|仅限 057 的迪特，完整日志 115 进行中。/api/npc/open 只接收 epoch、request_id、npc_key、npc_generation、expected_resource 269。仅本人看到首屏，通用选择始终禁用。独立的 profession_candidate 要求已核接取记录和对应首屏。deliver 12 只核单只移除，claim 22 需重登后再读，核 115 结束与 116 开启、20000 经验及 489 的完整记录。确认均走 /api/quests/profession。见[九 R](evidence/client-phase-9/profession.md)|按本入口任务行提供目标和进度。消耗核唯一实例与数量，不能按同种全删|
|查看公会身份|仅本人 world.player.guild 的 id、name、rank。示例为 0、空串、0。缺值或矛盾不推定会籍。单独查询需有本人建会或申请记录及本次有效会籍。可选 guild_view 与 guild_state 的[完整版本示例](evidence/client-phase-10/guild-research.md)已另验四人名单，不从入图职级派生权限|S7 另发名单版本、权限和可见范围，成员信息不得投递给会外人|

建会核对 [guild_formation](../gateway/guild_formation.py) 仅接受已归属同一次提案的隔离输入。对照四端在本次与重登后各自的会籍、会长和 GP。creation_observed、decline_observed、unconfirmed 仅表示观测组合，不能作为写入或重发许可。未接入原服。自研 S7 待另核报价、关联标识与独立授权。回归见 [test_guild_formation](../tests/unit/test_guild_formation.py)。

回归用例见[职业](../tests/unit/test_profession_session.py)、[社交](../tests/js/test_social_ui.js)与[多端回放](../tests/js/test_social_crowd.js)。

## 八 · 成长、物品与技能

|操作意图|输入和原服事件|可见范围与自研适配|
|---|---|---|
|拆分、合并、寄取|背包优先取 inventory_transfer_capability_v2，旧版保留。357 数量 11 → 8、3。仓库手套 5917 单件，需当前管理员 item_ids 放行|源、目的和结果限本人。S4 按物品实例、容量和版本交接|
|出战、停攻、核位|pet_position_uncertain 带 epoch、entry_generation、slot、generation、motion_revision。出战槽 0 对应运动槽 1。只撤销原静止判断|宠物栏只限主人。S3、S5 使用自身移动结果，不要求断线核位|
|对调、查询、合成|换序清空旧候选。需本次服务、税率、原宠代次、查询及余额都有效。记录源宠变更、新宠、余额、技巧和结论|限本人。S5 不可从方向或显示成功率推导产物|
|施法与旁观|主人 skill_cooldown_until，宠物按施法身份单独计时。9A 仅 skill_broadcast，施法者和目标均绑定当前实例才显示。火球仅对技能 8、等级 1 或 3、原始结果 1 的主人对怪广播播放特效，9A 不更新 HP|旁观者无本人操作凭据。S6 需可去重的事件标识、范围名单、命中状态与实际属性变化|

复核使用 test_inventory_transfer_phase8、test_phase8_pet_vitals、test_remote_skills、test_phase8_selfheal、test_phase8_skills.js 及[八阶段证据](evidence/client-phase-8/stage-acceptance.md)。

## 七 · 社交适配

|意图|原服网关请求|快照与事件|允许看到的人|
|---|---|---|---|
|附近发言、队聊、定向聊天、好友|/api/chat/channel、/api/chat/whisper、/api/chat/contact|chat、chat_state|附近角色、当前队友、私聊或好友双方，按频道分开|
|邀请、答复、转让、离开|/api/party|party、party_state|被邀请方及原服实际通知的成员|
|请求、取消、报价、锁定、结算|/api/player-trade|player_trade 同名事件和快照字段|仅交易双方。对方只见公开报价|

共同校验 epoch、entry_generation、request_id，结构变更用 revision，队聊使用 party_revision。示例目标 `{"key":"3:25","name":"East","entry_generation":4}` 仅在当前视野内有效。leader、members 和 capabilities 都来自当前快照。trade 的 ready、confirm 还要逐字段核对 expected.mine 和 expected.theirs，改价后废弃旧确认。HTTP 成功只证明网关处理过请求。原服缺全局交易号和逐条送达确认，自研 S7 需单独约定持久交易号、幂等查询与受众，不照搬原服通知缺口。

`party.capacity` 是可选人数上限。1707 由四个有效位置确定为 4，快照和 `party_state` 一致。例如 `{"capacity":4,"capabilities":{"invite":false,"leave":true}}` 为满队时的字段节选。个人权限取决于本次名单和 `capabilities`，余位本身不能授予邀请权。缺省时页面不猜上限。名单结构版本变化使右键角色菜单失效，普通生命值更新不改变该版本。S7 可以提供自己的上限。

1707 组队邀请没有可核实的截止字段或独立撤回指令。本地 30 秒仅约束收件端，按当前邀请、入场、写入前单调时间复核。已发送的答复等待原服结果。过期不写网络、不推断对方收到撤回、不开放发起端重试。

1707 新加入已有两人或三人队伍时，初次名单可见仍可能无法发言或离队。此时使用原有 notice 提示独立重登，队伍 capabilities 全关、聊天 party_revision 为空，仍按当前名单核收件。新入图前的名单不能授权。见[三人及四人组队实测](evidence/client-phase-7/party.md)。自研 S7 将成员版本和频道权限一起提交。

[7k](evidence/client-phase-10/guild-research.md) 的 guild_state 可在 guild_members 携带 refresh_needed 布尔值。仅 true 且同代、同名单、当前频道有效时提示手动刷新。没有可重放内容、身份、授权或自动查询。刷新后重新按完整名单判断。

/api/guild/members 取 epoch、entry_generation、revision，另回 guild_members 与 guild_view。完整名单与当前获准的成员集合严格相等且 LRMM_GUILD_CHANNEL=1 才启用 /api/guild/chat，另传 request_id、text。LRMM_GUILD_DUTY=1 才能由会长两步调用 /api/guild/duty，另传 target、grade 和 token。示例为 East、10、null，返回一次性确认凭据，30 秒内核对同一对象。网关从完整名单取原职级、成员号。只允许 10 与 11 互换。职务账本 guild-duty-journal.json 保存全员前像，收到变更通知时撤销旧菜单，独立登录后再查全员。复验 test_guild_members、test_guild_duty 和 test_social_ui.js。S7 应提供持久请求号、授权范围与可查询结果。

[城际旅行](evidence/client-phase-9/travel.md)沿用 `/api/npc/fare`。229–233 对应五城，原件目的层为 253。expected 在旧字段之外须含 speaker_generation 和 menu_id，分别对应当前实体代次与未关闭的对话请求。fare_candidate 保留选项 5，fare_alternatives 逐个提供选项 2–4。城际回执含出发人物 resource，选项 2–4 的回执同时带 choice，缺省沿用选项 5。不能用同一人物的另一方向回执解除待核。旧 281 报价与回执不变。示例为余额 1500 → 1000 GP、槽 8 戒指原样保留。未确认落地前关闭窗口不解除冻结。

五城 229–233 禁用通用选择。专用收费预览只接受本次完整报价中的城镇选项 2–5。6 和 7 分别为对战和野外，均不开放。体验道具 290–294 仅在同一实例原始首页开放 2–4。12–31 会写资产和次数，不通过通用选择。关闭只影响本地显示。

原服专用 /api/npc/trial-gift 只接受 epoch、request_id、expected。后者必须原样匹配 npc_session.trial.candidate 的 epoch、entry、revision、menu、npc、item、count、free。仅当 LRMM_TRIAL_GIFT 指定当前角色且该角色已在 LRMM_SOCIAL_NAMES 范围内才可能提供预览。角色以服务端选角核对，浏览器不能指定受领人。仅当未有保留记录、背包有空位且没有 897，才在第一分类开放单独确认。状态 available、pending、delivered、refused、unknown。每份运行记录最多一次，未知时仅保留登录、选角和退出等恢复入口，不重发。S8 应由服务端给出资格、截止、唯一领取号和结算状态，待联调。

公会仓库 /api/guild/store 只收 epoch、entry_generation、revision。LRMM_GUILD_STORE=1 且三人名单完整、兵斌在场时，网关请求清单并在有效响应后请求归还。guild_members.vault.counts 按宠物、物品返回占用格数，不包含其他角色身份。closed 表示已提交关闭请求，未收到独立结果。busy 为本次读取结果，不推断当前持有者，不操作他人的占用。unknown 禁止补发。S7 需要可核对的释放结果与独立库存版本。

即时邀请 /api/guild/invite 使用本人 guild_invite 视图和一次性 token，LRMM_GUILD_INVITE 限定一位已离会的同图角色，依赖已核实的移除和剩余名单。接收端只能拒绝。本地 30 秒后失效，不替原服答复，不推算原服计时。拒绝通知没有邀请编号。新服应独立提供可查询的邀请状态。

转让 /api/guild/transfer 由会长和接任者分别提交 epoch、entry_generation、revision、transfer、token。LRMM_GUILD_TRANSFER 指定原会长和接任者。申请 /api/guild/admission 和离会 /api/guild/departure 传当前服务端签发的 view 及 token，预览传 null，只读申请名单仅允许会长。LRMM_GUILD_ADMISSION 限定已核会号、会名、会长和唯一申请人。配合 LRMM_GUILD_DEPARTURE 时只允许指定会员自退或指定会长移除普通会员，关闭申请。不可与提案、晋升、转让同时启用。入图职级 4 保留原会名，无名单与频道权限。按 test_guild_transfer、test_guild_admission、test_guild_departure 回放。S7 的授权以其服务端版本为准，不沿用原服职级码、人数和冷却天数。

公会建会采用本人 charter 及 guild_charter 事件。仅独立原服适配器使用 LRMM_GUILD_NAME 与 LRMM_GUILD_FOUNDERS 限定一份提案和四位自有角色，首位为会长。未配置不显示。LRMM_GUILD_CONSENT=1 才允许会员确认同意，否则只提供拒绝。每次重登分别核入图会号、会名、职级及余额，不从临时回执授予权限。/api/guild/charter 的预览不发游戏请求，确认需整份本人视图和预览凭据。网关复核当前角色、服务点、另外三人和费用，再写独立持久记录。S7 可用独立提案编号和回执，不能将收到邀请视为入会。见[原服证据](evidence/client-phase-10/guild-research.md)。

原服可写范围由同一批专用网关启动时设置的 LRMM_SOCIAL_NAMES 控制，逗号分隔最多五个已授权角色名，每名 1–12 位 ASCII 字母数字。空项、非法字符、忽略大小写重名或超限时整份关闭。按精确原名匹配，不含账号密码。观察席位本身不授予公会权限。普通广播另需仅自有角色在线并明确设置 LRMM_LOCAL_CHAT=1，默认关闭。私聊用手动收件角色。协议、样例和离线复验见[聊天](evidence/client-phase-7/chat.md)、[队伍](evidence/client-phase-7/party.md)、[交易](evidence/client-phase-7/trade.md)。

## T1802 · 任务与资产

- [工会及送达](evidence/t1802-world/guild.md)按任务编号、角色、地图、当前对话和背包核对。141 的读碑只能显示阅读请求已发，直到贝乐交付核实。采集一次一份结果，既不自动续采也不把非目标成熟度相加。奖励分别核物品、口袋、经验和日志。
- [商店](evidence/t1802-world/towns.md)以本次目录、货位、数量及单价重新确认一笔。清单不批量扣款，清空清单不能撤销已发请求。关闭或切换目录不丢操作结果。[复活](evidence/t1802-world/revive.md)只对已核实的等级与税率报价。[合成](evidence/t1802-world/recipes.md)的随机结果与请求是否已确认分开记录。
- [宠物装备](evidence/t1802-world/pet-glasses.md)只取实际开放空格和服务器时长。[宠技](evidence/t1802-world/pet-skills.md)按当前等级、身份和代次选择，不能把普通攻击触发的效果算作手动施法。重登只核对，不补记上次请求。
- [长测摘要](evidence/t1802-world/world-loop.json)保留输入间隔、就绪状态、网页请求和分段性能。[网关抽样](evidence/t1802-world/zone-counts.json)单列发送与收到的计数。两者均不能替代资产和个人回执。

## T1801 · 桌面操作

默认单击与可选双击在每次按下、松开和最终动作前核对唯一目标。窗口失焦、目标换代和重叠均不得触发追击或拾取。火球术快捷格无存活目标时进入选怪，消耗这次地图点击，选择后仍须按确认。移动修订变化会使原预览失效。NPC 的选项仅绑定当次对话、请求和修订，正常重绘保留焦点，点击时重新核对可用性与未决。

桌面普通快捷药格可直接指向头像或场景中的队员加号。加号依照同代次队员的呈现位置绘制，重叠时隐藏，空白处取消且不分派攻击和移动。鼠标或多选时按 F 只进入指向，单选按 F 保留直用。限定原有药品清单与首堆，记录快捷格、编组、人物、宠物代次与物品前像，按下头像或加号时冻结收药者和属性，释放及写前复核。切图、失焦、Esc 和超时撤销指向。战斗中的主人与出战宠各用原先的提交约束。任何时候只发送一份，部分回执不重发。

普通宠物双击和指定槽拖放直接复用原提交路径。口袋移动、交换与详情预览保留确认。单击怪物只跟踪该次选择，最多 5 段，每段最多 6 格，切换战斗同时核对停攻请求和全队事件。NPC 单击只允许调用现有对话入口，复用 16 格位置约束，地图服资格仍由网关复核。重入不自动拾取。普通装备只在首次按下和提交时的整份前像均有效且候选槽空闲时直接穿上。脱下目的槽由服务器选择。上一段手动移动的传输、成员投影和目标都一致时才可采用 850 毫秒内的新点击。等待已接受的同次拾取后追击仅限明确点击的目标，最多 1.8 秒。无重试或自动选怪。


同一出战宠用药的扣量与数值可能分开发回。首个部分回执仍锁定该笔请求，350 ms 内若已收到确认，取消此次补读。仍未完成且连接、人物、入图和请求相符时，最多刷新一次。传输未知和冲突沿用即时核对。关闭、切换或刷新都不补发。相同目录条目按原货位绑定，展示序号为 slot 加一。

<a id="current-contract-index"></a>

## T1800 · 任务与战斗

- 本地 HTTP 的 `/api/quests/action`、`/api/quests/npc300-guidance` 和既有的 `/api/pets/revive/all` 允许 1 至 65536 字节。超限返回 JSON 413，其他普通操作仍小于 4096 字节。Origin、正文、领域前像和发送前校验保持。HTTP 成功不能证明游戏结果。
- 走到出口后最多额外观察 3000 毫秒，不补发移动。目标图、同一角色、相邻连接代次及入图代次、通行数据和主人移动资格必须匹配，无未决才报告到达。超时只结束观察。停止导航不撤销已发段。
- 快捷栏直用药水要求单选有效成员，绑定角色、当前连接、物品和操作回执，按服务器数量与属性更新显示结果。背包保持原开闭状态。迟到的 HTTP、重复按键或结果未知都不会派发第二次操作。
- 双击宠物只预览召唤或收回。收回预览绑定出战记录、连接与当前首空口袋，确认前如有变化需重新选择。收回请求只提交原有出战位和宠物前像，实际位置按服务器回执核对。
- 宠物资料以当前出战或口袋记录为准。形态转换或装备变化后 `stats_current` 不为真时，队伍卡和宠物窗口隐藏旧的 HP、MP 与上限，单项变化不能补全整组数值。口袋 `variant=1` 的核心即使保留正 HP 也要先复活。显示逻辑不改变操作许可或收据条件。
- 普通 NPC 打开对话只生成当前菜单。任务确认使用现有 `/api/quests/action`，校验角色、地图、NPC 实体、菜单版本及原文、完整任务与资产前像。发送前再次核对，写入后只认接收序号越过本次发送界线的回执。结果不完整不能从新入图或新请求号推断旧操作成功。
- 057 贝乐 250 的 138 接取选项 42 按任务更新确认，无额外对话。交付 52 还需经验、物品、署名对话与完成日志。138 已完成后，139 接取 62 需要任务 139 进行中与匹配对话。139 交付 72 要求恰好十张普通 4418、完整无出战的宠物口袋有空位、经验加 8000 不升级。发送前复核完整角色、逐槽资产与口袋修订，收据须含逐堆扣除、首空口袋 101 新记录、经验更新、139 完成和署名回复。结果残缺不可补发。017 埃克特 263、014 凌柏林 220 和 002 洛维德 217 使用 12 接、2 交，需要对应的日志与对话。物品 178、179、180 按持有判断，原脚本的加钱调用已注释。106 要求 104、105 均已完成。后续 296 会消耗全部三种圣物，未开放。
- Q 日志只投影当前角色、当前连接的完整任务表。1 表示进行中，2 表示已完成，其余状态待核对。静态目录只提供名称和世界或一般分类。原图不证明可接取、已获奖励或资产扣除。操作预览时收起图册。
- N 小地图的脚底点按世界像素投影为 `trunc(x*278/16384), trunc(y*139/8192)+68`。原始帧宽不能替代 278。提示按文件次序首命中，四条边均排除。地点文字、路线和现场实体分开，悬停不触发导航、选中或对话。
- 063 杂货商人 60 只在本图按普通商店流程读取真实目录。地标、原图、异图同名 NPC 均不能授予买卖权限。
- 主人技能 8 对移动怪要求主人权威静止、怪物报告两端均在八格内并绑定运动修订号。两端只用于发起尝试，射线、范围和结果由服务器判断。主人仍在已确认的移动段时仅能对静止目标使用已验证的范围校验。明确匹配且无相反证据的结果 0 标为拒绝，保留冷却。扣魔、命中或死亡证据矛盾仍要求恢复。结果未明不重试。
- 主人静止提示要求连接就绪、无移动发送或未决、角色代次和移动修订相符、画面停步、位置有效且不要求重入，服务器起止格都要等于画面当前格。该提示不参与任何操作授权。
- 地面同步提示不跨角色、地图或事件流。只在原地重入后按资源、位置、编号、类型和数量或核心状态核对新记录。不复用旧代次、选择和请求。重选与拾取是两个独立操作。

本索引以普通页面为准。历史驱动限额仅适用于对应驱动，旧租约和前像不得复用。

历史合同已完整移至[带稳定锚点的历史原文](CONTRACTS-HISTORY-20261211.md)。以下索引说明适用入口与覆盖关系；历史“当前/待实施/恢复推进”仅属于当时状态，不能据此登录、重放资产操作或否认后续已验事实。原文无删减，原始字节另存[阶段保全](evidence/stage-pause-20261211/original-documents/PINS.json)。

## T1799 角色与宠物成长

- Y 面板的四种基础属性沿用逐点选择和确认。完整提交前像与本人 BC03 核对，一次只接受对应请求的终态。攻击、命中和回避按 T821 计算，变化对比只取当前确认的前后值。经验用十进制无符号 64 位字符串，边界不一致时等等级同步。自然回复不会变成分配结果。
- 角色装备沿用独立穿、脱请求。静态配置增加 5904–5909，依次为装备槽 2、3、5、4、7/8、9/10。能力由网关据类型、等级和已核配置产生。仅取首个空候选，替换必须先单独脱下。位置未确认时可预览，提交前核主人静止，网关再核移动证明和战斗污染。穿脱等背包、装备、本人属性齐全。属性比较跨 HTTP 结束保留至匹配终态，不把旧结果归给新请求。
- 3709 沿用口袋宠物单件穿脱。目标要有实际开放的槽。穿戴按 85、4E、BC 确认，脱下按 85、BC、4C、BC 确认。剩余时长取实际读数。宠物记录的装备容量与已占数量分别处理。
- 核心在实际写入前重核掉落身份、代次、位置、口袋、战斗和未决条件。写入前的事件不能确认获取。满血和可出战状态分开读。升级提示允许 B8 和 BC 之间有一次同代、同级、等值的 B6 经验同步，后续按最新 HP/MP 投影，不覆盖服务器低值。
- 每段步行仍用当前碰撞和原版寻路，急弯前可缩短本段。chinchilla 经已有出口链到 023，终点 (98,196) 半径 2。synthesis 仅在 057，终点 (119,108) 半径 4。前者不绑定怪物，后者复用城内服务距离校验，均不代为攻击、对话或消费。选最近目标也不派发攻击。
- 合成的随机失败保留与拒绝和未确认的区别。仅当本次已确认失败、金币已观察、无新宠、主副槽各有对应移除证据时，结果区明确显示两只素材都已消失。预览不写入资产，目标槽号以后可能被别的宠物复用。
- 参见[本阶段任务](tasks/T1799-growth-loop.md)与[玩家步骤](GROWTH-LOOP.md)。此前的证据和操作边界按各自会话保留。

## T1798 地图战斗与技能

- battle-hud.js 读取当前活动成员、选择及代次，分离发送中、已下令和已观测命中。攻击可加入同一目标，跳过已有命令的成员。选择变化不会停止已发成员。同键换代失效，旧命中不确认新目标。停攻可能已发且未核时沿用会话保护，等待新入图，不重复发。停止也会撤掉宠物的支援，不能保证怪物停止反击。
- 位置入口在安全待机时调用已有 /api/resync，一代只请求一次。重入后重新选人和目标。火球走现有 /api/skill/fireball，绑定本人当前等级、MP、怪物身份和代次。Lv1耗15、距离≤8、共享冷却5500ms。99成功值与本人扣MP双证，6E和收益另核。收到部分事件时保持锁，有活跃事件流最多等350ms再核当前请求是否需刷新，未明不重发。0保留未生效及恢复记录，不能用历史99确认本次。
- 快捷栏给药需明确单选，实际受药人和物品源都要核。已确认主人普通攻击时允许普通药。收据后同步可能清空选择。技能8本次5SP额度已经用完，分配/施放/保存分开见[T1798](tasks/T1798-combat-loop.md)。

## 第一阶段产品约定 · T1794/T1796/T1797

- 普通攻击每成员单次请求；明确sent:true才结束提交等待，明确serverRejected只拒绝该次。未知结果保留sessionStorage最小epoch标记，同epoch同步/硬刷新不能解除；正常新epoch权威入图退役旧请求，绝不补旧成功。存储不可用时本页锁定并提示刷新前正常退出。
- 请求等待中的「取消后续攻击」只取消尚未发送成员，不假称取消已发攻击，也不并发发送stop。明确提交结束后的正常「停止攻击」沿原服务器移动取消协议。
- 「靠近目标（一段）」只复用当前成员正常native移动，最多6路径步/native上限8；当前目标身份/位置和成员在发送前复核。无自动攻击、自动循环或未知重发。数字是网页有限移动政策，不是服务器攻击距离。
- 普通5917零附加单件加入既有NPC90出售，base_price2750绑定T1797独立配置SHA，fresh9C仍决定倍率。须真实85清源与BE精确金币双证；357零价和未知ID不开放。1016及1034已取得代表实服成交双证；其他ID/附加/批量仍不扩张。

- 日常目的地`practice`在057/003/006沿原链前往023；023内部采用原XMP layer4南块内203,149/radius2地标。复用同有界native8/9、双C/T路径、全部出口屏蔽、状态/碰撞绑定和严格剩余距离下降；`at-practice`仅证明到地标附近，不确认怪物身份、掉落或攻击资格。到点后玩家重新选择当前参战宠物及怪物；无自动攻击/拾取。独立普通目的地023仍只到草原入口。
- 主人F键普通药使用独立`quickbarConsumableGate`：已确认的持续普通攻击本身不阻止用药；运动/攻击请求未决、经济锁、技能预览、唯一成员/当次代次、HP存活、源数量和冷却仍必须通过。宠物药保持现有独立前后端限制，不据主人门放宽。源数量与目标属性双证才确认；不以旧MP回执显示为新HP成功。

- 状态重建时world为空表示资产未知，不表示背包/宠物口袋为空：正常界面显示数量待确认，禁用操作并清旧选择；权威快照恢复后提示重新选择成员。宠物用药现有半证refresh、未知锁与双证规则不变，不自动恢复可发送目标。
- 1041宠208自然升级原B8→BC当前值回落忠实投影；客户端不丢弃低值或缓存高值。正常缺值用药BD+85与之后召回67/新1046六67另作有限证据，不能推导全局保存修复。

## 普通成长与当前召回恢复

|接口|当前有效约定与覆盖关系|
|---|---|
|单次成长、资产与运动|既有GrowthAssets/MotionLedger及run_growth_once。独立完整资产/运动、真实HTTP登记、结算和正常召回不可用bool替代；同entry最多三轮共享预算，checkpoint只来自已完整召回末态。普通023初始主人20/SP3或21/SP4，实际22/SP5后的停止不能伪装成新轮。 细节：[当前普通成长复用接口 · T1647 / T1668](CONTRACTS-HISTORY-20261211.md#contract-007)。|
|未发送目标观察|T1791覆盖旧“先before_attack预留再复核路径”的顺序。prepare_growth_attack在原5秒/51次窗口内完成选择/身份/完整recall_eligibility/最终native路径；只有空路径可继续观察，无候选走正常召回。身份/资产/意外HTTP或ARM仍停止；成功后唯一预留，ARM/dispatch另核。30相关离线通过，尚无新实服路径竞态验收。 细节：[T1791 攻击前有限目标观察（当前有效补充）](CONTRACTS-HISTORY-20261211.md#contract-001)。|
|完整末态复用|CompletedGrowthReference显式growth/bounded_growth/recall_only/recovery_only分开，精确六件已根审材料与哈希、尾包和释放。默认完整growth不接失败或活动宠；bounded_growth才支持已证前置普通移动及无攻击正常召回末轮；新66/六67必须严格核保存。 细节：[T1786 已完成无战斗回复参考（当前有效补充）](CONTRACTS-HISTORY-20261211.md#contract-002)。|
|无战斗自然回复|recovery_only=True仅023六口袋普通208 Lv20..22，不与prepared/recall_only/wounded/checkpoint混用。一次正常summon、最多240秒真实BD观察、正常recall；满值也不扫描攻击。T1785实际995已完成，保存由997确认；不关闭HPMP回退债。 细节：[T1784 无战斗回复范围（当前有效补充）](CONTRACTS-HISTORY-20261211.md#contract-003)。|
|未发送召回前像刷新|只在recall_only且未ARM/未HTTP/未dispatch时，以完整root原包资产运动证明接受同一源单调BD；最多三次正常UI重新准备。任何已发送/不确定请求不刷新、不重发。 细节：[T1778 未发送召回前像刷新（当前有效补充）](CONTRACTS-HISTORY-20261211.md#contract-004)。|
|升级通知与仅召回范围|BA四字节source0..3按真实actor采集，不当作B8/分点ACK。覆盖T1755仅BA03；旧961/986缺载荷不补造。recall_only主人20/SP3或21/SP4、普通208 Lv20..22活宠，只正常召回，不开战。覆盖T1734旧20..21宠范围。 细节：[T1773 升级通知与仅召回范围（当前有效）](CONTRACTS-HISTORY-20261211.md#contract-005)。|
|认证取消|仅正常取消自有无世界认证链，cleanup_only，不授权select/adopt；最多六次，原脱敏读取器与正常close不变。 细节：[T1769 自有认证取消清理（当前有效补充）](CONTRACTS-HISTORY-20261211.md#contract-006)。|

T1724 wounded023_growth的半血底线、主人满HP/宠满MP和全历史停止门仍有效；T1744在召唤后最多150秒等真实满HP/MP再攻击，超时正常召回。每批600秒/最多四段有界接近与三次攻击的既有限制不变。显式candidate_max_distance是验证选点政策，不是服务器攻击范围。

T1792/T1793是暂停前生成的**禁用离线候选**，没有runtime/租约/执行目录。其元数据仍有复制的旧标题，不能当实服接受结论；完整源和离线结果已保全，恢复时须重新审查并核新现场。不要直接运行旧--prepare/--execute。

## 产品与公共接口导航

下列链接保留对应协议、数据形状、范围及拒绝规则。产品实现/实服/恢复的当前状态只认FEATURES及具体任务根审；不从历史标题推断状态。

|系统|有效详情与覆盖关系|
|---|---|
|连接、硬刷新与代次|9290bbcb的迟到状态响应必须同时匹配连接代次与SSE流版本才更新时间；默认测试发现修复保留。加载/资产来源按CURRENT重新核实。 细节：[当前有效约定索引 · 2026-12-09恢复推进](CONTRACTS-HISTORY-20261211.md#contract-057)。|
|成员选择与移动|原八组与73/74子集；后续T1517右键框选、T1535 Shift、T1540/T1576/77位置桥继续适用；不造到达。 细节：[当前有效补充 · T1032八控制组与子集移动](CONTRACTS-HISTORY-20261211.md#contract-045)。|
|右键框选|有限原窗口几何与当前成员身份，沿正常选择与移动。 细节：[普通右键矩形成员选择 · T1517 当前接口](CONTRACTS-HISTORY-20261211.md#contract-017)。|
|Shift添加|共同选择快照和代际；不能以旧对象替代当前成员。 细节：[Shift 成员按钮添加 · T1535 当前接口](CONTRACTS-HISTORY-20261211.md#contract-016)。|
|普通party72位置|按原75已证目标建立新66预期；完整资产与写前候选另核。 细节：[普通party72位置桥与写前短候选 · T1576/77](CONTRACTS-HISTORY-20261211.md#contract-010)。|
|远端可见性尾|覆盖T1586单6C限制；仅逐包证实远端怪变化，不称尾后完整world或更改自有资产。 细节：[T1592 完成态远端可见性尾（覆盖T1586单6C范围）](CONTRACTS-HISTORY-20261211.md#contract-011)。|
|正常召唤拖放与攻击身份|复用正常召唤预览/API与目标资源/入场代次；不扩已占槽交换。 细节：[当前增量合同 · 召唤拖放与攻击目标身份](CONTRACTS-HISTORY-20261211.md#contract-014)。|
|首次战后位置桥|只适用其固定已核原证，不泛化成任意战后/回退豁免。 细节：[T1602 首次战后位置与已证经验桥](CONTRACTS-HISTORY-20261211.md#contract-008)。|
|等级提示与掉落声音|当前92宠身份、5F两个原u8标志；声音消费/静音/离线清理，不声称随机掉落或Windows已验。 细节：[T1600 当前战斗反馈接口](CONTRACTS-HISTORY-20261211.md#contract-009)。|
|057背景音乐|正常页与声音设置、生命周期；原999循环和Windows对照仍欠。 细节：[057 背景音乐首轮 · T1492 当前接口](CONTRACTS-HISTORY-20261211.md#contract-019)。|
|主人对宠强击/遮蔽|当前自有目标、原双证及代际；2/7的已验首次流程不重复。 细节：[主人遮蔽术到自有活动宠 · T1499 当前增量合同](CONTRACTS-HISTORY-20261211.md#contract-018)。|
|地图大地图表现|原版资源/显示边界继续，缺帧不猜补。 细节：[当前有效在建合同 · M 大地图](CONTRACTS-HISTORY-20261211.md#contract-021)。|
|主人4/9/10移动施法|覆盖旧仅C=T门；当前请求资格与目标关系、原MP/99/45范围独立。9/10学习及首次施放已发生，不以旧“待验”重放。 细节：[当前有效补充 · T970本人移动后4/9/10范围（覆盖旧仅C=T选择门）](CONTRACTS-HISTORY-20261211.md#contract-054)。|
|主人9移动怪|当前C/T与真实消息语义；死亡/伤害仍认服务器。 细节：[当前有效补充 · T1038技能9移动怪请求](CONTRACTS-HISTORY-20261211.md#contract-044)。|
|主人28/29|精确当前profile与互斥、45状态；29沿T978独立profile，不混用技能收据。 细节：[T961 当前速攻术28本人接口](CONTRACTS-HISTORY-20261211.md#contract-055)。|
|主人5/25|25消费与实际解除分开，宠状态未知保留；5是HP吸取，非金币盗窃，沿T995/T1003。 细节：[当前接口：主人25解毒术 · T1007（覆盖T999待实施状态）](CONTRACTS-HISTORY-20261211.md#contract-049)。|
|火球8|已有低级prepared模式和固定5级接口分开；slot2现Lv1/allocated5、SP0，1082首次低级实服确认。 细节：[T1611 当前火球实测驱动调用接口](CONTRACTS-HISTORY-20261211.md#contract-198)。|
|宠目标技能族|T917覆盖旧variant1资格，须存活variant0；T918/T925/926各精确等级/资源，原表现族白名单独立。 细节：[T917 生存状态勘误（覆盖以下T912历史variant约定）](CONTRACTS-HISTORY-20261211.md#contract-062)。|
|宠18另一自有宠|T1087覆盖旧本人-only范围，六字段目标、双代际和双证；历史主人目标/自目标/另一宠样本分列。 细节：[T1087另一自有活动宠目标（当前有效）](CONTRACTS-HISTORY-20261211.md#contract-197)。|
|角色成长与SP|普通单项原48→46/47，完整前像与未决锁；不为补证重复已分配点数。 细节：[T413–414 技能分配正常入口与会话](CONTRACTS-HISTORY-20261211.md#contract-139)。|
|普通NPC技能学习|沿原菜单/配置及费用权威结果；后续技能独立profile覆盖旧有限集，不自行扩规则。 细节：[T431–433 首个正常NPC技能学习（root协调，待实现/验收）](CONTRACTS-HISTORY-20261211.md#contract-142)。|
|NPC300任务|两阶段只开放已证路线/咨询；缺任务165/167不能冒充领取/完成。 细节：[当前有效补充 · T1068 强角色两阶段 NPC300 验收](CONTRACTS-HISTORY-20261211.md#contract-040)。|
|神树后续|原任务与回复、保护资产及不重发；其它分支仍待。 细节：[当前有效补充 · T1041 神树后续询问](CONTRACTS-HISTORY-20261211.md#contract-043)。|
|F单成员普通药|T1102覆盖已证延迟药F直用，完整源、公共间隔和当前唯一成员；物品族原规则不扩。 细节：[当前有效补充 · T1050 F键单成员普通用药](CONTRACTS-HISTORY-20261211.md#contract-042)。|
|全体口袋复活|原C7逐槽收费/复活无整体ACK，部分/未知切点独立；有限最高费门不称原客户端规则。 细节：[当前有效补充 · T1110 全体口袋复活（正常代表流程有限验收）](CONTRACTS-HISTORY-20261211.md#contract-038)。|
|宠物装备脱穿|普通4D/4F、完整源和原结果；不支持未经证实的占槽直接交换。 细节：[当前有效补充 · T1142 口袋宠物正常脱下（集成验收中）](CONTRACTS-HISTORY-20261211.md#contract-037)。|
|普通强化与共鸣|876–881沿各原type/effect/option与原包；T1217普通1018、T1244普通1027/9003槽2独立已证范围。 细节：[当前有效新增合同 · T1293 普通879精炼敏捷石](CONTRACTS-HISTORY-20261211.md#contract-031)。|
|807/808染发|不同物品的原颜色和耗用结果独立；不再重放已发生的染发以构造前像。 细节：[当前有效在建合同 · T1396普通808不同色染发](CONTRACTS-HISTORY-20261211.md#contract-025)。|
|背包与仓库|既有数量、金币和宠物仓库不同事务/原证，T511/519/523/524/530细节保留；未知经济操作只核对不重发。 细节：[T483/T489 当前仓库运行契约补充](CONTRACTS-HISTORY-20261211.md#contract-149)。|
|合成|原A0材料/结果/44/A3技巧，容量和生命有限修正规则分别见T668/675；随机须真实样本。 细节：[T655 root实际配置与执行开放](CONTRACTS-HISTORY-20261211.md#contract-169)。|
|NPC/资源/动作族|NPC命名空间与普通演员独立；T943两原图不扩NPC260服务，原表现包只接受各自精确family与当前权威收据。 细节：[T203/204 NPC资源命名空间](CONTRACTS-HISTORY-20261211.md#contract-111)。|
|Windows对照|用户已恢复桌面并关闭PowerShell；工具cgWindowNotFound保持为工具限制，无新原版样本，不记录解锁凭据。 细节：[当前有效在建合同 · T1411原Windows生命对照](CONTRACTS-HISTORY-20261211.md#contract-024)。|

## 授权、归属及恢复规则

原测试服虚拟资产使用授权保留为恢复后工作边界：普通自有移动、战斗、拾取、虚拟资产使用和关闭自有连接的恢复实验可按已核范围推进；不包含现实付费、删除/重置存档、改DB/服务器规则概率或GM、中断共享服务、联系无关玩家、对外发布。本阶段依本次用户授权推进，新鲜状态与独占操作权仍必需。

主agent独占账号/角色、网关和共享缓存。子交付只待验收，不能并发覆盖公共源；用户要求新子上下文gpt-6-astra/high，实际不可用须说明，不静默换模型。本轮三个指定模型离线子任务已交付，主agent顺序集成；当前仅主工作树，无额外任务树。

旧执行租约和PID只是历史证据，永不复用。恢复先核Git/进程来源/使用者/加载源缓存/离线和最新角色前像，再建立新有限租约；原active文件为不可改历史，released配对记录才表示已释放。根assets-manifest与共享缓存一致性不可省略。

证据清理须先核已停用、集成/补丁等价和独有成果保全；保留main/集成/用户分支、原失败/原包/源指纹、verified bundle与映射。不强制重置、不推送发布。此次没有删运行进程或未完成候选，完整保全见[阶段记录](evidence/stage-pause-20261211/README.md)。


### T1794 日常步行入口（所选往返已验，重复循环仍在验收）

`DailyRoute.edge/plan/valid`仅做023—006—003—057六条已证普通出口的fresh帧纯规划，不能发包。正常页面经同一`walkBoundedDestination`与`command`发送，每段native≤9步、候选前进≤8步；`command`内部可选validatePlan在trackPartyMove前拒绝漂移。停止/切图/连接变化不会续发或回放路段。新图必须正常同步后再次点击。边界、原据及离线检查见T1797 walking-navigation-proposal与T1794任务。


T1797增量：`edge('057','supply')`只定义普通道具商人附近的规划地标，`arrived(frame,edge)`仅判当前通行近点与原reported_near包络，`plan`可返回`at-service`；不携带历史NPC实体、不自动打开服务、不承诺NPC实际可用。全部出口对城内规划屏蔽。普通页面到达后必须重新选择当前可见商人并读取fresh目录。

共享walker在页面隐藏或完成渲染心跳超过5秒时停止未来段；5秒是本地可观察门，不是服务器RTT规则。已发段、pending、movingPost、unknown门与原动画保持，恢复不自动续走。原15秒等待界限未增加。网络栏把RTT与最近一次画面追赶事件分开标识；历史追赶值不能作为当前传输延迟。


T1797出售接近修正：普通057/NPC90出售沿用与购买相同的`reported_near(...,16)`整个运动包络；不再额外要求75的C=T。仍须当前motion_proof、非attack污染、position_valid、当前可走端点、完整NPC身份/位置、资产前像与写前重验。Stop不保证到达75，不能将等待或本地模拟到达当服务器新回执。原T372距离规则与本次冻结反例、71相关测试见[t1797-sale-movement](evidence/t1797-sale-movement/delivery.md)；1016fresh非C=T出售和1034两件战利品出售均已验。

T1796商店恢复文案：购买/出售本页显示来源独立绑定request_id/epoch/world，sync与clear清除；恢复的同epoch收据及其后SSE继续显示恢复记录。原未决/收据归属/双证规则不变，无自动重发。详[交付与边界](evidence/t1796-daily-ui-audit/shop-receipt05-handoff.md)。


T1797碰撞更新完成观察：仅日常walker允许合法同map/entry递增投影变化后继续观察原已发送段；不重发、不改共享trackPartyMove/moveProgress或战斗ownerEnvelope。须原HTTP成功、原request_id的全部参与者新75/76、正确generation/revision/target、主人同次move eligibility及本地全体到原终点齐全，才用新投影重新plan/read/valid。没有碰撞更新时仍走原moveProgress；同target成员缺新ACK时保守停止/超时，不能凭同坐标补证。5秒画面门、15秒确认门、unknown和取消保持。27离线对抗通过，新增实页行为待下一轮核验。

普通背包容量：正常页面80/80时禁止发起普通拾取并显示回城出售/整理提示，接近过程中和最终写前均再次检查；这是保守客户端策略，暂不尝试满包时的可能堆叠，不声称服务端一定不能堆叠。核心仍使用独立宠物口袋规则。已发送的拾取不因之后满包被重发或改写收据；释放空槽后需玩家重新发起。

重复死亡：新当前epoch的复活资格不再被同事件包含的旧prior_session终态回执遮蔽。只有有效旧epoch/同角色/终态历史收据且无当前flight/operation时可作为previousOperation展示；不能补记当前复活成功或解除unknown。旧session05冻结反例重放通过，真实正常同步恢复已观察，不为测试制造额外死亡。


同一liveEvent的面板刷新：源面板原paint及其资格/preview失效检查仍同步执行，仅抑制其重复展开全部兄弟面板；同一事件finally在原调用栈完成一次全组刷新。事件外按钮/HTTP/snapshot刷新保持原同步全组行为；不跨事件、不延迟到rAF、不合并或丢弃消息。unknown/当前收据/异常finally/嵌套事件与paint重入七类离线核验通过；减少重复调用不是卡顿根因或实页改善结论。
