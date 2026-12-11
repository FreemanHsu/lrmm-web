> 技术约定历史原文。有效入口及覆盖关系以CONTRACTS.md为准；旧实施状态、授权和“恢复推进”措辞不授权任何新操作。技术细节按新索引引用，原失败与原规则不删除。

<a id="contract-001"></a>
# T1791 攻击前有限目标观察（当前有效补充）

现有`fireball_growth_once.prepare_growth_attack`在原5秒/最多51次观察窗口内完成正常列表选择、当前身份、完整资产运动及最终native路径检查，期间仅使用recall_eligibility，不创建攻击预留。仅路径候选为空可继续当前窗口；最终候选身份变化、资产失败、意外HTTP/ARM仍停止。窗口内无目标返回None，原流程正常召回；只有返回已核候选后才建立唯一before_attack预留。已ARM/dispatch/HTTP后的原失败不重发规则保持，根写前与发送时路径守卫不变。见[tasks/T1791](tasks/T1791-unreserved-candidate-wait.md)。

<a id="contract-002"></a>
# T1786 已完成无战斗回复参考（当前有效补充）

`CompletedGrowthReference(...,flow='recovery_only')`仅接受根审成功的一次正常summon/被动回复/recall及全部recovery-only前缀证明，保留六项归档绑定、原包尾、正常关闭与严格新66/六67保存规则。与growth/bounded_growth/recall_only显式区分，不授予新的业务权限。见[tasks/T1786](tasks/T1786-completed-recovery-reference.md)。

<a id="contract-003"></a>
# T1784 无战斗回复范围（当前有效补充）

现有`fireball_growth_once.run_growth_once`、`GrowthAssets`、`MotionLedger`的`recovery_only=True`仅支持023六口袋普通208 Lv20..22活宠，不能与prepared/recall_only/wounded/checkpoint混用。一次正常summon→最多240秒原BD观察→正常recall，无目标扫描/攻击/结算/后续checkpoint；满值也不攻击。完整原包与不可抹去的伤害/下降历史、等值生命周期BC和所有保护资产守卫继续。默认成长及其150秒回复上限保持。见[tasks/T1784](tasks/T1784-passive-recovery-only.md)。

<a id="contract-004"></a>
# T1778 未发送召回前像刷新（当前有效补充）

`fireball_growth_once.recheck_unsent_recall(owned,current,body,dispatch=False)`仅可在root已经核租约、源、时限与scope之后、尚未ARM/UI动作时使用。只接受recall_only同一源的单调BD，并沿现full-assets/motion原包回调证明。成功记录后抛`UnsentRecallSourceChanged`，原pet_action最多三次完整正常UI准备；dispatch或任何已发送/不确定请求均不刷新。覆盖T1705“所有后续竞态都直接停止”中的这一已证未发送自然回复窄例外，不放宽其余严格源/HTTP/健康守卫。见[tasks/T1778](tasks/T1778-unsent-recall-refresh.md)。

<a id="contract-005"></a>
# T1773 升级通知与仅召回范围（当前有效）

`player_growth.level_alarm`接受原4B BA/source0..3，其中0..2为宠槽、u16为主人ID，3为主人域；仅采集/原包完整性验证，不增加任何资产或表现支持声明。旧`player_level_alarm`保持仅3。T1755仅BA03采集范围由本补充覆盖，原961/986缺包不回填。`recall_only`普通208活动0等级上限仅从21扩到22，所有真实字段/生命/非战斗/保存守卫保持；不改变成长健康门。见[tasks/T1773](tasks/T1773-level-alarm-recall22.md)。

<a id="contract-006"></a>
# T1769 自有认证取消清理（当前有效补充）

`tests/browser/owned_auth_cancel.cancel_boundary(initial,current,requests,rows)`仅证明正常取消自有无世界认证连接，最多六次连续原认证链；沿既有脱敏2MiB读取器，不接收凭据。返回cleanup_only=true、character_selection_authorized=false、earlier_close_observations_complete=false。不得用于select/adopt或写入其known边界。旧T1033选角限制保持；仍由原页面disconnect和正常close验证实际完成。见[tasks/T1769](tasks/T1769-owned-auth-cleanup.md)。

<a id="contract-007"></a>
# 当前普通成长复用接口 · T1647 / T1668

`tests/browser/fireball_growth_assets.py`、`fireball_growth_motion.py`、`fireball_growth_motion_ledger.py`、`fireball_growth_once.py`承接实际923所用单次完整流程；只清理原var导入与EXTRA路径，候选观察沿已验5秒/100ms。默认六口袋，显式prepared_active仅接受完整已证活动208；独立资产与运动证据不可用bool替代，实际HTTP登记后才校响应。正常段无认证/重登/经济/技能能力，默认禁用，root须明确复核开启并提供来源、独占权和完整回调。

一次段最多summon/attack/recall各一，未知不重发；当前目标原身份、原75/76、伤害/死亡/双B6与完整结算、UI idle和原召回链均保留。`test_fireball_growth_actual_replay.py`以归档921和923实际记录验公共模块集成，初始entry锚点复用此前独立审核；不是新实服。同entry多轮使用显式GrowthAssets.from_checkpoint与MotionLedger.from_checkpoint，必须是实际已完整正常召回的同entry末边界；cycle_index0..2原地保存每轮结果，checkpoint只后续六口袋轮可用。默认单次权限不变。完整批次root总预算与实际验收见[T1656](tasks/T1656-bounded-growth-cycles.md)，T1656实际925同连接三轮两次结算/三召回通过，根T1659逐轮checkpoint与共享预算全证明重算核同，正常926关闭；这不授权重放旧请求或把最新前像退回923。

T1688修正成长运动证明的召唤种子：完整已证普通75可保留主人C≠T，必须沿生产种子取C并保留`owner_projection/position_valid=False`；不能填成T或静止。原主人valid/noresync/无combat、完整route前缀与localidle外部前件保持，成长段内仍不允许新owner75。见[evidence](evidence/t1688-summon-after-owner-move/ROOT-REVIEW.md)。

T1705召唤/召回完整source在正常panel/select/preview之后重新读取与保存，再经同一完整资产/运动回调及arm/dispatch严格核对。UI前观察另保留；后续竞态仍拒绝，不能通过补写body或自动重试绕过。真实939原失败未改，修复后尚无新实际召回。见[T1703/T1705](tasks/T1703-first-map023-growth.md)。

T1734覆盖T1708/T1715仅召回入口的旧固定Lv20/HP180..182/MP58范围。`recall_only=True`仍仅与`prepared_active=True/map_id='023'`组合，主人20/SP3/fullHP；活动0普通208允许实际20..21级，14stats全部真整数、0<HP<=maxHP、0<=MP<=maxMP及完整五口袋。该范围只允许一次正常recall，零目标扫描/召唤/攻击；不能派生成长checkpoint。低生命不再套战斗半血门，但同entry只允许HP/MP单调BD，拒任何新增XP/B8/SP、ownerBC、真实owned伤害/死亡，后来恢复也不豁免。7B/7C/6E按实际kind+owner entity ID识别自有角色/宠物，不使用存储slot当战斗ID。T1715的confirmed召回区间内、53前唯一等值BC继续严格核全部14stats/synergy；其他完整资产/原包/SSE/运动/HTTP守卫不变。独立严格fresh桥必须先核新67原值，范围门不代替保存证明；默认003、prepared普通成长、wounded023成长健康史不变。历史T1711实际942召回证明逐值重放保持；本次21/75/17完整召回检查仍为合成，真实仅召回另验。见[T1734](tasks/T1734-living-recall-scope.md)。

T1744收紧显式`wounded023_growth=True`的开战时机：既有正常召唤完成后，只读当前状态并逐次沿原完整资产/运动/健康历史证明，最多150秒等活动宠HP/MP回满；原raw才是回复来源，不发送治疗/攻击/移动。迟到满值不授权攻击；限时未满则跳过扫描与攻击，沿正常recall结束本轮，root停止后续轮次。验证异常直接原错误退出，不发业务补救。root新轮次在六口袋时及summon arm/dispatch均要求执行elapsed<360秒、真实租约余量>=240秒；原570秒业务门/600秒总门不放宽。默认003/普通023、recall_only保持。此为有限验收驱动的保守等待，不是游戏召回规则或生命问题修复；实际955已逐次核原BD等待回满再完成一轮，959已完成三轮；955第二轮派发前拒绝未发保持，不以后续通过抹去原失败。

T1755补充：原1707 `player_level_alarm`仅接受BA/03/4B，返回裸actor身份，不是自身B8等级或加点ACK。网关在显式capture_packets时保留其原包；不认识的形状只保留opcode/长度诊断，既有业务守卫继续执行。成长RX闭合门不豁免BA，原961缺包仍为缺包；新严格有效BA无资产投影。原表现资源/UI仍待。recall_only主人范围覆盖T1734固定20/SP3为20/SP3或21/SP4，仍仅一次正常recall、零战斗、完整严格保存，宠物范围与其它门不变。见[T1755](tasks/T1755-level-alarm-capture.md)。

T1753 `slot2_completed_growth_reference.CompletedGrowthReference(config)`只复用已根验收、零主人移动、1..3轮完整单次攻击与正常召回的023六口袋末态。调用者显式固定report/raw/执行源archive/root-audit/replay/released六文件和SHA、原在线/关闭epoch、接受状态；不寻找“最新”。完整历史资产/motion逐项重放结果与原报告、实际HTTP/recall/尾包/正常关闭绑定；新入图仍核原66完整主人和六67完整120B、库存时效等，不让后来的BD掩盖保存回退。不接部分失败、活动宠或移动后位置例外，这些仍走已有专用桥。

历史依赖边界：只重新核这六件接受材料；此前根审已核的更早opaque archive保留其记录与SHA，不递归重读它们，不声称重新执行全部祖先代码。当前执行依赖另由root完整来源封存。接口无认证、HTTP或游戏权限，`compare_fresh`本身不授权操作；两批真实历史复核和未来合成入口测试均不等于新的实服保存。见[T1753](tasks/T1753-completed-growth-reference.md)。

T1759扩展T1753的同一比较接口：显式`flow='recall_only'`可引用根已验一次正常recall、零summon/attack/move的六口袋末态；默认仍为完整growth。必须精确四HTTP、实际recall原包/最后complete证明、全资产/motion和正常释放，不能从失败末态推断该模式。新保存比较完全复用原66/六67/时效守卫。已用实际964已验召回原证及946/959成长原证复核，模式互换拒绝；未来入口仍是合成。原961缺BA债不会进入新记录或被消除。

T1761/1765补充覆盖完成态仅零移动限制：`candidate_for(max_distance=None)`默认原逻辑不变，显式1..24同时限制怪物C/T至本地/报告宠位置；root arm/dispatch与`run_growth_once(candidate_max_distance=...)`一致。是测试选点，不改变服务器攻击规则。`CompletedGrowthReference(flow='bounded_growth')`才允许0..4前置普通移动、最多三完整周期，最后周期可以因无目标/回复限时正常召回且零攻击；所有已发攻击仍须完整结算。重放原Route023Assets/双写前/最后75/正常召回/完整资产motion和root原journal边界绑定；只有已证最后75目标可作为未来新66的严格预期副本，原缓存cell不改、不声明已到达。默认growth仍每轮一次完整attack且零owner移动，recall_only仍仅正常召回。实际970原证与21项离线检查见[T1765](tasks/T1765-bounded-completion-reference.md)，新保存实测另验。

T1724 `wounded023_growth=False`覆盖此前“023初始/每轮宠必须满HP”的可选范围：只在显式023六口袋成长、非prepared/非recall_only时可设true；当前宠真整数HP必须高于原半血底线且不越max，主人满HP/宠满MP仍要求。from_checkpoint只能继承同模式，不重置600秒起点；原owner首伤/宠曾半血或死亡/未决的历史停止门不变，MotionLedger无需变化。只是已有验证健康边界的复用，不是新游戏规则。默认003/普通023与仅召回保持；严格新67保存比较不放宽。见[T1724](tasks/T1724-wounded023-growth.md)。

<a id="contract-008"></a>
# T1602 首次战后位置与已证经验桥

[T1602](tasks/T1602-completed-attack-reentry.md)：CompletedOwnerPetAssets新增互斥owner_attack_move，仅已审907固定完整输入且重算证明；原自动75目标42,198/已证B6到新67八字节XP严格比较。非空旧combat保留，单78尾窄核，原全资产/生命债不放宽，后续recover不带例外。默认与旧两位置族保持；不是新实服或保存结论。

<a id="contract-009"></a>
# T1600 当前战斗反馈接口

[T1600](tasks/T1600-battle-feedback.md)：独立battle_feedback事件携当前entry与嵌套feedback；92仅当前活动宠提示，5F仅两个原u8的159/51音效选择，绝不添加资产或代替收据。原合法短包精确捕获，坏形只opcode/bytes；页面当前流/epoch/entry/宠代次门和静音/迟Audio/BFCache清理。覆盖此前未支持两opcode的状态；907历史payload仍缺失。

<a id="contract-010"></a>
# 普通party72位置桥与写前短候选 · T1576/77

<a id="contract-011"></a>
## T1592 完成态远端可见性尾（覆盖T1586单6C范围）

无combat目标/事件、pending空、online/ready/connected完成态，仅kind4的6A/6B/6C/6D/78按原20/20/26/3/12B解析，运动/离开须已知怪。原raw与明确可见性子投影保留，owner/pets仍仅原天然BC/BD更新；不重建完整world/效果或声明保存。owned75/76/77、战斗、其它类型/未知仍拒。T1593初始fresh可有界重新GET真实snapshot等待生命周期前缀核同，不能改旧snapshot、raw或重试业务。证据t1592-remote-tail-readiness。

T1668显式023接口覆盖旧003硬编码范围描述，默认003不变；`map_id='023'`仅当前197/六口袋准备，贯穿GrowthAssets、MotionLedger、GrowthBudget与run_growth_once，checkpoint继承map。root arm/dispatch同用candidate_for('023')。map113的023单程模式强制完整asset_check，独立CLI不能认证；T1666的Route023Assets已接完整原包/资产守卫，默认023终点不可动，显式allow_terminal_interior仅普通内侧，共用140/1800；它不承担认证，实测另验，不由合成控制桩授权。见[T1668](tasks/T1668-map023-growth-integration.md)。T1675仅023模式允许每图最多一次单owner规划侧移，要求首步原双路径及预测第二段严格进度；预测不发送，实际下一步重新读当前状态，原140/1800不变，见[T1675](tasks/T1675-bounded-route-detour.md)。

T1684 `approach_visible_monster(..., resources=None)`默认保持；显式非空唯一真int tuple只筛当前实体（023用`(197,)`），原24格/17点goal/双native及最多4普通步不变。hint不能作为攻击绑定，无合格当前实体/路径零移动。见[evidence](evidence/t1684-current-monster-approach/ROOT-REVIEW.md)。

T1694新增显式`max_path_points=17`，仅17/33两种总A*目标预算；默认17的实际JS不变。33允许现有四段walker接近较绕的当前怪物，逐段maxSteps8/native9、双native17/49、内侧门和24格实体范围均保持，不保证后续段可达。见[evidence](evidence/t1694-bounded-approach-goal/ROOT-REVIEW.md)。

<a id="contract-012"></a>
## T1589 完成态地图范围（当前有效）

公共owner_pet_asset_scope/reentry复用冻结纯库，资产范围仅057/003，原66地图及完整保护字段仍核同。owner_pet_positive_target新增map_id默认057；所有现施法默认保持057。CompletedOwnerPetAssets._adopt明确completed=True，使只读已完成结果桥可用于003；该模式observe必须cast=None，不能授权新施法。替代旧公共helper对var1413/1417直接导入；历史var与执行证据不改。来源t1589-completed-map-scope。

<a id="contract-013"></a>
## T1586 完成态外部怪物尾（当前有效）

现owner_pet_positive_assets.tail_proof除原BC/BD外仅允许无combat目标/事件、pending空、online/ready的精确26B kind4 6C，经原entity_entry解析，完整保留raw与remote_monster_entry观察。自有owner/pets不变，不构造新after或称完整场景/保存。其他REMOTE/owned75/76/未知仍拒；旧自然尾接口保持。来源t1582-normal-gate003。

`CompletedOwnerPetAssets(..., owner_party_move=None)`与旧owner_move互斥，仅首次bridge核最后一条实际party72、HTTP200、原request及四75/76/完整wire、原前后代次计数和无后续运动，内部expected cell取已证目标；实际新66必须严格核同，不伪造local或HTTP reply。旧默认/原member族/后续recover不变。`test_fireball_live.walk(..., candidate_guard=None)`默认不变；显式过滤只在写前按8→1选择正常PLAN，同options/body一次command，全拒或已发失败均不补发。原SAFE_MOVE仍完整保留，见[evidence](evidence/t1576-party-continuation-helpers/ROOT-REVIEW.md)。T1571五段真实移动/路径拒绝保留，新接续未验。

<a id="contract-014"></a>
# 当前增量合同 · 召唤拖放与攻击目标身份

[T1550](tasks/T1550-pet-summon-drag-contract.md)：口袋拖到空出战槽仅预览，确认复用原召唤API/完整收据；当前满三宠保持。T1552已根集成，T1553正常Chrome26及旧口袋21有限通过；真实手势/合成权威分列，未新增实服召唤。

[T1551](tasks/T1551-attack-target-generation-contract.md)：普通攻击新增必填expected_target两键resource/entry_generation；正常页全成员固定同一身份，request_lock内与真实socket写门均核目标存活和代次。覆盖旧仅target key接口；旧缺字段请求拒绝，历史证据不改。已接源码及185相关Python/10选择攻击和40旧攻击UI检查，T1562修正写后同身份正常死亡应正常结束、不重连或重设战斗目标，write前存活门不变；603相关检查通过。T1559曾加载4c76acfd；T1593真实907已有正常双发送/单pet结果，主人hit未见，原failed与载荷缺失限制保留。当前部署见CURRENT。

<a id="contract-015"></a>
# 完成移动后零业务位置桥 · T1540

[T1540](tasks/T1540-completed-movement-position-bridge.md)：公共纯compare/CompletedOwnerPetAssets新增默认None的owner_move。只初次bridge核完整既有移动proof及四local完成、无后续运动，内部expected cell取已证目标后严格比较真实新66；原snapshot/MP不改。默认None与后续recover保持旧严格位置，非完整保存声明。T1542实际895新66位置核同旧893已证目标，经root/T1544独核；三POST无resync，正常offline896/released，原宠MP−51回退债保留。

<a id="contract-016"></a>
# Shift 成员按钮添加 · T1535 当前接口

[T1535](tasks/T1535-shift-member-add.md)：addMember(expected,member)复用T1517完整snapshot/当前slot-generation；未选目标原子并集，已选幂等保持all/组/revision。正常纯Shift主按钮click只增加选择、零游戏请求；双Shift为网页兼容，原证仅左Shift。场景hover/右键修饰不放宽。

<a id="contract-017"></a>
# 普通右键矩形成员选择 · T1517 当前接口

[T1517](tasks/T1517-member-marquee-contract.md)：MemberSelectionUI.applyMembers严格匹配完整当前snapshot，矩形纯点算法与无DOM手势控制器复用当前选择源。root正常右键零游戏请求、不走pick/旧camera；只有下一明确左键走既有成员移动。首批非空替换/空框保留是网页适配，不宣称原像素hover或条件全选已实现。全部候选静止，epoch/entry/成员代次/revision/位置/camera及连接代次变化取消；busy含宠物穿脱装备，左右混键清旧drag。T1525原反例与修后有限证明保留；T1530 02实际四成员893→894已根审，原75/76确认与local reached分列，未宣称服务器到达/保存/原hover完整。

<a id="contract-018"></a>
# 主人遮蔽术到自有活动宠 · T1499 当前增量合同

[T1499](tasks/T1499-owner-pet-shield-contract.md)覆盖T1468的“仅2lv7”范围，新增且只新增7lv5→同owner活动宠。原2默认/profile/单能力/自用/快捷栏保持；新的有界capabilities数组与同API expected.skill/level表达两个精确组合。新7固定50MP/8格/共享7000ms CD，duration6500/effect5仅来源，不要求宠45/BC或展示增益倒计时。T1500模型/T1501会话/T1502 I选择已根集成；私有sender/可信provider/完整资产/driver由T1503统一接线，发送前profile匹配已补。T1503默认整命令与T1506独审已完成；T1507加载7b81d87c，T1509实际888唯一50MP+99、同entry刷新零重发、正常889退出/root释放。T1512实际独审有限接受；T1516零业务890→891恢复/892退出及T1518独审已有限完成，活动宠MP回退仍实样再现，保存另待，不能从消费收据推出宠增益。原880→882MP与活动宠生命债保留。

<a id="contract-019"></a>
# 057 背景音乐首轮 · T1492 当前接口

[T1492](tasks/T1492-map057-bgm-integration.md)：MapBGMUI只读sync(state,generation)/clear/destroy，固定057→原101字节，不发游戏请求。独立开关/0..130音量、实际播放后状态、结束或拒绝后手动重播；不猜原999循环。pagehide必须destroy，返回时重建UI并复用既有唯一pageshow权威刷新，禁止额外attach。其它非online/换图可复用clear；旧事件和promise不能恢复旧Audio。T1483构建、T1491完整构建/manifest导入、T1493 UI及T1495独审已根集成；18正常Chrome检查用合成地图，真实MP3解码和测试加速自然结束，T1509另已核真实888首段rate1播放；未证完整实服音轨/Windows/原音速听感。

<a id="contract-020"></a>
# 当前有效在建合同 · 主人强击术到自有出战宠

[T1468](tasks/T1468-owner-pet-positive-contract.md)只固定2lv7→当前自有活动宠，60MP/8格/主人共享4500ms CD。原T1466证宠分支无可要求的45/BC；主人相邻MP与匹配99最多result_observed，effect_observed=false，不伪造持续/倒计时/恢复证明。沿PetHeal主人链、独立I目标入口，旧self与快捷栏2不变。T1469纯模型、T1470会话、T1471 UI已根集成；T1472正常Chrome14检查与旧技能互斥检查通过，T1474实际锁内历史ID与RX分派复核完成。T1477按有限合同完成实际880唯一cast/915→855+99、同entry刷新及正常offline881，root操作权已释放；T1489已完成零业务恢复，不能重放已完成技能或借历史补ACK。

[T1489](tasks/T1489-owner-pet-completed-recovery.md)已完成884→885零业务恢复，T1494独审607原源/138RX/七完整快照/真实认证及offline886 released；不覆盖原880→882差异。T1484原882重登失败与T1486独审不覆盖旧守卫：880尾MP877→新66 899缺同次owner包解释，完整跨entry验证仍false。T1489已单独使用已证882末完整与真实三条宠BD尾，严格新66主人等尾MP915；不得重施放、合成完整快照或清旧差异。T1487只证基础回复22的静态可能机制，未证明本次因果。
<a id="contract-021"></a>
# 当前有效在建合同 · M 大地图

[T1462](tasks/T1462-world-map-integration.md)接T1457已证原中文et009底图、原SCT地图区域坐标与M开合。独立WorldMapUI只读当前完整状态，原生modal隔离场景输入；无游戏请求或传送。原箭头frame1缺失单列欠项，本批标记明确网页适配，不冒称原像素。T1460构建和T1461 UI已由root T1462顺序集成，正常Chrome19与旧面板小地图19通过；T1463有限独审无阻断。开图同步释放旧场景pointer capture；区域显示不控制服务器时钟或已有移动。原Windows箭头仍欠。

<a id="contract-022"></a>
# 当前有效在建合同 · 遮蔽术7一级原表现

[T1452](tasks/T1452-shield-seven-level-one-presentation.md)仅接已具真实施放/恢复/所选保存前件的7lv1原ef180/0096有限表现，已根审接线及隔离正常Chrome验收；旧3lv5 ef270/0091保持。只消费当前确认三证，不重播历史或改权威效果；实际entry_generation、显式25ms逻辑步、单after-body pass、750ms姿态、1450ms归首帧/1475ms清理，原0096播放独立。死亡清全部音画；未开始的迟音频在逻辑完成后失效。缓存和完整构建已接，Windows对照另欠。

<a id="contract-023"></a>
# 当前有效在建合同 · 首次学习7

[T1422](tasks/T1422-first-learning-seven.md)将slot2一次普通返城前件与单7学习分别封存验收；T1420/T1421仅扩现完整3路径为显式3/7，旧默认保持。现已真实返城057及单7学习、恢复/关闭，T1426/T1427独审与T1428所选保存完成；后续T1433已实际唯一分配5SP及7lv1本人施放/真实结束，原BC校验失败和正常关闭保留；T1442仅承认真实结束紧随的完整同值owner33B BC，不能解释新生命变化。T1444已实际完成态零业务876/877恢复/刷新/正常关闭，T1448独审及T1449完整六技能/GP/SP所选保存核同；不重放返城/学习/分点/施放或已完成3/4/8/9。T1432确认原预览/成功摘要金币显示正确，root初读误判不作为产品缺陷。

<!-- T1418 latest partial continuation: original failed862/close863 preserved; active0 cannot replay. -->
当前T1418接续合同见[tasks/T1418-native-partial-continuation.md](tasks/T1418-native-partial-continuation.md)：T1411初次543与T1418实际866剩余两召均已确认并released；禁止重放。native零连接停止，未取得样本。原实验时限结束，后续须另立三活动前像/真实时窗的有限接续，不得伪造native关闭前件。原完整原包/未知停止与生命欠项保持。

<a id="contract-024"></a>
# 当前有效在建合同 · T1411原Windows生命对照

[T1411](tasks/T1411-native-vital-comparison.md)限定网页完整资产准备→原Windows A自然样本/正常退出→唯一B重入→网页全资产补核收尾；复用T1350被动白名单，零药/战斗/移动/经济，不把旧阈值或退出TX猜测当证据。T1408运行前件已fresh核，当前尚未开始采样。T1410建议的完整停止条件作为该合同依据。

<a id="contract-025"></a>
# 当前有效在建合同 · T1396普通808不同色染发

[T1396](tasks/T1396-dye808-shared-contract.md)与[T1400根执行](tasks/T1400-dye808-root-flow.md)限定slot2在111普通取得808后23017→22176；300秒/12段/一购一用/一次完成态恢复，实际当前9C报价和动态新源槽。T1394当前27列配置已核同，T1397/1398/1399已顺序集成；T1400实际单购100GP/新源13、唯一22176染色、860恢复/861退出，T1404独审与T1405所选24列保存均有限完成，验收见[T1409](tasks/T1409-dye808-acceptance.md)。此条扩展闭合807/808 helper/flow接口，不放开任意商品或prepared808。T1387已消费807并完成恢复、T1390所选保存已核，下面旧807“接续”仅为历史执行合同，不得重放。

<a id="contract-026"></a>
# 当前有效在建合同 · T1371普通807不同色染发

当前807失败后接续合同：[T1385](tasks/T1385-dye807-prepared-contract.md)。仅固定已购slot2/袋13，无新购入/route；原T1371完整购买模式保留，不能用于重演T1377。

[T1371](tasks/T1371-dye807-shared-contract.md)限定slot2普通807取得→唯一23017染色、完整资产与实际双证、刷新/一次完成态恢复/正常退出；旧806与808范围不变。历史NPC66来源/精确空装备头像已核，T1372唯一固定当前27列配置已核同并正常退出，来源SHA ad32a59315a4d5cead59908c4e3533bd34b0fc03560627277ec12732b0aa1c2f；T1374/75/76独立实施，未新购买或消费。

<a id="contract-027"></a>
# 当前有效合同 · T1356首次学习3（有限验收完成）

[T1356](tasks/T1356-counter-learning-three-contract.md)只扩现learning验收模式为slot2/NPC267/4000GP/0SP/3lv0，补完整六宠原记录与owner守卫，不加点/施放或重放经济行为。T1360唯一实际学习、849恢复/850正常退出、T1362独审与T1364六行所选保存已通过，有限边界见[T1370](tasks/T1370-counter-learning-three-acceptance.md)。历史“尚未fresh”由本条覆盖；不重演学习、不扩lv0施放/收益/Windows结论。

<a id="contract-028"></a>
# 当前有效新增合同 · T1346/T1347/T1350 原客户端被动观察

[T1346/T1347](tasks/T1346-native-passive-observer-contract.md)与[T1350根集成](tasks/T1350-native-passive-root-integration.md)限定首65早期锚、活动BC/BD/67白名单、全部TX不透明、原样双向转发/真实EOF/有界收尾。T1351覆盖旧顺序：write成功后同步观察，drain成功后才计转发；不得把观察当交付。已根集成并有限离线验收，显式bridge --observe-vitals新日志只起既有私有VM映射，无HTTP/注入；未实际启动，fresh运行依据仍必须另核。T1349仅退出静态建议，当前未放开任何TX正文。不能替代保存ACK/load-clamp/Windows样本或放宽活动宠生命守卫。

<a id="contract-029"></a>
# 当前有效新增合同 · T1327 普通881精炼智慧石

[T1327](tasks/T1327-refined-wisdom-shared-contract.md)追加第九881→普通201/5910固定64/1，旧八保持。T1323原证SHA68fdf9eb6f80f0a21360df4317f09ef929e2b52cc1dd675b4273de6efe34be4b；原名与描述差异保留，不宣称收益。T1331唯一当前配置SHA b44cbf36fab6d0e983317ff9c6b2ed5d68cef7c8ee2303fe035f3dee715bf80a已核同，T1328/29与T1333/34/35已集成，T1336正常页面/模型组合有限通过；T1337首次实际取得/唯一64/1/刷新/845恢复/846退出已根审和T1342独审，T1341唯一八行所选保存核同，有限验收T1348；不扩收益/5910/原Windows/全部异常；运行事实以CURRENT为准。

<a id="contract-030"></a>
# 当前有效新增合同 · T1308 普通880精炼准确石

[T1308](tasks/T1308-refined-accuracy-shared-contract.md)追加第八880→普通201/5910固定32/1的有限范围；旧七保持。T1313实际配置SHA bdf8d622758ede71d7a106518c2e9b211671beda3499c6ed3c8d477a88792ff2核同完整49及唯一effect3/1/5。T1309/1310与T1314/15/16已集成，T1317正常页面及组合有限验收通过；T1318已实际取得/唯一32:1/刷新/恢复/退出，root及T1326独审核同，T1325所选七行保存已核；只支持此有限代表，不借879证据或扩大收益/真实拒绝。

<a id="contract-031"></a>
# 当前有效新增合同 · T1293 普通879精炼敏捷石

[T1293](tasks/T1293-refined-agility-shared-contract.md)追加第七879→普通201/5910固定16/1；旧六能力保持。T1296实际配置报告SHA `bbf22a153369c5b173a3eda45f39113bb643622960445121b89f490e14f08f8d`核同完整49与唯一effect3/1/4，仅作为配置依据。T1294/T1295及T1297/98/99已集成，T1300正常页面组合有限通过，T1302已实际取得与唯一16/1三证施用、硬刷新/恢复/退出，T1306所选六行保存核同；仅此有限范围，不继承878实服结论。

<a id="contract-032"></a>
# 当前有效新增合同 · T1266 普通878精炼力量石

[T1266](tasks/T1266-refined-strength-shared-contract.md)扩展T1186的材料范围：878→普通201/5910固定option8/1及普通NPC57取得，旧五profile保持。原证T1263/T1264已核；T1267显式模式已集成，T1269唯一实际3×54配置核同并正常退出；T1270/71产品及root正常Chrome已有限集成；T1275复用既有流程，T1276/77已集成两阶段有限适配；T1279已加载并首次真实采购/唯一8/1施用；原刷新等待failed保留，T1287窄修及T1288部分验收见对应原证，T1290独立零消费加载/硬刷新/一次恢复与正常退出、T1292五行所选保存已核，原failed保留；不扩收益/全库/活动宠。运行状态只认CURRENT。

<a id="contract-033"></a>
# 当前有效补充 · T1244 普通1027与9003槽2

[T1244](tasks/T1244-blessed-synergy-contract.md)扩展旧T1217：1018→9004保持，新增1027→9003固定+1（共鸣1..24），同六字段API、共享锁和C4 kind2→源85→目标85；1027矛盾result2只能conflict，不能补成成功。新增多profile快照，旧单能力保持；9003普通装备provider按T1243实际配置，只开放槽2。T1245/T1246与root[T1247](tasks/T1247-blessed-synergy-integration.md)产品已集成并离线/正常Chrome有限验证，T1255已加载并首次实际施用，root/T1258独审有限接受。旧T1217“仅1018/9004”的范围由本条扩展，其它原规则保持。

实际有限三操作流程依[T1249](tasks/T1249-blessed-synergy-live-contract.md)，仍复用旧driver/资产守卫；唯一1027已87→86、9003 24→25正常穿回。原timer失败保留，原68采样时界修复见[T1259](tasks/T1259-synergy-entry-timer-origin.md)，根验收见[T1261](tasks/T1261-blessed-synergy-root-acceptance.md)，T1265所选19列两行保存已核，仅1027/9003与GP。运行状态以CURRENT为准，不以配置、离线或合成页面代替实服。

<a id="contract-034"></a>
# 当前有效补充 · T1217 普通1018装备共鸣阶升级

精确产品接口与范围见 [T1217](tasks/T1217-synergy-upgrade-shared-contract.md)，真实有限流程见 [T1224](tasks/T1224-synergy-live-contract.md)。独立 `/api/inventory/synergy-upgrade` 六字段、普通1018→袋内9004、共鸣1..24，原C3/00、C4 kind2→源85→目标85；旧kind0强化不变。完整共享写门/代次/历史及正常UI已接，T1221当前配置核同；部署与实际验收只认CURRENT。原名称含宠物不改变目标域；不增加宠物API，不自动脱穿或追成功，恢复不补ACK。

恢复自然回复时界补充见[T1236](tasks/T1236-synergy-recovery-vitals.md)：完整旧代尾BD→原新66严格同值→新代BD重放，不给回退或未知包放行；原T1227 failed保留。首次实际结果与所选保存见[T1239](tasks/T1239-selected-synergy-save.md)，仅1018/9004及GP，不扩大原产品目标范围。

<a id="contract-035"></a>
# 当前有效入口 · T1186/T1196 普通877精炼回避石（首次实际及所选保存已核）

[T1186共同合同](tasks/T1186-refined-evasion-shared-contract.md)限定877固定option4/level1及正常NPC57取得；不扩878，不修改已由T801支持的非堆叠重复购买。T1187固定配置工具已集成，T1191实际3×54只读配置核同；T1192后端/T1193正常UI及root正常Chrome已集成，T1199自有网关加载五profile。新增实际取得/施用调用以[T1196有限流程](tasks/T1196-refined-evasion-live-contract.md)为准，T1197资产helper/T1198既有driver已顺序集成、root相关48项离线通过；T1201实际两笔采购及首次4/1施用、刷新/恢复/正常退出已根审；T1215唯一所选保存已核。旧876默认调用保持，严格budget变化另交原包审计。

<a id="contract-036"></a>
# 当前有效补充 · T1158 普通876精炼材料（首次201实际及所选保存已核）

[T1158共同合同](tasks/T1158-refined-attack-shared-contract.md)在既有enchant_item/API/共享锁上追加固定876→普通201/5910能力；option2/level1，实际材料85/C4/目标85必须齐全。T1157原证已核，170明确不合法；T1163当前配置3×54已核同，T1176已真实803施用876/201、804完整恢复与805正常退出；原失败尾段与保存适配见[T1181](tasks/T1181-refined-attack-observed-tail-contract.md)；有限流程见[T1165](tasks/T1165-refined-attack-live-contract.md)。[T1173所选保存合同](tasks/T1173-refined-attack-save-contract.md)与工具已集成，T1188已在真实876根审后唯一读取固定41列并核同；T1178证据限定prepared02从已审计801 fresh采样续接，原799取得SHA链保持，禁止重放采购。旧875/311/319形状及规则保持，不将固定分支称为已发生成功。

<a id="contract-037"></a>
# 当前有效补充 · T1142 口袋宠物正常脱下（集成验收中）

当前新增有效合同：[T1142 口袋宠物正常脱下](tasks/T1142-pet-unequip-shared-contract.md)。它扩展T1129共同owner事件为两个kind、getter按kind过滤，旧4F能力与收据形状保持；4D必须85→BC→4C→BC，模型/同owner/正常入口已集成；T1149首次792四包/793完整恢复/794正常退出已root有限验收，T1154独立有限验收通过，不能拿被动4C当返还。

完整接口及分工见[T1129](tasks/T1129-pet-equipment-shared-contract.md)。T1124/T1126纯codec及不可变投影已集成，T1128当前3709配置已核；T1130/T1131/T1132及root正常4F入口已离线有限集成验收，公共独审与固定51e2f0e6完整默认已通过有限范围，T1136已加载；T1137 actual01唯一实际4F及恢复/正常退出已root/T1141有限验收。唯一成功85→4E→口袋BC三证；原67不改写，被动4C/3D不当业务ACK。旧T1129本身不扩交换/活动宠穿装或经验收益结论；新增4D以T1142为准。

<a id="contract-038"></a>
# 当前有效补充 · T1110 全体口袋复活（正常代表流程有限验收）

公共接口冻结见[T1110](tasks/T1110-bulk-revive-shared-contract.md)，原证见evidence/t1108-bulk-pet-revive及独审t1109-bulk-budget-review。新C7沿原三字节，服务器忽略尾税、20槽逐只执行、BE→A4逐对确认；没有整体ACK或回滚，不套单只9F的税校验。全部完整候选仅现可信16/35/38域，首批余额须覆盖逐只全u8税最高费之和；这是网页有限准入，原客户端低余额门精确数学/兼容仍欠。新独立all API/收据/逐行进度、全20前像与one/all共享锁依合同；未知不重发，恢复不补ACK。T1111/T1112/T1113及root公共MRO/API/快照/正常页面/事件代次过滤已集成；T1122/T1123专用HTTP入口修正后已加载9f74c741，T1114 actual03首次正常C7/两组BE→A4/17802GP/取消与刷新零POST/785六宠恢复及786正常关闭通过root与T1125有限验收。仅all HTTP正文允许1..65536B、过限413；其余API仍4095B。实际部分/税变/未知切点、其它价域/低余额兼容、Windows与所选SQL继续欠项。原单只与卷轴共用互斥，逐只进度/历史独立；旧externalBusy用库存localBusy和明确宠用药锁，避免把all自身经库存聚合锁读回。正常隔离Chrome10场景、旧单只Chrome11及364相关后端检查通过，界限详见T1110/evidence。

<a id="contract-039"></a>
# 当前有效补充 · T1102 延迟普通药F直用

本条覆盖T1050及更早“延迟药F仍仅预览”的旧适配范围。T846/T849已确认的56项原目标列1/非零间隔普通HP/MP药，按精确item/stat/amount/client_delay_ms/maximum_stat及owner/pet profile进入既有唯一成员F直用；鼠标仍预览，快捷偏好/MIME格式不变。精确首堆、完整八字段、owner/epoch/stream/entry/member revision/宠代际及属性在冻结、paint、最终callback再核。

复用GameplayUI.consumableDelayRemaining与PetStatItemUI.delayRemaining，只接受严格0；未知/正值/缺方法/异常不发，间隔到期不自动排队，下一次用户按键才是新意图。pending/unconfirmed不随间隔解除。PetStatItemUI.confirm在beforeDispatch回调后、post前再核当前token.profile的delayRemaining===0，主人useStat既有重新核consumableSelection保持。服务器源数量+正确目标属性双证仍是结果依据，F入口不造药效。具体有限实现/离线与实服边界见[T1102](tasks/T1102-delayed-shortcut-root-integration.md)及CURRENT。

<a id="contract-040"></a>
# 当前有效补充 · T1068 强角色两阶段 NPC300 验收

T1074仅修有限验证工具timer比较：最近轮询时间不等于缓存duration刷新时间，使用初始权威前像累计elapsed+5，仍要求正值、单调、已知item和全部其它字段一致/1800秒上限。零NPC的已验003→057前段可在固定SHA/完整关闭/资产链下从057另fresh接续，四段及12.288054秒计入总140/1800；任何已发或未决NPC不适用该接续。root113出口与既有原GATES固定attr151/x117..130/y230..234，不能混入图落点。

T1073补齐NPC300自身永久roster锁：entry_proof/transition_proof可选roster_baseline_epoch，默认或同epoch仍全raw严格，仅显式前向新epoch使用T373/T530比较；flow保持最初baseline及SHA不替换，同entry连续性另由asset_observation严核。新entry实际67与当前120B/hash仍先逐字核同，不能用宽比较替代源证据。

T1072复用既有T373/T530：tree_handoff_flow资产观察在跨entry使用matches_transfer_record默认严格地址，仅96..99封包局部字节可不同；同epoch全raw仍严格，其他116B、decoded业务字段、时效92..95无豁免，报告保留真实差异/原文/hash并标not_persistence。原01/02失败保持；root完整准备准入仍需独立审核。

T1071补充T1067源生命门：仅当前tracker、53前、同epoch/代次源BC，543三3709或2035/2034三空装备，可接受newMax=new.stats[4]+10且无溢出/低于旧max、newMP=min(oldMP,newMax)的原式截断。HP下降、非源/BD/跨entry仍不豁免；完整原链和八宠保护不变，分类明确not_persistence。原744失败不改，精确原依据见evidence/t1070-recall-source-review。

公共NPC300协议仍以T1054/T1056/T1057为准。有限流程现在保留默认 `slot2-pocket6`，并由T1066显式增加 `slot0-pocket8`（slot0/arlen1707/type0/Lv200）；不能从后像推断宠物数量。T1067 `prepare_slot0_pocket_roster(page,owned,report,raw_path=...,entry_offset=...)`只组合既有正常PetRecall及根回调；最多三次/180秒，每源一次，无移动/NPC/重连/自有cleanup。完整原53→8E→67、当前收据和八宠重放核同后才允许下一源，异常只交root精确退出。

root在同一既有外壳分preparation与route权限。准备正常退出、独立审核及报告/原包SHA固定后，另一fresh八口袋入图须与已验完整准备末态映射，才准开始140段/1800秒路线；不得裁包、清计数或同次入图冒充fresh。进程仍绑定原09b33b46加载证明，当前静态manifest/HTTP另核。实际状态只认CURRENT和原证据；活动宠vital保存债务不因召回或新口袋基线而关闭。见[T1068](tasks/T1068-npc300-strong-root.md)。

<a id="contract-041"></a>
# 当前有效补充 · T1059 NPC300咨询与任务指引

本条覆盖T817/T1053“NPC300服务未接”的工程状态，不改变22/116未开放边界。原np073已接普通资源链；精确模型/会话/UI合同见[T1054](tasks/T1054-npc300-guidance-contract.md)、[T1056](tasks/T1056-npc300-session-contract.md)、[T1057](tasks/T1057-npc300-ui-contract.md)，集成及真实状态分别见[T1059](tasks/T1059-npc300-root-integration.md)和CURRENT。

`POST /api/quests/npc300-guidance`精确七字段epoch/request_id/npc_key/expected_resource/revision/action/expected，resource300，action仅check_passage或ask_guidance，expected完整quests/gold/inventory。候选仅113当前可见NPC300真实read1→2/read12→32菜单；同对象/owner/entry/静止16格/全前像及实际write最终守卫。generic只允许1与12，2/32绝不走generic，22禁用。合法42逐包投影并与原A7归属核同，单A7仅reply_observed，不从背包推断分支；未知不重发，终态迟矛盾42仍隔离恢复。持久化标志始终false。

正常QuestAction组合guidance/handoff busy，getEntry取同world的healContext；当前SSE原引用与NpcUI菜单投影相接。刷新/新entry仅显示历史，不补旧ACK。T1060复用Flow/OwnedSession的同步run及显式raw_path，T1061只读所选165/167工具均待真实root验收；子任务无实服权限。

<a id="contract-042"></a>
# 当前有效补充 · T1050 F键单成员普通用药

本条覆盖下方T708/T710“F物品只选源”和缺单成员模型的旧状态。T1048/T1049/root已接：QuickbarUI回调`onActivate(binding, source)`仅pointer/function-key，只有原守卫后的F路径携带后者；binding/localStorage/MIME不变。十项zero-delay普通药仅当前唯一有效成员可直用，none/多选不默认主人；技能/延迟药与鼠标仍原预览。完整接口及有限验证见 [T1050集成](tasks/T1050-quickbar-item-integration.md)。

GameplayUI.useStat(beforeDispatch=null)、PetStatItemUI.confirm(beforeDispatch=null)可选最终同步严格true检查；调用后重新核自身源/当前角色与未决状态，宠路径最后检查至post无paint空隙。新主人直用的statItemFlight只为本地未决锁，HTTP完成不释放；statItemBusy接共享门，匹配当前ID/完整意图及权威双证才释放，明确零发送拒绝与新epoch分别处理。不得保存target/generation/前像为快捷偏好，不创造药效/数量或重发。真实实服状态只认CURRENT；正常页面合成结果不能替代84/85/BD。

<a id="contract-043"></a>
# 当前有效补充 · T1041 神树后续询问

本条覆盖下方任务2完成态“后续尚未接入”的工程状态；普通 NPC open 仍拒绝完成态，不把打开窗口变成写入。精确接口以 [T1041合同](tasks/T1041-tree-handoff-integration-contract.md) 为准。T1040纯模型8679a947、T1042日志00cde826/12618796、T1043组件f6e1485b及root宿主/正常任务面板已集成；部署和实服状态只认CURRENT。

`POST /api/quests/tree-handoff`严格六字段`{epoch,request_id,npc_key,expected_resource,revision,baseline_digest}`；仅017当前251/公开任务2完成/完整角色与资产/权威静止位置。当前可信slot/name/type绑定固定部署账号的本地日志；同ID同完整意图只读返回，不再A6，异义拒绝。64角色、每角色16记录、8MiB聚合，无清空或淘汰；prepare预留终态容量，实际Connection write前耐久标记may_have_sent，同步重核所有共享操作门、身份、NPC对象与完整前像。加载prepared不能续发；存储不明不冒充未发送。日志版本/epoch预算按最大位宽保留，宿主候选版本耗尽锁存禁用。

唯一A7在通用对话解析之前由当前意图占有，固定choice1、关闭菜单预约；精确原正文只记reply_observed，其他合法正文unexpected_reply仅显示纯文本，无后续选项。`hidden_count=null / hidden_write_verified=false / persistence_verified=false`始终保持。原Lua可重复累加隐藏10；本批同角色may_have_sent墓碑禁止新的重复意图只是网页防误发范围，不是原版once规则。新完整入图解除活连接隔离，保留历史与禁止误重发，不能用新43补旧ACK。

正常任务面板提供预览/取消/单次确认，与旧任务UI组合共享busy并避免自身gate递归；quest_handoff全量状态/SSE沿现有连接代次过滤。99项相关Python、25组件UI、19旧任务UI、19硬刷新和12项正常隔离Chrome有限检查已通过；Chrome合成权威不代表实际A6/A7或隐藏保存。独立host审查的3处缺口与修复、12个实际类链探针、原环境失败均保留于evidence/t1041-root。默认Python7781原3error/3failure已定位修复，79相关及全部默认JS/地图/画布余段通过，跳过与原失败保留，不称原整命令全过。真实流程仍由CURRENT记录。

<a id="contract-044"></a>
# 当前有效补充 · T1038技能9移动怪请求

T1034原证、T1036后端与T1037正常UI已根审集成。本条仅扩9对当前移动怪的显式请求：主人须权威静止；静止怪仍保留旧T970主人移动包络，4/10范围不变，双方同时运动仍未开放。reported主人C与怪物C的8格门仅限制请求，不保证服务器处理时current/射线/关系必成功。

`/api/skill/owner-weaken`的expected现在严格四字段`{skill,level,mp,target_motion_revision}`，9静止和移动目标均须revision为0..2^53-1非bool整数并等当前实体；旧三字段9拒绝。4/10仍原三字段；target与receipt身份不变，revision不入原98。正常预览冻结revision，78/6E同值或ABA也撤销未发选择；预约及Connection实际write前复核完整前像。写后合法运动不撤销原MP/99收据，换代/移除与旧连接仍隔离；不复制5伤害/回血语义，不自动追击/重发。

root98相关后端、39正常隔离Chrome（含原27和新增12）及独立代码复核通过；默认Python7682运行、7报告跳过、1旧驱动断言失败已保留，修断言后51相关及全部剩余默认JS/地图/画布通过，未机械重跑不变Python。T1039已有一次721真实移动怪9/99(1)/40MP及同目标死亡，独立根审完整保护资产；724零业务加载经验及其它保护字段核同，但两活动宠MP788→712回退继续未解决。窄驱动原BD停止、启动/认证失败保留，详见evidence/t1039-moving-actual03与t1039-loading01。原视听/Windows、随机/存活结束/多目标和完整vitals保存另欠。见tasks/T1038-moving-weaken-integration.md及evidence/t1038-root。部署加载状态只认CURRENT，不能以磁盘集成冒充网关已重载。

<a id="contract-045"></a>
# 当前有效补充 · T1032八控制组与子集移动

本条覆盖下方T987“Ctrl/5–8/任意编组未开放”的旧实现状态；原证见T1027，具体接口/适配/有限验收见tasks/T1032-member-groups-integration.md。正常MemberSelectionUI新增subset、八个按槽保存的角色隔离本机组、勾选组合、1–8恢复与画布焦点Ctrl保存；组模板不保存generation，但当前选择仍冻结epoch/entry/generation并在失效时整组none。组1–4可改写，反引号动态all独立；立即存本机/勾选是明确网页适配。

独立`POST /api/move-members {epoch,actors:[{slot,generation,target}]}`只接受2..4严格升序当前成员，逐原73/74，显式组覆盖全成员也不变72；旧all/single/none路径不变。一次共享锁/ticket、每个实际write前核完整roster与全部所选生命/碰撞/连接；按原部分组队形逐人有界规划，任何缩短/障碍即拒绝整个计划。多包非原子，pending仅在各write gate arm且sending期间不释放；失败停止后续成员并仅恢复本操作仍拥有的连接，attempted/written分列、无重发。HTTP返回实际waiting_slots；网页保留全部所选槽到当批即时原移动证明/实际等待集裁减，并等待该确认revision进入延迟动画投影后才判断抵达。旧HTTP不能清新等待，部分未知提示跨恢复保留。

代码与正常隔离Chrome有限验收之后，T1033/715已独立实际验默认组5主人+宠0各一73/74和75/76、本地抵达；716召回后六原67/完整资产/生命及主人188,126保存核同，offline717。只此两成员路线，不代表非默认模板、3/4成员、组合攻击、Windows或全局活动宠回退已验。actual01零移动、actual02认证停止与各观察脚本失败单列保留，见evidence/t1033-subset-actual03。

<a id="contract-046"></a>
# 当前有效补充 · T1015宠18本人正向接口

T1016纯语义、T1018会话、T1020正常遮蔽术面板已接，当前T1015固定27列18lv3/race278配置等于原T923；不是泛化任意宠技许可。仅278Lv35/state0出战宠→本人kind3/entity≤1023；16宠MP、8格、同宠共享CD5000、effect5。HTTP严格`POST /api/skill/pet-positive {epoch,request_id,caster:{slot,generation,resource,level},target:{kind:3,id,entry_generation},expected:{skill:18,level:3,mp_cost:16}}`；entry_generation取当前顶层state，私有五字节只由当前鉴权socket编码。

完整68/宠生命周期/属性/主人效果与权威静止位置、空effect5在预约和实际write前复核。started_ms固定预约；write_started_ms为真实write时刻，CD与RX水位从此开始，共享旧宠技冷却及普通攻击污染记录。成功须宠相邻16MP＋匹配99(1)＋主人45开始18:5三证，六序相同；旧epoch/代际/他人/主人MP不能补证。0失败、14付费抵挡、2/4/6/9拒绝、未知或矛盾unconfirmed；恢复不重发。效果结束由原owner reducer按slot处理；结束先于迟到MP可完成历史receipt但不重新开启当前效果。公共共享锁与双向跨技能request_id排他，正常预览/确认/取消已接，面板关闭取消未发选择。

主库5公共集成＋4固定sender＋19会话、333相关宠session/101解毒及正常Chrome12检查通过（均离线；后两集合含重复导入，不是唯一总数）。正常Chrome已目视桌面/430宽显示；这些离线检查本身不提供实服结论。T1026已添加18快捷栏绑定：仍仅当前278/35→本人，{kind:pet-skill,id:18,caster:0..2}三字段本机偏好；F键/点击只进入原面板预览，取消/拖放/重载零POST，真实施放仍需原确认。当前capability/宠代次/entry/stream与共享锁在激活、拖放前后重核；旧拖放不能跨新快照，旧15/19/20/21仍走PetTargetUI。自宠等目标仍欠。slot2当前成长前件及首次18见CURRENT/T1019，不把旧664前像当新实测。

T1021实际验收覆盖旧“未施放”状态：699唯一18真实99(0)/MP65不变/无45；704第二独立18真实MP65→49、99(1)、45开始18:5。取消/硬刷新零POST，正常召回首空5，705六原67及全资产/选定宠61049保持、706正常退出。首次刷新观察Error、根审把后续召回BC误计作施放唯一属性包的脚本失败均保留；修正观察边界后独立重放核同。仅确认当前成功/0失败与有限召回恢复；自然结束、抵挡14、收益、自宠、SQL/Windows及全局活动宠回退仍未完成。见evidence/t1021-pet18-actual01、t1021-pet18-actual02。

T1023/T1024原表现已接正常页面：固定278Lv35→18Lv3→本人type0，PET_POSITIVE_ASSETS/独立PetPositivePresentation只接受当前epoch、owner entry、caster slot/代次与实际write的confirmed/raw1三证事件。hydrate包括pending消耗已见ID，旧历史/重复/0/14不播；started/write/CD接受实际有限非负浮点毫秒。278原mh243 action3共17步850ms，离开step6于350ms声169；目标主人posture1仅idle保方向，ef190声96创建、30步每2tick，tick58回frame0/tick59清理。逻辑25ms驱动，render/墙钟不补帧；主人正常Y队列身体后绘制，音效受开关/音量及异步生命周期约束。45当前状态、HPMP、请求与效果持续长度完全独立；结束先于迟MP的合法历史receipt可以有限呈现但不重开45。新4缓存独立重建逐字同，旧267不变；原8资产/14表现与正常Chrome15有限验证及目视通过，原视听的实服/Windows相位仍欠。见evidence/t1024-root。

<a id="contract-047"></a>
# 当前有效补充 · T1011毒系23/24原目标限制

T1011主审四源SHA、六级原表和54有限窗口已复跑通过。原23/24普通mask t0000000、PK t0001110，关系6怪物不合法；不新增kind4施放接口或用网页模拟毒周期。怪物通用槽8/9可到期结束45，标准Com无DOT，slot8另被攻击间隔读取消费，不能混为完全无效。合法PK目标需第二自有会话/原关系与区域/可信目标身份，当前部署配置和真实样本未核；25仅清8/15、不清9保持。详见tasks/T1011-owner-poison-contract.md、var/t1011；本条精化旧T933描述，不声称原静态表为当前runtime。

<a id="contract-048"></a>
## 当前覆盖：技能5移动怪候选请求 · T1003

本条覆盖T995/T997关于5仅静止怪的工程门；主人仍必须权威静止。HTTP expected新增必填target_motion_revision，目标身份/receipt仍原三字段。kind4每新入场revision0，78/6E每次递增，同值亦撤销未发预览；HTTP入口及最终write均核。仅按当前reportedC<=8请求，不能保证服务器执行时坐标或AI目标不变；最终99/MP/HP结果仍权威、拒绝/未知不重发。发送后运动不取消原身份收据。详见tasks/T1003-snatcher-moving-target.md；原T975/T991语义依据，实服单独记录。

<a id="contract-049"></a>
## 当前接口：主人25解毒术 · T1007（覆盖T999待实施状态）

原合同T999/T1000继续有效，当前配置T1001三级3×25字段及名称/mask字节已核。独立OwnerCleanseSession已接公共MRO、45权威reducer后的原包观察及每包continuity；正常I/F1默认本人、可选自有出战槽0..2。`POST /api/skill/owner-cleanse`精确`{epoch,request_id,expected:{skill:25,level,mp},target:{kind,id,generation,resource}}`，id是本人entity；self kind3/gen0/resource0，自宠kind0..2/当前generation/resource。私有身份仅sender从当前socket取得，HTTP禁止提供。主人及宠静止、8格、完整资产/已学/效果门；本人已占10暂拒，宠效果前像始终unknown。

三级40/50/60MP与3000/4000/5000共享CD。MP相邻精确扣费+匹配99(1)确认消费；写后45精确8/15前像结束另列，25:10不算清毒、9保留、因果false。本人有8或自宠不要求25:10开始。无毒也可消费；宠无完整效果表，不借主人66称全清。已确认同目标收据可单调追加45，新操作/替换/死亡/新entry停止归属，旧成功不回滚。

原宠BC/BD经PetLifecycle完整重放，只允许同代HP/MP更新及一致投影，非vital/原67身份/装备/资产仍精确；宠MP不能作主人消费证据，此规则不修复持久化回退。public started_ms固定预约时刻，内部write_started_ms独立记录最终写包，CD用后者；T1009已复现并修正双pending时间漂移导致UI拒绝confirmed的问题，原失败及跨Python→UI复验保留evidence/t1007-root。

正常Chrome本人/自宠17项有限离线检查通过，82相关后端含40会话、23组独立UI及原有快捷/技能互斥通过；actual01/648本人60MP+99、25:10开始/结束，actual02/650自宠60主人MP+99、仅25:10结束已核；652/653独立零业务加载保护资产和旧收据历史隔离已核。无真实8/15毒前像，不能接受解除毒；HP/MP完整保存仍欠。T1008原25lv3双ef253/双234与750ms type0动作已研究，但ef253.ina缺末六步启用记录，不能猜补完整动画。当前开放协议和真实状态入口，完整原视听/Windows单列欠项。

<a id="contract-050"></a>
## 当前抢夺术5七级原表现接线 · T997

在T995原三证接口之上，正常页只把当前可信skill_operation交给OwnerSnatcherPresentation。固定type0/lv7、ef230单目标层及一次94；目标key/resource/entry_generation和对象锁定，25ms逻辑tick，750ms主人动作、1850ms完成/1875ms清理。快照/历史/重复/旧代不回播，不写HP/MP。共享缓存263项；其他等级、目标受击动作音效和Windows仍欠。见tasks/T997-owner-snatcher-presentation.md与evidence/t997-root。

<a id="contract-051"></a>
# 当前有效补充 · T995 抢夺术5

独立七级profile/配置pin、`POST /api/skill/owner-snatcher`精确`{epoch,request_id,expected:{skill:5,level,mp},target:{key,resource,entry_generation}}`。fresh完整唯一已学、存活主人与普通怪、静止位置/八格及共享操作锁、最终写guard；当前未借用4/9/10移动资格。98固定主人3/skill5/怪4，私有尾零。新family共享ID缓存和跨entry各family历史拒复用。

唯一当次99成功名义damage只投影当前目标一次，死亡零HP不复活、换代不投影、迟绝对BD覆盖；主人HP绝不本地加。确认需相邻精确MP扣费、匹配成功99与写后独立BD03/10绝对HP三证，任意序。`hp_after`是首次窗口内HP同步值，非因果净回复或99尾；BC/快照不可补HP证据，满血同值和名义伤害0有效，无45效果。0/14/9未知保留并恢复不重发，2..8按费用/成功证据拒绝或冲突。7级80MP/CD4000仅已核配置；正常I/F1预览、取消零发送与三证收据已离线验收，未真实施放。证据t991-owner-snatcher-contract、t995-snatcher-configuration、t995-snatcher-root；原表现另T997待集。

<a id="contract-052"></a>
# 当前有效补充 · T987单成员移动与普通攻击选择

T986原4源SHA/32窗口已root重核，见evidence/t986-member-selection-contract。原73正文`73 x y`、74正文`74 activeSlot x y`独立于整队72；只控制指定成员，75/76仍为原权威路径，无本地坐标或ACK合成。本批仅默认1–4与反引号：纯本地选角色/出战槽/全队，作用于正常地图点击和普通攻击；技能/物品仍用各自显式选择。Ctrl保存/5–8/任意编组未开放，原重登最终选择尚未知；网页明确新entry默认全选，所选槽替换/失效变none，none不能fallback72。输入焦点/IME/repeat/修饰不抢，原NumPad不扩。

`POST /api/move-actor`精确`{epoch,actor:{slot,generation,target:[x,y]}}`，slot0主人、1–3对应宠0–2，generation不入原包。原/api/move完整72语义不变。独立SelectedMovePlan复用完整有效roster，所选必须当前variant0；shared request_lock、最终Connection write guard、collision、generation、生命与同entry均核。主人73仍沿唯一写后75移动资格；宠74使用kind pet_move只使旧资格失效，76不能授予主人移动范围证明。单成员移动只通知清该成员普通攻击；全队停止接口保持。

原Move同当前格可不回启动包，运行时C又可能领先报告C。本批对target==reported C且C!=T的单成员请求拒绝，不能当到达/无ACK成功；当前可信死亡或写前死亡亦拒绝。其它发送不明/超时沿已有恢复，不重发，不把选择切换当服务器停止。已通过离线公共/正常Chrome16及独立缺口修复，T990/623正常数字单选真实74/76与73/75、保护资产/刷新零POST通过，625/626原66加载主人40,181且旧移动资格撤销；T1013/659正常数字3单宠actor1和数字1主人actor3各一次7A，原7B1362/756、各6E死亡、每次B6主人/宠1/宠2各+300，未选成员报告C/T/代次不变；661/662独立原66/8份67加载经验和主人47,168通过，HPMP保存不通过。证据evidence/t987-root、t990-selected-motion02、t990-observe01、t1013-selected-attack03、t1013-observe01。T1012明确同entry只读refresh的ready=false也撤销选择并保持none，现合同需明确重选；跨层14/正常页22离线通过，不自动恢复旧攻击选择。

<a id="contract-053"></a>
# 当前有效补充 · T978急行术29本人接口

原合同evidence/t976-owner-haste-contract；独立当前配置evidence/t978-haste-configuration，固定两行25字段、COUNT1/1/2及LIMIT3核同，console已退出。显式self_effect_candidates当前集合1/2/3/7/28/29，覆盖下文旧集合；29独立owner_haste_profiles/verified，旧28与T697许可不扩。两级MP50/70、effect14、名义360000/480000、CD15000/25000；完整当前本人效果槽11/14同时空才允许首次流程，任意skill占用拒绝。本人身份/唯一fresh已学/锁/最终写guard/三证/恢复不补旧ACK沿现self-effect。

原BC03严格33B的尾byte是服务器移动预算。仅当前29实际写后/RX屏障后允许这个原投影同步意图role.budget，随后共享MRO完整stats/资产连续性仍核；其它技能、写前变化、旧代和无BC变化仍拒绝。speed不是三证，45和本地名义时长不改移动速度或恢复默认预算；新66与BC保持原权威路径。T981 actual01/611已完成唯一29lv2真实施放：70MP、99(1)、45开始与BC预算5→7；正常刷新零重发，613/614独立新66加载29:14和预算7，旧收据仅历史。T990/623真实单成员73/74、原66/76预算7已覆盖有限普通移动；自然结束伴随BC重算、0/14、覆盖抵消、Windows仍待。T983两次检查停在驱动前置、零移动，原失败仍保留。

T980固定29lv2原表现owner29lv2-spl301-ef257-ef557-double-v1：双ef557、双238、750ms type0姿势、66tick完成67清理，音频1729.138ms独立。只当前live三证confirmed1且当前29:14有效触发，HTTP/历史/66/重复不补播；45结束不直接删除有限粒子。其它等级/type/Windows另欠。

<a id="contract-054"></a>
# 当前有效补充 · T970本人移动后4/9/10范围（覆盖旧仅C=T选择门）

`owner_motion_envelope` Python/JS只做固定8格充分几何判定；必须当前静止怪物、实际报告C/T均在范围内，长段按原native score完整剩余方形检attrs<100，短邻段检两点。不能用时间、RTT、画面到达改写C或宣称服务器站定，远C9格近T仍拒绝。

`OwnerMotionCommands`每次entry清目标集合但命令代次只增；所有普通move/stop/attack在等待request_lock前reserve，issued与seen目标都永久记入本entry。唯一新目标必须在实际Connection write gate之后匹配75/revision、send成功返回才confirmed；重复/ABA、早包、失败不给资格。底层无ticket发送unknown锁存至fresh66，不能被普通move洗白。写后drain期间代次变更沿既有自有连接恢复，不把pending留在线上。

公开只读`world.owner_motion_eligibility`/同名SSE `{epoch,entry_generation,generation,kind,confirmed,target,motion_revision}`，仅内部上下文计算，不接受HTTP自带证明。4/9/10选择冻结当前proof、owner revision/实际C/T、目标完整前像、当前碰撞对象，98最后write gate全部重验；新意图或旧entry/实体/碰撞不能授权。已写98的MP/99归属不被后续被拒移动抹掉。其它技能分支不扩。

正常UI额外要求本次普通command的整队local reached、相同目标与新revision，刷新不可恢复历史local move；移动完成首次刷新动作面板，资格/位置/碰撞/目标变化取消预览。UI只送既有epoch/request_id/expected/target。T970已集成df13f75e，相关187后端/9组JS套件/正常Chrome27及root目视通过，写后代次竞争另验；默认检查各段完成（原139、单项/余段0分别保留）；T974 actual09/605已验静止目标9的新移动路径及607/608零业务加载、旧资格清除。4/10新移动路径、运动怪和完整异常仍欠，不借9代表全部技能。见`evidence/t970-root`。

<a id="contract-055"></a>
## T961 当前速攻术28本人接口

独立owner_speed_profiles与owner_speed_verified绑定t961-speed-configuration三等级当前配置，旧T697 provider不扩许可。显式self_effect_candidates仅1/2/3/7/28，复用self_effect、/api/skill/self-effect和原私有本人身份/共享锁/冷却。28仅1..3级，MP50/60/70、效果13、名义持续240000/360000/480000、CD15000/20000/25000；fresh完整效果12和13同时为空才准发。任意skill占任一槽均拒绝；等级/MP/当前身份仍重新核对。MP+匹配99(1)+45开始三证确认；45结束先到不禁止迟到MP确认历史收据，但不能重开状态。新66不补旧ACK，刷新不补发。T964actual01已完成唯一3级三证与刷新，独立597/598新66恢复28:13，旧收据仍历史；不得重放首次流程。T967固定28lv3原表现只当前三证confirmed1且当前完整28:13 active，独立双ef556、双237、30tick完成31tick清理；root正常本人body后层、动作方向0 overlay、显式25ms，不改服务器方向或状态。45结束不直接删有限粒子，启动前已结束的迟到收据消费不补播；66/历史不播。T968当前600真实45结束、完整状态13缺席及423份保护资产已验，正常601退出；不据未知fresh剩余时间验证精确480000ms。攻击间隔/Windows仍欠。

<a id="current-contract-index"></a>

<a id="contract-056"></a>
## 2026-12-09本批覆盖说明

T937 actual07已取得角色9唯一真实施放：匹配99(1)+相邻40MP、同目标死亡；独立观察572/573核加载经验与所选资产。原driver的XP守卫停止保留，不能称全脚本通过；宠HPMP恢复仍未解决，移动后施法仍受原静止守卫限制。此前“尚无真实9”是历史范围。见[evidence/t937-weaken-actual07/root-review.json](evidence/t937-weaken-actual07/root-review.json)。

T949原完整group2研究遗漏3/27；当前五级skill10 Data/Property已只读核同，完整前置已以LIMIT7+COUNT6只读核同，见t949-bind-configuration。旧1/2/5/7只是充分子集，不得声明完整原规则。T951纯10模型不授予部署许可；T953独立verified provider绑定当前配置，公共session仅明确4/9/10、固定owner_bind/10及/api/skill/owner-bind；完整唯一fresh等级仍必须核对。正常NPC256学习10路径1/3/23、确认202/取消203，六项满级group2前置与9共用。T954 actual02真实10学习/5SP，actual03/04 fresh保护资产保存已核；actual06首次10已真实确认，见root-review；原XP停止不改passed。后续不得重学/分点/回城/重放首次施放。T956正常9lv1表现只接受当前live confirmed1+MP双证；双层并行，不把粒子生命周期当服务器状态，45不删粒子。T958固定owner_bind10lv1同可信live门，基础ef060与15位余3视觉附加061/062/063并行、双音98；随机只影响本地表现，不能推断游戏结果或宣称原种子复现。

<a id="contract-057"></a>
# 当前有效约定索引 · 2026-12-09恢复推进

本文件下面保留分阶段合同，包含已过时的“当前/待实施”措辞；运行/任务状态只认[CURRENT](CURRENT.md)，接续顺序认[HANDOFF](HANDOFF.md)。先用以下索引判定适用修正，再读原合同；不能把旧分支或旧角色状态直接当现态。用户在本聊天明确恢复持续推进；HANDOFF暂停仅为历史交接，不再限制当前执行。

|主题|当前有效入口与覆盖关系|
|---|---|
|用户授权、协作、清理|下文“测试服虚拟资产追加授权”“里程碑后的任务分支与工作树清理”“推进与验收双队列”继续有效；HANDOFF归纳最新停止/接管要求。资产使用授权不允许删存档/改DB规则/现实付费等。|
|角色9高级学习与施放|tasks/T937-owner-weaken-integration.md及evidence/t937-weaken-configuration、actual02根审；下面新增的当前约定优先，旧“未学”已被真实学习覆盖。|
|宠目标15/21/19与生存条件|T917覆盖T912中variant1资格：必须当前存活variant0。T918为7级profile，T925/T926增加543Lv200/state0→19lv7；不能借其它等级/技能收据、特效或随机样本。|
|表现包|T921/T922、T906/T907、T885/T886等各自精确family白名单有效；T931原543普通演员不等于宠19技能表现，视听不修改服务器状态。|
|地图与缓存|T942原014/source/root证据；map_registered_regions清单为当前12图，gateway pin、JS白名单、根assets-manifest、共享缓存必须同批一致。新worktree缺缓存不算回归。|
|移动/实际工具|tests/browser/test_fireball_live.py与owner_weaken_assets.py当前实现及T941研究：身份用slot/generation/resource/variant等，不用会随HPMP变化的ownerRevision；保留碰撞/原终点/有限重规划，等待内fresh完整handoff优先识别。|
|网页连接时钟|`web/live-connection.js`：读取状态返回后，当前连接代次和当前 SSE 流版本都有效才可以更新网关时钟偏移。`tests/js/test_hard_reload_resume.js` 覆盖替换连接和同一 SSE 流重连时的迟到响应。|
|本批集成|T943083d324d→f4362c19原NPC256/260普通外观，服务行为不变；T9444725126f→2556b8a3复用共享普通路线。root补014相邻已核HP下降即停；正常页与实服分别验收。|

<a id="contract-058"></a>
## 当前角色9有限合同（root集成）

NPC256选择之镜高级学习链1→3→22→202支付/203取消；group2/70000GP/0SP，基础1/2/5lv7或7lv5任一满级。当前五级配置、四前件和菜单是独立可信pin，候选漂移拒绝。46/BE/49/A7确认学习，普通48→46/47确认5SP分配；actual02已完成，不能重放。当前9lv1/allocated5，仅fresh权威状态可成为新请求前像。

固定POST /api/skill/owner-weaken沿4/9共享pending/锁/冷却/有限历史，正常I/F1入口，0级不可施放；9lv1 MP40/距8/CD6000，目标普通怪物关系，MP+99相邻双证确认，HP/死亡只认服务器。部分状态观察4/9分开，45按匹配技能清理；原即时damage存在但不能把99尾当伤害。真实9施放、45、伤害、0/14等尚无验收。

实际prepared-cast禁止卷轴/学习/分配，未知结果只核对不重发。Completed transition历史仅在epoch/map/完成时间精确匹配时视为已完成，不放松进行中交接屏障。资产safe只保证保护数量/身份，vital/时效review另按证据审，不把活动宠回退静默视为正常。

---

<a id="contract-059"></a>
## T925/T926 当前公共变更边界

T925仅增加原006注册与region manifest；root更新消费者SHA、JS白名单/index及共享缓存。T926仅增加精确543Lv200/state0→宠19lv7（50MP、距8、5000ms）的既有pet_target接口白名单；HTTP/SSE形状、98怪目标私有尾归零策略、99+相邻宠MP双证及服务器HP/死亡不变。19不借15/20/21或主人8表现，不增加效果状态。当前配置由root固定查询核原值，真实换宠/施放由root独占。18本人正向身份尾/三证仍为独立待实现契约，不能因19可用称18完成。

<a id="contract-060"></a>
## T921/T922 · 原15/21四family表现包与模块

原证evidence/t920-pet15-21-presentation/source.json SHA c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b，root已重读53源匹配。独立profile `pet15-21-levels3-7-original-v1`，global `PET_FAMILY_ASSETS`。builder API build_pet_family_assets(client_root,output_dir)，CLI --client-root/--output，只fresh隔离目录。输出manifest.json、pet-family-assets.js、0092/0093/0098/0189.wav；root接总构建和web/pet-family发布。

包字段schema_version1/profile/tick_ms25/evidence_sha256/source_sha256（原53项）/resources/families/actors/sounds。resources为T920十三ef，值{resource,format,frames,steps,action,ticks_per_step:2,completion_step}；frames={x,y,width,height,pixels}沿T906 marked[x,y,keep,rgb555]或普通[x,y,rgb555]，步骤{frame,flags,visible}完整原INA。families键`15:3`,`15:7`,`21:3`,`21:7`，值{skill,level,base,successor,random_extras,resisted_extra}；base/successor（null或slot）及random_extras数组每slot={resource,script,slot,trigger,active,attach,pass,motion,posture,direction,action,offset,ticks_per_step,completion_step,creation_sound,successor_trigger}取原源，resisted_extra为etcspl007/308的同形slot。15successor非null/随机空，21successor null/随机精确3槽。15/3 base160→successor161，15/7 170→171；21/3 base070+随机071/072/073，21/7 base080+随机061/062/063，14额外308。sound数值只是原音频ID，绝不网络发送。运行时successor_trigger仅15 base为2，其余为null；原通用尝试trigger+1但无实际后继的分支只留审计元数据。

actors键327/341/2034/2035，沿T906 {resource,sprite,layer,action:3,ticks_per_step:2,step_count,sound_events,direction_frames}；对应当前宠等级38/38/200/200，variant0才有调用方可信收据。sounds键92/93/98/189，沿T906完整{id,file,sha256,sample_rate,channels,sample_width,sample_frames}。manifest另存原完整metadata/帧像素hash与输出hash，运行包不嵌巨量审计反汇编。

JS class PetFamilyPresentation(pack,{now,audioFactory,baseUrl='pet-family/',soundEnabled:false,volume:1,pickVariant:()=>Math.floor(Math.random()*3)}={})；pickVariant只接受返回0/1/2，无效不建视觉，且已消费本次ID防重抽。API reset(context)、observe(operation,context,binding)、retainActors(bindings)、step25ms(bindings)、drawTargetAfterBody(ctx,binding,camera)、casterPose(binding)、setSoundEnabled、setVolume、destroy，static validPack；binding/context/actor同一、当前logicTick与mapWidth/mapHeight、casterAction/targetAction/casterDead/targetDead结构沿T907。pose返回{action:3,direction,step,pet_family_skill:true}。root接实际world绑定/事件/画布/独立动作override与音量；子任务不改公共接线。

只当前可信live pet_target_operation confirmed1/resisted14且MP/result双证、精确family和对应resource/level、非history/snapshot/prior，一次去重消费；0/拒绝/未决零效果音动作。21第一次消费冻结随机一次，基础/附加同时创建且各请求音98，即使附加40tick隐藏；14再加308。15只有成功在base完成且源/目标仍同代存在时创建后继/93；销毁不当完成、14不后继；45不删视觉，视觉不改状态。源姿态冲突/死亡取消其动作及动作音，目标死亡保留有限粒子不覆死亡；移除/换图/离线清实例与待加载音轨。去重上限256沿T907并记录有界限制；render不推进。目标物种action2/音轨与Windows相位/mixer暂有明确limitation，不借其它动作。

<a id="contract-061"></a>
## T918 当前活动宠7级（沿既有目标族接口）

精确新增2035/currentLv200/state0→own-pet15-level7-v1，50MP/8格/5500ms；2034/currentLv200/state0→own-pet21-level7-v1，50MP/8格/5000ms。15原duration5000仅配置，不建本地状态倒计时；仍按首次同代99观察及精确45结束。当前两行×27列、物种race唯一性已核同，evidence/t918-pet-active-config-01.json。其余profile/receipt/API同T912；3级与7级expected不可混用，UI等待按冻结profile，20表现白名单不变。新的实服必须fresh当前自有活动身份，历史T881不作新实测。T919只扩现driver，无召唤/收回/复活前置；不为38级宠先练级。

<a id="contract-062"></a>
## T917 生存状态勘误（覆盖以下T912历史variant约定）

327/341技能资格必须为当前存活variant0，与正常召唤规则一致。历史口袋variant1是待复活状态，不能作为施法资格；必须正常8115或NPC复活取得权威state0后才可出战。T908/T912把历史state1硬编码到技能门禁属实现前提错误，原报告保留并标注，绝不放宽召唤门禁。首次实服actual01零8D/98、正常offline510，未消费；root正在修正并用既有复活机制建立前置。

<a id="contract-063"></a>
## T912–T914 当前宠目标族扩展（冻结接口）

20旧接口不变；仅新增resource327/currentLv38/variant1→15lv3与341/currentLv38/variant1→21lv3，固定profile_id own-pet15-level3-v1 / own-pet21-level3-v1、mp_cost16、distance8、cooldown5000。其余profile/API/receipt字段沿20；不新增可选任意skill参数。expected必须等于当前profile。技能名分别昏迷术/大地之力，MP/等级来自已核配置。当前库两行27列与原证匹配（t912-pet-debuff-config-01），不等于实服。

15新增entity.pet_skill_observations，结构{epoch,target:{key,resource,entry_generation},complete:false,active_skills:[]或[15],ended_skills:[]或[15],sequence}，仅当前唯一匹配99(1)观察；与MP请求确认分离，不因晚MP重开已结束状态。45只skill15/effect4终止，不能清主人4；不需要怪45开始。T913公开observe_pet_target_effect(body)，root路由45并维护绘制实体同代引用；旧schema skill_observations不变。phase/entry/目标换代或移除清。21只显示已证结果/MP，HP死亡沿服务器绝对更新，不解99尾/造伤害。

T913拥有pure/session/client窄函数及新观察；T914拥有petUI/quickbar；root拥有standalone/world-player/index/公共文档及所有外部操作。15/21绝不借播20表现。三任务基于同一公共提交，原资源T910另行主库合并，不依赖未提交缓存。

<a id="contract-064"></a>
# T899/T901/T902 · 自有宠20lv2首次手动施放

<a id="contract-065"></a>
## T906/T907 · 宠20lv2原表现包/模块冻结契约

共同原证T904 source.json SHA256 `9756fcf5133471ae1931da9bd3bb22da44902daf1bafb2a08081c6eee065f48f`；root重放原源相等。profile `pet20lv2-ef090-ef091-v1`，schema_version1/tick_ms25/evidence_sha256/source_sha256（精确20项）/effects/actors/sounds；window.PET_TARGET_ASSETS。builder输出manifest.json、pet-target-assets.js、0097.wav/0148.wav/0190.wav，manifest给输入/输出hash，不把自己hash递归放入自身。

`effects`为精确资源键ef090/ef091/ef308的object。每值：resource、script（spl061/spl185/etcspl007）、format（marked_rgb565/ordinary_rgb555）、active1/trigger1/attach2/pass1/action0/direction0/offset[0,0]/posture1/motion0/ticks_per_step2/completion_step（41/37/29）/creation_sound（97/0/0）、steps（{frame,flags,visible}严格等原INA action0）、frames（{x,y,width,height,pixels}原anchor/尺寸），无其它未确认运行字段。marked pixels=[x,y,keep,rgb555]，普通pixels=[x,y,rgb555]，按y/x递增；普通零尺寸帧保留且pixels空。RGB555颜色值范围按原数据确认，不因字段名先裁高位；绘制按原低15位通道。source.json中的完整metadata/像素hash由manifest承载而非运行包。T907/root原源重读勘误：ef308 frame0为17步，step17/34tick/850ms首可见，末frame8六步；原source.json不变，禁止照旧稿800ms硬编码。

`actors`精确键269/208，各值{resource,sprite,layer,action:3,ticks_per_step:2,step_count,sound_events,direction_frames}。sprite mh137/mh067、layer0/1、step_count8/12；sound_events数组{step,id}为269[{step:5,id:190}]和208[{step:2,id:148},{step:6,id:148},{step:10,id:148}]，在离开该步时触发。direction_frames为8个数组（方向0..7），每数组是完整action3原解析的[frame,mirror]对；mirror为bool，builder从resolve原输出规范化。不是另画宠物图，root与原GAMEPLAY_ASSETS clip交叉核。

`sounds`精确键97/148/190，每值{id,file,sha256,sample_rate,channels,sample_width,sample_frames}，均原22050Hz/width2，帧数52754/9637/8829、声道2/1/2。播放开关/音量沿既有设置，不自动开声音。

模块context={world,epoch,generation}，其中generation为浏览器stream。binding={caster:{slot,generation,resource,level},casterActor,target:{key,resource,entry_generation},targetActor,logicTick,mapWidth,mapHeight,casterAction,targetAction,casterDead,targetDead}。actor.pos是当前屏幕世界脚点{x,y}，actor引用必须同一个；root仅从实际当前liveWorld/sim/gameplay构造，不接远端传入对象。target.key='4:'+id；level固定16。当前绑定名单多宠可存在但一事件唯一exact match。

接口：reset(context)，observe(operation,context,binding)（仅live事件调用，返回是否新建），retainActors(bindings)，step25ms(bindings)，drawTargetAfterBody(ctx,binding,camera)，casterPose(binding)（{action:3,direction,step,pet_skill20:true}或null），setSoundEnabled(bool)，setVolume(number)，destroy()。模块暴露static validPack与可只读limitations；source/target静止只用于取消冲突姿态而不改网络。consume同context已见request去重，明确有限上限/清context释放，不为低风险visual引入无限历史。目标posture/action2未知保持limitation，由root后续补，不能临时借主人或419姿态。


T894原证与T899当前29列配置核同；T900纯模型82890b70。只当前活动宠269/208、16级→20lv2/10MP/距8/每宠5000ms，无主人SP消耗/主人共享CD，无未知值伤害。root公共接线，T901独立session/T902独立UI，各自新文件独占，无子agent实服权。

POST /api/skill/pet-target严格{epoch,request_id,caster:{slot,generation,resource,level},target:{kind:4,id,generation,resource},expected:{skill:20,level:2,mp_cost:10}}，无HPMP本地扣/任意字节/身份尾。PetTargetSession独立方法init_pet_target()(仅构造器一次)、cast_pet_target(obj)、pet_target_capability_view()、pet_target_operation_view()、check_pet_target_idle()、pet_target_phase(phase)、pet_target_entry()、pet_target_ready()、observe_pet_target_owner(body,before,after)、observe_pet_target_alarm(body)、check_pet_target_continuity()。root client提供send_pet_target_guarded(slot,monster_id,guard)，沿现GameClient._send_self_skill_guarded+固定20/怪物零尾（同现8/4忽略尾策略）。不新公共低层发送。

独立pending/requests/history，不占主人skill_intent，不写skill_cooldown_until。top state pet_target_capabilities={casters:[{caster:严格T900四字段,profile:T900 profile,cooldown_until:非负monotonic_ms}]}按活动槽排序，仅完整current可信活宠；pet_target_operation=null或T900 public+epoch/started_ms/cooldown_until，历史可prior_session:true。events pet_target_operation(operation=clone)，pet_target_state(capabilities=clone,operation=clone)；owner更新/ready时publish_state可去重。宠MP/实体变化仍沿已有权威事件；收据不再次投影。

请求与实际写锁内复核epoch/client/zone/world/entrygeneration/ownercontext、角色存活/complete68/宠技能快照、actor0:slot完整stats_current/generation/resource/level/variant0、该宠HP>0/MP≥10、target当前kind4/key/id/resource/entry_generation、主人及宠latest静止/positionvalid、目标静止/活着（6A/6B无target允许cell静止）、从宠cell到target Chebyshev≤8。检查shared check_skill_idle/check_shop_idle及inventory/pickup/NPC不明/移动combat；guard只对自身reservation同步免除check_pet_target_idle，不免其他操作。root把check_pet_target_idle接公共skill/shop/storage/reward/revival旁路。请求exact重复语义可返回原收据，不重复写；异义/旧session拒绝。RXfloor+write_started在Connection实际write guard内设置。发送前冻结所有实际必要资格与位置，宠自然HPMP回复不能冻结roster revision；需重核MP足够，模型before_mp应使用真实write时当前MP，避免排队期间回复错归属。预先发pending可先用当前值，写锁前更新模型及冻结MP再发布一次，不变请求意图。

CD按本entry+slot+petgeneration键：send guard成功时记started_ms，后续0/1/14至少至started+5000；保守发出即锁5000可接受但需文案为本次施放等待，不标服务器拒绝剩余CD。不得读取主人CD作为宠门禁；同槽换宠/新entry不继承旧演员CD。全局只有一个未决技能互斥，冷却期间可用主人或不同宠技能。未知结果只同步，禁止盲重发。

root在严格OwnerPet reducer after被接受且last_sequence==skill_rx_seq后调用observe_pet_target_owner；仅该当前宠已投影BC/BD可给pure stats，67/新entry不补MP。99调用现skill_alarm严格五字段→pure，归属需同原context/generation且write_started/RXfloor后。99没有手动标记：首批只平静无普通攻击；任何当前pending期间7B/7C战斗、世界combat target、主人或宠attack motion、召回换代/level变/目标替换或删除/连接变须finish unconfirmed，不能将自动99凑成成功。root在7B/7C处理前调用pet_target_combat(source=None)（attack_event已严格解析source），持续检查在正常packet reduction之后。目标同代死亡可保留原对象结果但不能重绑；未确认时确实无法安全归属则未决。宠普通攻击实际send成功后root调用pet_target_attack(slot)，实际7B/7C源为当前自有宠时也标记其entry/slot/generation战斗经历；在freshentry/更换代前不再提供该演员手动能力，以免stop后的残留自动结果误认手动ACK。无关玩家的战斗不永久封锁所有宠；pending时仍保守失效。新phase或66结束旧pending；新的ready只释放旧uncertain锁并保留prior_session，不补ACK。超时/异常仅自有current transport abort沿现reconnect，不重发。

T900结果1+该宠MP双证confirmed、14+MP抵挡resisted、0未扣MP failed、2/4/6/9未扣MP rejected、其它未知unconfirmed；value不展示。每宠CD/捕获归属与恢复由session维护；pure不是网络验收。既有安全capture99尾继续删去，若根接9A仅合法11B结构与尾value删去，不能将无初始化尾放报告。首实服只单次观察可能随机失败，不自动反复直至成功；完成后收回/恢复/重登核资产，更多机制与真实欠项独立排队。

<a id="contract-066"></a>
# T895/T896 · 8593普通回城卷轴跨入图契约

依据T893固定原字节及T895当前17列配置相同；仅普通8593，无目标map/坐标参数。root已根复跑T893 probe与result字节一致。

POST /api/inventory/use-return-scroll严格{epoch,request_id,source_slot,expected}；expected为八字段fresh普通8593/count1..999，量固定1，写84 slot03一次。profile由gateway/return_scroll_profiles.py提供，不改已有普通药物清单；客户端不接目的地、不虚构返回057。root独占HTTP/client/standalone/UI主接线。

纯ReturnScrollUse(request_id,epoch,source_slot,item,character,from_map,from_cell)在gateway/return_scroll.py；public返回独立clone：kind='use_return_scroll',request_id,epoch,source_slot,item,profile_id,status,character,from={map,cell},expected_after={source:record或null},observed={source85:bool,transition:bool,entry_inventory:bool},to=null或{epoch,map,cell},consumption_evidence=null/'source85'/'normal_entry_inventory'/'source85_and_entry_inventory'。status pending/transitioning/confirmed/unconfirmed/conflict；epoch是请求代，不随换图伪改。纯模型observe_source(record)、transition()、ready(epoch,map,cell,record)、finish(status)，严格类型原子失败，不含I/O。精确85消费后才source85 true；其它源记录冲突（原样不是成功）。transition只标观察，不凭单B0成功。ready由adapter仅正常同client B0→新66→完整68/69链调用；精确消费后态可confirmed，即使旧socket85未可见，但必须entry_inventory true并标证据normal_entry_inventory，绝不声称补到85。单85或单B0不confirm。新登录/真实reconnect只finish unconfirmed，永不调用ready补旧ACK。terminal不再升级；冲突/超时仅同步，不退款/重发。

独立ReturnScrollSession在gateway/return_scroll_session.py（不继承其它session、不复制登录/传送），root调用init_return_scroll；use_return_scroll(obj)；return_scroll_capability_view()={profiles:[profile]}；return_scroll_operation_view()；check_return_scroll_idle()；return_scroll_phase(phase)；return_scroll_transition(opcode)（在begin_transition前）；observe_return_scroll_packet(body)（skill_rx_seq递增后、通用world门禁前）；return_scroll_entry()（新66投影后）；return_scroll_ready()（69完整屏障通过后）。事件return_scroll_operation(operation=clone)，顶层snapshot return_scroll_operation/capabilities。root把check_return_scroll_idle接到共享互斥；没有public新低层发送接口，使用client.send_guarded。

发送前/写锁内复核epoch/client/zone/world/entry_generation、名字、存活、普通源全记录、完整pets/skills/68、stationary、无战斗/NPC不明/其它经济动作；request_lock、check_skill_idle/check_shop_idle已有门禁复用。不得将自己的刚创建pending卡死自己的guard；rid同语义返回原收据，异义拒绝，旧请求不重用。预先保留操作再写，RX floor/write_started隔离排队前包。使用独立pending字段，勿塞inventory_intent使begin_transition销毁。root协调共享门禁覆盖。

B0严格单字节，只有当前原client/world/zone且write_started的本次请求允许转换为transitioning；可选B1沿原client身份正常换zone，不等旧85延迟握手。源85可在world=None期间收集，但只能原zone、write后、尚未新66的来源；不可把旧85投影新world。新66须新generation、同原client同角色、已观察B0，建立新entrycontext；ready需同context/完整inventory/loaded/online。普通new-entry68仅这条合法链可确认后态；真正断线phase/replacementclient/不同角色/重复不明B0/第二无关entry标unconfirmed。状态history只按同角色展示；prior_session标记后不得倒填。超时与write异常最多恢复自有当前连接，沿既有reconcile方式，无blind重发。

root最小接线包括top state、on_packet早期85观察/B0钩子/66钩子/ready钩子、set_phase、初始化/重置以及公共锁和API；子任务不得直接修改这些公共文件。属性/金币/pet/其它物品一律不做本地预扣。F3/CC沿现诊断反馈，不推定未消费或伪造特定拒绝；静默超时unconfirmed。UI提示失败可能消费、目的地由服务器决定，正常背包选择/预览/取消/一次确认，操作后读取真实消费/地图，禁自动重发。

必要验证：count1/99、fullrecord/boolean/错源/slot边界；85/B0/新entry不同顺序、B0同map、丢85正常entry后态、单证、新登录不补ACK、取消零写、唯一写/迟结果/RXfloor、动态源/死亡/宠变/其它操作锁、写挂起/超时、不相关client/generation；真实测试由root专属另立有限用1流程。无生产能力接线前不得称可操作已实现。

<a id="contract-067"></a>
## T871–T873 · 群体治疗12原表现

T869已由root复跑原源并归档evidence/t869-area-heal-visual-source/source.json；固定SHA b7b0f04c80692c0e6521f61a75bac1438f16eca05ac2f6135ab8f2752823303c。纠正旧索引：220/221仅lv1/lv2逐目标，中心222。T870保存边界原证复跑相等；不改变既有HP恢复欠项。共同基线由本条提交确定。

T871独占tools/area_heal_effect.py、tools/build_area_heal_assets.py、tests/unit/test_area_heal_effect.py及自身任务；复用fireball原marked decoder及OR后word混合，禁改公共decoder。builder build_area_heal_assets(client_root, output_dir)，CLI --client-root/--output；新profile `area-heal12-ef120-ef130-ef412-rgb565-v1`。只输出0095.wav、manifest.json、area-heal-assets.js（global LRMM_AREA_HEAL_ASSETS）。支持独立tree/var输出，不写主库缓存。格式schema_version1、profile、tick_ms25、pixel_fields['x','y','keep','rgb555']、source_sha256（T869十二源）、sounds一个{id:95,file:'0095.wav',sha256,sample_frames:49376,sample_rate:22050,channels:2,sample_width:2,trigger:'effect_creation'}、effects按ef120/ef130/ef412。每effect字段按现area-stun格式：resource/script、slot0/trigger1/active1/attach2/pass(1,1,4)/direction0/action0/offset[0,0]、ticks_per_step2、timer_calls_per_tick(1,1,2)、completion_step(29,37,30)、completion_frame0、successor_trigger:null、creation_sound(95,95,0)、cleanup_rule:'target_completed_check'、steps[{frame,flags,visible,events}]、frames[{x,y,width,height,pixels}]；metadata可加审计数据但不代替逐源/逐帧核。无后继，无PNG alpha替代。

T872独占web/area-heal-presentation.js、tests/js/area-heal-presentation.test.js及自身任务。class AreaHealPresentation(pack,{now,audioFactory,baseUrl='area-heal/'}={})；API reset(context)、observe(operation,context,bindings)、retainTargets(bindings)、targetCompletedCheck(bindings)、draw(pass,ctx,binding,camera)、casterPose()/pose()、cancelPose()、setSoundEnabled、setVolume、destroy。context {world,epoch,generation}以对象同一和身份字段核；binding {kind,id,generation,resource,actor,ownerCell,targetCell,targetDirection,dead}，三格均{x,y}，selfkind3/gen0/resource0、petskind0..2/gen>0/resource>0，id同owner，绑定actor引用且同代。root负责将原targets转换当前身份，组件不得查世界单例。当前confirmed area_heal12/lv1或2、mp/area均true、总1、非prior/snapshot/history/http，仅实际自有row1/hp_observed=true/严格冻结target并当前同身份绑定播放；foreign null不补。按实际行序创建，center必须该行同operation.target才创建额外ef412，空或无绑定也消费request_id避免补播。去重context+request_id，不修改HP/MP/移动或发送请求。移动保持效果跟随，但cancelPose只终止施法姿态；HP0不强制删特效。selftype0施法20步交替50/25ms名义750ms由root门控；方向按有效行序最后一个目标，不固定选中中心。

root T873独占world-player/index/manifest/README/build_preview/scripts/test公共接线、目标绑定/场景层级/生命周期、共享缓存和正常Chrome。pass4地图后实体前、pass1每本体后，使用现actor.pos跟随。epoch/map/world/stream/pagehide/destroy以及对象换代清理，snapshot/history不重播。首批不伪造未核其它角色/宠目标姿态、远端和死亡隐藏规则，列视觉差异欠项；不为显示改动重复真实消耗。子任务提交待验收，root审核后顺序集成并有限资源/生命周期/正常页验证。

<a id="contract-068"></a>
## T862–T865 · 群体治疗12与422附加层实施契约

共同基线由root本条提交给出，T859/T860原源已逐字复跑；T861当前DB两级严格20列匹配并正常退出。实施不等于实服验收。群体治疗固定两级profile字段 `{skill:12,level:1|2,target:"own_area_center",mp_cost:70|100,max_distance:8,target_range:4,cooldown_ms:6000|5000,duration_ms:0}`。provider `profile(level)`无效返回None、`validated_profile`严格全字段；配置证据t861固定SHA。按fresh4A当前级取，不接受选低级施放。

T862仅新增gateway/area_heal_profiles.py、area_heal_intent.py、area_heal_codec.py及对应单元测试/自身任务。codec `area_heal_request(owner_entity,kind,identity)` 11B、kind0..3/private5B；`area_heal_result(body)`严格95/12/lv1或2/12+6N，返回沿area_skill字段与逐行额外value，重复结果字节一致。`area_heal_capture(body)`只对已校验12返回原hex安全包（若沿旧接口则明确root），不修改旧11。pure `AreaHeal(request_id,target,before_mp,barrier,*,source_id,owned_targets,profile)`；owned_targets严格list，1–4项，各 `{kind,id,generation,resource,hp,max_hp}`，包含self和中心；selfkind3/generation0/resource0，宠kind0..2/generation>=1/resource>0；id均owner，唯一kind。公开target严格4字段，结果每行 `{kind,id,raw_result,value,target:null|4字段身份,hp_observed:null|bool}`。不额外公开HP值；世界及原包保留。`observe_owner_stats(values,seq)`同次BC原子核HP/MP，`observe_pet_stats(slot,generation,values,seq)`匹配冻结代；`observe_area(parsed95,seq)`缓存前置HP，用实际名单确定义务；`observe_alarm(parsed99,seq)`，`finish`。自有未知/换代行不得按foreign跳过。副宠任一冻结身份变更时root保守finish unconfirmed，无重新归属。MP相邻扣级cost，原满HP同值有效；成功仅匹配95总1/全部行1/唯一名单+MP+所有自有行HP，foreign仅报告。终态幂等、坏输入原子、水位/身份/代际均保护。

T863仅新增web/area-heal-ui.js、tests/js/test_area_heal_ui.js及自身任务。global AreaHealUI(view)，view.live和areaHealGate()；沿现AreaStunUI/PetHealUI的sync/event/clear/busy/getProfile/select/confirm/cancel，另selectTarget(kind=3)；DOM area-heal-{target,select,confirm,cancel,preview,status,results}，target为select，值3本人/0..2自有宠。快照area_heal_capability，skills_state同键，shared skill_operation严格上述形状加epoch及可选raw_result/prior_session/started_ms。POST /api/skill/area-heal body `{epoch,request_id,expected:{skill:12,level,mp},target:{kind,id,generation,resource}}`。只当前自有身份/完整stats/静止/距离/技能/共享门禁，预览和取消零POST。结果逐行保留名义value但不标净恢复，HP仅已有world，foreign明确仅报告；旧epoch/迟到HTTP不得反转SSE。root拥有HTML/world-player/快捷栏/共享门禁，不由子任务改。

T864仅新增tools/forest_attached_effect.py、tools/build_forest_attached_effect.py、web/forest-attached-effect.js、对应有限tests/unit和tests/js及自身任务。固定422/ef810原源pin、6帧25ms独立循环、RGB565稀疏原核，不改现Counter组件。builder显式--client-root --output写自己var；root独占公共缓存。JS global ForestAttachedEffect：constructor(pack)，draw(ctx,binding,pos,camera) 首次实际draw从frame0，step25ms()仅推进已初始化实例，retain(bindings)清除已删除/换代，clear()。binding严格 `{epoch,map,generation,key,entity_generation,resource}`，resource422；generation为GameplayUI独立forestGeneration（仅sync变化，不能用会因选择按钮递增的generation），entity_generation为原实体entry_generation或自有宠generation，key保留实际entity namespace。同ID不同代必须新实例，暂时离屏仍保留tick；draw之前未成功资源/画布条件不得提前初始化。动作/方向/HP不进入counter身份，无额外音频。root在sprite主体前接draw、同场景40Hz接step、每render依据权威world全量存续列表retain，不以屏幕可见列表删离屏实例。

T865 root独占共享网关/路由/捕获/会话与GameClient/private98，world投影先于HP观察，原OwnerPetSession成功投影后再送宠HP；公共UI接线、缓存、Chrome和实服。沿共享锁/CD/history/写前完整重核；未知结果恢复不重发。根审与离线后使用arlen当前fresh12lv2、自有中心一次，依据实际95名单验HP/MP、恢复/退出；不制造伤害追多目标、不替代第二账号。422为显示修改只做原像素/生命周期/正常页检查，不套经济实服门禁。所有子任务无外部操作权，停止后提交待验收。

<a id="contract-069"></a>
## T854–T856 · 同族延时药扩至自有出战宠

T853已确认56项原SCT目标列8=1及target0..2原服分支，复用T849当前配置，不重跑整套研究。新profile `ordinary-own-active-pet-stat-delayed-v1`，固定同56 ID，使用T849可信provider clone，target仅`own_active_pet`，保留stat/amount/client_delay_ms/current配置证据并补T853证据/live_pet_use_verified=false。旧10 profile ID/功能保持；新能力显式client_delay_ms。回执profile取operation冻结profile；API和双证格式不变。

T854独占gateway/pet_stat_consumables.py、对应tests/unit/test_pet_stat_consumables.py和可新增test_delayed_pet_consumables.py、自身任务。不改session/公共网关/浏览器；纯profile、回执识别及有限专项后提交。
T855独占web/pet-stat-item-ui.js、tests/js/test_pet_stat_item_ui.js和可新增test_delayed_pet_stat_ui.js、自身任务。view新增可选`consumableDelayRemaining(profile)`回调：新族返回0可用，正整数等待，null/缺失/非法关闭；旧10无需回调。root提供共享GameplayUI原锚，UI不得复制解析计时表或写world。pet UI仅一个本地重绘timer，在等待正值时安排、取消/clear/pagehide清理，归零重核并paint而不POST/不清pending。新族按精确56 ID/stat/amount/delay验证能力与历史；选择/取消仍零POST，确认每次重核同一回调。原收据/恢复/迟到HTTP保护不降级。
root T856独占pet_stat_session.py、standalone.py、gameplay-ui.js共享remaining支持宠profile、world-player.js回调注入、默认test接线及集成浏览器/实服。prepare在旧ID查询及完整源宠前像验证之后、submit之前；写前完整重核加共享gate；实际发送mark/finally两处同时覆盖PetStatItemUse。绝不新建pet计时表；同主人同ID主人↔宠/宠↔宠和20总容量共用。旧10维持原兼容语义，发送未知保持资产锁。
新增族实施不等于实服验收；T747/T751宠HP保存回退仍欠。默认资源缺失跳过/合成必须按实说明。共同提交由root完成本条及T851/T852收束后给出；无子任务外部操作权。

<a id="contract-070"></a>
## T833–T834 · 普通堆叠13项拆合扩展

依据T832和docs/evidence/t832-stack-family，复用原83/双85/公共锁/history。固定集合 `[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391]`，max999、完整八字段/strict int/五附加字段0。未知、max1、时效/附加/协同不放开；不同ID双single仍既有swap，其余跨ID禁止merge。目标空时1<=q<S；目标同item未满且T+q<=999可合并，源为0清空；不预测原服截断或交换。

- T833独占新增gateway/inventory_transfer_profiles.py、inventory_transfer.py、inventory_transfer_session.py及对应纯/session专项和自身任务。provider导出`TRANSFER_ITEMS`固定tuple、`transfer_capability()`独立clone `{profile_id:'ordinary-stack-transfer-v1',items:[固定排序13项],max_count:999}`、`ordinary_stack(record,slot)`严格完整普通记录bool。pure/session共用provider，merge显式同item，API/收据/history形状不变，不改standalone。
- T834独占web/inventory-transfer-ui.js、tests/js/test_inventory_transfer_ui.js及自身任务。读取顶层`inventory_transfer_capability`；精确形状/排序/值正确才开放13项，缺失/畸形仅旧3704。新动作与历史收据验证分离：收据可按已证族解释，操作必须当前能力；能力变化使未发选择/预览失效，不补旧ACK。UI新增公开`quantitySource(record,slot)`与`quantityTarget(source,sourceSlot,target,targetSlot)`供root的drag复用；后者按当前能力核同item/目标空拆分或未满同item合并，不包含swap。
- root独占standalone snapshot能力接线、inventory-drag-ui.js、index正常帮助文案、浏览器驱动/实服/缓存/公共接口；drag只调用上述方法决定新族数量预览，不另写不同白名单；drop零POST，确认仍原UI/API。
- 旧3704/普通single swap/整堆move及相关拒绝、旧epoch、迟到HTTP/full68不补ACK继续保护。所有新文件不依赖本地cache/config/外部。先有限离线与正常页验收，再选现有319普通堆拆1/合1（必要恢复及所选保存）；不为13编号逐一重跑全套实服，不把代表机制验收说成逐项实样。

<a id="contract-071"></a>
## T823–T824 · 319/201附加等级1→2实施契约

原依据T822与t822-option-upgrade-source；实施不等于当前部署或实服已验。首批只开放319材料→普通201的现有option1/level1，duration/synergy/level0、单件。5910原rank0仅耗材保留，另列未实施的已确认拒绝/失败范围，不伪称可成功，也不移出总范围。

- 复用同API/kind/C3、公共锁/写前重核/RX屏障/历史，无新端点/重试路径。新增精确七字段profile：`{'profile_id':'ordinary-option-upgrade-319-v1','material_item':319,'target_items':[201],'quantity':1,'option':1,'option_level':2,'random':True}`。旧875顶层及875/311 profile形状不变；profiles列表按875/311/319顺序。旧两profile快照仍可显示旧能力，不能凭缺失列表开放319。
- 材料319完整8字段、count1..999、五附加字段0。新增纯`enchant_target(record,slot,material_item=875)`验证与材料匹配的目标：875/311仍0/0的201/5910；319仅1/1的201。保留`ordinary_record`原默认target语义，不能为319把311的已附加目标放开。材料选择改变要清理不兼容目标/预览。
- 319 result1目标1/2；result2完整1/1保持；result3目标空；result4完整0/0（装备保留、附加属性清除）。三证实际材料85+C4+目标85才confirmed；result2也需实际原样85，result3重复清空幂等。C4 result4仅3字节kind0无目标槽；875/311遇4不得确认，按冲突处理；5等未知仍拒绝。允许写后预结果候选1/2、1/1、空、0/0，匹配后锁定，冲突诊断保留各合法候选，不能倒填确认。
- 正常UI明确“消耗1材料；升级可能失败、清除附加属性或销毁装备”，结果分别显示成功升级/失败保留/销毁/属性清除；不标数值概率、不改变原规则。level2或0/0不满足首批319再次入口，不做自动连升。已发送取消仍不撤销，不以新68或重登补旧ACK。
- T823独占enchant_profiles.py/equipment_enchant.py及纯专项；T824独占equipment-enchant-ui.js及其JS专项。root拥有equipment_enchant_session、普通319商品精确profile与当前配置核查、GamePlay公共反馈、集成和实服。T821独占角色growth-ui/HTML，与两者不交叉。

<a id="contract-072"></a>
## T806 · 311随机附加属性扩展

复用875的API、kind、两源完整前像、C3、公共写锁/RX屏障与恢复，不新增重试路径。保留旧顶层enchant_capability；新enchant_capabilities.profiles列875与311两个精确七字段profile。311目标201/5910未附加普通背包单件，max999消耗1，不能自动改概率。原失败读取目标rank（不是kind）：201 rank3可销毁，5910 rank0无行只保留。

C4 01 00 target成功，材料减量85＋目标1/1的85；C4 02 00失败保留，材料减量85＋目标原样85；C4 03 00失败销毁（本范围只201），材料减量85＋目标空85（原顺序可能清空重复）。三项实际写后证据齐全才status confirmed，confirmed表示结果已核实，不代表随机成功。C4 00 00仍是不消耗的rejected；变更后拒绝或分支矛盾conflict。full68只能重建资产，不能补旧请求ACK；未知结果不重发。无目标ID的result2/3仅路由本会话唯一意图。

正常UI按目标提示随机失败可保留/销毁，结果分别说明材料消耗与目标归属；冲突接受该profile各合法候选后像以保存矛盾诊断，不能因此确认成功。T807独审发现result2→3矛盾时旧后像被UI拒绝，root已补并覆盖恢复历史。

311静态价0与部署相同，NPC77 menu2与sale已核；只在真实新9C列出时可购买。原零价成功仍要求新增85与同余额BE，两证皆必要；单同值BE也能是失败，不能确认。T808只允许已批准311的0价，其他未知/缺价及旧商品限制不变；不从静态表伪造目录。NPC77“还没开门”原文保留，营业与否由真实目录结果判断。T811实际311/201取得1、2、3三类结果（五次1/2/2/2/3），不能由有限样本推断概率或扩展到未证配方；未决切点/5910等仍待。

<a id="contract-073"></a>
## T792–T795 当前装备附加属性与113接入约定

T790原17窗口/6物品行已root精确复跑，T791原地图结构/普通gate亦复跑同hash。下批共同基线由root提交确定。装备强化与地图实现独占文件，root独占Standalone/shared history/LiveConnection/world-player/index/manifest公共接线与唯一实服。

- 首装备机制仅875→普通201或5910，背包两槽不同，material完整8字段count1..999且五附加字段0，target完整8字段count1且五附加字段0。原restrict326 bit6必成，非网关保底；201对当前type0不能穿戴，不能因可强化改角色mask。能力顶层`enchant_capability`来自`gateway/enchant_profiles.py`精确clone。未完成当前配置核对前不启网关实服；取得路径root查当次9C。
- 玩家意图`POST /api/inventory/enchant`仅`{epoch,request_id,material_slot,expected_material,target_slot,expected_target}`；唯一C3 `c3 00 target material`，数量固定1。共用inventory锁/请求历史、写前同epoch/client/zone/world/entry/owner及两完整源重核，不另建经济传输/重发循环。
- 纯模块`gateway/equipment_enchant.py`：`enchant_request(target_slot,material_slot)`；`enchant_result(body)`只kind0，success `c4 01 00 target`→`{result:1,target_slot:n}`，failure `c4 00 00`→`{result:0,target_slot:None}`，其他抛ValueError且不得猜成功。`EquipmentEnchant(request_id,material_slot,material,target_slot,target)`：public `{kind:'enchant_item',request_id,profile_id,material_slot,material,target_slot,target,status,expected_after:{material:null|record,target:record},observed:{material:bool,target:bool,result:null|{result,target_slot}}}`；property request_id、material_slot、target_slot。`observe(pocket,slot=None,full=False)`仅实际85，`observe_result(pocket,result)`仅实际C4；`finish('unconfirmed'|'conflict')`。三个当前写后证据才confirmed；无资产变化的C4拒绝rejected，有变化则conflict；重复幂等终态锁定，缺证unconfirmed/full68不能补ACK。纯模块不改world、不拥有epoch/writeguard/网络。网关未知C4保留必要诊断，仅当前pending进入恢复，不降级既有终态。
- `web/equipment-enchant-ui.js` global `EquipmentEnchantUI(view)`，view包含live和`enchantGate()`返回空串允许；四按钮/区块接口源`enchant-material`、目标`enchant-target` selects，`enchant-preview`/`enchant-status`，`enchant-select`预览、`enchant-confirm`、`enchant-cancel`。class提供sync(snapshot,generation)、event(event,generation)、clear、close/cancel、busy、selectMaterial(slot,record?)、selectTarget(slot,record?)、select()。顶层能力严格验证；主页面材料按钮调用selectMaterial。当前确认发一次完整意图，取消零POST，不假改槽/属性；迟到HTTP不可改SSE终态。phase/owner/epoch/stream/profile/两源变更失效，已发送不因关窗释放。root先投影85再转事件；三证收据才确认，fullsnapshot不能替旧请求补证。
- T795只拥有map113构建注册与原区域manifest/专项测试，独立var导出；root随后同步gateway manifest SHA、web map白名单/正常资源入口及旧八图provenance。113无新解析规则，复用现有通用实现；实服入口111attr151↔113attr151，实际位置只来自新66。默认生成目录不得被子任务覆盖。

<a id="contract-074"></a>
# T784–T787 · 普通固定发色使用

配置已核806/807/808普通单件：profile_id ordinary-dye-<item>-v1、item/name/target3/quantity1/color，具体由gateway/dye_profiles.py定义，snapshot新增dye_item_capabilities={profiles:[...] }。只有完整八字段普通源（count1及五附加字段0），不能用maxCnt0当不可使用。三固定色不是随机，同色仍耗一件。

POST /api/inventory/use-dye：严格{epoch,request_id,source_slot,expected,expected_color}，expected是完整源记录，expected_color是本次预览的主人当前u16颜色，不接受目标/颜色选择/数量参数。共享inventory_intent/request去重/经济锁/写锁内guard/RX floor/同world与entry上下文；expected_color/源/死亡变化在写前阻止。结果未知只重新同步，不重发。root负责接共享会话，代理不得私改公共I/O。

纯gateway/dye_item.py：dye_use_request(source)返回84 slot03；character_color(body)仅严格4字节FC/通道0，返回{channel:0,color:u16}，其它拒绝。DyeItemUse(request_id,source,item,*,color_before)依据固定profile，不允许外传染色值；属性request_id/source供现inventory调用。public返回独立clone的严格字段{kind:'use_dye',request_id,source_slot,item,profile_id,status,state_before:{color:before},expected_after:{color:fixed},observed:{source:bool,color:null|u16}}。status pending/confirmed/unconfirmed/conflict；observed.source只在实际源85清槽后true，color保留实际FC值包括冲突值。

observe(pocket,slot=None,full=False)、observe_color(pocket,channel,color)返回None或terminal字符串；同会话两证任意顺序确认，重复幂等，full68/源替换/色值冲突不能造成功，full68终止unconfirmed。finish只接受unconfirmed/conflict且不覆盖已有终态。非法输入原子失败，不改输入。root保证write后floor，pure不生成状态/transport；正常结果无独立ACK，不把新66颜色/68补入旧意图。

root处理FC先投影world.player.color再emit character_color(channel0,color)，前端LiveConnection先核事件类型/当前epoch/stream和u16字段，正常world-player dispatcher再先更新当前world后分发UI/AvatarRenderer.select(valid)。事件依旧受epoch/stream/id隔离；未知channel/畸形包不得更新颜色，必要脱敏诊断沿原网关。原FC没有实体ID，只更新主人，不推断远端发色广播。

DyeItemUI(view)沿PetStatItemUI的独立world/epoch/generation、view.live和view.dyeItemGate()空串允许；sync(snapshot,generation)、event(event,generation)、selectSource(slot,record)、cancel()/clear()及busy getter。DOM dye-item-confirm/cancel/preview/status，背包外部入口由root调用selectSource；不要求独立select按钮。正常预览显示名称/固定颜色名/消耗1件，原色相同要明确提示仍消费；不在确认前修改角色外观。唯一POST使用上述body，当前回执确认只读；颜色事件本身不冒充消费确认；同会话刷新保持已知操作，inventory_previous只读历史且不自动重发。晚HTTP不能覆盖SSE，未决refresh最多一次。shared gate优先沿已有约定，不让自己的preview锁死自己的提交。

T787仅导出已证type0既有装备和空装备两组合×三固定颜色；不据资源生成宣称实际使用/存档/Windows已通过。root接索引和缓存清单，所有其它角色/装备缺精确图继续明确未导出，不能用旧发色蒙混。

<a id="contract-075"></a>
# 公共接口与协作契约

基线：143063a；最后更新：2026-12-06。公共代码由主 agent 协调，子任务只能写分派路径。

- 网页发送意图；网关校验 epoch、会话就绪、目标和条件。资产/伤害/属性只由服务器消息更新。请求发送不代表成功。
- 地图或连接换代递增 epoch，旧请求拒绝，迟到事件不写新世界；资源异步另校验 generation。
- 普通物品、地面核心和宠物记录分离。经济操作不明确时阻止重复提交并重新同步，不盲目重发。新增协议须有原客户端/服务端定位及精确字节约定。
- 旧历史证据保留；新增报告包含提交或工作树指纹、环境、步骤、结果和未验证范围。离线/回放/浏览器/实服分别记录。
- 不输出配置账号密码、认证票据、HTTP token；诊断仅非认证白名单或脱敏元数据。
- 全部真实操作由主 agent 登记单一操作权；其他 agent 禁止登录、操纵角色、关连接和重启网关。
- 本批研究共享只读基线，报告文件独占；后续并行实现优先独立 worktree，共同接口由主 agent 顺序集成。
- 新任务先读 CURRENT、CONTRACTS 与对应任务文件；研究任务完成仅待验收。

<a id="contract-076"></a>
## 按可玩功能推进（用户重心调整的执行约定）
交付单位是玩家可操作入口、服务器权威结果及相关异常闭环。可靠的解析、导航、普通UI操作和既有验证器直接复用；只在具体未知行为阻碍当前闭环时继续研究。相同操作因角色等级、位置或已有材料变化，不自动新建一整套研究/测试矩阵；应更新明确前像并复用已有机制验证。
真实随机掉落出现后，在同次有界运行内及时完成可安全执行的拾取，避免在掉落未入袋时为审查主动结束会话。源冻结、单一操作权、真实个人拾取双证、未知经济结果不重发仍保持；必要恢复按已证流程执行。根审可在正常关闭后核对已归档结果，不把每个内部步骤变成新的等待节点。普通报错先定位实现、验证假设或环境变化，再作最小修复；不得凭修改期望将原失败报告改为成功。

<a id="contract-077"></a>
## 已集成背包意图
`POST /api/inventory/move`: epoch、request_id、source_slot、target_slot、expected完整源记录；仅整堆→空槽。锁内重验epoch/快照/目标空闲；同ID不重发。同一会话最多保存256个ID，达到上限提示重登。实际协议无事务ID，仅双槽或全量状态后置条件确认，超时/不一致重登取全量。此时阻止拾取/新背包操作；旧操作不跨epoch重放。

<a id="contract-078"></a>
## 当前外观缓存
`tools/build_supported_avatars.py`默认从已审核非认证历史fixture构建组合；运行中按 `type:weaponItem:armorItem:color` 精确选择，缺失明确占位。图块宽高和anchor来自生成元数据（当前164×160/[82,120]），禁止写死160裁切。异步加载用当前session/stream有效性校验；T194/T196纠正：显式head颜色目标为layer4头发；T012旧body层结论作废，颜色算术仍按原RGB565路径；es017按T008–T010，坐骑仍未覆盖。

<a id="contract-079"></a>
## 普通HP药水（待实服验收）
`POST /api/inventory/use-hp` 接收epoch、request_id、source_slot、expected完整记录；固定普通3704/角色3/1个，不接受任意目标或数量。满HP仍允许并显示消耗提示，死亡或未知/不一致生命状态先同步。与移动和拾取共用资产操作锁/ID空间，HP与源减量都观察到才能confirmed；同值HP合法，不能凭HP增量反推因果。发送异常或确认不全只重取权威状态，不重发、不还原本地数量。迟到HTTP不能覆盖SSE确认或新会话状态。

<a id="contract-080"></a>
## 通用NPC（当前281/295/383打开、283既有免费传送）
A6固定npc索引0..63和choice两u16；A7原始ID/NUL文字完整保留，F3只作编号/参数提示不归因结果。`/api/npc/open/select/close`带epoch；打开/选择还含request_id、npc_key、expected_resource，选择必须当前revision与服务器唯一非零选项ID。close仅清本地菜单且必须匹配active request_id，不发送choice0。pending关闭仍保留锁直到旧回复或超时，不重新激活。
DialogSession单pending/256ID、防重、资源身份检查；移除或同key换资源立即使菜单及pending失效。请求超时/发送不明只同步不重发，旧epoch/client/flow不得中断新连接。NPC/移动/战斗/资产意图共享请求锁并校验冲突。菜单收到只表示received，不表示经济结果成功。
`npc_policy.py`仅记录逐分支证据覆盖，不替代Lua规则；281/295仅打开，未审核选项禁用；283 choice2保留既有免费057→111实服子范围。长时部署版本变更与其它服务仍需后续验证。

<a id="contract-081"></a>
## NPC放置阻挡、A7显示及宠物完整快照（T022–T027）
- world.npc_block_centers 是当前入图epoch内已观察权威kind5位置的去重数组。3×3/mask7叠加私有flags，不修改资源。6d/服务关闭不能清除已观察放置；新66/跨图/重连重建。npc_blocks事件带完整数组，SSE快照恢复覆盖。网页所有通道查询共享叠加flags；已失效预测边遇自由权威位置纠正须丢弃，不能卡在blocked端点。尚未验证动态NPC搬迁/地图服务重载，不推断所有来源。
- A7 items及顶层text_encoding_valid来自strict GB18030成功与否。原text及ID不改；仅true在显示层将@展开换行，@@为空行；无标记/非法编码安全字面回退。DOM textContent，单项一个按钮，内部换行不改ID/策略。原Windows ACP/字体等差异仍待对照。
- pet_entry保留完整120字节record_hex与SHA256 raw_hash；storage0槽0..2，storage1槽0..19。variant仅记录record30原数值，不猜业务含义。hash会随HP/经验/时效变化，不能作为永久宠物身份。
- 新66清空seen并创建PetSnapshot；成功67在初始阶段检查同槽冲突；成功68才设置world.pets_snapshot_complete。零宠允许，缺67不能凭预期数量猜完成。全局ready同时要求完整屏障、REQUIRED及出战槽，不能提前69。任何非online phase将完整标记置false；新client/epoch不能继承。on_packet异常沿已有run_session fail-closed关闭重入。

<a id="contract-082"></a>
## 核心拾取意图与跨资产串行（T028–T032，待实服）
- 70 kind1公开resource/variant，绝不作为item/count；id为裸0..255槽。每次70赋新generation（同epoch单调），expected完整{id,kind,resource,variant,cell,generation}，前端选择/接近/发请求均绑定此版本。
- /api/core/pickup必须epoch+唯一request_id+expected，ready+完整pets快照、活着、无移动/战斗、距目标≤1、口袋<20；和move/use_hp共用inventory_intent、inventory_requests及request_lock。普通pickup也全局只允许一个pending，避免无ID86误归属。
- 双证：请求前空storage1槽的新有效67资源相符，以及同drop自己的kind3/id的87；顺序不限。已有宠物HP/经验变化和任意地面消失都不是成功。宠物记录立即独立按服务器同步，不虚构回滚；intent仅报告confirmed/rejected/conflict/unconfirmed，终态不被迟到HTTP/缓冲包覆盖。
- 86只有唯一请求时可判归属拒绝；已出现partial新记录/own87又86则冲突。drop复用、未知91口袋变更、partial/发送/确认超时都重新认证完整快照，不自动重发81。普通pending遇他人87/71/离开可见也先重同步，不能直接腾出86归属窗口。
- pet事件携带完整解析记录；pet_snapshot complete=false使UI禁用核心拾取。口袋20槽只读，不提供管理/转移/合成。原六宠没有消费权限。
- 网页HTTP明确拒绝恢复此前操作视图并显示原因；网络不明refresh只重开SSE/GET快照，无login或经济重试。原始core地面、口袋与肖像已按T034/T038/T040/T044映射；缺失组合仍明确回退。

<a id="contract-083"></a>
## 移动来源时刻与交互范围（T039）
75/76的历史字段名deadline实际是本段移动起始tick，不是目标到达保证。核心/NPC门禁不再按tick推断到位；只接受权威cell与target均在服务范围且互距≤1的可通行段（原ComPathFinder只会到目标或停止，不会绕出范围）。pending移动仍阻塞。
角色主动攻击会使位置证明失效；72只清攻击预约，不保证清queued移动，未收到的旧75可能与新目标相同。因此motion_attack_tainted只由新66清除，任何同epoch移动回复不能恢复它。当前核心UI在战斗后第一次点击时仅POST /api/resync，恢复后要求重新选择核心；这是保守临时差异，不宣称原版交互已完整复刻。NPC同样不允许未证明位置，战斗后首次打开仅同步并提示重选。
/api/resync仅持当前epoch、ready且无未决资产/NPC操作时关闭本客户端连接并重入，不发送经济请求。移动/攻击/停止统一有界发送；结果不明只中断自己的连接同步，捕获epoch/client/world，旧发送返回/异常不得写或中断新会话。

<a id="contract-084"></a>
## 被动装备与角色全量属性（T037/T043）
8A/B裸u16 actor：own只改equipment对应槽及player.appearance；known kind3远端仅equipment_observed和appearance，unknown不创建实体/不写本人。equipment_delta事件字段scope=own/remote、key=null/3:<actor>、actor/slot/item或null/appearance/opcode/reason/received_ms，epoch/id由emit。8B reason2可能时效销毁，不补pocket，不推成功。BC03严格33B：stats[2:30]、free_points u16[30:32]、budget[32]，player_stats携带完整14项和HP；其余actor布局不猜。网页只接受当前epoch/stream，己方equipment或inventory变化重选avatar/effects；不重建远端运动对象。无穿脱意图/按钮或真实正常穿脱验收。

T039后续扩大NPC门禁：对较长段仅在以target为心、floor((D+dx+dy)/2)为半径的整圈都处于NPC16格范围时放行；原native严格降分确保任何阻挡导致的替代步也不越圈。不按时间猜位置；核心radius1不增加长段放行。独立源审复核通过。NPC战斗污染时首次打开也只同步后重选。

<a id="contract-085"></a>
## 角色技能只读快照（T048–T055，只读子范围已实服）
4A全包严格解析，仅发布skill/level/allocated_sp；4B未知尾不输出、不抓包。46是可用技能点，非属性分配点。两个合法section都到达才skills_snapshot_complete，且为69必需屏障。skills_state携带完整skills/skill_points/complete，同epoch/stream投影。所有非online阶段锁存技能输入直到新66；47/49暂未解析时清空、失效并关闭自己的连接取新快照，后续缓冲包不得恢复旧有效性，不发48/98。原目录31项纯原文不推断已学或可用；I键和按钮只查看，输入框/组合键/重复键不触发。角色当前MP仅来自stats11与BD/BC更新，不从静态技能表猜消耗。学习/升级/施放/快捷栏仍另行实施。

<a id="contract-086"></a>
## 固定角色自疗（T057–T063，正常子范围已实服）
/api/skill/self-heal仅epoch、request_id、expected={skill6,level5}；私有身份在当前GameClient同zone首66绑定，handoff冻结、关闭清空，不接收/公开HTTP身份或原始98。单pending、256ID幂等、共有请求锁与资产/NPC/移动/战斗互斥；权威HP/MP合法、MP>=70、完整技能6/lv5，4秒本地共享冷却来自T056当前表，server拒绝权威。匹配99(1)+发送前RX屏障后HP10/MP11观察才confirmed，BD03严格5B或BC03完整，HP同值合法；2/4/6拒绝，未知/不全/冲突/异常只重同步不重发、不回滚。所有回调/计时器守护client/world/epoch；非online保留unconfirmed，新66标prior_session，不倒填旧成功。SSE skill_operation只投影当前流，HTTP不得覆盖终态。选择/取消不发请求，显式施放一次UUID，满HP仍消费70MP；T063已有唯一98、HP同值→MP-70→99(1)、同ID不重发/旧epoch拒绝/正常重登证据；T067 HP-only边界恢复已验，保持unconfirmed不倒填成功、只发一次98；其他切点、真实拒绝、动画声音及其他技能仍未验。

<a id="contract-087"></a>
## T068/T069固定自疗表现接口（实施中）
公共基线35cb170，共享目录独占文件。资产global `LRMM_SELF_HEAL`，profile `selfheal6-ef140-rgb565-v1`；schema_version1；steps=[0,0,...,20,20]；tick_ms25，ticks_per_step2，completion_step41，cleanup_next_tick=true，offset[0,0]；frames每项{x,y,width,height,pixels:[x,y,keep,rgb555]}。actor={type:0,action:3,direction:0,step_ms:[50,25重复10次]}；sound={id:95,url:'0095.wav',sample_rate:22050,sample_frames:49376,channels:2,sample_width:2}；source_sha256保留原文件hash。生成目录web/selfheal，脚本selfheal-assets.js；构建子任务只写var/t068-selfheal-assets。
运行时global `SelfHealPresentation`，constructor(pack,{now,audioFactory,baseUrl='selfheal/'}={})；reset(context)清实例/声音并记录新context，observe(operation,context)只接受当前context、self_heal/6/lv5/confirmed、非prior_session唯一request_id；snapshot只reset绝不observe。pose()返回null或{action:3,direction:0,step:index}，draw(ctx,position,camera)在actor之后绘制，setSoundEnabled(bool)/setVolume(0..1)控制一次声音，destroy清理。默认声音关闭，由根agent接入正常设置。tick按elapsed离散25ms，2050ms重置frame0，2075ms移除；step_ms只管角色750ms。同步清理不改HP/MP，不发HTTP。root负责事件接入、avatar step override、页面/构建清单和浏览器整合。

<a id="contract-088"></a>
## 被动金币（T072，待实服）
66角色record20:24为u32绝对金币，world.player.gold；BE严格5B替换，gold事件{gold,received_ms}及emit的epoch/id。单独金币更新不代表购买成功。非online使独立gold_context失效，新66才恢复；初始入图66后可收BE。网页只接受当前epoch/stream/ready事件，整数0..4294967295；断线显示待同步不沿用旧余额消费。无商店购买调用。run_session每轮packet闭包固定owner，旧轮callback不得因循环变量重用命中新client。

<a id="contract-089"></a>
## 商店目录（T080/T084/T086；T090真实66/111子范围通过）
/api/shop/open严格epoch/request_id/npc_key/expected_resource，只允许证据policy内当前可见kind5商人，alive+权威16格范围+无移动/战斗/资产/NPC/技能未决，固定9Bmode0。256ID缓存、同ID不重发；request_lock共享，状态在await前建立。9C全包解析为原始slot/kind/resource/base_price/tax_ratio，收到仅received，不表示成交。close仅本地隐藏，未决锁仍等旧回复；旧ID不得关闭新目录，前端新B intent优先于旧A目录绑定关闭。新66替换context；非online锁存，旧client/world/epoch/flow/zone不能写新状态或关新连接。52仅严格mode0/1保守失效，非购买ACK；NPC移除/复用同理，不能擦NPC阻挡。未知/超时关闭自己的zone重同步，不自动重发。UI严格当前epoch/stream，snapshot不请求；卖出未开放，购买另按下节固定范围。

<a id="contract-090"></a>
## T093–T099固定单件购买（单件正常子范围已实服）
仅66/111目录kind2 item806，base100/tax100/quantity1/total100，T092已固定SQL核实18字段；T099实服唯一9D/双证/正常重登及T098after身份金币保存通过。BuyOne806纯状态以发送前完整pocket/gold及现RX屏障为基线，新空槽普通806×1的85与BE余额-100双证确认；同值BE不判成功/拒绝，部分或未知只恢复不重发。API /api/shop/buy-one严格epoch/request_id/npc_key/expected_resource/revision/slot/expected(kind/resource/base_price/tax_ratio/quantity/total)。状态world.shop_operation与shop_operation事件；与只读shop_session分离，关闭目录不撤销已发购买。root拥有公共状态/锁/接线/真实操作，T093仅pure模块+tests，T094仅ShopUI+tests。纯状态/传输/正常UI已编码，仅66/111的806单件正常路径已验，不推广至其它商品/出售/中断。关闭目录不能使已发送购买的HTTP结果失去归属；购买有独立token/version，明确拒绝解除UI锁，未知只刷新，SSE终态优先迟到HTTP。pending持续绑定同request_id；旧epoch/client/world/zone/flow不得写世界或关闭新连接。

<a id="contract-091"></a>
## T104 既有经济发送取消与终态锁存
背包移动/普通3704/核心共用submit_economic，发送返回、失败、取消和计时器绑定epoch/client/world/zone。取消保持CancelledError，仅本操作pending时标unknown并关闭本连接同步，不能中断新上下文；已确认不降级。非核心库存/HP观察器必须对应request状态pending，终态unknown/conflict不能被同连接迟到包升级；实际权威资产照常投影。该规则不新增任何经济重发。

<a id="contract-092"></a>
## T105/T106/T108/T113普通3704数量转移（正常子范围已实服）
仅普通3704、maxCnt999、selected记录option/option_level/duration/synergy/synergy_level全0。split目标空且1<=q<源数，merge目标同普通3704且1<=q<=源数、目标+q<=999。通用交换/不同属性/满目标/时效另列未实现，不能误发可能交换的83。POST /api/inventory/transfer仅{epoch,request_id,source_slot,target_slot,count,expected_source,expected_target}，expected_target空槽为null，两槽为完整当前记录。root持有公共接线/锁/后端意图；T105纯InventoryTransfer及unit、T106独立前端模块及JS测试，均无实服权。公开inventory_operation kind=transfer/source_slot/target_slot/count/item/target_item/mode/status，公共事件仍inventory_operation；数量与两槽仅由85/68变动，不乐观写入。两相关85与精确数量后置条件才confirmed；full68不是ACK，原前置可判未完成，否则不倒填确认。关闭发送前选择无83，发送后关闭不撤销，unknown只读刷新/网关恢复不重发。API和网页已接线，T111离线Chrome及T113真实拆1/合1双85、三正常会话重登与新SQL身份保存已通过；partial及其它物品仍另调度并检查总数与槽位，stack serial可0/重复，不能套806购买的新增唯一serial规则。

<a id="contract-093"></a>
## T109/T110取得连接写锁后核验归属
Connection.send(payload,wrapped=False,guard=None)取得自身lock后同步检查guard；检查失败不更新chain、不writer.write、不trace发送。GameClient.send默认也绑定捕获zone/未close；send_guarded(payload,guard)叠加调用方epoch/client/world/zone/pending/ready检查。send_self_heal_guarded额外固定私有identity对象与identity-zone；失败及取消公开异常不得携带原98或认证内容。检查与write间无await，已经write后drain失败仍是unknown，不能声称撤回。Gateway69入图、移动、背包/药水/核心、地面拾取、NPC、商店目录/购买、自疗调用方均接相应guard；迟到返回/timer仍独立守护。所有非online phase使仍pending的inventory操作先unknown，后续已缓冲85/HP不倒填确认，实际资产增量继续按服务器投影。

T109最终复核补充：69还捕获entry_generation与pet_snapshot屏障，非online递增generation，写前/await后双检，不能迟到恢复ready。skill_context统一epoch/client/world/zone，恢复仅可abort捕获zone；T067恢复探针同步采用四元上下文并补zone替换检查。

T112：NPC与普通pickup发送取消保留CancelledError重抛，仅在epoch/client/world/zone（NPC另含flow）当前且操作仍pending时进入自身恢复；终态回复优先于迟到发送异常，不新增重发。普通pickup sent:true只是发送层结果，不代替背包存档经济确认。

<a id="contract-094"></a>
## T119 宠物记录派生视图（纯模块，未接线）
基于T103/T116，新增gateway/pet_view.py，PetView.from_packet(body67)只接受真实完整67记录；独立origin={record_hex,raw_hash,storage,slot}永远指原收到120字节，public={origin,view,revision,provenance,stats_current}深拷贝。view沿用pet_entry已解字段但移除record_hex/raw_hash，增加hp/max_hp/synergy(record100)、equipment_slots(record101)、equipment_items(102/108/114)、equipment_durations(104/110/116)。不臆造slot count或时效单位。
converted(storage,slot,durations)返回新PetView，仅合法跨storage1→0或0→1、两个地址域合法、equipment_slots==3、三严格u32；origin不变、继承最新view（含先前BC）、更新位置/durations，revision+1、provenance=conversion、stats_current=false。updated_stats(stats,synergy)仅当前active，14严格u16+完整u8，返回新对象覆盖stats/hp/max_hp/synergy，origin和budget/record91/装备不变，revision+1、provenance=stats、stats_current=true。完整新67从from_packet新建，不把派生字节喂pet_entry；容器代际/53预像保存/请求确认由未来独立lifecycle负责，不在本模块冒充永久身份或成功ACK。

T119初始revision=0、provenance=packet、public()方法深拷贝；revision只为本地投影链，不替代未来容器generation。root17unit及12历史67向量检查通过；未接dispatcher/管理。T118 partial报告的prior_intent_evidence是probe自有旧intent归档，非网关/UI receipt；原cache与原pureintent必须真实锁存unconfirmed，新会话不得倒填confirmed。

<a id="contract-095"></a>
## T122 宠物主人容器归约器（纯模块，未接线）
PetLifecycle(epoch)限定一个明确entry epoch，apply(body,epoch,sequence)接67或T107 owner控制包，snapshot()深拷贝。epoch/sequence严格非bool整数；不匹配epoch或sequence<=last_sequence忽略且零变更；合法新序号的解析/语义错误ValueError并原子零变更。调用方未来负责换entry新建实例与错误重同步，容器不发包、不确认操作。
状态records按storage:slot保存{generation,projection:PetView.public()}，retired按active槽保留53撤除源预像，next_generation单调本地计数；每个完整67或跨域迁移取得新generation（保守版本，不是永久身份），全局revision/last_sequence仅成功应用后推进。67建立/替换该槽，active67清同槽retired；91移除口袋（重复清空无额外效果）。53将现active移至retired并立即移出records，重复53保留已有retired，未知且无预像拒绝。
8F要求已知口袋源、空active且无该active未消费retired，采用converted迁移源并新generation。8E严格要求先前53 retired源且active已空、目标口袋空，采用最新retired视图converted后消费预像；后续完整67才替换origin。BC只更新active或其retired视图stats/synergy，generation不变，无已知源拒绝。90只返回无归因notice，不推成功/拒绝意图。重复/乱序conversion不能凭slot猜幂等，语义冲突拒绝。snapshot可含retired供调试/测试，但不把它当出战或可操作口袋；不处理actor渲染/选择/操作ACK，这些由之后主集成负责。

<a id="contract-096"></a>
## T124 自动恢复后的只读数量转移历史（实施契约）
world.inventory_previous 可为null或 {original_epoch:严格整数, prior_session:true, operation:原transfer公开字段}。仅保留已提交transfer意图的unconfirmed/conflict（发送是否完整仍可能未知），不将其混入inventory_operation/request缓存，也不倒填ACK或重发。original_epoch<当前epoch；恢复完整快照时显示“此前操作未完整确认；当前背包已重新同步，请核对后重新选择”，不阻止新明确意图。新当前意图优先，历史自身不拥有flight/锁/选择，不让迟到事件改变旧历史。
该历史只跨同一自动恢复链/切图，内存一条，手动退出或重新登录起点清除；不同角色/未知所属不显示，不是存档或永久账本。浏览器刷新从当前快照恢复显示。UI新增previous独立状态，clear时清空待新完整快照；验证形状、原epoch和终态，不接受pending/confirmed/错epoch等伪历史。原inventory_operation接口不改。

T125补充：主人BD严格5B，active0..2/index0..13/absolute u16LE；PetView.updated_stat只更新对应stats和hp/max派生，保留origin及原stats_current，不将任意数量增量升级完整屏障。lifecycle在active/retired应用，generation不变；retired更新是本地保守保值策略，不宣称实服观察53后BD。root四源SHA/13机器码锚/BD分派及79pet测试通过，尚未接dispatcher。

<a id="contract-097"></a>
## T131 主人共同移动计划（实施契约，未接公共API）
纯 `build_owner_move_plan(records, motions, actors)`：records是PetLifecycle.snapshot()['records']；motions为按整数motion slot0..3的当前动作字典（每个含generation严格非负整数，pet generation须与records吻合）；actors是玩家明确目标列表 `{slot,generation,target:[x,y]}`，不接受多余字段/重复slot/非int或bool/越域坐标。只取player0及active升序、variant==0的宠物；variant==1不消费72坐标，非0/1拒绝。每个active记录需合法storage0/slot与key对应、generation正整数；pocket不参加，不能以hp或effect推参与者。传入actors集合必须精确等于参与集合（缺/多均拒绝）；坐标先以u8边界核验，可通行由caller做。motions可含variant1宠物，但不能含无records的悬空pet。
返回不可变OwnerMovePlan，public()为深拷贝`{actors:[升序slot/generation/target]}`，payload为protocol.movement的紧凑bytes（不写slot/generation到72）。`matches(records,motions)`纯只读重算参与slot/generation/variant，集合变化或原参与者generation变化false，未参与口袋改动不影响；未知/矛盾输入false而非静默默认。调用方在真实发送锁内检查matches及epoch/client/world/zone/ready。普通move和stop以后共用它，当前协议API尚未改，不能宣称真实稀疏宠物移动通过。

<a id="contract-098"></a>
## T133 核心拾取的生命周期基线（实施契约）
保留CorePickup现有构造器的完整67严格验证及observe_pet的新67严格证据；新增classmethod `CorePickup.from_lifecycle(request_id, drop, lifecycle, actor_id, epoch)`仅接受实际PetLifecycle实例、严格epoch相等、无retired待迁移预像。由其经过解析/归约的当前records取口袋占用slot/resource基线，不合成67、不拿origin.raw_hash假冒当前位置。Pocket转换视图可作为已有占用事实，不是新核心获取证据；active不参与口袋占用，但生命周期对象本身须合法。其余drop/actor/容量/状态机与旧构造器相同。新candidate仍只能来自严格完整原67，自己87仍是独立必需证据；既有slot换resource冲突、同candidate刷新和终态锁存保持。调用方依旧负责完整入图屏障、epoch/client/world/zone、共享经济/宠物互斥与实际请求归属，本classmethod不证明ready/不发包。

<a id="contract-099"></a>
## T134 主人宠物会话适配（实施契约，尚不接standalone）
新增OwnerPetSession mixin，方法init_owner_pet_session()/reset_owner_pet_entry()/invalidate_owner_pet_context()/observe_owner_pet(body,t)。reset在真实66完成world/player/latest0建立后调用，创建PetLifecycle(self.epoch)、捕获epoch/client/world/zone/entry_generation，latest0 generation=0；invalidate撤context防非online缓冲更新。observe仅在同完整私有上下文运行（初始entering允许，phase变化由caller invalidate），支持67及T107/T125主人包，序号使用self.skill_rx_seq；无归属时返回None且不变。合法67先pet_entry与pet_snapshot.observe，再归约；其它控制仅允许完整pet_snapshot，未完整拒绝。解析/语义错误向上传递，不发任何网络命令。
归约后一次替换world.pets，行是projection.view+generation+origin+projection_revision/provenance/stats_current；仅origin地址与当前地址相同才附兼容record_hex/raw_hash，明确仍为origin字节，不生成转换包。world.pet_roster_revision取lifecycle.revision。observe返回原始解析67（仅67时）供caller现有CorePickup.observe_pet，其它返回None；world私有容器self.owner_pets供T133 from_lifecycle使用。独立90只emit pet_notice，不冒充请求结果。
动作移除/新增由before/after active generation差决定；53立刻删latest[active+1]，retired不在公开pets/actors；8E只更新口袋，BC/BD同generation不重置动作。新active首次entry67可用66静止位置/server tick，动态67或8F不能复用旧代动作；种子仅当latest0.cell==target、position_valid true、无pending/combat且motion_proof且非attack_tainted时标owner_stationary_report/position_valid true，否则取latest0.cell副本并标owner_projection/position_valid false。动态新动作deadline=None（不是伪造76），budget=min(view.budget,31)，motion_revision=0、generation来自container。渲染将来可选主人当前显示位置，但不能将推定坐标用于距离证明。
任何removed/replaced动作从pending.slots/targets/received移除对应成员；仍未ACK的剩余成员继续等待；剩余slots为空或均已有真实received时置None；这是actor_removed取消等待，不是移动ACK。emit owner_pets事件含revision/pets深拷贝/actors_added列表/actors_removed[{slot,generation}]/pending_cancelled_slots；不含retired为可操作实体，不发旧pet upsert伪装67。完整snapshot仍world.pets+latest。没有当前动作更换的BC/BD只发布数据，禁止动latest路线或预算。emit参数不重复外层epoch。所有方法同步、无await；caller后续必须将延迟update/发送write guard/攻击循环绑定generation（本mixin不假称已做）。
调用方提供真实Bridge字段：world、client.zone、epoch、entry_generation、skill_rx_seq、pet_snapshot、latest、pending、loaded、motion_proof/motion_attack_tainted、emit。模块不得自行构造虚拟67、执行重连/游戏请求、把notice变成功ACK或开放新管理接口。

<a id="contract-100"></a>
## T136 浏览器主人pet状态传输（实施契约）
LiveConnection.sync从world.pet_roster_revision/pets建立独立ownerRevision/ownerPets副本；无此字段的历史fixture/legacy保持原行为。close清空owner状态。仅ready且严格当前epoch接受owner_pets，revision严格安全整数且递增；旧revision零变更。新事件按T134全pets/actors_added/actors_removed/pending_cancelled_slots原子验证再应用：motion槽1..3、generation正安全整数，active行地址/代与motion一致，无重复/悬空动作；移除需匹配当前代，新增后全active集合须有且仅有同代motion。取消槽必须属于移除槽，作为服务器诊断；所有移除槽均删除本地pending等待（即使服务器取消列表为空），不记ACK。先更新motion/targets/slots和owner副本，再调用onEvent给root/GameplayUI做动作/选择清理；不要在LiveConnection直接碰sim或DOM。
update在已有versioned motion时必须同generation且motion_revision严格递增；未知motion slot不重建，旧代/旧序号不更新motion/targets/received/pending/onUpdate。legacy无generation的已有motion保持原更新方式，但未知slot同样忽略。其它事件/manager/技能流不变；本任务不改move/post API，root后续共同移动计划接线。malformed当前owner事件抛固定错误，不能部分修改状态。


<a id="contract-101"></a>
## T135 主人宠物主接线（离线实现，实服未验）
66后建立owner生命周期与动作版本，所有非online撤私有上下文；67/53/8E/8F/90/91及主人BC/BD经适配器，玩家/远端原路由保留。CorePickup改用from_lifecycle基线，但取得证据仍是新的原67和本人87；核心pending期间容器控制变更53/8E/8F/91先投影权威状态，再unconfirmed及只同步。普通91是已解码口袋移除，不无故断线。90无请求归因，仅提示；初始完整67→68及其它section屏障不变。
真实entry后move API推荐仅{epoch,actors:[{slot,generation,target}]}；targets与actors互斥且至少一个，显式actors须list。owner_move_plan与stop共用72参与集合，active variant0消费、variant1省略、其它拒绝；保留真实槽的队形索引、wire紧凑无空洞。为现有测试工具保留legacy targets仅当前entry未发生动态active新增/删除/替换的窗口；一旦变化owner_roster_legacy_safe锁存false至新66，旧长度请求不能借槽复用。真实发送锁内核epoch/client/world/zone/entry_generation/ready与plan成员代际；失败保守重同步、不重发。返回后仍检相同归属。
宠物攻击带generation，后端验证当前代并在写锁及await后复查；未变更entry兼容旧工具省略generation，变化后必须显式。浏览器一次攻击先捕获世界/epoch/stream/操作代/目标及宠物代，逐await复核，不能在旧攻击循环中采集新宠。角色攻击仍使距离证明失效。
75/76派生generation与motion_revision，延迟事件在全私有上下文、槽存在、同代且最新revision时才交付；不能识别同epoch槽复用后首次收到且无线代标记的旧服务端包，此界限保留。页面动态事件按真实slot/generation撤除、新建、清选择及战斗引用；BC/BD保留旧动作对象。未知slot update不得按array index回退。动态owner_projection只作显示，使用主人的当前显示坐标，不转为服务器位置证明。当前完整管理意图/召唤收回UI与实服还未开放。


T139/T141复核修正：send_motion_action写后await期间成员变化，若原上下文仍online则立即只中断自身连接恢复，避免send_move未安装timeout而遗留永久pending。6E主人kind0..2严格11B并核owner entity_id后经observe_state更新同代PetView：显式status，status1同时hp/stats10=0，其它status不臆造HP；origin不改，同代BC/BD保留status，未知/retired状态来源拒绝，新67新代清派生status。由此另一宠或口袋全量owner事件不擦除死亡状态。此接线不宣称完整6E尾部/复活/死亡移动行为已经验收。
攻击目标普通entity对象替换并非换代；await后检查当前key存在、kind/resource相符与存活及选中/会话/stream/操作代。明确目标移除、列表重选或画面重选递增操作代，删除→同key重建→重新选中也不能复活旧循环。没有凭kind/resource声称永久身份。

<a id="contract-102"></a>
## T145 召唤单意图纯证据（下一步实施，未接API）
新增PetSummon(request_id,pocket_slot,active_slot,lifecycle)；lifecycle必须为实际PetLifecycle，epoch严格整数，retired为空，完整屏障/ready/expected源代与源视图由未来session调用方核验。原T145初始profile为variant0、equipment_slots3、hp>0；当前容量0..3已由T273扩展，T675根据原版与真实新合成宠改为严格u16 HP含0，目标active仍须空。此profile不证明全部时效/等级条件；后端服务器仍可静默拒绝。捕获源generation/origin、epoch及开始last_sequence，不伪造67或修改容器，不发送网络。public()深拷贝{kind:'pet_summon',request_id,pocket_slot,active_slot,source_generation,epoch}；payload由已验证summon_request生成只读bytes。
observe(body,before,after,epoch,sequence)只接受两个实际PetLifecycle对象作为调用方已经成功应用该包前后的容器；过期epoch/sequence<=开始/已观察屏障零变更；严格整数；合法新after须同epoch且last_sequence==sequence、before.last_sequence<sequence。解析或模型契约非法ValueError原子不累计；终态锁存后任何输入不改结果。仅处理原67及pet_control支持包；来源/ctx由未来adapter捕获，pure不自动接收连接。
正常必须相关8F（精确pocket/active；before源generation与origin相符、目标空；after源消失且目标为同origin的新generation、stats_currentfalse）再相关BC完整属性（before/after同目标generation、after.stats_currenttrue）两阶段；BC先于8F不算证据；BD不得代替完整BC。其它宠物属性可穿插，但已捕获源或迁移后目标代发生冲突、目标被移除、pending中已见迁移后又匹配90等不猜成功。匹配90仅在未见8F且该口袋源仍原代、目标仍空时rejected；若已部分迁移则conflict，其他pocket的90忽略。非匹配8F若仍保留本源与目标前置则无证据，否则conflict。同种/resource/hash不能单独代替源代与实际8F关联。
observe返回None或confirmed/rejected/conflict；finish_unconfirmed()锁存unconfirmed（不倒填确认，不重发）。纯状态只维护相关阶段与结果，所有实际资产只来自after容器；没有快照重登倒填、跨epoch完成、管理取消协议或自动补偿。离线成功只为状态机验证，需后续session/可操作UI/真实正常与拒绝/中断/存档验收。recall/83宠物交换另行实施，不混入本任务。

T145明确：匹配90在完整原前置下立即锁存rejected；此后即使有8F也不改终态，实际资产照外层生命周期更新不回滚。只有pending中已见8F或前置失效时90才conflict。观察可浅copy before并重放收到的原始包、比较完整after snapshot（revision恰+1、sequence和容器一致）；不是构造67，终态/过期仍必须最先短路。

<a id="contract-103"></a>
## T146 创建模板与结果只读解析（实施契约）
新增gateway/character_creation.py，只含parse_creation_templates(body)与parse_creation_result(body)，无05编码、网络、配置导入或创建。03严格2+13*count字节、count0..16，record type0..15互异、str/dex/aim/luck/points各u16LE；输出独立list[{type,str,dex,aim,luck,points}]。record末2字节服务器未赋值字段丢弃，不能输出、记raw或当外观选项；原本地外观表另调查。响应05严格2B：仅result0/1/2，输出{result,outcome}，0='created_unverified'、1='name_taken'、2='slot_occupied'；未知值拒绝，0不等于数据库耐久成功。bytes/bytearray严格输入，拒绝其它类型/截断/多余字节；每次输出独立、不改输入。名称编码/完整过滤/实际enabled原型/外观选项/空槽关联资产/认证会话/UI及真实创建均后续root负责，不猜默认模板。


<a id="contract-104"></a>
## T148 Manager只读模板与关闭边界
普通入图与creation_templates复用私有认证，00必须明确1/2之后才接受02角色列表；身份字节仅私有返回。creation_templates只用于独占离线账号，30秒主体边界，只03不05/06/Zone，成功返回公开解析字段和角色列表深拷贝。查询finally关闭自有连接，清_connecting。
GameClient.close先同步关闭所有writer、撤销身份/写权限，再并行等待各连接close，最多CLOSE_TIMEOUT_SECONDS=2秒。超时/失败/取消锁存_close_wait_incomplete，后续close不能抹去；新connect/creation_templates显式重置。取消仍传播，错误脱敏OSError；超时返回但不能当作完整关闭证明。creation_templates若主体成功但清理不完整则ProtocolError；主体错误/取消不被清理OSError覆盖。只读探针必须验证关闭标记及各连接wait_closed返回。新打开连接遇已关闭状态不能注册/认证。


T153实际查询差异：DB_Handle_MyGameData在02后另排09公会标记列表，03响应与09不保证跨线程总顺序。creation_templates等待03时严格识别09：gms_num:u8/more:0或1/count:u16LE+count×3B，当前server每块count<=600；只返回摘要kind/gms_num/more/entry_count，不记原始包，不声称完成guild序列/创建门禁。最多64条通知、主体30秒保持有界，未知opcode仍拒绝；03未赋值尾仍丢弃。T150第一轮真实查询正因先到09严格退出而失败，全部关闭/offline4保持，报告保留；必须修复后另冻结提交与源摘要再测，不改写旧失败。

<a id="contract-105"></a>
## T156–T158 玩家选角入口（当前实施契约）
既有空body /api/login 保留配置角色直接入图；新 /api/login body严格{select_character:true}表示认证后停在原Manager角色列表供玩家选择，不创建/删除/入Zone。选角在同一Manager连接进行，不为每次点击重认证。GameClient新增可选character_selector异步回调，输入独立当前characters数组，返回严格{slot,name}并与认证列表精确匹配后仅一次原06；默认无回调的老路径保持。等待选择时并行读取Manager断线/有界09通知，只有严格已知通知可消费，不能丢未知状态；取消时终止自有等待。
公开state.character_selection以及SSE type=character_selection携selection字段：null或{epoch,selection_id,status:'waiting'|'submitted',characters:[当前原02完整公开角色记录]}。selection_id为会话对象内单调正整数，epoch/slot整数严格，角色slot0..2/name原字节可往返<=12。POST /api/characters/select严格{epoch,selection_id,slot,name}，只当前selecting/client/epoch/selection_id、原列表对应slot/name才提交future；不发送用户提供的其他字段/虚构角色。提交后status submitted，重复或旧选择不得重发06；错误不悄悄转配置默认角色。
选择会固定本正常游戏会话的slot/name；自动恢复重新取得02必须仍精确匹配该身份，不能选择同名异槽或切回配置角色。手动logout/新login清除固定身份。phase切走/连接替换取消旧选择future，迟到HTTP/回调无效。取消直接正常logout关闭自有Manager；只读选角等待不产生资产操作。网页刷新可从真实state恢复等待，不重新login。
root负责client.py/standalone.py/live-connection.js/world-player.js/index.html接线与回归。T156只写character_selection_session.py及独立tests/task；T157只写character-selection-ui.js与独立JS测试/task；T158负责受审真实Chrome选角验收工具与离线守卫。角色创建不在此选角改动里偷发05，完整创建/空槽资产/名称非ASCII/27与28字节差异继续保留矩阵。


T159主审修复：正常选择完成不能cancel可能已消费包头的Manager.recv；未完成read task与已收09计数移交同一连接06等待，直到完整处理原帧，所有已知09共最多64；未知包严格拒绝。取消/失败后不复用连接才cancel read。disconnect在HTTP await前关闭旧页面stream/递增generation，旧hydrate不能恢复ready；仅当前generation收到明确logout成功才投影offline，旧response不能清新页面。选择面板的取消使用POST /api/characters/cancel严格{epoch,selection_id}，在同一request_lock内验证当前lobby后正常logout；JSON null、旧tab/id/epoch不能走无条件logout。旧普通退出/api/logout {}保留兼容。state.transport.last_close={epoch,complete,roles}只记录自有attempt close返回且无不完整标记，未确认不能冒充关闭完成。网页新增“同步当前连接”只GET config/state/SSE、不重新login；页面reload后用此正常入口恢复同epoch选择。

<a id="contract-106"></a>
## T165 同一选角Manager读取03（实施中）
GameClient.selection_templates()只在当前_select_on_manager有效，委托ManagerTemplateRequest单future/缓存。唯一收包循环接03/有界09、选择06前保留未完成read；03发送和响应分别15秒，HTTP waiter取消不取消收包/重发。未知/重复/未请求03拒绝。API /api/characters/templates严格{epoch,selection_id}，当前未提交lobby才能调用；state/SSE selection可附creation_templates={status:loading|ready|unavailable,templates:[解析后公开字段]}。共享请求锁不跨网络等待，loading/unavailable不许选择，当前cancel始终可执行；缓存只有本lobby有效，旧结果不能投影新lobby。此接口不创建角色、不发送05、不自动重认证。

T166复核修正：读取发布由会话拥有独立_load任务，HTTP仅shield等待，同身份loading请求共享；invalidate取消任务，异步失败有消费回调。HTTP await结束后再次在request_lock内核原context/未提交future/task归属，不能将已完成旧结果回给换代后的页面。03发送task与closed事件竞态，finally清理；不等待阻塞drain自然超时才关闭。T162纯CharacterCreationDraft接同会话完整02/03，当前仅已核验完整顺序[0,1,2,3]；valid仅未失效，不代表可创建。外观值为T163确认头发图层RGB555调色，非图片索引。T164静态边界支持原27B创建正文（Manager对象内多读1B不取下一帧，DB只用name前12B）；实际05/持久化仍须独立验证。

<a id="contract-107"></a>
## T168–T174 创建准备与纯意图
T168只支持已证ASCII字母数字2–12B，固定原三源与canonical词表digest，保留大小写，不trim/替换。非ASCII/标点为未实现范围，不能解释为原版禁止。生产策略生成web/character-name-policy；日常读缓存，不依赖原客户端运行。
T169四类×三完整静态预览只a0/d0/s0，原hb/he/hh图层与555/565路径，生成web/character-creation；build_preview整合两构建器，原源hash必须匹配。Windows显示模式/控件几何尚未对照。
CharacterCreationUI.onTemplates严格{epoch,selection_id}读同Manager03；onCreate未提供时禁提交。未来提交形状{epoch,selection_id,slot,type,head,attributes:{str,dex,aim,luck},name,request_id}，安全UUID、点数全分完才可发，HTTPresolve不代表创建；creation_operation={epoch,selection_id,request_id,status,slot}状态只当前请求接收，未知不重发，slot_occupied锁该槽直到新selection_id/epoch。已有选角UI在模板loading/unavailable/未知状态禁确认，cancel仍可。
T171 CharacterCreationIntent只是纯27B编码/结果锁存，不持活Manager/全局重发锁。05未知/异常后owner必须finish_unconfirmed；created_unverified+listed仅05和02内存旁证，不能当SQL耐久成功。owner需共享锁及写前/await后重验client/epoch/selection_id/模板/空槽，保证单一在途，恢复不得重发；准备快照失效需owner丢弃。T172审查及root真实固定policy正向assets通过，未接05实服。


<a id="contract-108"></a>
## T178–T182 创建提交接线（工作树实施，尚无实际05）
POST /api/characters/create严格既有草稿body；共享request_lock内用当前完整02/03与固定policy重建CharacterCreationIntent，前端不提供base/budget。仅纯验证在任何queue前失败返回{status:not_submitted,message}，不当创建成功；重复/旧身份/网络/协议错误仍不能当未发送。
GameClient.queue_selection_creation同步预留当前Manager唯一命令；唯一reader在Connection写锁内同步guard并mark_sending，再write原27B。03/05发送与响应分别有界；0后发送真实02，完整列表严格匹配后更新characters，取消await旧selector清理并启动新selector，产生新selection_id。1/2明确拒绝不请求02；同Manager不再queue任何创建。所有收包仍唯一reader，partial帧转移06、09总数64，未知/错序fail closed。finally即使command.close callback抛错也清理所有自身任务。
Session on_change只当前owner投影selection.creation_operation；HTTP waiter shield并await后重核，成功02换代后可拒绝旧HTTP，不能用它更改新列表。当前创建未完成阻select，明确拒绝可选已有角色；cancel不撤销可能已送05。creation_previous只旧未知跨登录锁新创建，不锁新lobby旧角色；creation_last_result为旧created_unverified+listed旁证，绝不称saved；sameepoch仍同Manager不可再建。creation_unavailable仅禁创建。
可选CreationJournal固定RUNTIME/character-creation-journal.json：queue prepared、实际write前pending同步0600临时文件flush/fsync/replace/dirfsync，非阻塞flock+磁盘CAS；所有失败终止写。启动pending归unknown且不改盘，水位推进epoch/selectionserial避免旧页面身份复用。损坏不当空记录，旧角色仍可用。单条记录不是SQL保存/全历史request去重/自动业务恢复；未知不可手删重发。
网页正常onCreate已接live.post，只有当前本地pending且无更强权威状态的not_submitted可保稿解除本地等待；HTTP其他成功不冒充结果。权威unconfirmed终态锁存，普通HTTP未知可被真实结果澄清。同Manager已接受任何意图则不再准备；新登录后known结果可新建，旧未知/记录损坏继续禁创建。分点完成提示已修正。

<a id="contract-109"></a>
## T194–197 外观纠正与未装备身份
原animation指针表+0x40、每层4字节，世界setter+0x50与绘制消费同一layer4对象。显式head染色必须作用hh头发，不能染动态bodylayer1。历史T002/T010/T012错层结论与旧图集保留为已纠正缺陷证据，不当视觉通过。新render_profile=hair-layer4-v2，显式颜色缓存key带版本，catalog和浏览器不接受旧profile。65535保持无显式染色旧像素；当前无染色层仍旧RGB555解码、染色头发RGB565，混合展示与原Windows全帧格式差异明确待验。
显式整数装备0仅构建条件性未装备资源；未知/None/bool/未知物品不回退0。type0武器0关闭0/5，铠甲0为hb000动态layer1继承timeline2，he000 layer2、hh000 layer4。浏览器只有实际68完成（现pets_snapshot_complete=true同时证明68 inventory解析成功）且完整inventory对象可用时才将缺席装备槽解释为0；未同步/无效记录不选裸装缓存。真实服务器最终装备/颜色仍决定精确key。

<a id="contract-110"></a>
## T205 宠物召唤会话/API（离线实现，待实服）
`POST /api/pets/summon`严格仅epoch/request_id/pocket_slot0..19/active_slot0..2/expected_source当前完整公开扁平宠物行/expected_target:null。源须variant0、equipment_slots3、存活，完整entry屏障、无retired、目标和motion空。独立PetSummonSession收据不混入inventory_intent，但通过共享check_shop_idle与反向检查阻止技能/商店/NPC/背包/拾取/移动/战斗交错。每entry256ID，同ID相同完整请求返回收据不重发；JSON深比较严格区分bool/int/float。
真实write guard最后标记write_started，逐次核epoch/client/world/zone/entry_generation/owner_context与源/目标。原owner reducer先应用，实际PetLifecycle before/after连同原body观察8F→同代BC双证；90不需owner_pets事件。主人6E先更新权威状态，再将pending保守unconfirmed并只中断本轮恢复；full68不补成功。写前包不归因，旧context仅封存旧私有收据，不发新epoch事件。drain异常/取消/超时不降级已终结结果，未知只重同步、不重发。
`world.pet_operation`及SSE同名事件公开kind/request_id/pocket_slot/active_slot/source_generation/epoch/status；status为pending/confirmed/rejected/conflict/unconfirmed。confirmed仅通信双证，不是存档；newentry=null，本批未做跨epoch历史展示。前端选择与取消在本地，发送后关闭选择不撤销；同epoch刷新跨stream保留HTTP飞行锁，旧HTTP不覆盖新world/stream/SSE终态，失败只刷新一次。新epoch不继承选择或重发。
T206明确record30=1需要NPC复活而非放宽召唤：单只9F→BE/A4，A4将已有口袋projection状态置0、HP/MP=max而不伪造67；该流程尚未实现，当前variant0门禁保持。旧重要宠物不得用于腾位或试错。

<a id="contract-111"></a>
## T203/204 NPC资源命名空间
GameplayUI kind5仅查`npc:<resource>`，kind0/1/2/4保留怪物/宠物数字key，kind3/未知不得误用同号怪物包。NPC_ASSETS独立生成与页面加载，当前审核383→np028及16/17/28→np003（T265）；图集dy已含原y-7。均1方向，383为12×50ms、三名np003为16×50ms，另加明确首帧循环hold3000ms，理想25ms逻辑模型；初相/墙钟补步与Windows活动显示模式未验。新资源必须依据原Nxxxx.sct/图像映射审核，不用怪物catalog推NPC。

T214/T211部署+T213原字节支持383仅choice1菜单，choices空。read_only指无资产/任务/地图调用，Lua仍写name/req全局；不声称VM直接观测。choice2含复合奖励及存档/切图，绝非283免费传送权限。复用原通用范围/身份/取消/恢复，不新增自定等级或地图规则。

<a id="contract-112"></a>
## T215 原版宠物状态与A4
67 record30、主人6E status在原版同为object+0x108；投影收到6E同时更新variant/status，死亡1清HP，不合成恢复HP。A4严格2B/pocket0..19，仅当前variant1口袋源置variant0，已有status别名同步0，HP/MP取先前权威max；origin/record_hash/generation/stats_current保留，projection revision推进。不是67、BC、召唤或扣款确认。未知/迁走/非1/fresh重复拒绝，旧context/sequence不写；同槽新67后的无线身份歧义保留。9F/费用/UI/请求归因尚未实现。

<a id="contract-113"></a>
## T218 任务与称号只读投影
原43为任务全量：u16 count后每条u16 ID/u8 state，严格长度≤5598；42为4B绝对更新；57为3B主人当前称号u16。完整66 record104:u16给player.nickname初值；44是合成技能，不能替代43。43同包重复ID整体拒绝是网页防歧义策略，不冒称原版也拒绝；未知u16 ID/u8 state保留。
每66 world.quests={}、quests_snapshot_complete=false；43整体替换并置true，42绝对upsert不把false变true。SSE quests_state全量深拷贝{quests,complete}，nickname{nickname}；不发成功toast或任何请求。五坐标epoch/client/world/zone/entry_generation+receive序号/失效锁存归属，完整新66重建，与旧phase字符串无关；每nononline phase、换连接/切图/退出前撤销。未初始化/旧context包不计seen；畸形当前包先失败不改状态。新增raw capture仅在42/43/57成功有界解析后写入非认证业务日志。
不改变通用REQUIRED：普通ready不等于任务完整；未来复合经济操作须额外要求quests_snapshot_complete。前端快照及严格epoch/stream SSE仅投影权威值，完整任务目录/面板/任务操作仍未实现，称号名称及全部所有权规则未确认。

<a id="contract-114"></a>
## T222/T224 复活服务只读基础（T230已接API）
revive_open_request(npc)仅9B npc 00；parse_revive_service仅严格4B 9C npc 00 tax_ratio_raw；revive_one_request仅9F npc tax pocket编码，不能调用即当获准消费。npc0..63/slot0..19/tax0..255严格int。tax是百分比原字节兼相等校验，非独立版本号。纯PetReviveService保持唯一pending、256不淘汰收据、同ID不重发；关窗pending保锁，迟到回复不重开，超时锁存unconfirmed。service视图无报价/items。T230/T231已接实际路由/类型政策/旧上下文过滤及跨服务9C归属；仍无精确费用/9F意图，不能凭4B长度推type4。

<a id="contract-115"></a>
## 复活只读适配器接线约定（T230/T231已实现，未实服验收）
基于T220-03+T227，map057/resource16,17,28仅候选type4/mode0打开；1348/1420客户端51与服务端4冲突暂不开放，保留待解释差异。新增PetReviveSession独立mixin拥有pet_revive_flow、捕获epoch/client/world/flow/zone/entry_generation上下文；init/reset/invalidate/check_idle/observe/action与其他service一致，9C由root按唯一pending service路由，52/NPC移除统一失效。POST /api/pets/revive/open带epoch/request_id/npc_key/expected_resource，close仅epoch/request_id；关窗无游戏包，旧close不可关闭新request。open写前重验实体对象/范围/源上下文/所有共锁，先取请求ID收据避免重复发送；当前服务仅显示tax原值，不计算报价或提供9F。T226同NPC迟包歧义明确保留，不能靠本地revision伪造服务端事务ID。

<a id="contract-116"></a>
## T233/T234/T237 奖励基础边界
完整快照使用T233精确白名单投影和当前entry屏障，visible_targets_match只为协议可见目标，不是整体ACK或存档；等级输入/历史落点仅诊断。120B随机宠物原文完整保留，hash不作跨重登身份。
AtomicJSONStore使用原始bytes CAS、同步文件fsync→replace→目录fsync；任何触盘故障永久锁存，最后缓存不证明磁盘旧值。业务防重由T236独立journal实施，禁止把重新构造store作为自动恢复。
load_starter_configuration仅读取固定T228/T229字节摘要证据并重推完整manifest；缺失/改变/推导漂移均失败。返回archived_configuration_only，live_configuration_verified/actual_reward_verified恒false，不接受用户选路径、不自动更新配置。

<a id="contract-117"></a>
## T236/T238/T239 奖励耐久与完整入图接线
StarterRewardJournal同步prepared→may_have_sent写前标记及永久profile墓碑；同ID同完整意图仅查询，重复mark拒绝。首次完整destination/reentry不可覆盖，缺屏障只返回incomplete不写revision；persistence始终unverified。1MiB/256ID/256观察均不淘汰，存储故障锁存，不自动重建实例重试。
Standalone在成功66重建独立五坐标+PetSnapshot证据，成功68/4A/46/43/BE后、69 await前观察；phase/退出/重试/切图清旧world前撤销。证据失败仅禁奖励并有限diagnostic，不回滚权威状态、不打断已发生的自然交接。普通ready不能替代完整43。
T241/T242公共UI合同：state.starter_reward及SSE starter_reward.state为{profile,available,reason,candidate,operations,storage_fault,revision}。candidate为{epoch,profile,npc_key,expected_resource:383,revision,baseline_digest}，确认时浏览器另加request_id；唯一POST /api/npc/starter-reward，不走普通npc/select。operations仅当前已选slot/name/type的T236公开收据；历史original_epoch不写world，delivery与可见后态/存档分别显示。T243已接正常页面和Standalone专属路由；T254网关3041已实际首次领取；普通npc/select持续拒绝choice2。

T243接线：StarterRewardSession._starter_reward_close_menu由host覆盖，同步关闭DialogSession并发布npc_session/dialog，再创建唯一发送任务；无额外游戏包。starter_reward SSE即使world未ready仍按严格当前epoch/stream投递，旧original_epoch只显示历史。奖励UI锁不参与InventoryTransferUI.localBusy，避免相互递归；所有普通动作的共同后端门禁仍为最终裁决。

T253后置核对：T250只读driver要求真实T248正常8POST/两完整close，固定13SELECT且每次前后核offline/source，已有console shell拒绝接管。T247 compare_save的untouched_starter_reward仅由已证明无装备/使用/转移的原首次领取轨迹开启；8326/type1背包public与SQL须分别10800秒量纲，余时效仍unknown，不改变persistence部分观察边界。T251只有login/select/logout三POST，离线先pure固定journal核may_have_sent/墓碑；历史reentry不可覆盖，也不能将旧barriers改成当前epoch。

T255关闭核验：run_session的attempt_epoch属于连接会话，begin_transition推进公开epoch但可能保留同一GameClient；last_close.epoch使用前者，roles完整保留每个Zone连接，不能去重。有界验收工具以显式connection_epoch、last_public_epoch、实际zone_connections分别核对offline epoch=last_public+1与完整有序关闭角色。已经完整关闭的失败清理不再发POST。
T254–T257观察来源：首次失败报告保留原字节；观察工具只允许login/select/logout，初始及最终journal元数据分别绑定对应offline epoch，退出前后审计实际包计数。工具commit与root确认已加载的gateway commit分开记录；本机Git字节一致不能冒充进程自证。T256只为已确认的跨服关闭工具失败提供原5POST+后3POST双报告核验，不放宽普通失败为成功，也不重发奖励。

<a id="contract-118"></a>
## T273/T275 宠物开放装备槽与转换（待实施/实服）
原record101为开放装备槽数，严格整数0..3；0是新核心合法值，A4不改变。8F正文仅3/7/11/15B，对应源count的0..3个duration；8E仍固定15B/三duration，67仍120B。codec返回真实传输tuple，lifecycle必须匹配已归属源count与generation；不补零或放宽其它长度。8F view只覆写传输前缀，三格公开形状尾部继承先前投影并保留origin；8E更新三值。转换stats_current=false，BC才更新完整属性。summon纯意图/session/UI统一接受0..3，其余状态/HP/锁/完整expected/8F→BC双证不变；T270收回候选同样须扩范围但保留53→8E→完整67及count一致性。原客户端固定三次读取越出短8F正文，网页不模拟未定义缓冲尾。>3拒绝；增槽/穿戴业务并未因此支持。T273 root核26窗口/7锚/四原源SHA通过，真实0..2槽转换及恢复保存仍未验。

<a id="contract-119"></a>
## T270/T278 宠物收回接线（纯模块已集成，API待实施）
PetRecall已支持严格0..3开放槽，8C仅active槽，目的地由服务器首空口袋决定；纯确认必须53→8E三duration→完整新67，保留111B字段比较、原始120B与新generation，不以旧快照猜成功。后续POST /api/pets/recall只接受epoch/request_id/active_slot/expected_source完整当前源记录，不允许指定目的地；收据kind=pet_recall保留pure.public首空pocket_slot。复用现PetSummonSession的同一pending/请求ID空间/256限制及pet_operation投影，跨召唤收回同ID不同意图拒绝；不另建可并发锁。复用完整入图、角色alive、共锁、六坐标context、写前source/首空及所有更早占用记录重验、发送/回复有限超时、自有重同步与终态锁存。宠物自身variant0/1都可收回，不要求宠物alive；无90收回拒绝推断，6E/未观察生命周期变化保守未确认恢复。T278可独立PetRecallSession继承现PetSummonSession，Standalone替换为该子类以复用既有生命周期hook/其他系统门禁，避免改所有公共锁；旧字段命名仅内部兼容，用户文案须涵盖宠物操作。真实请求/保存和正式UI尚未验。


<a id="contract-120"></a>
### T287/T289 宠物口袋整只移动与交换（离线接入，实服待）

`POST /api/pets/move` 精确六字段 `{epoch,request_id,source_slot,target_slot,expected_source,expected_target}`；source/target严格口袋0..19且不同，完整预期source，target空为null、占用为完整行。请求表达整只移动/交换，无数量，不走inventory意图。回执kind=`pet_pocket_move`，source_slot/target_slot/source_generation/target_generation(null空)/epoch及status，共用pet_operation、pet_summon_requests/last/pending及同一256 ID空间、操作锁、sender与恢复，不另开可并发通道。

只有当前真实packet/revision0/stats_current/variant0或1/equipment_slots0..3双方可准备；派生记录或仅槽及自身/装备时效不同的双宠交换明确不支持。空目标必须实际91源→完整67目标，交换必须完整67源(原目标)→67目标(原源)，完整118非地址字节相等。当前所有duration参与成功核对但不能单独作为两宠区分量。失败枚举不判成功或显式rejected；原始源/目标代及整个lifecycle观察连续。时效合法变化可能保守conflict，不冒称失败。终态仅confirmed/conflict/unconfirmed；不重发、不回滚、不由重登补造确认。

完整entry/角色存活/共享操作门禁和写前实际lifecycle全snapshot+world全rows相等由session保证。旧context回调不写新world；未知结果只自有连接恢复。UI尚待接入、真实83/拒绝/中断/保存未验，不能据离线确认矩阵称宠物管理已完成。

<a id="contract-121"></a>
## T290/T293正常口袋UI与跨请求收据顺序

正常pet-move-panel使用同一个PetUI selection/flight/sending和world.pet_operation；只发T289精确六字段，原始双方行深拷贝，空目标null。完整packet variant0/1、0..3开放装备槽可选择，HP0可管理；不可归因时效交换禁用。取消未发选择不请求，发送后不撤销/补偿，结果以权威收据为准。

同epoch维护被新操作替换的请求ID。新本地pending或新的合法外部收据替换旧请求后，旧ID的SSE及同epoch快照不能倒写新操作；该保护在HTTP pending已结束后仍有效。新epoch/明确clear重置此集合。未决HTTP下缺收据快照仍保留锁；无未决HTTP的空快照沿用原有空状态语义。HTTP终态和SSE终态都必须立即paint，不能等重复事件才更新按钮。不同kind/槽/代仍严格匹配，move没有明确rejected协议状态。这里只约束前端操作收据，不制造资产结果或永久宠物身份。

<a id="contract-122"></a>
## T297显式地图INA启用层投影

ina_enabled_projection.load_map_ina默认strict，仅name ob138且显式profile ob138-enabled-tail-v1接固定双SHA投影。保留source_incomplete/missing12，48动作steps.layers仅真实layer0，不补disabled字段；build与Auditor均显式参数选择，生成world的ina_projections留诊断。audit状态compat_enabled_projection及compat_enabled_references_in_bounds与parsed/bounds分列。未知profile或源拒绝，其它INA和正式MAPS不变。此接口不代表072–075实服支持或完整INA解析。

<a id="contract-123"></a>
## T307固定初始动作投影（已分派，尚未集成）

基线00e894e/T306原行为证明。与ina_profile独立的显式reference_profile，仅固定五图70完整placement和前驱INA来源；source_action/raw诊断必须保留，effective_action来自原loader signed上限限制。68实例用有效普通frame；仅056 ob016对象533/534允许native-static-bounds-no-write-v1，保留category/id/尺寸查询frame5的anchor[-10,-11]/[22,21]，实际frame7越界无像素，不能用查询frame替代画图。默认strict/正式MAPS不变，未知源/动态改动拒绝；不泛化至其它missing_action或bounds。T307已主审集成33efd2a；root五图原资源/实际world绘制专项通过。五图仍仅隔离构建，未注册正式MAPS，正常Chrome已通过T315有限专项；原版视觉/实服仍待。

<a id="contract-124"></a>
## 地图区域EE：T319已确认、生产尚未接入

完整body为EE/mode:u8/count:u16le/4B×count(label,operation,value,opaque)。mode0/1 apply，2及其他native clear；op1属性写/清0（不还原原属性、不减旧附加计数），op2低3mask主byte计数增回绕/减0饱和；同label重叠矩形按顺序重复访问。同payload不同TCP事件仍各应用，只有同接收事件投影按context+rx序隔离。静态attr signed16>=101仅raw101..32767加计数，动态value为u8。原EE初始在69之后且空表不发，禁止加pre69 REQUIRED或假造完成marker；mode0也不重置。176客户端SCT初始标签0，不能因此假设无动态区域。T320主审确认EE handler构造54 00后调用451910只清局部长度，未入发送队列；调用者也不发送。禁止自动54。真实54 01另属6E有条件分支，完整状态机未验，不开放动作。NPC每次原placement调用对3×3、固定256边界增加同一primary三计数；EE减计数能消耗NPC/静态来源，不能用独立OR层代替。第二计数及完整NPC生命周期尚待；不能把研究子模型当完整移动网格。现MAX_FRAME5598限制完整入站body。原证据T317/T319，当前实现缺口保留。


<a id="contract-125"></a>
## T321 纯区域引擎（主审通过，未接会话）
生产 gateway/map_regions.py 已集成569c3ee。parse_region_update严格完整bytes/4..5598/精确count，保留未知mode/op/opaque诊断；frozen输入重验。RegionGrid复制资源，x-major，原有序重复矩形逐格访问次数压缩，跨record保持顺序；apply先验证后原子提交，不做body去重。snapshot只含channel0/三个primary/原u16属性，无flags或导航结论。root29unit及最大包/65536格/255重叠精确比较通过；不是动态会话或实服碰撞验收。

T320次计数按对应switch非0才in回绕/out减0；switch关掉不清残留次计数，再开启不扫描实体。查询primary OR secondary，switch本身不等于阻挡。kind3注册/坐标setter/逐帧/移除有独立out/in调用；NPC6A/6B等完整生命周期映射尚未闭合。后续收包适配必须按原实际调用顺序和context/rx一次应用；SSE仅替换当前投影，不枚举实体重新累加。原176 label0仅静态初始化事实，不代表完整碰撞或EE同步完成。


<a id="contract-126"></a>
## T322 可选176区域资源
build_world.build(region_profile=None)默认无新读取/字段。唯一xmp176-regions-static-label-v1只精确字符串176、不可混INA/reference；完整XMP/SCT/cipher/plain/tail SHA及字段验证。world.region_metadata schema1包含原41有序五字段矩形、static_label0、source_sha256、tail及独立decoder_provenance，scope仅geometry_and_static_label。XMP/SCT各只读一次，报告复用已消费hash；不注册176。root3原资源检查及四图20产物baseline比较通过，尚无动态EE/完整碰撞/进入条件验收。


T326新可选profile registered-map-regions-static-label-v1仅现有四图057/111/112/130，独立固定manifest SHA核完整XMP/SCT行。区域数5/3/8/6，static_label均0，原顺序/重复保留。057背景位置byte9只记录；108B opaque suffix以hex/SHA保留，report unparsed_tail_bytes=108；其它三图0。默认与旧176 profile产物严格不变，未改共享cache/导航。新profile与INA/reference混用拒绝，不把未知tail或源版本放宽接纳。


<a id="contract-127"></a>
## T328/T329 现有四图可玩接线合同（root批准，实施中）
当前交付为四图区域/NPC阻挡→正常点击移动反馈→刷新/重连替换，直接复用T320–326证据。gateway/standalone.py和新map_collision模块由T328独占；web/navigation.js、live-connection.js、world-player.js及新辅助脚本由T329独占；root负责build_preview正常生成入口、默认脚本登记、集成/缓存/实服。不要新增研究切片，遇确切阻断立即报root。

公开`world.map_collision`及SSE `type=map_collision, collision=<完整projection>`，projection精确核心字段：schema=1、status='active'、map(三位str)、epoch(int)、entry_generation(int)、revision(int，从0开始)、profile='registered-map-regions-static-label-v1'、map_sha256(原XMP源SHA)、width=height=256、flags_b64(当前三primary非0映射低1/2/4，保留原高位)、metadata_b64(当前raw u16le属性)、initial_list_observed(bool，仅本entry实际mode0 EE)、complete=false、scope='static_regions_and_observed_npc_primary'。revision每个已接纳EE或6A kind5实际placement推进；不按payload去重、不按NPC中心去重。SSE/GET均完整当前投影，浏览器仅替换，不重放计数。缺少可选metadata可保持旧路径，公开{schema:1,status:'unavailable',reason:'region_assets_missing',map,epoch,entry_generation,revision:0,complete:false}，不携flags/attrs；存在但损坏/不匹配的metadata严格拒绝，不能静默退旧。仅本批四图，所有原static_label0，尚未接其它实体的次计数。

66当前entry创建后同步加载/核缓存的metadata、尺寸/源指纹和原flags/attrs，先建立计数网格再接后续NPC/EE；不等69后倒放中心集合。现entry身份epoch/client/zone/world/entry_generation绑定；失效旧回调/旧源不改新网格。每次实际收包递增序列，重复投影同序拒绝，两个相同真实body不同序各作用。EE严格parse后提交，只记录合法完整消息；不加REQUIRED/pre69门槛、不假造空表完成、不自动5400/5401。unknownmode/op/opaque保留有限诊断。实际mode0未出现时initial_list_observed=false并不阻止现有正常入图。未来完整同步及其它实体保留范围，不谎称complete。

NPC kind5：6A消费至少16B，合法正常包每次一次shared placement；6B更新可见对象不增加；6D移除不减少；6C/6E/78原路径忽略kind5状态/坐标/计数。这里只先补明确缺失byte的严格下限，不以研究合成exact16冒充native尾部拒绝语义。所有已验普通NPC对话/接近/旧角色流程仍回归。active projection时self.flags及浏览器导航都来自同一当前投影，旧npc_blocks不得再OR覆盖；对旧cache仅兼容现有有限旧路径，明确unavailable。位置/移动确认仍来自真实服务器；受阻不造移动成功、不自动切图或重发动作。pending移动遇投影换代须检查当前身份/路径，不能发送旧检查的计划。

浏览器按当前epoch/map/entry_generation/profile/map_sha256和递增revision拒绝旧/错资源结果；strict base64长度/整数/固定scope检查先于导航/metadata任何写入。刷新或SSE恢复取最新快照替换，重复事件不累计；切图/退出清身份。现有cache缺metadata走旧兼容，错误projection不能默默忽略后继续假定可用。正常操作界面给出可理解的受阻/未同步反馈，不暴露原计数调试细节。没有新增发包或玩法。

<a id="contract-128"></a>
## T332–334 正常游玩页面壳

地图和登录/同步/退出/跟随在正常首屏；战斗与拾取邻近地图。新增导航仅操作本地面板hidden/aria，原DOM id唯一、原onclick与服务器动作保持；技能I及选角/创建由原模块管理，不得被外层隐藏屏蔽。收起服务窗口不等于取消游戏操作，不调用原close/cancel、不清未确认意图。异步对话/奖励及地图选择NPC需有可见可达入口；重复paint不能抢焦点/反复开窗。调试故障/模拟速度/回放/计数与研究输出集中默认关闭details。无新增接口/协议/自动网络动作；离线页面显式与真实在线状态区分。原版视觉和快捷键完整性另行验收。

<a id="contract-129"></a>
## T336 单只复活纯确认（尚未开放发送）

PetReviveIntent(request_id,pocket_slot,lifecycle,*,expected_source,service,expected_service,fee,gold,sequence)冻结完整当前源/代次、服务NPC/resource/tax/open request/revision和可信报价/金币/RX floor，payload复用9F codec。fee不能来自HTTP任意金额。observe(body,before,after,epoch,sequence,*,gold_before,gold_after)观察每条实际BE及每次主人生命周期改变；BE→A4并准确生命周期重演才confirmed，单证/静默/超时unconfirmed、来源变化或不一致conflict。不重发、不本地退款、不伪造67；fee0也要真实BE和A4。绝对余额未扣前等值BE不推进，扣款后同值不重复记账，回退冲突。适配器仍须负责type4/距离、完整资产、entry/服务失效、共享锁、可信报价和恢复。

<a id="contract-130"></a>
## T339/T340 单只复活服务与界面接线

snapshot.pet_revive_service保持service/pending/uncertain，另有quotes数组：{pocket_slot,source_generation,level,fee,price_profile,affordable}。报价只由服务器端可信provider产生；无可靠费用则不提供正报价，保留查询。service仍是原七字段，不把quotes混进服务身份。snapshot顶层pet_revive_operation与SSE同名事件operation含T336 public+status。

POST /api/pets/revive/one仅{epoch,request_id,pocket_slot,expected_source,expected_service,expected_fee,expected_gold}；source是完整公开world.pets行，fee/gold是预览回显，锁内与发送前均重新核可信报价、源/服务/NPC对象位置、金币与全共享锁。界面选源→本地预览→唯一确认；取消预览零请求、收起不撤销。HTTP仅传输反馈，snapshot/SSE为操作状态；只有明确未提交且无权威收据可解本地等待。write_started后异常必须收据不明/冲突并恢复，不能伪装普通未提交400。

T341恢复补充：snapshot.pet_revive_operations是当前entry最多256项既有公开result的副本，不含intent或完整source，不含prior_session。多标签页遗漏自己的完成事件时，UI先按当前等待ID及完整operationKeys从合法、唯一ID、当前epoch列表恢复原收据，再消费最新pet_revive_operation。原结果缺失/pending/元数据不符不因其它最新收据解锁；conflict/unconfirmed仍按当前恢复约定等待新entry。SSE规则不放宽，旧已替代ID不能覆盖新操作。

T343价格接线：Standalone._pet_revive_quote绑定纯pet_revive_price.quote；仅等级16/35/38（基价1024/7247/8901）与全部u8税已有原数学/税阶段证据，fee=(B*tax+50)//100。严格int/u16/u8，其他合法等级None，无幂估算回退；profile=t343-original-libm-levels-16-35-38-tax-u8-v1。服务capability single_revive=true/read_only=false只表示已接单只操作，具体候选仍由当前quotes/余额决定；不能代表完整等级或实服收费已验。基础PaymentSession默认provider仍None。

<a id="contract-131"></a>
## T348–351 普通8115口袋复活卷轴

原正文C3 01 pocket_slot item_slot，固定8115普通物品，一次单只口袋variant1；满HP也合法。服务器subtype11先A4复活再85减一（count1清槽85 slot00，剩余85 slot01+record12），不扣GP/无需NPC。地图flag0x08及私有角色状态仍由服务器限制，公开快照不猜未映射字段；静默/F3提示不充事务拒绝。只本8115语义，不开放通用强化。

纯模型PetReviveScrollIntent(request_id,item_slot,pocket_slot,lifecycle,*,expected_item,expected_source,inventory,gold,sequence)，source为完整record{generation,projection}，inventory完整{pocket,equipment}。observe(body,before,after,epoch,sequence,*,inventory_before,inventory_after,gold_before,gold_after)，实际主人生命周期重演/源85精确减1且完整其它资产/GP连续；A4→85双证才confirmed，68仅未确认恢复，旧epoch/sequence忽略，畸形原子拒绝，不造状态/退款/重发。

POST /api/pets/revive/scroll严格{epoch,request_id,item_slot,pocket_slot,expected_item,expected_source,expected_gold}；HTTP source完整public world.pets行，item完整public pocket行，模型source由当前owner记录取得，完整前像在request_lock及真实写锁guard重验，使用guard时RX floor。scope普通8115/附加全0/count1..999与完整variant1/当前stats/合法装备0..3。

公开snapshot pet_revive_scroll_operation与pet_revive_scroll_operations（当前entry最多256个公开result），SSE pet_revive_scroll_operation {operation,epoch}。public为kind:'pet_revive_scroll',request_id,epoch,item_slot,pocket_slot,source_generation,item_count_before,gold_before,status。samecharacter prior_session仅历史；snapshot精确恢复原请求A后才接最新B，SSE归属不放宽。UI source→target→明确消耗1张预览→确认/取消；取消零POST、收起不撤已发、HTTP只传输、snapshot/SSE终态优先迟HTTP、未知只同步不重发、旧epoch隔离。单独get busy只看本UI自身状态，root纳入既有petReviveUI.busy和全共享门禁；未获实际权威结果不能自动召唤。

PetReviveScrollSession继承PetRevivePaymentSession，init/reset/invalidate_pet_revive_payment/check_pet_revive_idle覆盖兼容既有生命周期接线；方法revive_pet_with_scroll、两operation views，observer observe_pet_revive_scroll(body,before,after,gold_before,gold_after,*,inventory_before,inventory_after)须在真实owner/背包/金币先应用后调用；check_pet_revive_scroll_continuity每packet末尾。root负责Standalone接口及网页连接接线。

<a id="contract-132"></a>
## 里程碑后的任务分支与工作树清理（用户2026-12-07追加）

每个里程碑验收后由root统一整理，不等总项目结束。先核任务停止使用、成果已主验并集成；cherry-pick必须记录补丁等价或实际集成证据，不能只看祖先。检查tracked/untracked/ignored与仅在子worktree var的必要产物，先归档可复现材料；凭据/原始私有输出只进忽略的主库var，禁止进入提交。没有未保存的独有成果且证据明确才删除对应任务worktree和临时本地codex/tXXX分支，并移除已清理worktree的chat attachment。

保留main、当前主集成分支、用户分支、活跃任务、待验收或未集成果；禁止强制重置、改写历史、覆盖未提交改动或清理未知进程。不以一个cherry-pick后的非祖先状态自动认定有独有工作，也不以patch-id相同自动忽略未跟踪产物。每次任务记录列出原路径/HEAD、集成依据、归档位置、实际清理结果及保留原因。未满足条件的单独保留，不阻止其余可靠候选清理。T358负责首批只读审计，root执行归档和删除；已授权例行清理无需逐批重问许可。

<a id="contract-133"></a>
## 测试服虚拟资产追加授权（用户2026-12-07明确答复）

用户明确允许本次专用角色槽2普通8115使用1张（10→9），并授权后续所有测试服虚拟资产使用无需逐次审批。不再因重要/稀有/价值不明这一资产分类阻塞功能验证或重复询问；仍遵守真实服务器规则、单一操作权、明确前像/数量/归属核对、不盲重发及证据归档。此授权不扩大到现实付费、修改数据库/服务规则概率、重置角色存档、中断共享服务、影响无关玩家或对外发布。

<a id="contract-134"></a>
## T364 在线接收与单向心跳

`Connection.recv(timeout=15, *, idle=False)`默认握手期限不变；仅当前Zone成功发69后允许idle=True。idle只放宽等待首字节，首字节到达后的余下头部和body共用完整90秒期限；EOF/畸形/半帧超时向上终止，禁止吞掉超时重新从body解码。

GameClient._idle_ready_zone绑定当前Zone，connect/close/handoff重置；69写入失败、取消、guard失效或期间换Zone不开放。每Zone单一reader与捕获该Zone的heartbeat共同FIRST_COMPLETED监督；空心跳30秒一次、锁等待和drain共3秒期限，旧Zone/closed guard拒绝。切图/finally取消并await旧任务。原服无pong；零入站包不是断线证据，成功drain也不是端到端存活保证。无声TCP黑洞检测仍依赖传输层错误，不宣称固定90秒检测承诺。

<a id="contract-135"></a>
## T375/T376 普通单件NPC出售接线契约（实施中）

首范围057/NPC resource90、普通5904–5910、count1、option/option_level/duration/synergy/synergy_level全0。T372/T377原静态门禁已证，可信当前配置尚须root核；未经可信provider供应不能发9E。服务type2、ratio为当前9C mode1原字节，收入用内部profile基价与该ratio求得，客户端不自行算价；GP结果不超过4200000000。完整出售范围未缩减为这些item。

独立路径：POST `/api/shop/sell/open`严格{epoch,request_id,npc_key,expected_resource}；`/api/shop/sell/close`严格{epoch,request_id}，关闭未决服务只隐藏，不撤回、不放开未知操作；`/api/shop/sell/one`严格{epoch,request_id,npc_key,expected_resource,service_request_id,revision,item_slot,expected_item,expected_gold,expected_quote}。expected_item为当前背包完整记录；expected_quote严格{item,quantity:1,base_price,sell_ratio,revenue}，只回显后端报价而非授权价格。源仍是当前slot，提交前和实际write guard重复验证完整前像/身份/距离/共享锁。

snapshot顶层`shop_sale_session`={pending,offer,uncertain}，pending含request_id/npc/resource/status/closed；offer={request_id,npc,resource,revision,mode:1,sell_type,sell_ratio,quotes}，quotes是上述expected_quote形状数组，只有可信当前配置profile可出现（无可信价格时可空）。报价不含当前槽位，UI从完整背包筛可售count1普通记录，并只展示服务器提供的收入。NPC服务换代、关闭、离开、切图、断线清除当前offer；pending未知不重开9B，老9C不得认成新服务。

snapshot顶层`shop_sale_operation`及`shop_sale_operations`（当前entry最多256个原请求结果，same-character prior_session只读历史）。操作采用T374 SaleIntent.public()，kind=shop_sell_one，另附npc_key/npc_resource/service_request_id/service_revision；85精确源清槽后本次BE精确入账才confirmed，未明/冲突不得造退款、还物或自动重发。SSE `shop_sale_session`带{state,result,epoch}，`shop_sale_operation`带{operation,epoch}。snapshot历史用于恢复本窗口原request，迟到HTTP不能覆盖已到终态或另一请求。

ShopSaleSession继承ShopPurchaseSession，负责独立出售服务生命周期及SaleIntent，公共init/reset/phase/shared-shop-idle钩子必须保留super行为。root将其替换Standalone现ShopPurchaseSession基类并协调9C mode1路由、85/68/BE/own8A8B前后观测、每packet连续性、snapshot/SSE/HTTP和provider。普通buy mode0必须回归保护。当前世界完整宠物/背包装备/金币前像、实际owner/client/world/zone/entry、NPC可见资源/范围与confirmed位置、alive、无其他资产/移动/战斗/技能/NPC未决均由adapter验；真实锁guard中重新冻结RX floor，owner宠物变化冲突且不猜回滚。

ShopSaleUI独立新模块，sync(state)/event(event)/clear()/select(entity)/paint()，busy只反映自身未决状态；root把busy纳入全共享门禁并按单向paint通知，避免互递归。挂载现有商店正常面板内section#shop-sale-panel（root集成HTML）；局部id shop-sale-open/close/source/preview/confirm/cancel/status。选NPC→出售服务→选一件→明确物品/数量/收入预览→取消零POST或确认一次→权威结果；服务关闭、HTTP不明只读同步一次、旧epoch和旧事件隔离、刷新不重发。调试工具不能代替正常入口，界面不显示源码/provider等实现细节。

T376内部provider `_shop_sale_profile(item)`严格返回{item,base_price,max_count,duration,duration_type,restrict_type,price_profile}或None；profile标识为非空来源字符串，不给前端显示。root的shop_sale_price.profile已绑定T378真实配置SHA ba0e38436b1e736b7d04a4aa760a158b2633b477f6a377c9cc59b15563ba15d8，7项非堆叠无时效/限制bit0未设、550/825；仍要求当次9C sell_type2/实际ratio与实际85/BE。此配置是本环境观察，不声称今后配置不可变；若结果不符必须unknown/conflict同步，不重发、不退款。

<a id="contract-136"></a>
## T386/T388 普通装备穿脱首批公共接口

原版依据T035/T385，复用现88/89和8A/8B codecs。首可配置profile仅5910/6162/9004（普通、无时效、非堆叠、槽6）；当前配置由T387核实后root注入。未获可信profile的物品不发送。5910需5级、6162需102级、9004需140级；当前专用角色lv1只可显示限制，不伪造成功。旧arlen200级仅候选，真实操作先fresh资产。普通不自动替换/交换，不串发脱穿；89不接收客户端目标背包槽。

- POST `/api/equipment/equip`严格 `{epoch,request_id,pocket_slot,equipment_slot,expected_item}`；unequip用`/api/equipment/unequip`严格 `{epoch,request_id,equipment_slot,expected_item}`。expected_item为源完整8字段公开记录；后端锁内冻结全背包/装备/角色/宠物身份与黄金余额，真实写锁重验；首空由后端计算。
- 顶层snapshot `equipment_capabilities: {items: {"5910": {item:5910,required_level:5,allowed_slots:[6],ordinary:true,can_equip_type:true}, ...}}`。只暴露当前可信内部profile及当前角色mask结果；无profile为items空。type不允许仍可显示原因；unequip不以当前等级/角色mask阻止合法普通脱下。客户端不能提交/改写profile权限。item count1/duration0，option/synergy完整保留，不把9004误当五附加0。
- 顶层 `equipment_operation`、`equipment_operations`（当前entry最多256；same-character `prior_session:true`历史只读）。SSE `equipment_operation {operation,epoch}`，保持现epoch/generation/event ID守卫。
- pure `EquipmentIntent.public()`精确 `{kind:'equip'|'unequip',request_id,epoch,actor,pocket_slot,equipment_slot,item,status:'pending'|'assets_confirmed'|'unconfirmed'|'conflict',inventory_observed,equipment_observed,assets_confirmed,stats_observed}`。item是发送前源记录；unequip公开pocket_slot为服务端预期首空，构造参数不接受指定落点。stats_observed只窗口中合法BC03收据。
- session公开op沿上述字段，额外`assets_status`保留纯状态，`status`转换为`pending|confirmed|unconfirmed|conflict`。仅资产双证且角色BC03已观察才可confirmed；confirm表示装备资产与角色同步子范围，**不宣称8A之后全部宠物效果或存档已完成**。无BC/单侧/68/expiry2/意外资产/未知超时均恢复不重发，不rollback，不以HTTP成功代替SSE收据。宠物合法BC变化不能按“全宠物数据必须不变”误判。
- `EquipmentUI(view)`提供`sync(state)/event(e)/clear()/paint()`与只看自身的`busy`getter。正常bag面板内`#equipment-panel`，控件`equipment-source`（背包）、`equipment-worn`（已装）、`equipment-preview`、`equipment-confirm`、`equipment-cancel`、`equipment-status`。选择源产生单步预览，已装选项脱下预览；取消零POST，确认只发一次，关闭外层仅隐藏。不同候选普通装备默认取第一个空allowed_slot，满占用提示先脱下而非隐式交换。脱下只提示由服务器选择首空，不能允许用户指定目标。
- UI只根据gateway profile和权威快照显示等级/type/目标占用/满包/死亡/未就绪等限制，最终由session重验；其他资产操作共享busy锁，所有paint通知单向调用原始bound函数。未知一次只读refresh、迟HTTP不能盖权威终态、同epoch多tab先找自身history、旧entry只读，不自动重发。
- root独占Standalone/HTTP/SSE/provider、HTML/dispatcher/shared gates与正常页面接线。T386仅纯模型/专属test/doc；T388仅新UI/专属JS/doc；子任务无实服/SQL/进程/cache权限。每项完成仅待root验收，真实操作使用唯一操作权与现有长期虚拟资产授权。

T387现服配置已实际核对，证据`evidence/t387-equipment-configuration-01.json` SHA `1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd`。root内部provider `equipment_profiles.profile(item)`返回实际查询18字段及`configuration_profile='t387-'+SHA`（全19字段），未知None；`hero_mask(type)`仅strict int0返回201318434，其余None。session内部注入点`_equipment_profile(item)`/`_equipment_hero_mask(type)`默认None，root接production provider。不能把静态配置观察当88/89实测，也不把ech_type6全0误称9004全部效果0。

<a id="contract-137"></a>
## T400–402 角色单点成长分配

依据T399双端原字节/原角色Y入口。只角色3、原四项power/quick/accuracy/luck映射index1/2/3/4，正文BB0301..04，无count/任意source/index。原服无index校验，网关严格枚举，非法值不发送。66/BC的free_points不是46技能点；BC stats[1..4]为四项实际值，不假设派生值只+1。无点/未知值不发送，服务器静默不能伪称明确拒绝。原界面直接加点；网页版单次预览/确认是防误操作交互差异，需记录。

POST `/api/player/allocate` 严格{epoch,request_id,attribute,expected}，expected为{level,free_points,stats}，stats完整14*u16，严格int拒bool。发送前与真实写锁guard核当前本人/epoch/client/world/zone/entry_generation、完整expected、free_points>0、ready/alive、无移动战斗/技能/NPC/其它经济未决。冻结前像后只发送一次，256当前entry IDs不逐出；同ID同语义返回原收据，异语义拒绝。readonly历史只限同角色prior_session，旧entry不能触发新发送。

纯模型 `GrowthIntent(request_id,attribute,expected,*,sequence)`：内部BB编码严格四枚举；`observe(body,*,sequence,level)`只处理当前观察序号以上的严格33B BC03，level须保持前值；自由点P→P−1才可confirmed，P不变仍pending，其它自由点差异/level变化conflict；BD不作为确认。不得依实际属性必须+1确认，保留完整BC后stats/free_points/budget。`finish()`把pending变unconfirmed。public精确{kind:'allocate_stat',request_id,attribute,expected,status:'pending|confirmed|unconfirmed|conflict',observed}，observed为null或{stats,free_points,budget}的副本。此确认是串行窗口的消费观察，没有线上事务ACK，无法唯一归因的并发成长应conflict；不能新66倒填旧成功。

session公开沿纯public加epoch；顶层snapshot `growth_operation`、`growth_operations`（当前entry最多256），SSE `growth_operation {operation,epoch}`。未知/发送中断/超时均保持不明并恢复权威状态，不重发BB/不补点/不回滚；BC可能早于HTTP完成，迟到发送异常不得降级已确认收据。冻结全物品/GP/owner宠物来源布局，非预期变化冲突，真实宠BC/BD可由既有lifecycle合法更新，不能把合法HP变化当丢宠。root每包成功投影后喂observer，检查完整状态归属/level/资产连续性，旧observer/timer不可写新world。

`GrowthSession(EquipmentSession)`复用既有init_shop_purchase/reset_shop_purchase_entry/invalidate_shop_purchase/check_shop_purchase_idle链；提供allocate_player_stat、growth_operation_view、growth_operations_view、observe_growth(body,sequence)、check_growth_continuity。独立三秒发送/结果deadline、实际Zone写锁guard；任何实际send应从当前client.zone.send使用同级既有guard约定，不绕过Connection锁。root负责Standalone基类切换、observer/snapshot/API与UI dispatcher共享门禁；agent不修改公共文件。完整HTTP失败与本地校验按既有serverRejected语义区分，经济操作结果不明只同步不自动重放。

`GrowthUI(view)`独立web/growth-ui.js，sync(state)/event(event)/clear()/paint()/busy；busy仅自己的预览或pending/unknown，不读取别的UI再回递归。正常新角色面板`#role-panel`的`#role-name/#role-level/#role-vitals/#role-free-points/#role-power/#role-quick/#role-accuracy/#role-luck`，四按钮`#growth-power/#growth-quick/#growth-accuracy/#growth-luck`，`#growth-preview/#growth-confirm/#growth-cancel/#growth-status`。只读四值由实际stats[1..4]，未知显示待同步不是0，HP/MP来自实际stats。选一项→预览消耗1自由点→取消零请求或确认一次；关闭面板不撤已发；权威SSE/snapshot收据先于迟HTTP，未知一次只读refresh不重发，旧epoch/generation/eventID隔离，同epoch多标签优先恢复本请求history。root接角色toolbar/Y快捷键和全部共享busy门禁；输入焦点不抢Y。T400纯模型、T401UI、T402会话独占各自新文件，最终root集成验收，不以离线结果标实服完成。

T404补充：原自然成长使用B6/03精确10B当前经验u64、B8/03精确50B level/u16/free_points/u16/base_exp/u64/next_exp/u64/stats14*u16，无budget，不能等BC才更新等级。root player_growth_notice严格解析自己，u64公开十进制字符串避免JS精度损失；source0..2保留未支持诊断/原包，不能写到角色。B8原子替换level/free_points/stats/hp/max_hp、保留budget和当前experience，B6只改experience。公开SSE player_growth {actor_kind:3,experience}或{actor_kind:3,level,free_points,base_experience,next_experience,stats,hp,max_hp}，均当前epoch。LiveConnection双allowlist及GameplayUI严格当前epoch/字段投影，角色UI消费真实更新。任何当前pending中的自己B6/B8（含同值/同级）均使本次growth conflict并受控恢复，后续BC不可改判；非pending合法B8正确更新下次选择，不需全局断线或额外锁存。此为原布局与合成验证，真实经验升级仍待样本。BA邻域表现不当加点ACK。

<a id="contract-138"></a>
## T411 已有角色技能单项SP分配纯模型

T409原双端布局已root full-source复核（19窗/3函数/4表/确认资源），先单项48 count1 flag0，不与自疗skill_operation混用。原批量/学习保留完整范围。`allocation_request(skill,points)`→6B；strict int id1..31/points1..65535。`allocation_result(body)`仅严格4701或4700完整结构，success/failure各<=32且全ID唯一、levels0..9，丢弃8B行尾4未初始化字节；未知全局status/长度拒绝，未知failure.reason保留数字。无网络或原始尾部暴露。

`SkillAllocationIntent(request_id,skill,points,expected,profile,*,sequence)`，expected严格{level,allocated_sp,skill_points} u16（level0..9）；profile严格{skill,max_level,thresholds}，max_level1..9、thresholds为长度max_level的u16累计阈值数组，对应level1..max_level、非递减。profile是内部可信配置，不从API接受。请求<=可用SP、累计<=65535、已学level<max；按原flag0算法，尚未达下一阈值仍可全额投入且level不变，到max只消费至max阈值。预测只做输入检查与结果核对，不能写world。无有效正消费或不一致配置拒绝。

公开{kind:'allocate_skill_sp',request_id,skill,points,expected,status:'pending|confirmed|rejected|unconfirmed|conflict',observed}；observed null或{skill_points:<已见46余额或null>,result:<已解析47或null>}；不得暴露profile/未定义尾部。提供只读payload、preview（{level,allocated_sp,spent,remaining}副本）、public()；observe(body,*,sequence)在实际写锁冻结序号以上接46/47，其它包不充确认。46只有原余额或预计余额合法，消费后回退冲突；47成功必须单一对应skill且level/allocated与flag0实际消费一致，两证皆有才confirmed，46/47任意先后，重复不能回滚终态。已知全局1或单项reason1/2/3且无消费变化可rejected；未知reason/不对应/缺项/同时成功拒绝/矛盾余额冲突。独立4A不能补ACK，超时finish默认unconfirmed不制造成功。session后续负责当前owner/epoch/world/zone/entry、全技能/资产冻结与共享锁、真实唯一发送和恢复。纯测试合成不称实服。

T411边界澄清：不额外要求旧allocated处于当前/下一level阈值区间，直接沿原算法从current level+1扫描；非递减thresholds可含0/相等。若全0或封顶导致实际spent<=0，本首版正消费接口拒绝，原零消耗分配范围保留。47成功先于46时仍看到原余额保持pending，仅已见消费余额后回退才conflict。

<a id="contract-139"></a>
## T413–414 技能分配正常入口与会话

T412已实际只读核31技能/140阈值（报告SHA1ec6a5dff3b796ea64bf2611373c0dda4fcc912f273ed7d489d4f6a6857ecb00），gateway/skill_allocation_profiles.py::profile提供副本，仅内部可信来源。API /api/skills/allocate精确{epoch,request_id,skill,points,expected:{level,allocated_sp,skill_points}}；不能接受profile/flag/count/任意packet。公开顶层skill_allocation_operation及当前entry最多256的skill_allocation_operations，SSE同名携operation；沿T411纯public仅加epoch，历史加prior_session且仅同角色。capabilities顶层skill_allocation_capabilities:{skills:{"1":{skill,max_level,thresholds},...}}；必须结合当前已学全表才能操作，不把capability当学会。

T414独立SkillAllocationSession(GrowthSession)沿init/reset/invalidate_shop_purchase/check_shop_purchase_idle链，提供allocate_skill_points(obj)、skill_allocation_operation_view()/skill_allocation_operations_view()、observe_skill_allocation(body,sequence)、check_skill_allocation_continuity()、内部_skill_allocation_profile(skill)默认None。单request_lock、同ID同语义缓存/不同语义拒绝、256不逐出、实际Connection锁guard重验完整前像与RX floor、3秒send/result界限，迟早47/46赢过HTTP异常。当前owner/epoch/client/world/zone/entry/owner_pet context严格归属；完整skills/points/库存/GP/宠物与角色冻结，受支持BC/BD合法属性更新重演可接受，自己B6/B8等独立成长或49/new4A变化不能冒充旧确认。原分配不检查MP/角色等级/距离/死亡，不复制98或装备条件；只要求当前ready且完整一致快照、既有共享未决操作互斥，明确为网页并发限制。不得用通用_sale_ready引入其alive/服务条件。root在生产47完全解析后按ID原子替换当前已有技能，46更新绝对余额，再每原包观察一次。未归属47/结构未知保守resync；49学习仍独立保留旧未知恢复。终态不明/conflict保持并仅恢复自有zone，不重发/退款；切图撤销时保存最新未知记录（T406教训），旧timer不能污染新entry。

T413独立SkillAllocationUI(view)，sync(state,generation)/event(e,generation)/clear()/paint()/busy；busy只读自己预览/flight/request/未知/未决，不反读shared gate。外部view.skillAllocationGate()缺失fail closed，仅root检查其它UI自己的忙态，禁止递归。DOM放现有I技能面板内新section #skill-allocation-panel；#skill-allocation-select（当前已学技能）、#skill-allocation-points（数量input）、#skill-allocation-preview、#skill-allocation-confirm/#skill-allocation-cancel/#skill-allocation-status。选技能/数值形成预览，清楚显示实际旧level/累计/可用及预计实际消费/升级或等级不变（封顶可能少耗），权威数值不预测写回。取消清预览零POST，确认单次；同epoch history先匹配本request，服务器SSE/snapshot优先迟HTTP，unknown仅一次只读refresh不重发，prior_session只读，旧epoch/actor/map/generation/id隔离，满级/未学/缺配置/零SP明确锁定。原关闭技能窗清未提交草稿，发送后收起不撤销；root负责I开关接线与全部共享门禁/paint群组。多技能批量/flag1/学习与零消费仍保留范围，不冒充完成。

<a id="contract-140"></a>
## T424 角色独立新手奖励基线与记录（实施合同）

原 `canonical_baseline` 与 `StarterRewardJournal` 的v1语义、规范digest、旧文件和墓碑保持兼容，不把旧角色换到空本。新增 `character_baseline(snapshot)` 返回 `lrmm-starter-character-baseline-v1`（相同奖励PROFILE、明确当前选中slot/name/type范围）；完整130、空背包/装备/宠物/技能/任务、nickname0，允许已有严格合法GP/SP，后态目标保持保存的before余额。`_baseline`按精确schema校验；旧v1目标与输出逐字不变。该模型不新增等级限制，当前空资产范围以外仍保留功能缺口。

新增 `CharacterStarterRewardJournal(path, identity, *, create=False)`：身份由host已选角色给定，不受HTTP选择。独立新顶层schema `lrmm-starter-reward-character-journal-v1`含精确identity，空本也绑定；任意操作baseline与该身份一致。`create=False`文件缺失即拒绝，`create=True`仅允许明确初次不存在的空本原子耐久初始化，不能覆写已有本；重启原逻辑prepared不可发送/marked永久墓碑保持。不复制整套状态机，允许用小范围内部hooks共用原验证/方法；默认旧接口与旧validator严格不接受新schema。

主agent另行实现持久namespace登记/全局epoch和session捕获journal身份、UI新epoch revision重置。不会把固定测试角色白名单当长期注册机制；旧已领取身份永远绑定原本。子任务T424仅实现snapshot/journal与定向测试，不创建真实namespace、不读写真实var、不修改host/UI/配置/真实角色。主agent负责公共后续接线及真实唯一操作。

<a id="contract-141"></a>
## T426–427 当前角色奖励登记与会话

生产固定`RUNTIME/starter-reward-characters`，注册表持久全局epoch，旧`starter-reward-journal.json`只读保留且按原始字节digest绑定。实际66后绑定已选slot/name/type；读summary/candidate不登记，已确认完整character_baseline及当前原菜单、位置、共享锁后才创建。路径/身份选择不得由HTTP额外参数输入。公开summary/envelope形状沿原契约，不能从资源ID猜实体ID或跳过原A7菜单。

operation与post-entry捕获journal对象及身份，所有异步发送/计时/恢复/发布核当前owner上下文，切角保留原operation/fault便于同角色重登核对。旧异角callback只能封自己的原源，不能写新journal或abort新连接。正常offline/client=None可精确读取原envelope历史收据，另一当前身份不能读取/重用。新epoch UI revision可从0起，同epoch不回退。

注册/水位中断或文件缺失/损坏不能重建空本或重试奖励；T426保守锁定、正常退出保持可用。当前本地配置单账号部署范围，不把slot/name/type hash当身份认证；改账号/删角重建等需后续明确归属机制，同tuple当前保守沿旧墓碑。原重复奖励/非空资产分支保留范围，不能以当前空资产安全门禁声称全部支持。

<a id="contract-142"></a>
## T431–433 首个正常NPC技能学习（root协调，待实现/验收）

复用T418原路径与T420已读配置、T421纯意图；首个配置skill1/group0/3000GP/0SP。不是将全部NPC或技能标为支持。实际角色slot2已在057有GP12000/SP5、未学技能，T429奖励禁止重发。

- 原菜单按open1→53→72→82→121，当前原A7的201进入网页预览，202“否”仍走原菜单；201不加入普通npc_policy choices。常规安全选择仅53/72/82/121/202；返回1采用正常重新open即可。服务端仍核当前菜单revision与唯一选项；额外记录同epoch/client/world/zone/flow/NPC的完整已收到路径，不允许跳页选择201。当前NPC必须实际可见kind5/resource267、距离原门禁16内且无移动/战斗。
- 公共state/SSE `skill_learning` 形状 `{candidate,operation}`。candidate可空，否则精确 `{epoch,npc_key,expected_resource:267,revision,skill:1,expected:{gold,skill_points,skills},cost:{gold,skill_points}}`。cost来自内部可信配置；未满足完整前态/同上下文原菜单路径/共享门禁时candidate=null。operation为T421 pure.public加epoch、npc_key、revision和可选prior_session；pending/confirmed/conflict/unconfirmed。完整角色重入后同角色保留历史、不同角色不能显示旧收据；历史不是当前发送许可。
- `POST /api/skills/learn` 精确candidate除cost，再加request_id；不接受客户端费用。重复同ID同意图回旧结果、不同意图拒绝，不自动重发。唯一发送仍原A6(npc.id,201)，dialog_session.request/receive复用。必须同时实际看到46、BE、49与本次当前A7收到才confirmed；A7文本不作经济成功或拒绝证据。任一未确认、畸形、冲突、旧上下文无权改新世界；3秒期限、共享锁、恢复重入检查、零自动重试。
- 新 `gateway/skill_learning_session.py` 的 `SkillLearningSession(SkillAllocationSession)` 负责生命周期/共享门禁，`_skill_learning_profile(skill)`默认None供root覆盖；`skill_learning_action(obj)`、`skill_learning_view()`、`observe_skill_learning_dialog(result=None)`、`observe_skill_learning(body,t)`、`check_skill_learning_continuity()`。现有init/reset/invalidate_shop_purchase重写调用super；既有role owner/技能/背包/宠物完整屏障复用，纯意图RX floor使用skill_rx_seq。root在Standalone类、publish_dialog、packet接线、state/API/SSE处集成。
- 独立 `web/skill-learning-ui.js` 暴露 `SkillLearningUI(view)`：sync(state)、event(e)、clear()、canPreview(dialog)、preview(dialog)、busy getter。正常NPC201分支只打开预览；预览不POST、取消零POST、确认发送一次、服务端收据先HTTP后到不能被迟错覆盖；旧epoch/旧candidate禁止发送，新epoch history仅观测。HTML所需id由UI任务记录，root接工具栏、npc-ui、live-connection、世界共享锁/事件。客户端不预测GP、SP或技能。
- root唯一实服权；agent仅隔离代码/合成测试，不读配置凭据或真实journal、不联网、不碰缓存/进程/主库公共文件。子交付为待验收；真实多菜单、学习、SP分配和恢复/保存均后续root调度。用户已允许测试服任意虚拟资产使用，不反复审批。

<a id="contract-143"></a>
## T440–442 回避术self接入中的接口

原版skill1/lv1为主动持续效果，当前生产尚未开放施放。T441独立codec `skill_effects(body)` → {kind,entity,action,effects:[{skill,effect}]}，严格完整45，action0开始/1结束，原client按effect槽顺序替换/删除（结束不比较skill）；完整66尾count+(skill,effect)列表为恢复全量依据。只有完整66可标complete；45不是全量，无服务器剩余时间不做本地权威到期。root拥有entry/standalone/web接线。

root纯 `SelfEvasion(request_id,entity_id,barrier,*,mp,cost,effect)` 使用内部可信配置参数，strict skill1/lv1/self；`observe_stats`当前本人MP精确减cost，`observe_alarm`匹配99成功，`observe_effect`同owner45开始含当前effect/skill1，三证齐才confirmed，不要求HP更新。任一缺失未决，新66不能补旧确认；余额异常/已见成功后矛盾回复conflict，尚未核完整拒绝profile时保留unconfirmed，不假退款或重发。public含expected MP/cost/effect和三观察标志，不含私有身份；序号必须由实际写锁send barrier给定。当前纯模型离线通过但不代表已开放或实服验收。

T442固定只读查询仅skill1/lv1参数和该property，静态候选7MP/3000ms持续/5000ms共享冷却不先写为运行配置。T439仅一次1SP未决恢复，使用独立无监听Probe、同角色自动重连、root独占且先停自有旧gateway；不与配置查询或新正常cast实服并行。

<a id="contract-144"></a>
### T444–446 固定回避术self会话和正常I入口

T442当前固定配置已观察，内部 `evasion_profile.profile()` 返回新dict精确{skill:1,level:1,target:'self',mp_cost:7,effect:1,cooldown_ms:5000,duration_ms:3000}。root `SelfEvasionSession(SkillSession)` 将替换Standalone的SkillSession基类；T445仅实现该新会话文件，不改公共文件。复用唯一skill_intent/context/requests/world.skill_operation与共享技能冷却，不与治愈并发。root提供GameClient.send_self_evasion_guarded(entity_id,guard)，只固定98角色3/skill1/target3，私有身份与zone原子绑定、真正Connection写锁内运行guard。不能复用send_self_heal发错技能。

POST `/api/skill/self-evasion` 严格{epoch,request_id,expected:{skill:1,level:1,mp:<当前MP>}}，不接受target/entity/profile。可信profile由内部 `_evasion_profile()` 提供；T445暴露 `evasion_capability_view()`，返回null或只读{skill,level,target,mp_cost,cooldown_ms}，root接snapshot顶层evasion_capability。要求当前已学1级、完整资产技能、当前角色alive/MP足够、无移动战斗/NPC或共享资产未决、本人/entry/client/world/zone一致，写锁guard重验完整前像，实际写时才冻结序号。单ID同语义复用、异语义拒绝、最多256、不重发；确认按SelfEvasion三证，实际world不预测。未知先保留收据再恢复，新快照不补ACK，同角色历史只读，另一角色不得承接旧evasion收据。

T445提供 `cast_self_evasion(obj)`、`observe_evasion_effect(parsed45)`、`check_evasion_continuity()`；复用/覆写init_skill_session/reset_skill_entry/finish_skill/observe_skill_alarm等时必须保留原self-heal行为，原4秒和新5秒共用同一个服务端共享冷却门禁。99若属于evasion用profile时长，不能继承硬编码4秒；本地冷却只限制过早请求，服务器仍判结果。root在完整66后 `reset_skill_effect_entry`，45后 `observe_skill_effect_state`已完成权威归约并返回本人的parsed45，随后喂evasion observer；每包末检查continuity。未知45使效果完整性失效并走既有异常恢复。完整66恢复effects从不当施放ACK。

T446独立 `SelfEvasionUI(view)`，接口sync(state)/event(e)/clear()/paint()/busy；snapshot含world/evasion_capability，权威结果仍SSE skill_operation、world.skill_operation，模块只处理kind=self_evasion/匹配request。普通I面板挂 `#self-evasion-panel`，控件self-evasion-select/cast/cancel/status，先选择自己→明确7MP预览→取消零POST或确认一次。view.selfEvasionGate()由root给出其他操作门禁，禁止递归读取自己的busy；模块busy只自己预览/flight。HTTP迟到不得盖SSE终态，未知只读refresh一次不重发，epoch/generation/actor换代隔离，prior_session展示历史不复发，当前MP只服务器stats11。效果由world.skill_effects的complete和effects显示开始/结束；无权威剩余时间，不本地到期。root独占index.html/GameplayUI/LiveConnection/world-player/shared busy接线，T446不改这些文件。

T444表现诊断：仅当前实际写锁后/本人匹配skill1成功99，发`self_evasion_visual {request_id,skill:1,level:1,zero_value:boolean}`；布尔只用于原无数字表现前提审查，不进收据、不替代三证，拒绝/他人/旧上下文不读取或输出尾数值。原成功输出初始化依据evidence/t444-evasion-success-value.json。普通UI不依赖诊断。

<a id="contract-145"></a>
## T456 回避术相邻MP证据修正

原服自然增长与技能扣费共用BD03/index11绝对值，无事务/原因。发送前像expected.mp仍不可变，写前guard仍精确重验；发送屏障后私有游标跟随同值/增长，不构成成功证据。首次相邻权威值精确下降已审核cost7才锁存MP证据，之后增长不撤销；其余下降、第二次下降、超原maxMP或maxMP变化为冲突。仍须当前本人99成功与45开始三证，缺证超时未知，拒绝和旧epoch保持终态，不拿重连66倒填，不重发。私有mp_evidence保存before/after/receive sequence供恢复探针核验，公共HTTP字段不变。该策略不声称识别每条增长原因。T452-01原失败保持原样。

<a id="contract-146"></a>
## T459–462 仓库首个公共模型（实施中，未开放网络入口）

独立gateway/storage.py负责F7安全构造及F8严格解码，不改现有inventory/pet解析。首阶段开放编码仅list、quote、purchase、item(action1/2/3)；pet/gold请求不因能解析而开放。返回事件kind为list/quote/purchase/item_update/item_remove/item_detail/item_refusal/pet_update/pet_remove/pet_detail/pet_refusal/closed，保留原action/mode数字；宠物完整120B只作为独立record_hex，不送现pet_entry。列表含unowned、pet_capacity、pets（string slot keyed摘要）、item_capacity、items（string slot keyed仅slot/item/count）、stored_gold。详情和增量为slot+item完整record（含slot）。特殊remove mode7不得混普通0。拒绝保留raw_result不夸大具体原因。无NPC/requestid回显，session唯一pending归属由root接入。

当前只取得静态行为证据，不把解析器当完整仓库。下一session/UI应区分摘要/详情，缺字段不补零；服务器选目标而非83指定目标；跨域双证、总量/字段核对、未决重同步不重发；开仓成功回执容量为旧值，必须重新08。真实仓库容量/最低等级/可存物品/共享归属与保存等待实服及只读配置确认。

T463 root独立StorageState已实现（未接生产）：绑定epoch/generation/NPC身份、每次新目录清空旧详情，item_detail须明确读取revision且摘要id/count完全匹配；迟详情不覆盖新delta，错详情标未知。关闭/断线后旧对象不能被迟目录复活，重新打开必须新generation对象。item更新/普通或特殊清除只同步独立仓库，不确认经济事务；未实现宠物变更使目录未知，拒绝/报价/购买不冒充新目录。状态仅接受已由storage codec验证事件，公开深拷贝，不改world.inventory/pets。


<a id="contract-147"></a>
## T468/T470 仓库公共接线

snapshot顶层storage_session/storage_capabilities/storage_operation/storage_operations/storage_purchase_operation/storage_purchase_operations。SSE storage_session用state/result，storage_operation及storage_purchase_operation用operation，当前epoch/stream隔离。读取API沿T465；物品POST /api/storage/item严格epoch/request_id/session_id/generation/revision/direction/source_slot/quantity/expected_source完整record；首普通5904×1，附加全0/无时效/目的无同ID/全部仓库详情完整，服务器选目标。

开通POST /api/storage/purchase严格epoch/request_id/session_id/generation/revision/expected_quote/expected_gold，quote完整{request_id,current_state,price}，T466校验原档位/旧容量/费用关联；F803旧容量+BE精确扣费才confirmed，标capacity_refresh_required且清旧quote/目录完整性，玩家显式08刷新新容量。局部close只隐藏，经济私有前像和锁持续到终态。旧读取timer必须先核原pending对象，不能终结新经济操作。

root共享gate不得反调storage_idle；所有存取/开通与其他资产操作互斥，真实writeguard再核身份/范围/前像/接收屏障。F8先归约独立库，再经济hook；85先归约背包，再存取observer；BE先更新GP，再购买observer；每包末检查相关连续性，新68不倒填旧收据。根基类顺序StoragePurchaseSession→StorageItemSession→StorageSession。同角色prior_session只读历史，不跨角色继承，不自动重发。

T472已闭合原加载/保存身份：u_store及u_store_item.id_idx为账号，仓库在同gamedata库内由同账号角色共享，无hero_order；区别于receipt的当前角色隔离。旧“不明是否共享”由原代码证据更新，尚无本轮实服跨角色证明；后续存档查询不得按角色serial或额外hero_order筛仓库。证据T472及evidence/t472-storage-ownership-source.json。

<a id="contract-148"></a>
## T473 页面硬刷新恢复

正常启动只在同标签sessionStorage布尔键lrmm.resume.1707.v1为1时调用LiveConnection.resumeIfRequested，走attach GET config/SSE/state；不自动login或重发游戏操作。标记不含凭据/角色/资产，connect在明确standalone且将发送登录前建立；显式attach可建立；当前成功logout/cancel或有效offline快照清除。旧generation/stream/epoch不得清新标记。无标记或存储拒绝零启动API，保持静态浏览器能力；手动同步可用。resolve true仅表示接回流，ready及资产仍以服务器快照为准。


<a id="contract-149"></a>
## T483/T489 当前仓库运行契约补充

上述T459–470实施前措辞保留为设计历史；当前读取/报价/购买/普通5904存取已接生产与正常网页，有限真实验收见FEATURES与CURRENT，不意味着其他物品/堆叠/库宠/库金已开放。实际移动确认区分玩家75与宠物76；只有slot0当前motion带position_valid/position_requires_resync证明，宠物实际回包不含这两字段。按各槽target/generation/新received_ms及相应opcode增量和pending清空核验，不把seed字段当回包必有字段。

仓库购买的异常收据与物品存取不同：StoragePurchaseSession._finish_storage_purchase(abnormal=True)在已有reply_observed或gold_observed任一证据时保持`conflict`，零证据才`unconfirmed`。本处conflict包含未完整核对的部分结果，不能由状态名断言资产已丢失。T489应保存实际单证cut后conflict/prior_session，不为迎合最初任务措辞改成unconfirmed；新完整66/68及明确08/余额只是当前资产核对，不补旧ACK、不回填另一单证、不重发。下一档新2500000GP购买与已confirmed的T483500000请求完全独立。

正常UI刷新可恢复当前完整目录绑定的管理员选择，不发新请求；只有当前epoch/NPC明确新目录容量大于购买前像时，收据补“当前容量已同步”。尚未读新目录或prior_session不得假称新容量已观察；服务器容量仍来自显式08。

<a id="contract-150"></a>
## T494–496 普通堆叠接线约定（未启用）

仍沿原storage item请求字段，quantity为选择的整数数量。后端内部`_storage_stack_limit(item_id)`默认None；仅可信已核profile正整数启用T490普通堆叠确认，实际写锁重验类型和值，不能来自HTTP。capabilities保留item_ids，可选stack_limits映射如{"8115":999}供正常数量UI选择；无声明时旧单件行为不变。资格须实际配置与已知原type/限制/无时效/无特殊合并机制核对，不凭maxCnt或名字开放。root在T494实际只读核验后统一启用；当前无8115实服存取支持声明。

T496实际接入：Standalone普通8115仅可信server-side999上限，cap item_ids含5904/8115及stack_limits={8115:999}；字段仍不接受客户端stack_limit。T494当前配置证据通过，实际F8/85仍双域权威，不由UI模拟。完整数量实服尚待。


<a id="contract-151"></a>
## T511 仓库金币存取实施接口（待实现/实服）

依据T509原1707 Store_Gold，下一完整入口沿现有NPC仓库。`POST /api/storage/gold`恰含epoch、request_id、session_id、generation、revision、direction(deposit/withdraw)、amount、expected_gold、expected_stored_gold。数额严格int1..4200000000，两余额严格int0..4200000000；原确认只挡非正数，MAX填源余额，故不以源不足或目的超限替代服务器拒绝。网页初值空、MAX/编辑/取消零请求，不复制原低32位截断。开始前要求当前已购完整08目录、完整角色/资产快照及现有NPC门禁；一次冻结并发送锁内重验，两余额及全部非目标资产连续性仍校验。

请求F7 npc 0A action amount:u32LE(action1存/2取)。成功BE携带绝对新值+F8 0B 01库金绝对新值，两个真实观察均归属当前唯一意图才confirmed；不可行意图若收到成功包则冲突恢复。F8 05的2/3/4/9为金币拒绝共用子号，按唯一经济锁及发送后RX屏障归属，不能投给物品请求；保留raw_result及原文本。目的超限优先于源不足；金币上限4.2b，P+S可8.4b，不做32位位运算。仅支持有原服务器证据的0B/01，其它0B mode不猜测。

纯模型暂定`StorageGoldTransfer(request_id,direction,amount,gold,stored_gold,barrier)`，`observe_gold(value,sequence)`、`observe_reply(event,sequence)`、`finish(status)`、`public()`；公共kind=storage_gold，字段direction/amount/gold_before/stored_gold_before/expected_gold_after/expected_stored_gold_after/transfer_possible、gold_observed/stored_gold_observed/raw_result/status。不可行意图的两个expected_after为null；模型保留拒绝路径。序列单调，终态不能被重复/迟到结果覆盖。只有意图创建时校验，绝不直接写world。

会话`StorageGoldSession`协作mixin在StoragePurchaseSession前，由root接线；快照storage_gold_operation/storage_gold_operations，SSE storage_gold_operation。使用现有request_lock/全局asset gate，不与物品、扩容、商店、宠物或移动/战斗并发；结果不明只重入，绝不重发。旧receipt保留unconfirmed/prior_session，新68+08只能证明当前两余额，不补旧ACK；网页状态和业务入口须使用相同会话隔离。新增codec/state/model由独立任务，root负责公共路由和会话集成，UI仅在冻结接口后独立实施。

<a id="contract-152"></a>
## T519/T522 仓库宠物纯模型边界（root冻结首实现接口）

依据T519原字节窗口，首实现可信duration_type0/无装备普通宠物；不据variant1/等级附加存活门禁。原record保持120B原文，不放宽entry.pet_entry的storage0/1。普通核心物品、口袋宠物和仓库宠物不混为同域。

T522只负责storage.py新增`storage_pet_request(npc, action, slot)`，严格F7/npc/06/action/slot五字节，action1口袋0..19，2/3物理仓库0..59；及新storage_pet.py纯模型。已有F8 parser保持opaque `record_hex`。

`decode_storage_pet(record_hex, *, expected_storage=None, expected_slot=None)`：严格240小写hex与120B；仅原地址storage1/slot<20或storage2/slot<60，显式expected约束；返回独立原记录字段（storage/slot/resource/name/name_hex/name_text_valid/level/sex/variant/record91/stats/budget/synergy/equipment_slots/equipment_items/equipment_durations/record_hex/raw_hash），无owner generation/provenance，绝不改原bytes。名字原bytes必须保留，非法编码可nameNone/text_validfalse；不得把record92当目录raw54或给raw53填0。`matches_summary(record, summary)`只核slot、resource、NUL前name_hex、level、sex、variant和record91==raw52；raw53/raw54保留目录但不声称得到完整记录验证。存F80701外库槽与内源槽分别处理，不能调用此函数把内源槽冒充库槽。

`StoragePetTransfer(request_id, direction, source_slot, source_record_hex, pocket_records, stored_slots, capacity, barrier)`：pocket_records是str(slot)->原storage1 record_hex；stored_slots是唯一0..59整数列表；capacity1..60；deposit源原文必须等于口袋源，库存数量<capacity且服务器目标为60物理槽首空；withdraw源storage2/源槽在stored_slots，目标为20口袋槽首空。普通无装备前置检查可在模型拒绝未经支持装备字段，可信duration_type/profile由会话内部提供，不相信HTTP。无目标槽/数量参数，不伪造目标记录。

`observe_storage(event, sequence)`接已解析实际F8 pet_update/remove/refusal，`observe_owner(kind, slot, record_hex, sequence)`中kind仅entry/remove：entry为真实生产67归约后完整record原文，remove为真实91归约后且record_hex=None。两者单调接收序号>写屏障、每包一次；重复/旧序号忽略，终态不再变化。deposit目的必须F80701外槽等于首空且内原文完整等于源；源为91精确源槽。withdraw目的67地址1/目标槽、118非地址bytes严格等于仓库源；源为F80700精确库槽。不靠列表、详情、完整重入快照填ACK。未知/矛盾证据封为unconfirmed/conflict；已知2..6拒绝只能无部分证据时rejected，保留raw_result，不窄化06为死亡。两真实域都匹配才confirmed。`finish(status)`限unconfirmed/conflict；`public()`深复制kind=storage_pet/request_id/direction/source_slot/target_slot/expected_source_record_hex/source_observed/destination_observed/raw_result/status/reason。方法返回None或终态status，与既有纯模型风格一致。

全资产前像、归约后实际owner比对、NPC/epoch/角色/写锁/读互斥/旧请求和恢复由未来会话承担；纯模型不写world/state、不开网络。F80701不能构造完整目录，保留state既有pet_update invalidation，经济hook必须容许已归属的预期失效；confirmed后显式新08和目标03才开放下一经济操作。详情缓存与API/会话/UI由root在纯模型交付后一次冻结，未授权各子任务自行改共享接口。当前严格原文差异若实服出现必须记录和核实，禁止泛化忽略92..99或盲重发。

<a id="contract-153"></a>
## T523/T524 宠物仓库会话、详情与正常界面接口

root已接`StorageState.pet_details`（str仓库槽->独立decode_storage_pet结果），public同步此字段；任何新完整目录/关闭/断线/宠物变更清详情。`POST /api/storage/pet_detail`字段为epoch/request_id/session_id/generation/revision/slot/expected，expected是当前F809完整宠物摘要原对象（逐字段及类型一致，不重新拼造）。只读F70603；返回必须F80708外/内storage2同槽、已证摘要字段一致。共享唯一读锁、旧revision隔离和正常取消沿既有StorageSession。新详情不是经济ACK。root专项test_storage_pet_detail覆盖。

经济`POST /api/storage/pet`严格字段epoch/request_id/session_id/generation/revision/direction/source_slot/expected_source；direction deposit/withdraw。deposit expected_source严格{record_hex,generation,projection_revision}对应当次完整world.pets['1:'+slot]且仍有同地址原文；withdraw严格{record_hex,raw_hash}对应当前pet_details[slot]。没有数量/目标/serial/客户端profile。rootcap在完整接线后为已有NPC配置增加pet_transfer:true/pet_ids:[208,278,327,341]；详情可读其它库宠，未支持转移资格必须明确保留，不冒充全宠物实现。内部`_storage_pet_policy(resource)`对严格int且resource∈(208,278,327,341)返回新dict(duration_type=0,duration=0,restrict_type=2)，其余None；严格三键/类型和值，调用者冻结并在写锁重验。deposit核restrict bit8，withdraw不能新增存入restrict门禁；仅由root提供可信T228四resource配置；无装备仅equipment_slots/items/durations全0，不因variant1拒绝。

T523新无父类协作mixin `StoragePetSession`排在Gold/Purchase/Item/Storage之前。入口`transfer_storage_pet(obj)`；view`storage_pet_operation_view()/storage_pet_operations_view()`；SSE`storage_pet_operation`含operation。model public字段外加epoch/session_id/generation/revision/npc_key/npc_resource；旧同角色最后收据prior_session保留、当前数组仅本entry（重入空），不同角色不继承。正常logout清空。唯一pending、请求ID缓存最多256、不重复发送；数据异常/部分证据/发送超时只恢复不补偿。

root原owner派发在实际生命周期变更且当前owner/last_sequence一致后调用`observe_storage_pet_owner(body,before,after)`，before/after为不可变PetLifecycle；仅真实67/91供模型。root每currentpacket末尾调用`check_storage_pet_continuity()`；完整68遇pending先封未决并恢复，不作为ACK。F8经既有StorageSession归约后调用`observe_storage_operation`，pet_update/remove是预期目录失效（completefalse/原因对应kind/revision+1，详情清空、旧catalog保留），不能因该预期失效误终止唯一宠物意图；反之无归属目录变化或错误revision须恢复。

会话冻结完整非目标资产（背包/装备/金币/技能/SP/任务、所有非目标口袋宠原文和版本、出战宠稳定归属），只容许目标pet的实际owner新增/移除；天然出战HPMP沿既有稳定投影，不制造错误冲突。初始要求完整66/宠物快照/68/技能、当前NPC/位置、空闲健康玩家；源宠物不套召唤健康门禁。写锁内再次核全前像，观察后核实际owner归约。仓库整个catalog、物品详情和宠物详情冻结，仅目标F8导致的预期失效允许；存取成功后必须显式新08/必要03核真实新目录，禁止用F80701源record捏造完整目录。共享锁包括原物品/金币/扩容、移动战斗等；旧read timeout/旧其他操作token不能终止新pet或原gold/purchase意图。未决关闭不释放保护，允许保守恢复，不能自动重发。

T524只改web/storage-ui.js及新pet UI专项/task：现有正常管理员窗口内物品/宠物tab、20口袋来源/真实仓库摘要、独立详情、单只存取预览/确认/取消；没有数量。沿上述API，字段从真实snapshot/SSE取值，不在UI改world或伪造记录。确认前冻结完整上下文；新收到pet/source/catalog/版本变化撤销尚未发送预览。拒绝2/3/4/5/6分别显示原码原因范围，06不叫死亡。confirmed提示“宠物存取已确认，请重新打开仓库读取当前状态”，按钮仅用户点击新08/详情恢复。current pending优先于任一旧终态历史（包括本标签终态A与另一标签pendingB同快照），所有storage经济类型共享busy；旧epoch/session/generation/迟HTTP隔离，无隐式经济重试。

root保留standalone/live-connection/shared-gate接线、生产全链路测试/默认回归/Chrome与唯一实服权；T523仅新module/unit/task，T524仅storage-ui/newJS-test/task。正常原版宠物tab完整视觉、全部类型/真实拒绝/单证恢复/保存仍待本功能接通后真实验收，不把纯模型或详情接口标成功能完成。

<a id="contract-154"></a>
### T530 普通仓库宠物封包时间差异的有限裁决

T527实际135：存入双证与真实storage2详情成功，取回67与详情除地址外只有record96字节0→40；没有收到源F80700前即因严格模型conflict触发恢复。136完整重入该字节回0，六原record与135初入完全一致；明确08空库，close136/offline137。旧withdraw收据保持conflict/prior_session，不补ACK，原报告failed不可改判。

复用T373同SHA原MakeHenchPacketData完整函数及原客户端41d360..41d67d：record96..99为未确定来源局部时间，不是实际H.last_check_time，原客户端不读取其功能值；record92..95由客户端消费，仍逐字节严格。此证据加T527实际差异，允许当前受可信profile门禁的普通无装备仓库存取，在新目的packet证据匹配时只排除96..99四字节。不是忽略92..99，不改源raw/观测raw/hash，不扩大时效宠物范围，不推断数据库时间。

准备实现：纯模型提供明确comparison helper，仅针对已严格decode的record120：deposit地址仍完全等于原pocket地址，withdraw地址仍严格storage1/服务器首空slot；其它字段（包括92..95、所有装备及未知字段）全部相等。API expected_source、详情缓存版本/原文、同ID复用与owner当前源一致性仍全raw exact，不能用比较helper替代这些身份门禁。成功观察保存完整destination_record_hex到receipt，便于诊断差异；在确认源端之前仍pending。任何非96..99差异维持conflict、不重发；独立root原失败raw回放应只证明修复后的新目的证据可被识别，不能凭离线重算把旧运行变confirmed。

<a id="contract-155"></a>
## T543/T544 普通购买接线（实施中）

依据 research/ordinary-purchase-contract.md。trusted ordinary_purchase_profile(item) 返回隔离副本或None；806 profile_id ordinary-806-v1/max_count1。OrdinaryPurchase(request_id,pocket,gold,rx_seq,*,profile,quantity,unit_price)，public kind shop_purchase及 item/quantity/unit_price/total_price/profile_id/slot/proof/status。buy_request(npc,tax_ratio,catalog_slot,quantity) 编码单行9D；旧codec/模型兼容仅供历史调用。

shop_capabilities[resource].purchase_profiles 为按item字符串索引的轻量可信profile：profile_id/item/max_count/generation。当前服务身份仍POLICY；任何实际目录kind2且可信profile、tax100/正baseprice均可选，不据caps虚构目录。/api/shop/buy 顶层保持epoch/request_id/npc_key/expected_resource/revision/slot/expected；expected增加profile_id，并有kind/resource/base_price/tax_ratio/quantity/total。旧/api/shop/buy-one仅接受原固定六项806预期结构，最终也走新严格模型。HTTP意图不是报价或确认；会话重新查profile/目录/完整资产，真实85+BE后像双证。旧shop_buy_one仅历史receipt兼容显示。新的模型严格首可容同ID堆/首空；旧允许任意空槽的合成测试需改成原规则正确槽并增加错误槽拒绝，不能仅改结果来掩盖失败。

T551补充原版客户端前置条件：T075 mode0跳表→48d2b2、48d2f0空槽数≥购物车行数；单行必须至少1空槽，合堆不豁免。UI和公共HTTP锁内都拒绝满80槽，零9D；纯模型保留服务端可合堆结果验证。T542关于满袋可合堆只描述后端能力，不能作为玩家入口权限。

<a id="contract-156"></a>
## 任务1的有限写操作契约（T558/T562，尚未实服）

下一目标为057 NPC210的任务1，公开任务日志与隐藏switch分开。普通菜单1–5可沿现有NPC通道；6领取/12提交必须独立写意图、同一NPC菜单revision及角色/连接/世界/zone/entry五坐标、完整43、独占请求锁、接收序号屏障与去重。当前原脚本不消耗三珠/不发3000GP；保持原A7文字，以服务器状态为准。不能因UI文案补金币，也不把日志42等同隐藏switch原子提交。具体HTTP接线由root在纯模型交付后统一确定，当前不开放任意choice。

T562仅准备gateway/quest_action.py纯模型及tests/unit/test_quest_action.py与本任务单：QuestActionIntent(request_id, action, expected, *, npc, sequence)，action固定accept/submit、quest固定1；expected包含完整quests字典与gold/inventory前态，不接受任意目标/奖励。accept要求原表无1，submit要求原表1=1；提交可缺珠以观察原服拒绝，不能本地假定成功。public/observe(body,sequence=...)/finish接口沿SkillLearningIntent的纯函数风格，无网络/时钟/全局状态副作用。只有写屏障后的当前42目标变化与对应NPC的精确原A7成功分支都到达才confirmed，任意43全量不能补旧ACK；另一任务42也不能确认当前任务。独立保留已观察日志与对话，不将两个消息说成隐藏switch事务凭证。原脚本确证的缺物品分支可在未发生目标变化且前态一致时拒绝；未知文字、相反日志或资产偏移不得误报成功。终态稳定、序号单调、畸形无部分修改、断线finish保留unconfirmed/conflict且不重发。适配器负责唯一归属、全部非目标资产和菜单关联、失败重同步、新43恢复与不回填旧收据，模型不能单独提供实服归因。

来源只复用T558固定Lua/样本及既有42/43/A7解析；精确原文字应进入有限profile常量并保留来源hash，不能把全部历史研究JSON当运行依赖。新任务面板和收集进度后续接当前权威背包354/355/356；本地准备齐全仅提示，服务器choice12裁决。缺人工/材料不移除完整目标，但普通测试服虚拟资产已获长期授权。

T567已接运行接口：POST /api/quests/action exact epoch/request_id/npc_key/expected_resource/revision/action/expected；state与SSE quest_action={candidate,operation}，operation在纯模型字段上加epoch/npc_key/revision/write_started，跨entry的旧收据加prior_session。NPC210普通select仅2..5，6/12只走单次写意图。生产web先投影world再处理quest_action，全部动作共锁纳入任务pending/unknown/preview；任务自身gate不读自身busy。当前实现已离线集成，真实任务验证待。

<a id="contract-157"></a>
## T573/T574普通拾取接线约定（实施中，尚非已实现）

正常/api/pickup升级exact {epoch,request_id,expected:{id,kind:0,item,count,cell,generation}}；旧仅drop_id请求不能绕过当前代次绑定。保持原裸81消息、当前inventory_intent/requests/request_lock，不另设资产锁。公开inventory_operation.kind=pickup_item，request_id/drop/status/observed；UI不得把87地面广播或HTTP200当个人取得确认。实际85完整背包唯一槽增量及本人87双证，两个顺序都支持；70无附加字段，不猜新增属性为零。T573有限核对原AddMyPocketItem单槽机制；按结果机制支持全部可表示普通item/count，不将生产限为三珠白名单。非堆叠count归一、type60溢出/无85等不满足双证时保守不明恢复，不能宣称取得；不根据当前证据猜测最大堆或目标槽。

预选/接近/发送前绑定drop代次，停止战斗、存活、reported_near位置证明、共锁、完整前像及当前五坐标；发送guard内复核并建立RX屏障。未知结果不得重发，恢复新68不补旧ACK。86/其它玩家87/目标复用/迟到矛盾保留权威状态并明确拒绝或不明结果。root统一standalone包尾/finish/history/生命周期接线，T573只新增模型/mixin，T574只改正常UI。此段不宣称实现或实服通过。

<a id="contract-158"></a>
### T578 有限采集的公开实体入场代次
Standalone每个新world内6A/6B/6C递增entity_generation，entity.entry_generation随完整实体同步；78/6E只更新状态，不增加代次。移除后重入一定新代次。绑定epoch/key/entry_generation/resource，不能把received_ms当身份。此为观察到的entry代次，非服务端永久serial。

<a id="contract-159"></a>
## T599/T600 · 任务2繁殖之树第一批接口
交付单位是任务2完整玩家闭环；本批先接017实际地图/NPC251与纯物品消耗证据，子任务只待验收。root统一后续session/UI公共接线与实服，当前offline195，无子任务真实操作权。T598为原Lua/配置依据。

T599新增017到现有按需地图注册/构建及NPC251原np030资源。原碰撞、区域、对象保留，离线preview不当服务器spawn；不改move协议或用静态目标当真实位置。只扩原build/manifest/必要测试，不开放未验NPC业务入口，所有新生成物写子树自己的var，root独占主web缓存。

T600新增独立gateway/quest_consumption.py纯模型，不直接改任务1公共类。建议ConsumptionQuestIntent(request_id,action,expected,*,npc,sequence)，quest固定2；expected沿用完整quests/gold/inventory。接受实际42/A7/85以及调用者已经投影的完整inventory，先由模型重放/核对原85前后像，再累计精确消耗；领取需要三珠各1减少、42/2/1与原A7，提交需要357×1减少、42/2/2与原A7。原Lua文本/扣物查找与重复堆/附加字段语义需小范围静态确认，不以加总猜槽，不能把68快照当旧ACK；未知/超量/无关改动冲突与恢复不重发，不能假造奖励。原task1所有行为不变，公共adapter由root在纯模型交付后集成。接口最终签名及支持范围先短消息确认，有证据不足点明确收窄可操作条件但保留范围。

NPC251完成后choice1写隐藏switch10；不作为只读自动open，普通刷新只GET/SSE；领取前choice1/2必须是当前menu/原visible实体/同epoch绑定。choice101和32作为显式经济意图，只发一次；实际菜单没有33不得臆造。后续状态恢复只能重建当前状态，不补旧操作ACK。059/023 secondary视觉由有限原版研究确认，不能仅注册地图就称视觉一致。

T600交付接口已接：inventory()为最后由实际85验证的全库存深拷贝，observe(body,sequence,inventory=已投影像)核完整重放；observed={quest,dialog,consumed:[{item,quantity:1,slot,before,after}]}，consumed按实际到达顺序为唯一资源子集，不要求固定三珠前缀。root先核其它资产再调用模型，连续性使用模型已证库存。任务2预览按原扣物路径统计所有匹配珠（含附加字段），任务1仍显示普通珠。NPC251完成后隐藏switch10普通open目前显式未开放，保留后续范围；不标整个任务链完成。

<a id="contract-160"></a>
## T619 宠物成长公共投影
完整67的PetView新增experience/base_experience/next_experience十进制u64字符串（record37/45/53），沿owner_pets同步。B6/B8宠物槽0..2由PetLifecycle.apply处理，分别provenance experience/level，保留generation与origin，只增projection revision；B8不含currentXP/速度/协同，保留原值。B8保留头2B不是自由点。owner_pets追加opcode/sequence/received_ms元数据，仍只有当前owner上下文可投影。成长后召回按当前已证level/三经验字段核新67，不再把旧origin成长区当当前值；其它稳定bytes和真实53/8E/67证据不放宽。见tasks/T619-pet-growth.md，真实升级样本与保存尚待。

<a id="contract-161"></a>
## T616/T618 实际宠物入图与击杀结算边界
- pocket基础record61与active67当前record61不能跨转换无条件作持久资产等值；原T270/T129分别证H+4c与B+4c1。T616真实223召唤投影budget3、恢复224原67 budget0；新67原文/哈希与0值保留，不填旧3。运动预算单独由首真实76覆盖，T618 epoch226实为4；PetView原67 budget仍0。静止初始0只允许不推演速度的几何规划，未知或在动0不能猜速度。
- 不保证伤害包先于死亡、成长、金币或掉落。T618 actual01真实原包依次6E死亡→普通70(含357)→主人B8/B6与宠B6→BE→核心70→7B，末伤害比死亡晚32.309ms。生产状态按实际消息到达顺序应用，不能为了验证重排、改事件id或生成包。验证可将唯一当前自有actor/目标代次的正伤害、死亡与奖励作有界完整批关联；半批只读等待，超时不补结果。该关联不是70的协议归属标签，也不代表所有战斗模式都同序。
- 完整结算已证后，目标正常离开视野不撤销已有资产结果；批内换代/移除/竞争仍不能混用。旧目标绑定不得用于新攻击，新drop/generation仍须重新核验。T618 actual01只有自然357出现，未拾取；入背包仍须本人87+85及当前确认收据，不能由70或新68倒填成功。
- 来源：`evidence/t616-root-verification-01.json`、`evidence/t618-root-verification-01.json`、独立T622/T623。原两份failed报告保持原标志，限定root证明不伪造原driver整体通过。

<a id="contract-162"></a>
## T633 背包占槽交换（实施中）
在现有InventoryTransfer及/api/inventory/transfer七字段内增加mode=swap，kind仍transfer。仅两个不同item、count各1、无option/option_level/duration/synergy/synergy_level的普通记录；count必须1。不同item原83整记录互换；同item会走合堆/满堆条件，暂不扩展同item交换。完整source/target前像、当前epoch与两槽身份重验、同ID不重发、其他资产守卫沿现有机制。仅两个实际85齐全确认；full68不能补ACK，未明只重取权威状态，历史不倒填。原3704拆分合并和旧InventoryMove接口不变。当前实测候选5904槽3/5905槽4，各1，沿T378 type1/maxCnt0普通永久配置，不重查。root负责session/API/网页与集成；T633仅纯模型/tests/task文件。

T633 root接线追加：submit_economic对InventoryTransfer在真实send_guarded写入条件中复核完整pocket前像；等待发送锁期间任意背包变化拒绝继续写，按既有未知结果恢复不重发。网页沿现有整理面板，swap自动数量1、数量不可编辑、显示双向交换并单独确认，发送前取消零请求，旧history仍仅只读。

T635修复：InventoryTransfer在socket写锁内guard通过前，85/68只投影权威背包，不进入本次纯模型observe。私有_gateway_write_gate_passed不进入公开receipt；写前外来两槽后像不得制造零83成功。通过guard至writer.write无await，write后drain内正常双85仍有效。

<a id="contract-163"></a>
## T636 背包交换单证恢复（准备，未实测）
仅专用slot2普通5904槽3/5905槽4，一次同API count1 swap，复用T118/T128受控source85后中断：生产原包完整应用、纯模型仅source3证据且receipt pending之后，保存真实cut证据，abort仅当前zone并抛ConnectionResetError阻止缓冲target85继续派发。不构造包、不改状态/概率、不改生产网关或增加公共故障接口。下一完整66/67/68确认交换后全背包，原unconfirmed/conflict只读history不改confirmed，不再83、不自动换回；正常关闭。fresh249须独立attest，首次新66先核T634末次换回已保存。所有实服/进程/浏览器由root独占；agent仅离线实现测试适配器。

<a id="contract-164"></a>
## T647/T648 宠物合成查询契约（T649只读子范围已实服验证）
T646原版证据确认type4 mode1：9B npc01→9C npc01 tax；C1 npc main sub 50 50→C2 effective skill base minLoss span。首范围只读，不发A0、无物品材料；0不可合、255配方门槛特殊，保留五u8字段，不将显示百分比当精确随机率。C2不返回金币，当前界面不标服务器金币报价。
- `/api/pets/synthesis/open`精确epoch/request_id/npc_key/expected_resource；`query`精确epoch/request_id/expected_service/main_slot/sub_slot/expected_main/expected_sub；`close`精确epoch/request_id（匹配当前pending或service）。两完整源必须不同口袋槽0..19、variant0且stats_current、原记录可核；同性允许查询以获得真实0，不虚构成功。
- snapshot `pet_synthesis_service`含service/pending/result/uncertain/revision；SSE同名事件用state=完整view。service为service:'pet_synthesis'/npc/resource/mode1/tax_ratio_raw/request_id/revision；pending含kind(open/query)/status:'pending'/request_id/closed/npc/resource/mode1，query期间service可保留。result含request_id/main_slot/sub_slot/main_generation/sub_generation/service_revision/effective_rate/skill_level/base_rate/min_loss/loss_span；最后五个是C2原u8。关闭/源变化/新query清除result。flow.revision非负整数，expected_service绑定服务自身revision。
- `pet_synthesis_capabilities`按16/17/28含map057/open/query/read_only/name。当前只读，无A0按钮或发送路径；功能矩阵保持部分实施，不称合成完成。
- 共享请求锁及双向互斥；9C按唯一pending路由且核mode，C2必须当前已写guard/RXfloor、唯一pending及完整双源/entry/client/world/zone/NPC。关窗pending仍持锁，迟包不重开，超时/身份失效只恢复自有连接不重查。HTTP/SSE/源异步结果不得跨代回填。界面选宠/取消/失效按当前完整state，不更改真实资产。

<a id="contract-165"></a>
## T650/T651 · 合成执行准备（尚未发送A0）
基线55c0646，root独占真实执行。T650仅生成有界只读配置查询，information_schema列顺序确定后只取候选208/278/327/341及已可接近197/247/256的race/baselevel/forbid与定向type2/1/0配方数字字段；最多1001哨兵检测1000上限，不取全账户/秘密/全行，不改库。选定配方不等于获得异性核心。
T651新增独立纯执行模型/codec，不修改现有只读service或启用API。无材料固定80/80，A0七字节；完整A3七字节与税拒绝三字节严格区分。当前C2=0不允许执行。真实成功必须双源移除、新67、BE与完整A3共同吻合；失败需真实降级/死亡或删除及BE和完整A3/result0，不猜结果或补偿。profile冻结允许资源/基础等级/费用，明确缺失证据时保守未决；所有非目标资产、写屏障、唯一请求/关闭恢复由root适配层负责。新入图不得回填旧收据，无自动A0重发。最终签名在交付前由root协调记录。

<a id="contract-166"></a>
### T652/T653 执行会话与界面接口（准备，尚未开放）
root新增执行适配层；T653仅正常合成UI/index与专项。现有service/result保留不变，pet_synthesis_service新增可空candidate；有效候选包含query_request_id/main_slot/sub_slot/main_generation/sub_generation/fee/price_profile/profile_id/gold/affordable。候选仅由当前真实查询、完整双源及可信静态profile生成；无候选禁止执行，不能从客户端字段造候选。capabilities增加execute:true表示实现支持，read_only:false；原query-only兼容。
POST /api/pets/synthesis/execute 精确字段epoch/request_id/expected_service/expected_query/main_slot/sub_slot/expected_main/expected_sub/expected_fee/expected_gold/expected_profile（profile_id字符串）。均绑定当前查询/双源/金币，root复核并只发一次A0。snapshot字段pet_synthesis_operation及pet_synthesis_operations与复活一致；SSE pet_synthesis_operation含operation。operation含kind=pet_synthesis/request_id/status/epoch/main_slot/sub_slot/fee/gold_before及原模型证据；status=pending/confirmed/rejected/conflict/unconfirmed，confirmed额外outcome=success/failure，后者指服务器实际随机失败，非请求拒绝。prior_session仅旧只读，不能补ACK或重发。
UI先预览并明确金币、成功两宠被替换、失败可能降级死亡或消失，再独立确认；发送前取消零请求。发送后无撤销，不自动重查/重发；当前pending优先旧历史，源/查询/服务/epoch变化撤销未发确认，旧HTTP不污染新连接。root负责shared gate、world同步和API；T653不自行修改web/world-player.js或live-connection.js。首收费仅支持已证tax100，100*(主级+副级)，不复研通用浮点税。

<a id="contract-167"></a>
### T655/T656 追加边界
T655源基线6d5fad5，扩有界伙伴查询以当前208/278/327/341及race1/5/7/6为至少一侧锚点，保留type2/1/0方向；已验metadata02可按SHA/原Git来源及原数字行复用，实际console开头重验指定metadata，无须因工具新HEAD单独重复整个schema发现流程。只查询必要伙伴/结果numeric配置与有界模式计数，仍无经济操作。
T656仅证实原合成技巧数组入图字段/索引和真实A3更新关系后交纯codec/state；root负责entry/session/world统一投影。C2技巧字段当前作为A3同索引守卫，经验只保存实际A3，尚未验证完整前后技巧增长；不可从C2或假定record空白补经验。所有实际材料取得、移动、查询、A0及恢复由root独占。

<a id="contract-168"></a>
### T656 root接线 · 44与A3技巧权威状态
44 exact22B/count10为独立技巧前像，world.synthesis_techniques为按skill1..10的十u16列表，synthesis_techniques_complete表示当前entry完整取得；没有44时None/false，不从66填零。44先严格解析/核当前entry再计入原REQUIRED屏障，非认证捕获加入44。新44若执行pending则保留未决并恢复；若已有查询结果则失效旧候选，不能据新快照回填A3。phase切换标不完整，新66重置数组。
执行候选必须当前完整44及C2 skill1..10、目标经验<=9999；全十槽与其他资产共同冻结，写guard重验。完整A3仅在宠物/金币/原顺序证据齐全且经验等min(old+成功2/失败1,9999)后确认。receipt增加synthesis_techniques_before、technique_growth_verified；只有验证过实际A3才增加synthesis_techniques_after。短税拒绝不改技巧；跨代或冲突恢复不补确认。原u16保留，不将异常值夹紧成9999或0。
当前有效A3可独立投影对应skill的实际绝对经验，不能当任何旧请求ACK；陌生/非法index不造第0槽，技巧标不完整。公开SSE synthesis_techniques={values,complete}严格epoch过滤，网页正常查询结果显示当前该阶经验。此接线仍属离线验证，新的真实44/成功失败/恢复保存待实际登录与合成。

<a id="contract-169"></a>
### T655 root实际配置与执行开放
冻结42eb3fa实际六SELECT，只有type2/720条；四现宠关联九条唯一方向配方，main/sub mixnum门槛均0、18相关物种forbid均0。实际根审报告evidence/t655-root-verification-01.json，配置原报告SHA02d6329768adf573803f15553d9d8c076fd5e6d1943e225bb9e1d55424f2ca68。gateway/pet_synthesis_recipes.py只静态承载这九配方及原baselevel，未支持的组合返回None，不猜其他711条或运行时配置。
Standalone provider已启用该subset、capabilities execute=true/read_only=false；真实C2/完整新44/双源/级别/性别/装备/费用与全资产门禁仍必需，开放能力不等于已有有效材料或实服成功。级别收费仅tax100，查询零率仍可显示但不可执行。其他配方、材料和特殊时间类型保留完整范围，不能以subset冒充全覆盖。


<a id="contract-170"></a>
### T664 入图出战屏障修复
同连接地图交接时manager选角列表可能早于召回/召唤。69必需出战槽从当前owner lifecycle的新67快照得出，要求各motion generation与记录一致；owner context、entry generation、全量section和snapshot complete在socket写guard内再次检查。零出战合法，不等待历史槽。真实actual01七宠全口袋059暴露此问题；原失败与成功的复活/召回证据分别保留，不补写69或冒称返程完成。


<a id="contract-171"></a>
### T668 实际合成结果与开放装备容量
T273已确认record101是开放装备槽数0..3，非已穿戴件数。T668唯一真实A0成功的新269带容量1、三item/duration全0；旧==0门禁误报conflict并自动恢复。普通无装备合成来源和新结果必须容量合法0..3且所有item/duration为0，仍要求完整原packet/当前stats/派代、双源与非目标资产、BE及完整A3。实际308恢复六宠/金币2825212/技巧第2槽2已独立核验，307旧conflict历史不升级；修正后的回放不能冒称又执行一次合成。

<a id="contract-172"></a>
## T675 新合成宠物的普通状态与HP0

原MixCore主动生成state0且HP/MP0；原双击/拖放及服务端召唤均无宠物HP>0前置。当前三层source gate允许variant0、合法u16 HP含0、容量0..3；保留显式status1拒绝、主人HP>0与全部当前源/目标/锁/写guard。不得用HP0推死态、发复活或伪造HP。唯真实8F+完整BC确认；HP可仍0，后续只能消费真实BD。自动回复依原服务端，未观测不填值。原证及边界见T675任务和evidence/t675-new-pet-summon-source.json。

<a id="contract-173"></a>
## 推进与验收双队列（用户2026-12-08最新约定）

主线按新增玩家操作和首次系统流程推进；新宠有限可玩闭环收束后优先多人基础与技能/物品机制扩展，地图资源/出口和正式交互并行。FEATURES维护新增功能覆盖、验收欠项两队列，CURRENT维护活跃任务和当前事实。缺少拒绝/断线/随机/保存证据不得标完整验收，但不让少数可用功能的罕见边界反复阻塞整体覆盖。每批新增覆盖并关闭部分相关欠项；只有资产不明、数据损坏、基础流程不可用优先打断。

多人验证须两个独立自有账号/会话；同账号多登不替代。root调度具体账号/网关/角色，子agent仍无实服权限。聊天仅向明确自有测试会话定向发送，未授权对无关玩家广播。缺账号只阻塞实服多人项，其余继续。技能/物品/NPC按有证据的机制分类扩展，不按单一编号无限派任务，也不泛化不同规则。共享验证能力应收敛，脚本假设错误单独修正并保留原失败；不无限派生驱动。低风险显示/资源按其风险验收，不套全部经济验证。用户原服务器权威、资产/原规则和每里程碑安全清理要求保持。

<a id="contract-174"></a>
## T688 私聊与通用即时消耗
`/api/chat/whisper`严格epoch/request_id/recipient/text，ChatState只当前entry；无服务端送达ACK，7F独立目标通知。chat_state完整有界快照替换，旧HTTP不得覆盖新SSE；非online清草稿和旧消息，重连不重发。正文不进入永久event/raw日志。首批ASCII发送只是部分支持。
`/api/inventory/use-stat`严格epoch/request_id/source_slot/expected，固定数量1/角色3；world.consumable_capabilities.profiles最初定义十项zero-delay同族（T683当前整族配置已核）；T849已追加56项已核延时普通族，见顶部T854–T856及下方T847–T849。MP按权威stats11/13读取；UI只预览加值不改变资产。write guard重验完整源和相关当前属性，接收序号下限+源85/对应主人BD双证确认；68/BC不是ACK。与现有资产意图同锁/去重/恢复，旧use-hp兼容保留。新物品恢复history仅同角色同自动恢复链，不升级成功。实服新MP仍待验。

<a id="contract-175"></a>
## T694/T696 自用持续效果族接线（7034acb后的批次）

T692白名单1/2/3/7、对应原等级24组，root可信当前配置provider以(skill,level)返回精确七字段session_parameters；HTTP不得传profile/target/entity/identity。`self_effect_capabilities={profiles:[{skill,level,target,mp_cost,effect,cooldown_ms,duration_ms}]}`；POST `/api/skill/self-effect`接`{epoch,request_id,expected:{skill,level,mp}}`，新收据`kind=self_effect`沿现有`skill_operation`与history，并保留skill/level/expected三证。当前4A必须持有精确level，当前66/45完整且同effect槽为空，写锁再检查；相邻MP扣费+当前99+45三证，未决不重发/恢复不补ACK。旧self-evasion接口与原kind兼容，不额外改变已验占槽行为。新入口占槽保守关闭为支持边界，原版同槽刷新规则仍是欠项；不得用本地计时结束效果。UI只显示已提供能力、已学精确level，取消零POST，HTTP迟到不倒填旧会话。

文件归属：T694 self_evasion_session/intent、skill_cast/client和专项；T696 self-evasion-ui/index技能局部及专项；T695 NPC构建与资源专项；root standalone/state/API/公共beforePost锁、provider/配置观察和总记录。各自隔离树，集成后root复核再实测。

<a id="contract-176"></a>
## T708/T710 快捷栏有限接线

原两页20格/F1–F10/Tab/拖入覆盖/右键清除，技能激活只进目标选择，物品ID每次取当前第一同ID占用槽再核合法；不越过不支持首堆。网页当前没有原单一actor选择模型，首批鼠标/F键均只选择已有技能预览或背包源，再由原面板确认；这是明确有限适配，原F单一角色/宠物直用与宠技仍欠项。QuickbarUI只存{kind,id,caster:0}，version1/20格/按origin+name/type本机隔离，绝不保存请求/目标/前像/身份。每次getContext/getSources取当前ready/epoch/stream；拖载体token换代失效；偏好恢复不恢复操作。4A空完整列表只清角色技能格，非空仅显式level0清相同ID；缺失其它技能/物品耗尽保留禁用，补货可重新解析。

root QuickbarIntegration负责来源与公共选择接口，SelfEvasionUI.select/SkillPanel.selectSelf/GameplayUI.selectInventory保持旧意图归属，所有快捷选择零POST。目标确认/经济结果仍走已有权威操作锁/去重/恢复，不能用DOM事件序列或快捷键绕过守卫。Tab只在游戏画布/body/快捷格作用域翻页，输入/IME/修饰/repeat/已消费与Shift+Tab保留浏览器焦点。

<a id="contract-177"></a>
## T709–T716 指定自有出战宠治愈（已接线，局部实服）

固定角色6lv5→slot0..2存活自有出战宠；`/api/skill/heal-pet`仅{epoch,request_id,expected:{skill:6,level:5,mp,hp,max_hp},target:{slot,generation,resource}}。private98只在当前GameClient构造，协议targetID为主人entity、targetKind为出战槽，HTTP不给身份。当前T713已核70MP/8格/4000ms及关系2目标mask；可信pet_heal_capability为{skill:6,level:5,target:'own_active_pet',mp_cost:70,max_distance:8,cooldown_ms:4000}，不授予未知资源条件。

PetHeal三证分离：仅主人MP绝对值恰好前像−70、当前指定generation宠物HP BD/BC、匹配caster3/slot/owner/skill6的99(1)。共享RX水位及epoch/client/world/zone/owner_context/entry代际，目标移除/替换/死亡先失效，67/新快照不倒填ACK。与原技能共享一pending/ID/冷却/业务锁；unknown/部分结果只权威恢复不重发。UI不公开私有owner_context；绑定epoch/stream/world/map/player.entity_id和目标slot/generation/resource，不能用world.entity_generation代替入图token。原自疗仍独立受原既有规则保护。

T716实际固定6lv5→自有slot1/2035满HP样本，BD01HP、BD03MP−70、99(1)三证；正常界面与完成后恢复不重放已观察。该真实证据不开放其它等级/目标，也不替代未知拒绝、未决恢复或原目标特效。原脚本对九条计时时效严格相等导致failed保留，时效需按原不同type/时间基准解释；不在产品中预测删除或自行改余时。

<a id="contract-178"></a>
## T720 目标治愈表现接线契约

PetHealPresentation继承SelfHealPresentation共用已验RGB565/tick/audio，仅提取_startVisual，不放宽旧self_heal.observe。新observe(op,context,binding)只当前confirmed pet_heal6lv5/三证/raw1/非prior；binding为root从当前world.pets+唯一sim actor取得{slot,generation,resource,actor,ownerCell,targetCell,targetDirection,targetSteps}。actor有serverSlot/generation，无resource字段。首批仅2035=21步、2034=13步；其余不声称原目标动作已支持。

casterPose/cancelPose与targetPose(actor,generation,resource)/cancelTargetPose独立；drawTarget仅同对象代际脚点后绘制；retainTarget(binding/null)校验slot+1/代际/资源/对象引用，坐标变化不删除跟随效果。reset沿共享context；snapshot只reset，不播历史。角色750ms action3按原九格方向，宠物action2每步50ms、原方向，光效2050ms回首帧/2075ms删除及原声95均复用。根接线保证真实pet提前return前画后效，目标死亡不盖死亡动作；不伪造combat或网络事件。

<a id="contract-179"></a>
## T723–T725 固定火球8lv5接口（待实现/未实服）

仅角色→当前kind4怪物，POST /api/skill/fireball {epoch,request_id,expected:{skill:8,level:5,mp},target:{key,resource,entry_generation}}；key规范4:0..1023，resource1..65535，generation正安全整数。能力fireball_capability={skill:8,level:5,target:'monster',mp_cost:65,max_distance:8,cooldown_ms:3500}，无当前配置证据则禁用。前置需主人权威静止/无普通攻击未决，目标当前存活、静止/当前代际，距离Cheb≤8；射线/资源位服务端权威，不自动接近。

共享skill_intent/请求表/锁/冷却，禁止第二pending。收据kind='fireball', skill8/level5, target原三个字段, expected:{mp,cost:65}, status pending/confirmed/rejected/unconfirmed/conflict, mp_observed/success_observed/death_observed三个bool；成功才有damage u16，另可有raw_result/epoch/started_ms/prior_session。只确认本pending匹配99(1)+相邻主人权威MP扣65，不需要怪物BD；6E死亡先到保留本代操作，移除/重入换代不能扣新对象。伤害投影只在当前受控99一次应用，重复收据/HTTP不扣血，远端9A暂不接。0/14及未知先保守unconfirmed并恢复不重发，2..8且尚无MP/成功观察才rejected；已见扣费或成功后又拒绝则conflict；9需恢复技能。不得把失败尾公开。skill_capture只有显式受信任当前8lv5上下文的成功99可保留伤害尾，其余继续清零；98仍不记录。

T723拥有新fireball_intent.py、skill_cast.py的有限新codec、相应纯测试；T725拥有新fireball-ui.js/专项与自身任务。root独占client/standalone/skill_packet_capture/可信配置/world-player/gameplay-ui/index/公共UI锁与接线。T724后续拥有新fireball_session.py及独立测试。所有agent无联网/SQL/浏览器/共享cache权，仅独立工作树代码；集成后root独审真实正常操作及恢复。

T724原生产parser补充：怪物6A/6B静止entry仅cell，无target/deadline；仅两字段同时缺失时可视静止。含target则必须合法且等cell；无target却有deadline不接受。主人仍要求完整显式cell==target及motion证明，不套此例外。UI/会话一致；不改原parser数据或推测移动完成。

T728火球写屏障补充：目标received_ms为本地浮点接收时间，仅诊断，不参与严格JSON资产/目标前像比较。删除该单个元字段后仍比较所有权威目标字段、entry_generation、HP/status/cell/target/deadline及现有完整角色资产；禁止放宽全局strict_equal、把浮点位置/HP视为合法或用新entry补旧ACK。实服整数时间fixture不足，新增生产float回归。

T732整队移动：worldPreview.planMove(cell,options)为纯意图规划，普通command与有限travel共享每actor native可达核对；主人channel0/宠物channel1、真实稀疏槽/代、variant1省略保留。完整队形无可达候选时不发送；必要缩短仅当前单段并显示未到原点击目标，不隐式无限续走。moveProgress的reached只指本地参考在原计划终点且所需回复已清，不能当服务器精确坐标或切图凭据；新75/76原地停步偏离原计划标stalled，取消/换图/碰撞/队伍变代标invalidated，自动travel停止。原native规则及服务器权威不改。

<a id="contract-180"></a>
## T739/T740 昏迷术与怪物不完整状态

固定4lv6能力、90MP/距8/6500ms共享CD/5500ms配置已核；POST /api/skill/monster-stun沿T737精确body，收据kind monster_stun不含damage/value。MP+当前自有99双证；99成功独立启动entity.skill_observations，45 kind4/action1按skill4结束，不按effect猜技能，不由timer清除。新entry/新monster generation/移除失效；complete永false、空列表仅未知。远端9A只脱敏diagnostic，不宣称已支持远端状态。保持单pending/请求ID/业务锁，未决关闭自有zone恢复不重发。

entity事件带完整当前entity/原generation与epoch，web先投影再交UI。同代观察-only不重启运动；同代其它原更新保持真实渲染actor引用同时同步新模拟字段，新代必须替换。skill_observations与received_ms不进入火球/昏迷锁内目标资产前像，权威HP/status/cell/target/resource/generation等守卫保留。快捷激活只预览；每个target skill busy只豁免自身endpoint，不共享其它技能白名单。

<a id="contract-181"></a>
## T741 原火球有限表现

当前confirmed8lv5/MP+success/raw1/合法damage事件且非prior才启动；snapshot终态不重播。绑定epoch/stream/world/target key/resource/generation/实际remote actor引用，原WAV94默认关闭须玩家开启。ef020 pass4全场实体前，ef021 pass1目标body后，均原target脚点/方向0无旋转；双timer与隐藏flag/u16截断保留。root每render实际25ms观察阶段清completed，同tick幂等；页面跳帧不会虚构未执行的Windows阶段。仅type0施法动作与419已核13步目标动作，未核声音10/其它目标动作仍欠项。

<a id="contract-182"></a>
### T744背包拖放入口
正常bag-grid native拖放仅生成既有move/transfer预览，源/目标完整八字段、epoch/stream/world/代际及一次性本地token绑定；drop从不发包。Shift普通3704→空槽仅网页拆分入口，数量明确输入；兼容堆合并与普通不同单件交换沿原有限协议。共享锁/全快照/换代/关闭/pagehide作废未发送选择，守卫只撤自己未发送预览，不取消已发送经济receipt。shared paint按Quickbar后InventoryDrag顺序；支持药品保留两种MIME，不让快捷栏取消非绑定物品拖动。点击/下拉/键盘入口保留，触屏原生drag尚未声称支持。

<a id="contract-183"></a>
## T745–T747 自有出战宠即时药品

T743首批开放十个零延迟普通profile；T854–T856已按顶部契约追加固定56延时宠物profile（实服另验），共用主人间隔表。POST /api/inventory/use-pet-stat使用epoch、request_id、source_slot、expected完整八字段、target{slot,generation,resource}、expected_pet{status,hp,mp,max_hp,max_mp}。slot只能当前自有出战0..2；服务器原84只含源槽和目标槽，不把客户端代际塞进协议。共享submit_economic锁内复核并只写一次；实际85精确减一与当前OwnerPet已应用BD对应属性双证才确认，完整快照/换代转未确认，不重发。满属性仍消费，HP0不自行等同死亡。

正常背包显式选“给出战宠使用”，预览或未决回执持有共享操作权；取消只撤未发送预览，折叠已发送操作不撤销。HTTP成功不充当经济结果；恢复历史只读，不用新快照补旧ACK。源/宠/代际/完整属性变化使原预览失效。不同物品族、MP实际样本、拒绝与未决中断仍分列欠项。

<a id="contract-184"></a>
## T752/T753 等级族增量

4lv1..6/8lv1..5的原11行已由T749根复验，并由t752-target-skill-family-config-01一次当前只读SELECT全量相等核对。沿现两个API和capability shape，只返回本人当前已学合法级对应profile；98不携带等级，绝不由浏览器选择低级。成本/冷却/目标与99解释冻结到发送操作，不以新级或新连接补旧结果。stun45仍不含等级且观察不完整；fireball尾只有当前可信8族成功可解damage。原火球表现继续只支持lv5；新昏迷表现只支持lv6，不能随协议扩级误播放。T752独占后端/相关测试，T753独占两UI/相关JS，T754独占新资源构建/独立presentation，root独占正常页、快捷栏、公共证据和实服。

T755接线追加：原skills_state同epoch/id事件在世界reduce后发布fireball_capability/monster_stun_capability，完整已学唯一级才有精确profile，不完整为null；UI按现stream/id守卫消费，新级取消未发送旧preview，旧flight和receipt仍按冻结级解释。正常标题/快捷栏getProfile不调用共享gate，避免递归。固定4lv6原表现只从本次live confirmed/raw1/MP+成功双证启动；context保存真实目标actor与代际，正常25ms逻辑检查才触发下一槽，本体Y队列pass1后绘制。45与动画独立，hydrate/phase/disconnect/pagehide重置，历史snapshot不播；四原缓存纳入标准build_preview及根manifest。

T758/T759学习入口：在既有NPC267候选中追加4路径(1,53,74,85,121)、8路径(1,53,73,89,121)；201仍仅学习API，不进入普通菜单许可。T757当前部署group0/GP30000、6000/SP0，原函数与原菜单证据复用，原MYD命名学习字段未解不声称静态全等。provider独立显式许可表与T703/T757两个报告hash，扩候选不能自动授权。仍原46/BE/49/A7齐证及共享锁/历史恢复，学习0级不开放98；实际新样本T759只覆盖学习/完成后恢复/所选保存。

<a id="contract-185"></a>
## T762/T763 角色死亡回城公共契约（普通15级回城已有限实服验收）

依据T761原1707：own6E/status1确认死亡；普通手动请求仅C0，无30秒人为门禁、GP/物品扣费。经验损失在死亡时发生。现服务器B0→同一GameClient所属完整新66/69入图可以确认回城，同地图也合法；断线新登录会自行复活，只核当前状态，旧C0必须保留unconfirmed。特殊101/102自动分支/原地复活另列欠项。

`POST /api/player/revive`严格意图 `{epoch,request_id,death_revision}`；session快照顶层hero_revival / SSE `hero_revival`的state载荷，状态 `{eligible,death_revision,operation}`。death_revision由网关当前own6E死亡边沿递增，不能把HP0或其他玩家死亡当作确认；eligible仅当前完整在线死亡状态。operation固定 `{kind:'hero_revive',request_id,epoch,character,status,from,to}`，from=`{map,entity,cell}`，to=null或`{epoch,map,cell,hp,max_hp,mp,max_mp}`；status pending/transitioning/confirmed/unconfirmed，旧会话同角色可附prior_session:true，跨角色不显示。HTTP返回operation；发送前锁内保留请求、防重，guard内再次校验死亡revision/client/world/zone；无任何自动C0重发。超时/发送不明确/断线标unconfirmed并按现有恢复机制同步，不能恢复后补记confirmed。正常B0交接允许换zone但不得换GameClient；B1本身、单66、旧6E0、HP变化不作成功。仅在完整新入图且存活HP/MP满、角色同名后确认。生命周期/超时回调须对象身份隔离。

前端新HeroRevivalUI(view)独立模块；view.live与view.liveWorld沿用现入口，sync(state,stream)、event(event,stream)、clear()、busy；root负责index/world-player接线。正常面板包含死亡说明、预览/确认/取消和未明同步提示。预览取消零请求；确认仅一次；不乐观改HP/位置、不阻止正常退出，不显示假倒计时或自动复活。epoch/stream/id隔离旧事件和迟HTTP；恢复新快照展示当前生命并明确上次未确认。

<a id="contract-186"></a>
## T767/T768 低级火球资源与播放契约（待实施）

依据T766原始映射与evidence/t766-fireball-level-source.json，后端技能/权威MP及伤害接口保持既有行为。新增固定资源包window.LRMM_LOW_FIREBALL_ASSETS：schema_version1、profile=`fireball8-levels1to4-original-v1`、tick_ms25、pixel_fields=[x,y,keep,rgb555]、source_sha256、resources、families、sounds、metadata。resources按ef002/ef011/ef010键，值含frames（每帧x,y,width,height,pixels，与既有高等级格式相同）、actions（按十进制action键，值{steps:[{frame,flags,visible,events}]}）、metadata；全部33帧保留。families按'1-2'/'3-4'键，值{levels,scripts,speed,slots}，speed15，slots逐项严格{slot,trigger,resource,action,attach,pass,ticks_per_step,motion,posture,offset,sound}，offset=[0,y_offset]，其余T766矩阵原值。sounds按'85'/'86'/'87'键，值{id,file,sha256,sample_rate,sample_frames,channels,sample_width,trigger:'effect_creation'}，允许86 mono。root独占共享web/fireball-low生成；代理只新var/t767-build。输出low-fireball-assets.js、0085/86/87.wav、manifest.json。

新LowFireballPresentation(pack,{now,audioFactory,baseUrl='fireball-low/'})独立模块，root接入，保留已验5级组件。reset/observe/step25ms/drawCasterAfterBody/drawTargetAfterBody/retainActors/casterPose/cancelPose/targetPose/cancelTargetPose/setSoundEnabled/setVolume/destroy按T766建议；context沿{world,epoch,generation}，binding沿现fireballBinding另加caster真实actor、mapWidth/mapHeight、logicTick=Math.floor(sim.time/25)单调逻辑阶段号。step25ms只在logicTick较前次大时推进一次（同/旧号忽略，跳号不补帧）；不可用performance.now()/25去重，因为同一RAF可能执行多个真实25ms阶段。整数脚点由binding.actor.pos/caster.pos读取（非整数拒绝且记录限制，不私自插值）；step25ms每次表示一个真实逻辑阶段，render不可推进/建后继，暂停不回填。exact confirmed技能8/level1..4/同代目标/原receipt/去重门禁；snapshot历史不播。保留逐槽实例与有限静态末步归零/下一owner阶段删除；飞行到达仍执行该tick原运动/timer，不强制统一归零，飞行原整数轴误差、同格到达、目标实时脚点、声音逐槽一次。caster采用已证type0 action3节奏；目标action4完整clip未具备，targetPose返回null并明确保留欠项，不套高等级action2。网络和状态不由渲染改变。

<a id="contract-187"></a>
### T770/T772 419命中动作增量

T770已root复跑原419/mh537八方向96步/像素：action4实际已在现图集，12步各50ms，没有额外INA声音。T772仅对419且八方向clip完整12×50ms提供binding.targetAction4Steps=12及当前targetAction。命中posture2槽创建时当前idle0/存活才起独立pose，创建phase呈现step0；下一实际logicTick开始计数、2阶段一步、完整24阶段600ms撤pose，独立于350/750ms粒子。攻击/移动/死亡/换代/clip丢失立即取消、不排队补播。GameplayUI仅419/kind4/当前idle可接受action4，旧action2逻辑保持；不会改actor.action、伤害、状态或发送消息。原允许移动状态与完整state2生命周期未等价，当前攻击450ms启发及Windows创建同tick相位仍欠；其余目标继续粒子/caster部分支持，不泛化所有资源。

<a id="contract-188"></a>
## T774–T777 固定群体昏迷11/lv1公共契约

原T773与当前固定配置t774-area-stun-config-01已root复核。正常页只选当前monster中心，POST `/api/skill/area-stun` 精确 `{epoch,request_id,expected:{skill:11,level:1,mp},target:{key,resource,entry_generation}}`。profile来自area_stun_profiles：110MP/中心距4/target_range4/6000共享CD/4500配置时长，原半开8×8收集由服务器决定；不传坐标/数组/raw。私有98固定3/11/4/id≤1023/忽略尾零。主人/中心静止与当前完整权威、共享业务锁沿原有限入口；实服选择无人区域普通怪物，非自有玩家不作为测试对象。

新 `area_skill.py`：`area_stun_request(id)`；`area_stun_result(bytes)`严格12+6*N的95，仅skill11/level1，source_kind/source_id（13位）、target_kind/target_id（独立u16）、raw_result、results有序{kind,id,raw_result}（键名id，值为13位）。source/逐目标kind0..4，中心kind0..4；N由u16和完整长度约束，不编造100上限；末尾重复result必须相等。value不公开不解释伤害；`area_stun_capture(body)`经严格解析后只清每行offset15+6i的2B，reason='value_not_exposed_for_area_stun'，不声称未初始化；未知/畸形不raw dump。95里可能非怪目标，不能继承中心kind。

新纯 `AreaStun(request_id,target,before_mp,barrier,*,source_id,profile=None)`；源id0..8191，中心受现4:0..1023/代际约束。`observe_owner_stats(values,seq)`沿相邻MP110和自然增长；`observe_area(parsed95,seq)`匹配自有source3/id、中心4/id、11/lv1、总1；`observe_alarm(parsed99,seq)`只处理早拒绝11/中心，99(1)不能确认区域；`finish('unconfirmed'|'conflict')`。全通道共享RX水位，旧事件/终态幂等、坏新输入原子。总1+空列表或含14可确认本次施放；逐行1/14分别保留，不推全体成功；未知总/行结果或重复同kind/id防御性unconfirmed，不把重复视为原协议禁止。MP已扣后拒绝为conflict；0/9/未知恢复不重发。确认只凭MP+95，中心离开/换代、连接变代、超时等由会话结束未确认；不得补ACK。

纯public `{kind:'area_stun',request_id,skill:11,level:1,target,expected:{mp,cost:110},status,mp_observed,area_observed,results:[],raw_result?}`，结果原三个字段。会话增加epoch/started_ms/prior_session，并给results逐项增加 `target:null|{key,resource,entry_generation}`：发送时冻结可见怪物身份，接收时同代才归属；其余保留服务器kind/id/result但不造实体。不修改HP或公开value。副目标换代只取消该归属，中心换代关闭整次确认。其他人的95仅脱敏诊断，不完成本pending。结果1只是服务器成功指示，ApplySkillEffectiveTime bool未传，不能证明新效果写入或续时。

root另维护entity.area_skill_observations `{epoch,target,complete:false,reported_success,end_observed,sequence}`，只11；reported_success表示本代接到本次95成功指示，不叫权威active/不报剩余时间。匹配45 kind4/action1/skill11记录结束（正常effect4，原按skill清理）且撤reported_success，skill4不能清11；同网关刷新保留、完整新连接/入图/实体替换未知。旧skill_observations/单体4语义保持，所有技能前像忽略这类明确观察元数据但保留HP/位置等权威字段。未出现名单不等于拒绝，未归属对象也不是失败。

`AreaStunUI(view)`新独立正常面板组件，view同MonsterStunUI，prefix area-stun；sync(state,stream)/event(event,stream)/clear/getProfile/selected/select/confirm/cancel/paint/busy，沿原未决/迟HTTP/旧snapshot门禁。状态capability键area_stun_capability；结果面板逐项成功指示/抵挡/未归属，空列表明确0对象，不显示假damage或效果倒计时。UI不画假原技能特效。root独占index/world-player/gameplay-ui/quickbar/live-connection/standalone/client/共享capture/观察模型；T775仅新codec/纯意图/独立测试，T776仅新UI/独立测试，T777后续独立会话。共用已提交基线后再分派，所有代理无实服/SQL/Chrome/共享缓存权。
<a id="contract-189"></a>
# T780–T781 · 技能11/lv1原成功表现固定包与多实例接口

基于T779原证（t779-area-stun-presentation-source.json SHA a0e3d556690a422c19a3f9cea36a24ff730e306aaed76d19753558ffb5995a24），首批只行1正常成功表现；14仅文字，未归属与空名单不画成功。不能造伤害/状态或本地权威到期，不借表现扩大协议成功范围。

资源固定profile=`area-stun11lv1-ef150-ef161-ef411-rgb565-v1`；生成`area-stun-assets.js`的window全局`LRMM_AREA_STUN_ASSETS`及CommonJS。根对象沿stun schema_version1/tick_ms25/pixel_fields[x,y,keep,rgb555]/source_sha256/sounds/effects，声音0092/0093原PCM原hash，生成包自带两WAV（避免部署引用跨目录缓存）。effects固定顺序ef150/spl210/slot0、ef161/spl210/slot1、ef411/spl211/slot0；其余沿stun effect字段，分别trigger1/2/1，action0/1/0，pass1/1/4，ticks_per_step均2，timer_calls_per_tick1/1/2，completion_step17/78/40、completion_frame0，successor_trigger仅ef150为2，其余null，creation_sound92/93/0；attach2/direction0/offset[0,0]/active1/cleanup_rule target_completed_check。frames全原尺寸及稀疏像素，steps来自完整原INA，不截宽图。

表现类`AreaStunPresentation(pack,{now,audioFactory,baseUrl='area-stun/'})`保持reset(context)/setSoundEnabled/setVolume/casterPose/pose/cancelPose/destroy；新observe(operation,context,bindings[])、retainTargets(bindings[])、targetCompletedCheck(bindings[])，draw(pass,ctx,binding,camera)；context与旧stun相同world/epoch/generation，binding沿旧stun key/resource/entry_generation/actor/ownerCell/targetCell/targetDirection/dead。observe只吃当前非snapshot/http/history的area_stun confirmed、总1、mp_observed/area_observed、11/lv1；用operation.results行序匹配当前binding，行1才建独立链，只有同operation.target中心行才另加ef411。每个目标都保留，不能后一个覆盖前一个。request去重与逐对象实例身份隔离，换代/移除只毁对应实例，entry/reset毁全部；重复snapshot不重播。

时钟沿现有stun now→25ms tick，pass1每2tick一步、pass4两timer调用故每tick一步；draw不得创建后继或播音，只有targetCompletedCheck创建ef161。每对象每槽创建一次声音，无论同request是否多个目标。caster有限action3/750ms沿现有已证姿态，朝向最后一个可支持成功行，不声称14时原姿态已还原。每目标本体后draw1、地面实体前draw4；45不控制finite动画，动画不控制权威观察。root唯一负责正常页面接线、共享缓存与浏览器验收。


<a id="contract-190"></a>
## T842反击术3lv5表现边界

CounterPresentation只消费当前context/epoch/generation经正常skill_operation分派的本人3lv5确认三证；不消费HTTP历史、45/66快照作为新施放。原ef270/0091与type0 action3/方向0独立加载，普通声音开关与音量沿既有设置；750ms动作、1650ms完成归frame0、1675ms视觉清理不改变服务器效果生命周期。移动只取消pose，死亡权威事件即时reset（绘制清理仅兜底），换图/失联/退出/pagehide释放上下文和声音；不发请求、不预测伤害/MP。只核type0动作，其他等级、其他角色动作及99非零数字仍未验。原素材及公共接线有限验收见T842/T845和evidence/t842-forest-counter。

<a id="contract-191"></a>
## T847–T849延迟药族待实施接口

共同源73606b1/T846固定56项；此处记录候选阶段，T849已核当前配置并启用角色provider，T851/T852有限实服代表已验。纯候选模块使用独立profile_id `ordinary-character-stat-delayed-v1`，保留旧10项profile与返回形状；root核当前配置后才接候选到实际使用与购买provider。静态候选的client_delay_ms固定105..966，不能接受HTTP传入的时间值。

正常UI由既有背包使用入口消费world.consumable_delay_state：`{profile_id:"same-item-client-delay-v1",epoch,blocked_ms,capacity_remaining_ms,remaining_ms:{"物品ID":毫秒}}`，三个等待值均为非负整数（逐项最大967）；每次snapshot或同名SSE事件是当前剩余时间，浏览器从接收时performance.now递减仅作提示。新族缺失/坏形状/旧epoch状态时不开放，旧族兼容；按钮到时仅重绘，不发送、不清资产pending/unknown，不改变数量/属性。root负责LiveConnection精确epoch事件白名单和网关投影；T848负责GameplayUI同步/事件消费、单一有限刷新计时器、提示和取消清理。

纯门禁T847不拥有I/O：同ID跨槽保留，严格elapsed>原delay、总表容量20；注入单调毫秒钟用于测试。root在真实write guard前查/登记、发送调用返回后保守重记时间，失败已可能写出的记录不撤销；同主人跨epoch/刷新不清，主人切换隔离。网关重启丢钟的>966ms启动等待明确本地保守策略。时间到不构成BD/85确认，未知资产仍沿原恢复锁。多项压缩与原Windows帧边界尚未复现，不称完整一致。


<a id="contract-192"></a>
## T877–T879 技能13群体伤害公共接口

原T875及当前固定两级T876核通过（evidence/t876-area-damage-config-01.json SHA 0e957543b3937ce01eff64e9b7186a755b18be0eed6b0ba657d898ba38bcb788）。profile严格skill13/level1|2/target monster、70|100MP、距离8/范围4、CD6000|4500、duration0。当前完整skills唯一级才能开放，HTTP不能选低级；98固定3/13/4/id≤1023/尾5B零。

POST `/api/skill/area-damage` 精确沿11的epoch/request_id/expected{skill:13,level,mp}/target{key,resource,entry_generation}。纯`AreaDamage(request_id,target,before_mp,barrier,*,source_id,profile)`和observe_owner_stats/observe_area/observe_alarm/finish API沿AreaStun；新模块area_damage_profiles.py、area_damage_codec.py、area_damage_intent.py。codec `area_damage_request(id)`、`area_damage_result(body)`、`area_damage_capture(body)`。95严格12+6*N，固定13/1..2；行{kind,id,raw_result,value}，总1时kind4行1 value为实际施加伤害（可超过剩HP），行14仅原值0可公开；其他value=null，capture将其2B清零、注明unsupported_area_damage_value，不称未初始化。畸形不dump，未知码保留诊断但不确认。

纯public沿11增加value、动态level；总1+无重复的1/14行与相邻成本MP双证confirmed，空名单允许。所有事件共RX水位，坏输入原子；同一有效95重复不变，不同名单/value必须conflict并保留第一份有效结果。当前匹配99(0)且尚无MP扣费/95为明确failed、failure_reason='random_failure'；不需同值MP包、不自动恢复、不重发、仍占共享CD。99(2..8)无证据为rejected；0/2..8与已有MP/95冲突则conflict；9/14/未知为unconfirmed。所有99尾不读。终态不可被旧包/历史改写。

会话`AreaDamageSession(AreaHealSession)`只新文件，由root将Standalone接到此类；继承共享锁/历史/门禁，所有旧技能入口拒绝已用13请求ID，13也拒绝旧族ID。方法_area_damage_profile/area_damage_capability_view/cast_area_damage/observe_area_damage_result/check_area_damage_continuity；send_area_damage_guarded(id,guard)由root GameClient接线。收到95前后MP均可，先到6E同代死亡不撤pending；中心移除/换代结束未确认，副目标移除仅不归属。发送guard冻结所有可见怪身份；只同epoch/world/代际/资源匹配的行可绑。每行在public增加target:null|身份、death_observed:bool、damage_applied:bool。death_observed只表示本代已收到死亡状态，不归因此技能；damage_applied表示实际95行1已一次投影，不是另一个ACK。实际95（总1、所有行已知无重复）首次到达即可对绑定kind4行1 hp=max(0,hp-value)并发entity，即使MP尚未到；不造状态死亡/经验/掉落。死亡HP0仍归属，重复/不同名单不双扣，不给替换对象扣血，恢复快照不补ACK。会话在发布first95前记录绑定和投影标志，终态receipt保持冻结，不在事后按世界重算归属。缺MP后恢复不回滚真实伤害。

`AreaDamageUI(view)`新文件，view{live,getTarget,areaDamageGate}同11，DOM前缀area-damage及title/target/state/select/confirm/cancel/preview/status/results；sync/event/clear/getProfile/selected/select/confirm/cancel/paint/busy沿11。当前怪中心预览/取消零POST/一次确认，按真实行展示伤害/抵挡/未归属；不写HP/MP，不虚构名单。failed为已决无伤害/不扣MP但冷却的明确文案，释放flight、不触发refresh，结果列表空；新技能可与旧技能切换且共享CD。正常模块严格支持两级冻结profile、epoch/stream/request与迟HTTP隔离。

任务隔离：T877仅新profiles/codec/intent及独立单测；T878仅新UI与JS测试；T879仅新session及独立harness测试。root独占client/standalone/capture/index/world-player/live/quickbar/.gitignore/scripts和总记录/实服/共享缓存。代理不读取凭据、不联网、不Chrome、不运行真实游戏、无共享产物构建；以本提交共同基线工作，提交后待root审查。原表现/PK/完整各分支仍欠，不借本契约称实服验收。

T877–T879 value澄清：公开数值仅总1下kind4行1的u16与kind4行14原值0；kind0..3所有行value=null（含14）。kind4行14原值非0则value=null并令意图unconfirmed，不能制造0。非怪物语义未支持仍可保留已知结果指示，但不投影其HP。
<a id="contract-193"></a>
# T885/T886 · 原13表现冻结增量（2026-12-09）

基于T883已根复跑证据；13真实机制不改。共同基线为本契约提交，root拥有正常页/入口/缓存/接口集成；T885只新builder和资源专项，T886只新表现及低火球纯函数导出/专项。无子agent实服、公共缓存、配置或原资料写入权限。

资源profile `area-damage13-low-fireball-ef296-original-v1`，`schema_version:1,tick_ms:25,pixel_fields:['x','y','keep','rgb555']`。输出`web/area-damage/area-damage-assets.js`全局`LRMM_AREA_DAMAGE_ASSETS`、manifest；无219 WAV输出。pack `source_sha256`为T883的22源pins，`evidence_sha256`为62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839。`target_families:{'1':{script:230,low_family:'1-2'},'2':{script:231,low_family:'3-4'}}`引用旧低火球资源，不复制33帧。

`effects:[center]`仅ef296，沿area-heal effect结构：resource:'ef296',script:'spl232',slot:0,trigger:1,active:1,attach:2,pass:4,direction:0,action:0,offset:[0,0],ticks_per_step:2,timer_calls_per_tick:2,completion_step:55,completion_frame:0,successor_trigger:null,creation_sound:219,cleanup_rule:'target_completed_check'，新增motion:0,posture:1,loaded_by_sound_sct:false,playable_sound:null。完整13稀疏帧/56 steps，step18 events219保留，其余−1；metadata沿builder原frame hashes/keep/bounds。`sounds:[]`，旧85/86/87由lowPack引用，绝不按0219文件存在播放。构建必须核全部源/INA/AN对原证，拒绝漂移；新输出只本worktree var或root明确发布路径。

`AreaDamagePresentation(lowPack,areaPack,options)`，options沿LowFireball的now/audioFactory/baseUrl(low-fireball目录)/soundEnabled/volume。公共API：reset(context), observe(operation,context,bindings[]), retainActors(bindings[]), step25ms(bindings[]), drawBackground(ctx,bindings[],camera), drawCasterAfterBody(ctx,bindings[],camera), drawTargetAfterBody(ctx,binding,camera), casterPose(), targetPose(binding), cancelPose(), setSoundEnabled(), setVolume(), destroy()。binding沿低火球actor/caster/ownerCell/targetCell/mapWidth/mapHeight/logicTick/targetDirection/dead/targetAction/targetAction4Steps，但副目标id≤8191；operation中心仍≤1023。

只接live完整confirmed13/mp+95/raw1/非prior，按context+request一次消费，空或未绑定也消费避免后补；results按真实顺序，kind4/result1且身份同代才建独立链。不可伪装skill8收据/等级；纯混色/移动/方向/pack验证可从低火球导出静态helpers，保留旧8入口与验证不变。N个lv1目标各有蓄势/声音，caster方向取最后有效行；中心必须在实际绑定成功行内，立即独立创建232，不等投射命中。每条链独立目标Y排序，中心地图后实体前。死亡同代保留粒子、死亡姿态优先；移除/换代清理。25ms单调逻辑阶段同/旧号忽略、跳号不补帧，draw不推进。

首批中心posture1/state2动作明确部分支持：不伪造idle/action2时长，不无条件在中心建action4；中心目标整条有限链抑制新增action4并记录局限。非中心只复用已核419 idle/action4 12步24tick；不推广其它怪。行14仅文字，原抵挡视觉欠项。reset/epoch/map/连接/pagehide清理，历史快照不补播；不改变HP/MP/请求/冷却。Windows混音、中心完整动作与同tick相位不冒充通过。
<a id="contract-194"></a>
# T889 · 固定附加810资源映射增量

经T888固定monster.sct与T860通用resource查表窗口确认，385与422均引用effect810。新包profile=`forest-ef810-rgb565-v2`、schema_version=2、resources=[385,422]替代单resource；类`ForestAttachedEffect`及全局`LRMM_FOREST_ATTACHED_EFFECT`保持。新增实例`supportsResource(resource)`，gameplay绑定/自有宠/绘制共用此判断，不复制第二套附加层。旧`forest422-ef810-rgb565-v1`/schema1严格仅支持422，不凭新代码给旧源包声明385。源monster.sct固定SHA和两个实际资源映射由构建器核明，像素/6帧/25ms/混色/前景主体前层级与代际清理保持。root独占主缓存重建与正常页验证；不包含385完整战斗时序或INA声音。

<a id="contract-195"></a>
## T975 有限原证补充：移动怪请求语义

见evidence/t975-moving-monster-contract。原客户端已核选择→98链无怪物静止或8格门，服务器按处理时current/射线/关系判定；6C/78没有AI queued目标/代次。此结论不修改T970当前静止怪产品接口，不构成执行时范围保证；待后续独立实现和实服。

<a id="contract-196"></a>
## T1075实际范围与T1077自身目标增量

T1068 route02在cc08e3c5完成真实NPC300 pass咨询/零任务42/两恢复/正常返回退出，原回复与完整资产验收见tasks/T1075-npc300-route02-acceptance.md；不覆盖no_pass、165写、22/116或SQL保存。T1077-pet18-self-contract.md为在建精确self目标接口，补充原T1015 owner-only限制但不降低原主人MP/99/45三证；owner profile/收据不变，新self分支独立kind/result_observed、同宠generation、当前效果未知，未集成实测前不得称可用。self实际距离为caster→自身0，owner原8格保持，双方仍须权威静止和归属前件。

<a id="contract-197"></a>
## T1087另一自有活动宠目标（当前有效）

有效合同见tasks/T1087-pet18-other-contract.md，原证见T1085，产品6ff6f5e1/72099e8c与root73028712已实施。六字段other target、独立other_pet_casters能力与pet_positive_other双证结果语义；不覆盖owner三证或self四字段契约，不扩远端/口袋/任意技能。T1094首次实际769原99(1)+施法宠MP16形成result_observed；宠当前效果、收益与结束仍未知。T1093驱动另外核完整施放窗口的相邻MP，终态收据冻结不表示后续额外下降可忽略。完整收回/恢复接续及原失败见CURRENT/T1094；离线和首个请求结果不代表全部验收。


<a id="contract-198"></a>
## T1611 当前火球实测驱动调用接口

现`test_fireball_live`允许显式keyword-only `level=1`或默认5，逐级取既有可信profile并严格核当前能力/唯一已学行/现MP。`run_prepared(x,raw,state,*,level=5)`仅复用既有取消→一次正常确认→原回包→恢复→关闭，不负责认证、角色选择或合法成长；旧`run`仍固定原slot0/111–112准备流程。主人BC03须完整33B，原31B驱动假设已覆盖；收据必须匹配本请求/epoch/skill8/实际级/成本/目标代次。完整资产仍由root当前前像与原包账本接管，旧差异输出不是全资产通过。见[tasks/T1611](tasks/T1611-low-fireball-live-driver.md)。


<a id="contract-199"></a>
## T1614 当前slot2普通成长验收工具边界

`counter_learning_assets.current/entry`新增封闭keyword-only `map_id='057'`（另仅003），旧调用不变。`slot2_exit_assets`只用于六口袋/无出战宠的057 owner-only原72/75、门101→003；完整entry与累计计数经真实旧尾解释。T1617只在本适配层重放当前kind4可见性（NPC入图计全局generation），核合法78后分离比较副本，原raw/state保留，不扩counter.VISIBILITY。此层不授权账号/JS导航/发送，也不吞战斗6E或未知78。

`fireball_prerequisite_growth`是纯同entry结算/实际B8-46-B6阈值与600秒/32段/最多3次预算；不能替代完整原包/资产、owner/pet motion、health历史和执行租约。真实21级next须102368，满足22/SP5停止新战斗，旧已学8不重学。当前工具通过离线不代表新实服成长或火球施放。见[tasks/T1614](tasks/T1614-low-fireball-growth.md)。

T1621已接root完整GrowthAssets/MotionLedger/真实HTTP登记/原safe SSE范围，有限实际结果见[evidence/t1621](evidence/t1621-first-growth-route-partial/ROOT-ACCEPTANCE.md)。本批实际912只完成完整入图和8无宠移动；未到003、未召唤/攻击。后续前像必须用完整912末态、真实8个75和零尾，fresh原66才确认保存位置与生命；不得套旧877 cached位置或将latest target直接写回原记录。现walk(candidate_guard)可在未发送阶段逐8→1缩短原候选，不能重发未决命令或弱化dispatch原native/资产检查。

当前覆盖旧前像：T1656真实925三轮两kill/三recall并关闭926，最新六口袋，主人XP65939/208XP73769/GP8004624；T1659完整资产/motion/checkpoint/共享预算根审、原包及已知远端78尾和released记录为下一入口依据。T1647的923/924及6D尾仅历史，不能当新登录基线。T1636/918活动预算0已严格保持至921，正常recall新67口袋预算3；不得套旧915口袋继承→active预算分类。T1630真实915曾将口袋1/208变为活动0，以下为历史失败边界：原76的第二字节为slot高位+budget低5位，T1631验证器改复用生产decode_update；原bad helper/原failed不重写。root/T1632实际全资产+motion回放只证明pending_target/no hit/reward，不恢复已关闭会话或授权重发，见[evidence/t1630](evidence/t1630-first-slot2-summon-attack-partial/ROOT-ACCEPTANCE.md)。
