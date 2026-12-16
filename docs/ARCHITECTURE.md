# 架构与代码归属

[任务簿](evidence/client-phase-9/quest-review.md#L471) 145 与 146 的冲突提示从原始日志派生。保留各自行与状态值，按当前背包更新注释。任务路线只跟踪进行中的记录，无可用交付目的地。

[技能选择](evidence/client-phase-8/skills.md#L646) `pet-target-ui.js` 在指针按下时记录三方位置版本，放开时复查。预览后再核对到确认时刻。其他宠物的独立移动不撤销本宠选择。

[靠近目标](evidence/client-phase-7/stage-acceptance.md#L707) 单段移动复用连续追击的出口检查。选中的编组和原生路线经 command 的提交前回调再核。地图导航、自由点击和攻击各走原入口。

[宠技选怪](evidence/client-phase-8/skills.md#L597) 名称、坐标和距离均来自本次扫描选中的同一实体。提示刷新不生成预览，不把格子写入步行导航。

[神树路线](evidence/client-phase-9/stage-acceptance.md#L1269) 使用 NPC 窗口已有任务判断，地图或窗口快照不同步时等待，不从按钮状态推断服务器权限。宠技选怪提示只保留失败时的页面上下文，后续绘制不修改当前目标。

[九 BQ](evidence/client-phase-9/stage-acceptance.md#L1226) 场景将当前主人运动和碰撞投影交给小地图。通行位随占位更新，坐标由移动记录决定。受阻提示没有写入或重试路径。

[九 BN](evidence/client-phase-9/stage-acceptance.md#L1167) 浏览器预览绑定当前主人位置记录和运动版本。操作组先撤下过期预览，再让其他面板读取锁。网关在取得写锁后复验自己的记录，不读取前端对象标识。

[八 BL](evidence/client-phase-8/stage-acceptance.md#L704) BattleHUD 在路线未改变时也识别移动提交和未决的转换。背包核位复用战斗区入口，穿脱确认还会独立检查当前连接。

[十 AX](evidence/client-phase-10/stage-acceptance.md#L949) 聊天和社交窗口按移动状态变化更新控件，在按下和释放时分别核对。私聊提示随字节数放在输入区，避免聊天状态的日志监听器记录每次步行。

[七 AQ、AR](evidence/client-phase-7/moving-peer.md) RemotePresence 对同代玩家重读当前对象，交换仍绑定起初选定的对象。SocialUI 在移动提示变化时才更新队伍及交易按钮，保留报价输入。点击时另行检查，连接层继续独立拦截。

[八 BJ](evidence/client-phase-8/gate-ready.md) 日常步行仍每 100 ms 检查当前段和等待出口。切图后新快照就绪可唤起本次检查并取消相应定时器。停止、隐藏、未决与错图仍由同一观察逻辑拦截。

[三宠入图](evidence/client-phase-8/pet-vitals.md#L40) 网关在接收时绑定入图代次，延迟投递保存该值。连接层先核快照及事件所属世界，再维护成员与等待槽。渲染逐槽读取当次入图投影。

[攻击动作](evidence/client-phase-7/combat.md#L110) 由出手者和最近目标关联。时间只控制播放长度。浮字有数量上限，不能用于追踪攻击归属。

[通行数据](evidence/client-phase-9/stage-acceptance.md#L1104) 静态地图与网关投影使用 MapCollision.bytes 校验长度和编码。两张纹理、寻路对象和属性视图均就绪后才更换当前地图。完整动态快照的代次优先级不变。

[九 BJ、BK](evidence/client-phase-9/quest-review.md#L423) 沃普只读对话走现有 NPC 会话。任务簿只按本人完整日志和背包投影。281 的 N0281 单独锁定来源，按 np028 与非零停顿标志复用 383 图集，不继承其服务。只有收费旅行状态机确认扣款、落地与戒指后才能结束本次核账。

[合成助手](evidence/client-phase-8/advanced.md#L92) 的本地选择由 PetSynthesisUI 校验。实体重现只清除失效选择，已发送的合成由原服务与持久记录继续管理。

[转让时限](evidence/client-phase-10/guild-research.md#L196) 由 GuildTransfer 在发送前重验双方和一次性凭据。社交面板分开计时，接任答复以网关时钟为准，核对预览包括网络往返。

[社交目标](evidence/client-phase-7/trade.md#L274)在 SocialUI 内按具体操作校验。保持远端场景的完整编号。交易页面只对照公开绑定，授权身份继续由网关核实。

[群技等待](evidence/client-phase-8/skills.md#L516)由 LiveConnection 管理一个兜底计时器。三种面板共用同一在途施法约束。连接关闭清表，触发时还须匹配请求和当前地图实例。

[区域技能](evidence/client-phase-8/skills.md#L496) 95 先判来源，再进本人技能确认或可见战报。旁观姿势复用动作 3 图集，生命周期由当前远端实例持有，换代即丢弃。

[八 AZ](evidence/client-phase-8/skills.md#L463) 各主人施法面板共用 skill-ui.js 的时钟和刷新调度。仅在施法资格与预览检查中读取，不改变背包、移动、普通攻击及宠物自己的时钟。

[女神圣物](evidence/client-phase-9/quest-review.md#L379)只在 quest-journal.js 的本人任务说明里计算。沿用当前背包快照和重绘，不缓存预测值，不新增任务或请求。

[群体抵挡](evidence/client-phase-8/skills.md#L426)从已加载的宠技资源取得 EF308 与普通 RGB555 绘制方法。群体昏迷与爆裂火焰各自维护播放位置和生命周期。共享资源不传递宠物身份、权限或技能记录。

[反击术](evidence/client-phase-8/skills.md#L391)共用原图与时间线。本地实例受私人回执驱动，旁观实例按公开事件绑定角色类型和入场代次，独立计时，不借用本地请求集合、音响或资产。

[七 AH](evidence/client-phase-7/trade.md#L198) 每个网关维护一份交易恢复文件。替换之前把已结束的旧记录按内容存入同目录。文件索引不含角色名，凭据仍属私有资产资料。只读审计按时间线区分交易。

[九 BD](evidence/client-phase-9/quest-review.md#L306) 日常路线与小地图共用城内目标。网关用人物实例和地图校验对话，前端显示返回的五档文本，沿用造型 48 的缓存。

[七 AG](evidence/client-phase-7/chat.md#L103) 仅由普通收件事件启动表情。ChatUI 校验当次出现标识，借用场景相机和现有渲染循环定位，最多 32 个节点，不接收点击。

[聊天表情](evidence/client-phase-7/chat.md#L76) 由本机原件编译图集和逐步样式。图册与原下拉框共用草稿校验，消息图案只按普通频道和完整短码选择。

**本段出口**　[九 BA、BB](evidence/client-phase-9/stage-acceptance.md#L998) 将备选出口追加到原标记表末尾。地图搜索保留原邻接顺序，步行上下文绑定实际出口，选门状态绑定玩家世界、连接、代次、地图与目的地。世界图仅列一次相邻图，小图突出所选门。

**公会仓库**　[柜台](../gateway/guild_store.py)持有本次独占访问，[存取](../gateway/guild_store_visit.py)只对已核准操作发送一次。[交接](../gateway/guild_delivery.py)分别持久化本人前像和回执。双方共享目录只含流程步骤、仓位和两个关联值，不提供身份或权限。先保存本人核账结果，再发布进度，最后记录本人解锁。两个目录之间没有跨文件事务，半途失败必须保留记录。会长的末次空仓记录仍保持冻结。双方末次记录落盘后，另一次会长登录在名单回包时重新核验资产和共享凭据，仅关闭本人的交接记录。[十 AZ](evidence/client-phase-10/events.md#L501) 验证了本机两个网关顺序接续，不具备全服托管能力。

[步行地标](../web/daily-route.js)只决定接近路线。[对话能力](../gateway/npc_policy.py)按人物资源、地图、坐标及本次出现代次复核。共享场景的路线文案与原服权限分别维护。接入 main 889a1420 时保留 world-scene.js 的提取和自研连接，新增提示仅位于 dailyRouteText。

[组队会话](../gateway/social_party_session.py)在发送前最后一次检查后才清初始答复提示。[公会页面](../web/social-ui.js)在当前入图范围内分别记住邀请发送进度和当前可显示的内容。刷新清空显示不能重开旧答复。怪物入场、主人来源和宠技目标分别按字段范围核对。

[组队](../gateway/social_party_session.py)按名单恢复权限。[交易](../gateway/player_trade.py)隔离迟到证据，保留交易前像。[战斗](../gateway/gameplay.py)区分怪物普攻未命中与本人效果。网页任务簿复用询问页的地形说明，NPC 对话同时检查当前入口和已收菜单。见[复验与边界](evidence/client-7-10-review.md)。

[仓库查询](../gateway/guild_store.py)负责核对独占、清单和归还。[存取预览](../gateway/guild_store_visit.py)把单次票绑定到人、会、名单、地图、柜员和资产前像。[核对记录](../gateway/guild_store_item.py)区分个人背包、公会清单与独立重登。原始记录只在本账号运行目录保存。公会页复用现有社交面板。

[任务交付](../web/quest-guild-late.js)复用背包扣除与奖励空间计算，导航不产生操作请求。[交易会话](../gateway/player_trade_session.py)沿用已封存的本人前像，通过只读差额计算向本人返回三个整数，不向页面传递原始账本。重登比较与双端复核均不改变锁。

[社交面板](../web/social-ui.js)把物品和金币各自的编辑状态绑定到报价按钮。公会邀请预览独立核对当前可见角色，已发送的操作继续等回执。[任务记录](../gateway/quest_action_journal.py)在重新打开时复用交付前像、首空位和原奖励定义。

[宠物正向技能](../web/pet-positive-ui.js)对三种目标统一复核发送时的施法宠。仅在原请求尚未决时保留已撤回宠物的未确认通知。[本端绘制](../web/pet-positive-presentation.js)区分主人和宠物受术。[旁观](../web/remote-presence.js)另核主人出现代次、模板和宠物实例，不借用个人回执。

[普通任务会话](../gateway/quest_action_session.py)在发送前复查后，交给[持久记录](../gateway/quest_action_journal.py)按角色槽、姓名和模板隔离。每账号在原运行目录保存最新前像、结果和有序摘要。写盘失败或结果未明时禁止续写，重启不推断到账。[任务面板](../web/quest-action-ui.js)分开呈现历史回执与当前事实。聊天与公会频道共用按住发送期间的草稿检查。

[动作 3](../web/low-fireball-presentation.js)由火球、自疗和群疗共用角色类型与当前图集的时序检查。特效、声音、回执和目标寿命仍各自处理。[远端场景](../web/remote-presence.js)只读自疗与遮蔽术的时间点。入图与出现代次失效时收回实例。[社交面板](../web/social-ui.js)独立校验交易对方和公会职级，不解除网关锁定。

[社交面板](../web/social-ui.js)在组队、会籍和仓库控件激活时分别核对发送状态、成员身份与名单。旧按钮失效不清网关未决。[任务簿](../web/quest-journal.js)按物品关联一到两个来源地区，同图可见数只读当前实体和地面实例。

[八 AE](evidence/client-phase-8/skills.md#L174) 由 [PetPositivePresentation](../web/pet-positive-presentation.js)复核技能、主人、两只出战宠的代次和槽位，再由世界绘制队列将特效排在目标宠之后。[远端展示](../web/remote-presence.js)靠可见实体绑定，不共享本人的回执或 MP。

[任务簿](../web/quest-journal.js)按完整任务日志取行，按背包取持有量，视野只影响同图怪物和地面物提示。[路线选择](../web/quest-action-ui.js)读取同一会话，复用旅行面板预览。查看任务、接取确认和移动分属不同操作。[队伍网关](../gateway/social_party_session.py)保留首份有效邀请，将答复绑定本次入图、邀请和当前同屏对象。收到第二份不替换、不排队，原版弹窗和网页行为见[七 T](evidence/client-phase-7/party.md#L120)。

[公会仓库](../gateway/guild_store.py)以当前连接、入图、名单版本及会员身份绑定单次等待。打开前落盘，收到清单后在原连接请求归还，遇占用不代为归还。持久记录只含作用域、进度和占用格数。[社交面板](../web/social-ui.js)复核成员、名单和占用数后接收本次明细。频道更新不能凭空恢复明细，权限失效时清除。详见[十 AD](evidence/client-phase-10/events.md#L265)。

[同屏角色](../web/remote-presence.js)检查主人、出战宠、目标和出现代次后，调用[宠技绘制](../web/pet-positive-presentation.js)创建静音的旁观实例。通过场景的 25 ms 步进播放宠物动作，主人绘制后叠加效果。宠物移动停止姿态，身份失效清理实例。本人操作确认、声音和效果状态保持独立。见[八 AB](evidence/client-phase-8/skills.md)。

[社交页面](../web/social-ui.js)中的 AnswerClock 每个邀请来源单独计时，按网关时钟和浏览器单调时间取较早的截止。到期只移除操作。网关写锁内另核。区域传送由[连接适配层](../gateway/region_travel.py)复用选择前检查生成菜单，普通 NPC 窗口只显示当前人物和等级允许的选项。页面没有原始包、连接标识或角色凭据。

[七 R](evidence/client-phase-7/trade.md) 的会合点由 daily-route 管理，沿用地图碰撞和编队步行，末段限一格。原服适配层对本人及对方当前段的四个端点独立核距。到达事件不能直接发出交换请求。

[十 AB](evidence/client-phase-10/guild-research.md) 将隔离公会的当前频道名单与建会发起人、管理行为分开。原服网关用完整名单、已核会号和本机授权范围决定频道权限，会员编号不传入网页。社交面板按同一角色、会名及名单版本更新。会籍失效时清空正文和草稿，保留无操作权限的只读视图适配。

[好友](evidence/client-phase-7/chat.md)请求排队时只占用请求号，取得写锁再检查邀请和实例。联系人答复只更新名单，保留同期的频道、消息和可见对象。[牧场](evidence/client-phase-9/art.md)用 GameplayUI 已选好的攻击步，主体绘制后由 RanchEffects 合成标记像素。首次绘制对应角色才加载带完整性校验的脚本，失败时仍画主体。

[公会仓库](evidence/client-phase-10/events.md)由 guild_store 在读取和归还前分别核当前连接、入图及会员名单。social-ui 只把同一次查询的仓库状态合入现有名单，保留期间收到的频道消息。撤权会使旧结果失效。[逐图核对](evidence/client-phase-9/coverage-delivery.tsv)只在离线工具中运行，网页不读取审计留档。

[凯利材料](evidence/client-phase-9/quest-review.md)只由当前完整任务列表和背包投影生成。选择保存在当前任务面板内，不改角色记录、不持久化、不调 NPC 接口。

[探险队](evidence/client-phase-10/events.md)按城镇标识、资源、出生格和代次分开。地图菜单只负责引路，npc_policy 只允许打开，npc-ui 复核说话人和禁用所有选择。共用同一图集不会扩大准入范围。

[职业任务](evidence/client-phase-9/profession.md)在现有任务窗口按角色、任务状态和快照生成说明。world-player 在导航状态改变时通知 npc-ui，不触发打开或代选。原服网关在申请和实际发送前分别核对导师与角色归属。页面只按能力和可观察状态提供选项。

[旁观宠技](evidence/client-phase-8/skills.md)在同一场景绘制。SkillArt 按可见宠物或本人能力加载固定资源，RemotePresence 按连接和入图代次维护旁观实例，PetFamilyPresentation 复用已校验的帧表。本人回执、声音和去重记录与旁观实例隔离。PetTargetUI 通过 world-player 的回调更新既有目标，未新增网关接口。

[神树问路](evidence/client-phase-9/tree-inquiry.md)由 npc_policy 校验脚本回复、请求和说话人，npc-ui 用当前地图与已登记路标生成预览。quest-journal 只消费已同步的任务行与背包投影。原版图按任务号加载，正文随背包和等级刷新。悬浮石与神树共用逐格校验，统计结果只用于显示。缺失或不合法的格位会让持有量显示为待同步。网关和网页均在已出现后续任务时拦截初次询问。

组队 HUD 共用 BattleHUD.createCard、paintCard 和 meter。卡片只处理文本与进度条，原服的选中代次、位置可信度、死亡状态、经验和手动核位仍由本线处理。自研服按自己的成员期和可见范围生成行。两条线沿用各自的连接和授权。

[野外对话](evidence/client-phase-9/waypoints.md)延用同一套日常路线与 NPC 面板。dailyRouteText 按本段进入的地图提示危险。npc-ui 核对地点及当前实体，网关 npc_policy 在发送前独立校验。日常路线不发送对话或选项。

[远端图块](evidence/client-phase-10/crowd.md)仅用于 AvatarRenderer.selectVisible。每名远端角色缓存当前图集和动作方向的一条透明图带，至多八种图块，共 262144 像素以内。切换选择时清空，失效或超限回退原图。使用软件画布提示保持半透明合成一致。本人 select、动作时间步、锚点和效果顺序不变。

[公会收件](evidence/client-phase-10/guild-research.md)由 gateway/guild_members.py 核会籍、完整名单和频道范围，guild_view.py 保持原收件资格检查。web/guild-view.js 显示查询时状态，social-ui.js 在同名单且入会操作状态一致时只更新消息和提示，保留中文输入法与草稿。手动刷新或换角时清空旧记录。

当远端角色表非空时，地面由 [MapObjectRenderer.drawBase](../web/map-object-renderer.js) 按目标画布保留一张不透明底图，左右各多 128 像素，上下各多 64 像素。相机按原贴图方式舍入。越界、地图、地砖数组、图集或尺寸更换后重铺。使用中的地砖和图集保持只读。失去上下文即失效。独行场景传 buffered=false，清除缓存并直接绘制，避免三宠切图首帧开销。没有文档、无法建立画布、单边超过 8192 或总计超过 3145728 像素时直接铺图。每张缓冲按四字节计至多 12 MiB，不含浏览器额外分配。保留 drawGround 供直绘和对照。遮挡物、玩家、宠物、特效与输入仍每帧处理，见[五页回放](evidence/client-phase-10/crowd.md)。

[七 C](evidence/client-phase-7/party.md) 的原服组队上限在 gateway/social_party.py，与解析、转让目标下标和邀请权限共用。web/social-ui.js 按当前连接的 capacity 显示人数。web/remote-presence.js 将名单版本绑定到远端角色右键目标，成员变化后按下时的选择不能沿用。队聊成员判断由网关执行。

[八 H](evidence/client-phase-8/stage-acceptance.md) 由网关的 pet_revive_price 约束等级和税率，standalone 提供仓库存取名单并在写入前再核。页面只读本次能力和报价，原服与自研服继续共用宠物栏。离线浏览器样本与实服观察工具分别保留。

## 普通合成的中断恢复

[合成执行](../gateway/pet_synthesis_execution_session.py)在发送锁内重核本次选择后，用 [SynthesisJournal](../gateway/pet_synthesis_journal.py) 持久化 pending。写前记录按独占账号运行目录和角色槽分开，保存角色身份、代次、查询、费用、完整受保护字段与宠物快照。每槽保留最近一笔，另存已用请求编号的摘要。文件采用 AtomicJSONStore 的原子替换、目录同步与旧内容比较，不能用空目录重启来绕过未决。

完整 A3、资产序列和技巧核验由原执行模型负责。断流、冲突、存储故障时禁止替玩家再次发送。重启只恢复历史和保护状态，旧记录不会补成新连接的成功回执。测试专用 HTTP 与事件流中断只存在于 tests/browser，普通网关没有对应开关。

## 地图、职业任务与公会

凯利克复用 DialogSession。KellyQuest 按角色保存接取、出示、交药三步前像，在发送锁中重验后写入，独立核对 42、A7 及交药时的 85。购买复用单行目录和余额同步。日志只依赖原服快照。新服接入须明确中断后的继续点。

特殊 NPC 仍走共用对话窗和 DialogSession。npc_policy 按资源、地图、原出生点和当次实体校验。莫纳斯的通用选择始终关闭。FareSession 单独核对出发地图、人物代次、菜单摘要、传送戒指和余额。五城报价绑定本次打开请求和各自选项，旧布迈收据沿用原格式。发送前持久化，落地后须同时匹配下一代地图、落点、余额和完整物品快照。未知结果冻结。体验道具只允许在同一 NPC 的完整首屏选分类。分类页不授予通用发奖权限。TrialGift 仅给显式指定的本机测试角色提供一项预览。提交前在发送锁内重验菜单、身份、位置、资产，先持久化再送出。A7 和背包增量允许乱序，合并核验后再显示到账。

- [覆盖生成器](../tools/client_world_coverage.py)从配置、门、网页登记和实走补记生成表。扩区需分别核碰撞、方向和到达。frontier 提供地点，daily-route 只规划当前图内的一次步行。过图后选择是否继续。
- [职业面板](../web/profession-ui.js)保存用户所见对话、角色、任务、背包、宠物版本、NPC 实例与坐标。网关按[任务链](../gateway/profession_chain.py)推导当步结果，[职业会话](../gateway/profession_session.py)核对前像、绑定请求、处理晚到状态。迪特首次接取将出战宠物前像和口袋容量分开校验，接取回执必须包含新宠。接取后仅 115 允许合成能手首屏回访。任务页从本次口袋与出战格分别计算进度，仅在重新登录后按唯一源宠与持久记录开放交付或领取预览。两阶段各自核对完整前像和资产变化。mentor_read 在请求前和发送锁内核对本人、日志与接触位置，普通 NPC 路径不允许写入。面板关闭不撤销扣料。旅行单独核对到达与费用。
- [社交分区](../web/social-ui.js)显示本人的入图公会概要。[建会适配器](../gateway/guild_charter.py)独立保存每位发起人确认前的资产、提案和结果。收到成功时仍按原入图状态显示，等待重新登录核对。切换角色或地图后重建，不从附近玩家的外观、头衔或队伍职务推导公会管理权限。[会员页](../gateway/guild_members.py)绑定完整名单与频道，[职务变更](../gateway/guild_duty.py)保存独立前像。[转让](../gateway/guild_transfer.py)、[申请和审批](../gateway/guild_admission.py)、[退会与移除](../gateway/guild_departure.py)共用本人入图和同图角色校验。各自保存操作前像，授权来自当次完整名单，数据变动后须重登核对。职级 1 和 4 均不授予会员权限。名单与频道不进入通用事件日志。会籍变动后本次登录不能再使用旧授权。后续 S7 需独立的会内名单版本和能力授权。

## 出战与施法

宠物栏与战斗栏共用 [PetUI.petStatus](../web/pet-ui.js)。当前值、上限来自本次入图的完整属性，位置可信度单独判断。追击写出后仅撤销仍为原代次和版本的旧静止位置，迟到的失效通知不会撤销后续移动。只有玩家主动核位才重新连接。见[跨图与撤销顺序](evidence/client-phase-8/pet-vitals.md)。

主人冷却从网关时钟换算，到期只刷新可用性。宠技按出战身份独立计时。群体中心在预览与确认时分别校验身份、位置和移动版本。远端技能广播只有能核实双方实例时进入旁观战报并短暂显示技能名。已观察的自疗及火球形状使用各自独立的旁观时间线，复用已校验的原件，绑定双方渲染对象。低阶火球的动作绑定施法者类型和当前外观的方向片段。动作和飞行、命中各自结束。广播不消费本端确认或改变本端余额、伤害、冷却。见[技能边界](evidence/client-phase-8/skills.md)。

## 原服多人和社交

一个网关只持有一种账号身份。网关启动时同时取得按账号和运行目录区分的本机独占锁，失败即停止。原服独有身份保留在 Python 会话。远端实体按地图、种类、实例和出现代次投影，远端宠物不进入自己的召唤栏。聊天、好友、队伍与交易分别读本账号快照和增量，私有内容不写通用事件日志。报价和未决凭据只在所属运行目录维护。

场景菜单见 `web/remote-presence.js`。聊天、好友、组队、交易共用现有窗口管理与输入焦点。原服差异留在 `gateway/` 和 `web/live-connection.js`。自研接线见[意图与可见范围](CONTRACTS.md)。[多端工具](../tests/browser/multiplayer_session.py)仅管理本次独立进程、上下文、操作测量和只读证据。

## T1802 · 按地图加载与服务权限

`tools/build_world.py` 的 `ALL_MAP_IDS` 按原有顺序合并 15 张基础图和 22 张扩展图，供全量构建、小地图和单图导出共用。`build_playable_maps.py` 默认只构建基础图，`--frontier` 单独构建扩展图。130 是新手图，没有普通步行出口。其余 36 张图有登记的步行路线，实服可玩范围另见[验收](evidence/t1802-world/stage-acceptance.md)。

- `tools/map-frontier.json` 与 `tools/build_daily_routes.py` 核对原始出口、落点区域和地标。浏览器用 `web/frontier.js` 加载当前地图依赖，`web/daily-route.js` 按有向出口逐图规划。碰撞、实际入图、服务对象和写操作各有前置。详见[路线与未验证出口](evidence/t1802-world/routes.md)。
- `web/quest-guild-late.js` 提供工会等任务的进度和路线，具体分支以当前 NPC、任务前像和服务端回执为准。商店清单只保留当前目录选择。物品、角色属性、宠物和金钱分别核收。角色装备与宠物装备按不同配置及包序校验。
- `web/gameplay-ui.js` 在移出视野后释放旧选择。迟到命中仍进日志，不能修改新目标。绘制可按帧合并，身份换代、回执、未决保护仍按顺序处理。性能口径与追击突发见[长测](evidence/t1802-world/stage-acceptance.md)。

## 桌面游戏视口

网页画布按视口逻辑像素重设大小，脚点相机和指针换算共用画布尺寸。experience.js 投影队伍、消息和连接等待，保留原有业务控件及请求。play-shell.js 管理左右前窗、常驻小图及模态地图。原始素材经 build_native_hud、build_native_entry、build_field_audio 校验后只在本机生成。

群体昏迷、治疗、爆裂火焰、宠物昏迷和大地之力的大型稀疏帧表由 skill-art.js 按入图和技能能力动态加载。主人与宠物能力更新分别校验版本，脚本路径固定。只有仍属当前会话的加载才可安装，原控制器校验后才可播放，离开角色或页面时释放。

场景地砖按等距投影的坐标和与差裁剪，保留 x 主序和物体的脚点遮挡。音乐包 v4 的选服、选角路径由原客户端程序和本地字节摘要核对，地图音乐由 map.sct 原行核对。选角曲编号为 0。选服与地图 057 的曲目字节相同，路径和生命周期分别处理。旧 v1 至 v3 包仍按原有范围校验。

商店打开时由 play-shell 将未拖动的背包放到对侧，仍由各服务保管目录、确认和回执。场景核位按钮只投影现有 battle-position 的状态。装备历史不因其他模块加锁重新进入消息区。NPC 位置提示引用 daily-route 已登记的地标，不改对话或选项。

## 第四阶段的运行路径

桌面窗口由 `play-shell.js` 管理焦点、快捷键、层级与拖动。收起面板保留业务模块中的资产预览和未决状态。队伍卡通过 `battle-hud.js` 投影角色、出战宠物和服务器经验区间，经验按十进制字符串转 BigInt，阈值尚未追上累计值时只提示等待同步。

`build_minimap_assets.py` 按基础地图和[扩展地图登记表](evidence/t1802-world/routes.md)校验原版 mm 帧和 SCT，生成本机图集与提示表。绘制时按当前世界、连接、地图与宠物代次投影脚底位置。底图不可用时回退到地形，隐藏原版提示。

`daily-route.js` 集中维护出口和地标。小地图标记与本图导航提示使用同一份名称和坐标。途经其他地图时只显示本段出口。地图注册、碰撞数据、当前角色快照和每段路径计划分别核对。静态路标不提供服务权限。切图后等待新快照，再由玩家选择下一段。队伍修订变化默认中断导航，仅连续且单一的出战宠物 HP 或 MP 增加允许重算下一段，仍检查当前位置、成员身份和发送条件。任务追踪从当前角色已同步的日志、背包和等级计算，不缓存击杀计数。

出口最后一段由 `world-player.js` 观察服务器切图。只在原导航、角色、地图、连接及有效通行数据一致时显示成功。仓库和瞬移能手共用路线坐标，打开服务仍需当前实体和业务校验。静止状态、地面列表和角色快照分别到达。

`quickbar-integration.js` 将按键用药交给既有主人或宠物操作。将操作与回执对应后在快捷栏显示结果。回执不依赖背包窗口可见性，旧连接或旧操作的消息不会覆盖下一次提示。

`quest-journal.js` 按服务器任务编号关联本地 QuestLog 目录。原图按需加载。角色、地图或事件流失效时清除选中项。预览置顶由窗口层处理，不改变任务请求或确认逻辑。

`quest_action_profile.py` 依当前 NPC 资源号和完整任务日志分派。工会 138、139 共用贝乐，女神任务 104 至 106 分别使用埃克特、凌柏林和洛维德。各意图只处理各自证据，通用会话负责实际发送前复核、回执归属和未决保护。详见[接口索引](CONTRACTS.md)。

| 目录 | 职责 |
|---|---|
| `web/` | 手写页面和 JavaScript：world-player 绘制/控制、navigation 选路/整数步进、live-connection 会话与SSE、gameplay-ui 战斗/背包投影。生成资源同目录但被 Git 忽略。 |
| `gateway/` | client 登录/选角/地图服交接；protocol 封包加解密；entry 入图解析；gameplay 战斗与物品解析；standalone 权威世界/HTTP动作；settings 本地配置。 |
| `tools/` | AN/INA/XMP/SCT 解析、图集/地图/物品构建、静帧渲染。只读取原文件。 |
| `scripts/` | 环境安装、本地配置和资源导入、SSH/网关启动、默认无联网测试。 |
| `tests/unit` | 无网络的协议、会话隔离和配置测试。 |
| `tests/assets` | 原资源格式、动作序列和地图规则验证。 |
| `tests/js` | 选路、宠物跟随、延迟追赶、原版采样轨迹和旧会话事件隔离。 |
| `tests/browser` | 离线页面回归与需显式执行的实服集成脚本。 |
| `tests/fixtures` | 已筛选的非认证协议包和原版运行轨迹，不包含持续抓包。 |
| `docs/evidence` | 2026-12-06 历史实测证据，保持原始字段/旧路径/旧源码指纹。迁移后的验证单独记录。 |
| `var/` | 本机当前日志、抓包、测试输出；全部忽略。 |

网页只能通过网关发送意图。网关验证当前 epoch、目标存在和动作条件后发真实协议；伤害、掉落、背包只随服务器消息更新。重登入图整体替换世界状态，旧目标、队列和迟到事件不能进入新会话。地图加载有独立 generation，避免异步贴图覆盖新地图。

当前网关仍继承 `bridge.py` 的 HTTP/SSE 与任务管理；该文件保留最初原客户端转发实验的代码，但 `scripts/start.sh` 只启动 standalone，不开启原客户端代理。后续可以把 HTTP/EventHub 拆出；本次迁移没有顺带重写已经验证的协议流程。

原始资源由本地配置指定，生成资源不依赖外部 CDN。运行中的账号凭据只在网关进程使用，不传给页面。当前只有本机回环 HTTP 入口；不提供公网用户注册、多租户或部署配置。
