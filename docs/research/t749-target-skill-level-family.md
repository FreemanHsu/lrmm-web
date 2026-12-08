# T749 · 火球8与昏迷4等级族最小参数化差异

2026-12-09，受托冻结基线 `d5d7310`。结论：可同批扩为 **8/lv1..5、4/lv1..6** 的有界协议候选，复用既有目标选择、共有发送/冷却和恢复。新范围必须由可信当前配置和本人实际已学等级共同开启；本任务未核新等级部署值，未实现产品、未进行实服。T728/T742已有最高等级正常/恢复证据复用，不重复实测。

只读原件与现有代码，仅写本报告、T749任务单、`var/t749`。无网络/API/SQL/浏览器/账号/游戏/配置/共享缓存/进程控制，无提交或新worktree。

## 11行精确参数

原 `s_SkillData.MYD` 每16B `<6BHII>`：FF记录标识、skill_index、level、consumedMp、maxTargetDistance、targetRange、requireSP、continuityTime、coolTime。命名字段与loader `08080b20`沿T045原证；本次只抽11个已定位记录，不建立通用MYD解码器。

|skill|level|MP|requireSP|持续ms|共享CD ms|MYD offset|script|
|---|---:|---:|---:|---:|---:|---:|---|
|8|1|15|5|0|5500|672|170|
|8|2|25|13|0|5000|688|171|
|8|3|35|25|0|4500|704|172|
|8|4|50|42|0|4000|720|173|
|8|5|65|65|0|3500|736|174，另加175|
|4|1|40|30|4000|6000|304|130|
|4|2|50|55|4500|6000|320|131|
|4|3|60|75|4500|5500|336|132|
|4|4|70|90|5000|6500|352|133|
|4|5|80|100|5000|6000|368|134|
|4|6|90|105|5500|6500|384|135|

所有行maxTargetDistance=8、targetRange=0。**昏迷冷却不单调，不可插值。** requireSP是分配/升级阈值，非每次施法SP扣款；SCT首行“下一等级SP”也不是持续时间。skillinfo第8/4行与property分别给maxLevel5/6；level0、越界、布尔及其它技能不在候选集合。

|property字段|8|4|
|---|---|---|
|targetRangeClass / positiveEffect|0 / 0|0 / 0|
|effectIndex / effectingStat|0 / 10|4 / 0|
|targetClass / pkTargetClass|t0000001 / t0001111|t0000001 / t0001111|
|maxLevel|5|6|
|MYD定位|offset308，44B|offset132，44B|

两property复用T722/T734固定块及命名字段解释，本次重新与原表字节/hash核对。原块零压缩不同，不能套统一字节下标。仅角色kind3→当前怪物kind4，不因mask更宽开放玩家/宠物目标；11群体昏迷的95区域协议不在本批。

## 施法与确认的最小差异

- **98不携带等级**。已有两个固定sender继续发 `98 03 08 04 idLE 0000000000`、`98 03 04 04 idLE 0000000000`，服务器按当前已学技能取等级。HTTP expected只是前像，不能让已学最高级角色选择低级施放，不增加任意kind/raw/身份接口。
- 目标规则沿T722/T734：当前地图活怪物、裸id≤1023、关系6、射线、切比雪夫≤8、资源禁用位；网页保持已证静止、无普通攻击/业务未决、key/resource/generation、写锁二验和RX屏障。这些没有等级分叉，无需重研。
- **8各合法等级沿同一伤害语义**。补核 `GetSuccessRateByFireBreath@0804dee0..0804df21`、`GetDamageByFireBreath@0804e090..0804e0b3`均读取level，不能复制lv5伤害/概率。共同负向effectingStat10→ApplyDamage→XMOB::Damage→99尾沿T722；网页仍只读服务器成功99尾u16，不本地算公式。非致死不等怪物HP BD，致死6E可先到。只在可信当前pending的8/lv1..5/result1开放damage，其他技能/失败/旧水位保持脱敏。
- **4各合法等级仍为effect4持续状态**。`GetSuccessRateByStun@0804de60..0804de6a`返回基础100且不读level；共同修正/随机/抵挡仍存在，不能声称必成功。本级相邻MP扣费＋匹配99(1)确认；所有4尾不解释、不造HP变化、不等45开始。持续用本级表，旧槽expiry覆盖规则不变；成功不保证完整刷新时长。
- 99无level/request_id。发送时冻结本人4A与可信profile的level，后续MP/capture/CD/收据均用该值。9A虽带level，目前远端仍diagnostic，本批不宣称远端或本人9A确认已支持。
- 45仍按skill4结束当前代观察，无level字段；`complete:false`永久保留，新连接/空列表是未知，不由duration计时器清状态。既有45 parser不用按级分叉。
- 2..8在无MP/成功时拒绝，已有证据则冲突；0/9/14及未知继续既有保守恢复，失败尾不读。0/1/14共享CD取冻结本级coolTime。不自动重试、退款或新entry补旧ACK，不逐等级追稀有随机样本。

## 原表现边界

`0041aab7..0041aafa`按skill/level取script；`0041acc2..0041ace7`仅8lv5附加spl175。下表只核SCT差异，不继续展开AN/INA或三组视觉研究。

|等级组|已核SCT资源/声音|界限|
|---|---|---|
|8 lv1–2|spl170/171，3 active槽，ef002，sound85/86/87|槽数、attach/trigger/动作不同，不能播lv5双特效|
|8 lv3–4|spl172/173，2 active槽，ef011/010，sound86/87|不能只换lv5资源号假定时序|
|8 lv5|spl174+175，ef021/020，sound94/0|复用T735纠正后的attach2及双pass|
|4 lv1–2 / 3–4 / 5–6|ef150/151、160/161、170/171；均sound92/93|两个active槽均attach2、action0/1；不声称渲染已验|

4共同创建/result模式窗口`0041aeaa..0041af1a`复用，result14不得渲染为成功昏迷。现`FireballPresentation`及资源包保留lv5守卫，不能删守卫误播低级。第一批可交付正常面板、权威伤害/状态与恢复并标“原动画部分支持”；低级时序/混合/音轨/Windows对照留欠项，不阻塞协议可用范围。

## 可信provider与精确改动面

**沿现有两条内部读取点扩展，无需另一套发送/pending。** 当前 `Standalone._fireball_profile()`→`fireball_profiles.profile()`与`_monster_stun_profile()`→`monster_stun_profiles.profile()`分别固定8lv5/4lv6；并不存在已可直接读取8/4全等级的统一provider。`skill_family_profiles.py`“静态候选→命名字段/唯一性校验→可信能力”的结构可参考，但其1/2/3/7自用集合不能直接当4/8能力。

root可将两provider改为内部真实已学level查核准集合（如`profile(level)`），返回副本或None，仍沿原两个capability key和API。每个key只给本人当前等级一个profile；静态11行候选与当前核准集合分开。HTTP expected/SCT不能充可信配置；旧无参provider若保留兼容，只代表旧固定级，不能当低级fallback。

|位置|现硬编码与最小变更|
|---|---|
|gateway/fireball_profiles.py、monster_stun_profiles.py|固定返回5/6级，改内部level→已核精确参数，保留逐行证据出处|
|fireball_session.py、monster_stun_session.py|PROFILE全体相等、已学/expected固定5/6、MP/距离/CD读取改经provider严格族校验的当前profile；写锁重验并随operation冻结|
|fireball_intent.py、monster_stun_intent.py|before_mp下限65/90、相邻扣费65/90、public level5/6及cost改内部冻结profile；两种不同成功语义不合并|
|skill_cast.fireball_damage_alarm、skill_packet_capture.skill_capture|严格int level5白名单改1..5；仍只接受当前pending可信level，普通parser/失败脱敏不变|
|FireballSession.fireball_capture_level、observe_skill_alarm|return5、`==5`、codec实参5、skill_damage level5、CD常量改冻结level/profile；保留投影一次、致死不撤pending|
|MonsterStunSession.observe_skill_alarm / MonsterSkillObservations.observe_success|observe_success(6)、level!=6改严格1..6；45仍按skill4清观察，complete永false|
|web/fireball-ui.js、monster-stun-ui.js|capability常量、learned、receipt level/cost、confirm expected、MP/CD/持续说明用当前能力；预览冻结level，升级使草稿失效，旧收据用自身level|
|web/fireball-presentation.js及lv5资源包|保持仅lv5，不因协议扩级误播旧资源|
|root正常I面板/快捷栏接线|保留endpoint与共享busy；检查静态5级/6级标题、能力门禁，以真实已学级判断入口|

关键是结果使用**操作中冻结profile**，而非到包时重新读当前等级；新4A/升级/切图/恢复不得把旧扣费和CD按新级解释。完整资产/技能前像、received_ms诊断排除、目标权威字段、真实位置和归属守卫均保留。98本身无level，两个sender无需改任意skill encoder。

## 当前配置与真实验收前置

现provider引用的历史根配置：8lv5 `docs/evidence/t726-fireball-config-01.json` SHA256 `73e3213ee021acff52ffb9bce92026ac40dbd47cfffa631ba2ed30449805612a`；4lv6 `docs/evidence/t739-monster-stun-config-01.json` SHA256 `224e7f663f84e2c846c4d6accab9ff9339e200beabcef65e5ea6e801e7fb5655`。不是本任务新核，更不证明运行内存不漂移。**8lv1..4、4lv1..5部署值全部未核。**

root后续一次有界读取两族11行即可，复用现两个check_*_configuration工具的20数字schema：data八字段、property六字段、两mask长度/精确binary比较、两唯一键count。限定8/1..5、4/1..6并排序，验证完整11键集合及逐键count1、每skill property唯一、maxLevel准确；缺失/NULL/重复/漂移fail closed，差异关闭相关项。不要LIMIT11隐藏重复，不查账号表、不改库；SQL一致也不等于运行内存/实际施法。本任务未执行查询或新增配置工具。

实现一批覆盖11级；离线验证全部参数的扣费/CD边界，重点补等级变化、跨级旧收据、99缺level的上下文/capture脱敏，复用原业务守卫专项，不为每级派生驱动。实际低级必须有正常可得且本人真实已学该级的角色、fresh4A/MP/目标/位置/资产前像；不能最高级角色伪填低级、降技能/改DB/GM。没有合法低级角色只阻塞低级真实验收，不阻塞实现。

每族首个合法低级代表走正常入口单次：8见本级MP+99并一次投影服务器damage，4见本级MP+99和45结束；按共享工具恢复、旧ACK不补。最高级T728/T742证据复用，随机0/14/拒绝/致死/覆盖/未决切点与原表现继续欠项；不重做每级完整经济全套，不标完整复现。

## 可复现证据与独有产物

仓库根 `python3 -B var/t749/probe.py`只读原件并输出JSON。`var/t749/source.json` SHA256 **50a4ce9c185731af066cb05b479c783b60adc7d7fdf5a9ec4e549c9e850ad5e8**，含11行hex/hash/offset、2property、13SCT原文/hash、6机器码窄窗/反汇编/hash。四原件及四技能表全文件hash已匹配；无模拟实服成功。新增窄窗正是上述两个fireball公式、stun基础公式、client脚本选择/火球lv5附加/昏迷模式。

|源|路径或定位；SHA256|
|---|---|
|client|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`；`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|server|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`；`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|client asm|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`；`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|server asm|上列server目录`ZoneServer.asm`；`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|静态表容器|`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`中`/var/lib/mysql/S_Data/`，只读固定四表|
|s_SkillData.MYD|`5d1e9b9d12dd39de495010fcc305ea26f8399567246d8c2ffd408a127dfac9fd`|
|s_SkillProperty.MYD|`412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9`|
|s_SkillData.frm|`9f4bf2563f0bf8269510253dc9993031daaade0ff3ae376fbe3ebc32900c0835`|
|s_SkillProperty.frm|`3cf2b4ec7c827d37cd1ec66daec5b8824086071c7418fdd8fc0e5136dcecdb60`|
|skillinfo.sct|原client目录`data/script/skillinfo.sct`第4/8行；`ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899`|

通用证据沿T045 loader；T722 `0807cc06→0807d229→0807d286`伤害、`0807c677→0807ca02`MP、`0041ab28..0041ab55`怪物扣血；T734 `0807ae27`效果槽、`080c2da0`45结束、`0040d4f3..0040d54b`按skill清状态；T735 SCT字段/attach纠错。根核`t722-root-verification.json`、`t734-t735-root-source-check.json`复用，不重复全部窗口研究。

独有var仅`probe.py`、`source.json`。root里程碑先连两文档归档再清理；JSON含新增原字节，临时server消失也可读证据。不建任务树/分支，不提交，无进程/连接遗留，交付后停止。
