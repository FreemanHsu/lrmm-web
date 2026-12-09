# T1017 · slot2 宠18成长与召唤前件

基线 `e09c871d3cacfe6b43c33dffaf3f8dcb1a3c0212`，独占 `codex/t1017-pet18-growth-prerequisite`。本任务只交付本文及 `var/t1017/` 有限离线证据/probe；未改产品、公共文档、缓存或原源，未访问网络、SQL、API、Chrome、运行服务/进程、账号或凭据。沿祖先目录及本树没有发现适用 AGENTS.md；范围按 T1015 与 root 派发执行。所有实际动作仍由 root 独占。

**优先路线是同一 slot2 角色正常成长到20，届时正常复活278并单次召唤；root已取得fresh664资产，当前最小可执行准备是一次正常208召唤＋有界普通击杀结算观察，而不是保证一批升到20。** 原等级差来自 `LOCALE_MODE`；原表到20需要累计65,136，到30需要518,526。已有网页支持普通攻击、B6/B8与存档加载，缺的是这个角色当前可击杀目标/真实XP收益，以及把现有有限驱动的历史硬编码改为本次明确前像和成长结算。

## 召唤差值与证据层次

复用 T355/T356，不再寻找新配置系统。`LoadMyInfo@080e8000` 以 `fopen("zs.cfg","rt")` 读 **ZoneServer工作目录相对zs.cfg**；固定键 `LOCALE_MODE`：korea→mode1→`[0825bba4]=15`，china/japan→mode2/3→5。默认1不是缺少当前证据时可套用的运行事实。原 `080b3d27..080b3d40` 比较 `uint16(hero.level+D) >= pet.level`，等于允许；278Lv35对应主人至少20或30。客户端+16和90文案减15不能替代该值。state1在等级判断前被挡，不应拿死宠试发8D探配置。

已有 `docs/evidence/t356-summon-locale-01.json`（2026-12-07 08:02:46 UTC）两Zone磁盘枚举均korea，`loaded_global_verified=false`；本probe逐hash核归档，没有读取配置。T912已归档5/15初始化窗口也逐hash核同。

root本轮另告知已完成当前固定只读观察：两Zone4894/4895原映像SHA核同、cwd zones-a/zones-b、唯一磁盘korea，控制台退出/前后offline663/源稳定，证据主库 `docs/evidence/t1015-summon-locale01.json`。这是 **root现场结果通知**，本子树不重复查询、也未独立认证该新报告。它支持优先20级计划，仍不是已加载global证明。无需继续为此普查SQL；此值本来不是SQL列。若以后须重核，只复用T356固定guest的原映像→cwd→唯一LOCALE_MODE枚举及前后身份/源稳定检查；旧main硬锁gateway43715/epoch34不可原样执行。root已处理本次包裹，不新增第二套transport。

达到20也只表示磁盘规则下等级条件满足。fresh278/state0后一次当前8D若获得匹配90：记录明确等级拒绝、宠仍活在口袋、零重复复活；不得重发同一未决。先审当前完整结果，再按已证规则考虑继续正常成长至30，不能修改配置/角色/宠等级。

## 历史资产与新鲜事实

`T944 actual02/report.json.gz` 的 `steps.final_assets` 是 **epoch562历史前像**，不是当前在线状态：

|字段|原历史值|
|---|---|
|角色|slot2 / 1707120702 / Lv15 / 023[166,39]|
|累计/base/next XP|23,100 / 17,757 / 23,569|
|主人|HP59/59，MP15/15，自由点49，GP771,112；无装备/无活动宠|
|口袋0..2|269Lv16/state0（HP6/116）；208Lv16/state0（131/131）；208Lv16/state0（121/121）|
|口袋3..5|341Lv38/state1；327Lv38/state1；**278Lv35/state1**|
|候选复活来源|物品槽2：8115×8；只是历史数量，实际须fresh|

source.json保存该有限投影并pin完整gzip和root-review。278唯一属于此角色；slot0 arlen200及其活动宠不能借作前件。root本轮随后告知：fresh664零业务slot2观察仍Lv15/XP23,100/next23,569、023[166,39]、GP771,112、六口袋无active；六份原67与562逐字同，208口袋1/2满HP131/121、269口袋0仅HP6/MP26、8115槽2×8、8593槽1×98、无HP/MP药。已正常offline665/释放，主库证据 `var/t1015-slot2-observe01`。这是root现场通知，本子agent未访问现网或独立核该新报告。下一执行连接仍须重新建立raw、epoch、entity/generation与完整当前资产；664不作为可跨会话沿用的操作身份。

## 原成长阈值：只读足够15→20或30

原Zone `LoadDefaultSData@08084042..0808418f` 构造 `select * from s_LvUserInfo ORDER BY 'Lv' ASC`；列0索引Lv，列1经十进制strtoull存u64，表项步长12。`GetNextExp@08090410` 读 `Exp[L]`；`GetBaseExp@08090430` 读 `Exp[L-1]`（L=0时0）。因此 **LvUpExp行19是升到20的累计门槛，不是行20**。

本轮仅原镜像固定成员 `S_Data/s_LvUserInfo.frm` / `.MYD`，核FRM列 `Lv,LvUpExp`，归档14..30的17条固定11B记录（ff活动标记、u16Lv、u64XP），没有用户表或其它配置扫描。FRM SHA `fb4a03a8a54fe175acfb5fc6bf9dd58513ad6719ab45f5bb8ea1019410435dd4`；MYD SHA `c55cacecf47627fb7fb610f626a28a6570f8805fc4d3fca459ef5cfe94a4e252`。八个有限机器窗、完整原ELF/ASM SHA与行offset/hex在source.json。

|达到等级|原累计起点XP|达到等级|原累计起点XP|
|---:|---:|---:|---:|
|15|17,757|23|127,144|
|16|23,569|24|156,754|
|17|30,753|25|193,506|
|18|39,848|26|239,082|
|19|51,299|27|292,971|
|20|65,136|28|356,475|
|21|81,751|29|431,088|
|22|102,368|30|518,526|

从旧23,100算：到16还469；到20还42,036；到30还495,426。30级next为620,762。旧562的base/next恰与原行14/15相符，仅证明该历史点一致，**不证明当前全部等级表已加载相同**。

不需要先重查所有经验配置才能打一只正常怪；每次以真实B8的base/next与新66为准。若root需要一次确认完整目标表，最小固定只读建议为：

```sql
SELECT Lv,LvUpExp FROM S_Data.s_LvUserInfo
WHERE Lv BETWEEN 14 AND 30 ORDER BY Lv LIMIT 18;
```

本任务未执行SQL。要求恰17唯一整数Lv及精确u64十进制值，保留差异；列大小写/表名已由原FRM证，不查账号。现库行仍不自动等于运行内存。无须为此推伤害/XP公式、倍率或全怪物表。

## 当前普通战斗能证明到哪里

已证原 `XHERO::AddExp@080b47c0` 在正增XP到达next时可循环升级：每级+5自由点，Refresh后服务端把HP/MP设max，发B8与46/SP，最后B6。**没有必须另等BC的前提**；B8本身含完整14 stats、level、free_points、base/next。网页 `gateway/player_growth.py::player_growth_notice` / `standalone.py` 已按原包更新这些字段，无需产品新增“练级API”或本地加经验。

可用历史事实分开看：

- 同角色 T618 / epoch226在023，208Lv16活动0只派宠普通攻击当前197Lv11/HP64；原7B damage36（extra28不推其含义）、6E死亡。probe从原66重解主人XP4,300，按真实B8顺序11→12→13、最终B6=9,500：**主人+5,200**；宠23,569→28,769也+5,200。原failed保留：当时driver误要求伤害必须先于成长；root已独立验收该结算。这个原样本不等于当前197收益/战力，也不保证宠独自吸收伤害。
- T1013 / epoch659在003，arlen200两次resource1/HP17普通击杀，主人及两活动宠每次原B6各+300。它证普通低怪仍可发XP，但不能把Lv200样本或伤害756/1362搬给slot2。slot2历史T581/T586也在003击杀过252Lv3并真实升级，说明该图已有正常成长路径，不能由此预报今天伤害。
- 当前slot2可用怪、净XP、耗时与敌我伤害都尚无本任务新观察。**现机制能累计成长，但有限一次/三只批次不能承诺达到20，更不能承诺30。** 不用历史+300/+5200乘次数作为执行保证；首只真实B6差值才是本轮决策输入。没有已证更低级race5自然取得入口可替代278，本轮不普查全图掉落/合成。

## 最少可复用流程与有限停止点

优先保留在023，利用已证同角色/同种存活208与197普通战斗路径；这比先远行003少地图步骤，但仍需fresh目标和生存条件。root可复用现有正常网页手动完成，或在原有driver上作固定小模式；**不要直接运行旧历史CLI，不复制一套登录/恢复框架**。

1. **只建立fresh前像。** `OwnedSession.select_owned_character(2,'1707120702')` / `snapshot` / `click` / `close`；当前操作权、加载源pin、唯一会话沿root现制。若已到20，跳过成长只做后续278资格检查；否则确认真实Lv/XP/HP/现有宠完整状态。
2. **023首选一次准备＋一只。** 当前口袋1的208若仍Lv16/state0且满生命，则正常宠物面板一次召到空active0，8F＋完整BC确认后新baseline；Lv15即使D5也足以召Lv16。不选历史HP6的269，不为208再次复活。当前范围只选resource197、完整HP/level/entry_generation、无竞争伤害且现主人/宠的双native内侧路径≤25；可复用T618 `combat_paths/pet_paths`，当前实体可移动，不能把历史(189,126)或出生框当当前目标。必要接近最多24段原导航；无合格目标则结束，不扩大搜索地图。数字2只选活动0/actor0，经正常怪物下拉与普通攻击按钮一次请求，20秒未结算则正常stop并结束；不假定一击杀。
3. **首只后才决定最多三只总批次。** 仅实际唯一请求、同代目标、本宠正伤害＋死亡＋真实B6/B8/BE/46在有界结算内且全部资产核过，才能新选另一只。每次重新取身份/距离/HP，禁止对未决重发。整个本批最多3攻击、24接近段、600秒；达到所需等级、第一次主人受伤、任一参战成员≤半血、死亡、未知/竞争结算、异常恢复、资产差异立即停止新业务。允许正常战斗中已原包证明的宠HP变化用于记录与半血停止，不因升级HP回复掩盖此前伤害；不自动喝药、加点、拾取、学技或改宠。批末正常召回、53→8E→新67核当前成长宠并核服务器首个空口袋，不固定回原槽，不为整理槽位另发交换；召回未决则只记录/退出、不重试。
4. **若023无合适当前目标，才选普通退路003。** 复用 `test_map113_live.py::Flow.walk/PLAN/current/party_motion/raw_proof`，有限模式为023/attr104（x19..26,y170..177）→006/layer101（224..229,181..193），再006/attr103（48..63,220..226）→003/layer102（70..77,33..36）。T924原和当前四gate既有root证据可复用，无需SQL普查；023→006反向尚非T944实际走过，不能称已验安全。新增模式需明确这两gate、fresh起点023/006、目标003、最多80段/1200秒、no_active_pets，沿当前碰撞/怪物避让/全部非目标gate排除。HP下降或无路即停止，不能“为返回”放宽原导航守卫。到003后root另以当前resource1（历史HP17）或已证252弱怪做单主人同样一只/最多三只模式，不从[70,33]无限追到历史arlen位置。
5. **正常保存。** 每个有限批次停战、归属清楚后正常logout；独立零业务fresh同slot2及至多一次resync，原66核当前level/XP/base/next/free_points/stats/SP/金币和实际保存位置，六份原67与全物品/装备/技能/任务核账。不把硬刷新或HTTP成功称数据库落盘；新epoch不补旧未决。活动宠HPMP现有跨entry回退欠项仍须单列，不能用B8合法满血掩盖保存差异。

建议本轮先实施/执行第1–3的一次结算观察；003退路是当前目标不成立时的明确备选，不需要两条路线都先做完。若鲜活前像本已在003，可直接选择弱怪模式。任何一小批结束后root依据实际XP/血量/保存结果安排下一有限批，无须让用户重复批准已授权虚拟资产，也不开放无上限自动farm。

## 驱动及资产守卫的最小改动边界

|现有入口|可直接复用部分|必须明确适配的窄处|
|---|---|---|
|`tests/browser/live_owned_session.py`|唯一所属登录、正常DOM精确一次POST、源pin、快照、正常退出|调用者传slot2；不得沿arlen旧固定前像|
|`tests/browser/test_map113_live.py`|原PLAN/逐段MOVE/75/66/门禁/完整导航资产|现`--map014`会去014再回023，不是返003；只增加上述固定返程数据/终点，不直接复用其路线名|
|`var/t1013_selected_attack.py`|正常数字单选、候选双端内侧路径、原攻击包/有界观察|硬写slot0/arlen200、8宠与GP；`normalize_experience`明确拒绝任一B8，不能直接放行或删除所有成长字段|
|`tests/browser/test_pet_leaf_collection_live.py`|`settlement_batch`允许原死亡/伤害任一先后，`pet_ledger/apply_pet_event`、`assets`按实际事件重建|原固定actor0/023/任务2及历史preparation引用须收窄绑定本次fresh；关闭拾取/叶子成功要求；多目标仅逐笔结清后新建binding/floor|
|`tests/browser/test_natural_leaf_live.py`|`attack_paths`/当前实体与导航辅助|旧`assets`要求先有伤害/死亡才成长，不能回用该已知时序假设；用T618后续结算批|
|`tests/browser/owner_weaken_assets.py`|全字段、来源、时效分项保护思想|`_scope`限定arlen200/8宠/部分地图；不能直接拿来验证slot2，也不能仅删这一断言当通用成长账本|
|`tests/browser/test_pet_target_live.py`|T917 `revive_first`的8115一次C3→A4/85、新67 resync和召唤90/8F/BC/召回收据|目前flag只15/21；278/pocket5是后续固定18准备适配，不能冒用15/21 profile或先改宠等级|

账本必须从本次完整fresh复制所有字段，按实际顺序只应用**同epoch/来源/序号且原包已独立解码匹配**的变化：主人B6/03累计u64字符串；B8/03完整level/free_points/base/next/14stats（不带budget）；相关BC/BD；同结算46仅自然SP、技能列表完全不变；同死亡唯一BE仅实际绝对金币。B8可能先于B6且可能一次连升多级，最终稳定点核XP范围与最新B8，不能把过程中XP仍旧但level已更新误判为造数。B8也可能同级刷新，不能仅因收到B8就声称自然升级。

宠分支只允许本次已召唤的那个current active/generation，经T619 `PetLifecycle` 的原B6/B8/BC/BD投影与T618 `pet_ledger`核；宠B8保留2B不是自由点。旧origin/raw_hash不能原地改造成新67，召回必须新完整67对当前投影，稳定身份/装备/时效/其他五宠保持。其他物品数量、装备、已学技能及allocated_sp、任务、44、技巧、外观、非参战宠等全部精确保护；定时字段仅沿已证类型和真实elapsed界。允许字段不是整组“忽略”，任何未知变化均停止并保留原报告。跨epoch保存比较以实际结算后账本作预期，不照抄新鲜结果反填预期。

## 到20后的278最短闭环

成长保存核清后，fresh确认当前278Lv35/state1、当前8115精确槽/count和其余全资产。正常一次8115复活→A4/85精确一张消费→至多一次正常resync取完整新67/state0（A4旧origin byte30仍1不能拿它作新状态）；再新baseline、空active槽一次正常8D，按90拒绝或8F＋BC确认分别收束。普通复活不提高主人等级；无需提前消费来证明此事。成功时fresh caster=278/35/0、代际、HP/MP及本人效果槽5等满足T923后，root才执行固定18lv3本人一次。技能成功/失败/收益由独立真实三证任务负责，此文不签收18实服。

## 有限核验与交付

`python3 -B var/t1017/build_evidence.py`：原ELF/ASM完整SHA、8有限窗口、原表17行、T944 gzip历史前像与15归档pin通过。该脚本只访问固定源，重建自己的source.json，不接运行配置。`python3 -B var/t1017/probe.py`：15pin/8窗口/17行、15级base-next交叉、两召唤等级目标、T356历史层次、T912窗口和T618真实原66/B8/B6经验链通过，结果 `var/t1017/check.json`。无合成游戏结果，无产品测试或实服通过声明。

真正未闭合只剩：下一执行连接的可击杀目标与当前实际XP/血量结算；root把固定小模式接已有driver的B8/全资产账本；达到20后的真实复活/召唤收据及保存。当前LOCALE_MODE窄读与fresh664前像root已取得，不再把它们当泛研究理由。独有产物恰 `var/t1017/{build_evidence.py,probe.py,source.json,check.json}`，全部随任务提交；提交后停止，待root独立核验/集成。
