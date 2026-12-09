# T984 · 主人27→普通怪，追加26有限候选

基线 `bad77dfc`，2026-12-09。仅只读原源研究。祖先、repo/docs/gateway及资料树未发现适用AGENTS.md；已读CONTRACTS当前索引、T959互斥报告、T976原源定位及指定monster实现。只在`/private/tmp/t984-exclusive`写交付；未读连接配置/凭据，未网络、执行SQL、浏览器、进程检查或实服。root独占账号；历史行不是fresh授权。

**结论：27可走原普通怪目标施放与槽12存储，但这份原服务的怪物普通攻击/移动路径不消费槽12，不能交付成“冰封使普通怪减攻速”。26确有槽11→怪物移动预算消费，却是异常的累计加法/字节截断，并非可承诺的固定减速。两者positive2成功后的共同XHERO刷新路径还缺目标kind门。本任务不把任一项授权为正常实服下一机制，也不把有限证据扩大成“所有运行版本/所有路径永久不可用”。**

## 27 精确配置与历史

原Property offset1172、44B，完整值：`skillIndex27,name冰封术,targetClass t0000001,pkTargetClass t0001111,targetRangeClass0,positiveEffect2,effectIndex12,effectingStat0,maxLevel3,upgradeType2,rquireUpdateType0,learningGold15000,learningSP0`。**upgradeType是2，不能套28的3。**

|等级|Data offset|MP|距离/范围|累计SP|名义持续ms|共享CD ms|
|---|---:|---:|---|---:|---:|---:|
|1|2080|50|8/0|18|4000|6000|
|2|2096|60|8/0|39|5000|7000|
|3|2112|70|8/0|63|6000|8000|

原Data按`<6BHII`逐行独立解出；SP是累计分配门槛，不是施放消耗。T928 actual02 `steps[11].state.world.skills`、epoch539、完整历史列表恰有`{skill:27,level:3,allocated_sp:63}`。当前是否仍已学/等级/MP须root fresh完整唯一行核对；不重学、不分点，不把历史当许可。

原skillinfo.sct行27：三级脚本280/281/282，描述“使对方在一定时间内的攻击速度减慢”。脚本描述不是服务端效果证明；未扩资源/音画研究。

普通关系6可选：GetBattleRelation在kind4走6，普通mask第6位为1；本人0、自宠1/2位为0。PK mask虽还开放3..5，本任务不扩角色/宠物/PK。目标仍须同zone当前存活普通怪、索引0..1023、同resource/entry_generation。`XMOB::chkPrecondSkillToBeApplied@80c10c0`也检查存在/非死亡及物种标志高位；不能仅按mask认为所有怪都能受术。现4/9/10选择/最后write gate的存活、距离、碰撞、当前静止目标、当前主人motion proof与entry屏障可作为有限保守门复用。

## 27 持续槽、互斥与实际消费

`ApplySkillEffectiveTime@807acb0`首先按target kind分支：kind3→807adc0（其中effect12/13互斥）；**kind4→807ae27直接按怪物槽寻址→807ad26共同存储，没有12/13互斥判断**。怪物基址`zone+0x10e410+id*0x524`，效果基址为XMOB+0x234，stride16；12 active/expiry/value在+0x2f4/+0x2f8/+0x2fc。26槽11在+0x2e4/+0x2e8/+0x2ec。

共同同槽规则807ad71–807adbf：候选expiry=当前服务器tick+duration；旧expiry更晚则返回false且不覆盖，其他情况写active、skill、ratio、level、effect。**27仍可能99成功但未刷新全时长。不能从普通怪部分观察缺席推断空槽，也不能照本人28要求怪物complete66的12/13空槽。** 现怪物公开状态明确`complete:false`，不具备完整效果快照。部分状态仅能说观察到成功/结束；首次使用同代未观察过27的目标也不是“证明槽12为空”。

27专属成功基函数`804dfc0`返回100；effect函数`804e300`计算`float32(0.20000000298023224)*level`，存float32后约0.2/0.4/0.6。这证明存储ratio，不证明每类实体消费它。角色路径`XHERO::Refresh@80b2b29–80b2b94`确实读12并增加攻击间隔，但普通怪不是XHERO。

本次归档了**完整**`XMOB::ComAttack@80c3db0–80c4730`和`XMOB::Com@80c7100–80c75ca`，不是只搜一个缺失偏移：

- 普通攻击阈值在80c420b–80c4333依次把基础`+0x4f0`交给槽7(+2a4)、槽8(+2b4)、槽13(+304)的CallPESkill；以结果同当前tick减`+4ec`比较。此链没有槽12(+2f4)。
- Com主循环只测试槽11以修改移动预算；死亡/槽4进入停止分支。正常分支进入路径移动、随机移动和ComAttack。这里也没有槽12或调用XHERO::Refresh。
- 12可被通用expiry扫描发现并发结束45；“能过期”不是“曾减速”。

因此对这份固定原源、普通怪这两条运行路径，**27没有产生预期减攻速，也没有冻结/停止或移动减速**。不应把原名“冰封”做成停怪、不应沿4的昏迷表现宣称停止、不应套10 effect7的延长攻击间隔。尚未静态证明所有可能非常规路径或当前进程行为；没有实服结果。

## 两技能共同98/99/45、无伤害与失败语义

请求严格11B：`98 03 <skill:u8> 04 <monsterID:u16LE> 00 00 00 00 00`，27是1b、26是1a。原客户端常规sender会带对象/主人尾，服务98 handler对kind4跳过角色私有尾验证；现monster零尾发送策略可沿用。无level/effect/duration/坐标/伤害字段，不允许HTTP注入原包/尾或任意skill。

99严格8B：`99 packed:u16 result:u8 skill:u16 opaque:u16`，packed须caster3、target4、冻结id，skill精确27或26。9A广播有level但不是本人ACK。数值尾不是伤害、速度、剩余时长或CD。原完整公式初始化未为26/27覆盖damage和positive函数：二者默认−1在共同CallSkill分别归零；positive默认置内部bool，但**不会造出1点伤害**（只有返回恰0的另一路才归1）。single target的`positiveEffect!=0`最终在807cc6f直接跳MP收尾，不进零伤害ApplyDamage。故27/26这条精确路径无即时HP伤害，不能借9/10伤害或其杀怪验收；也不据此承诺怪物绝不由其它行为攻击。

成功收据可沿现monster **相邻本人BD/BC stat11成本下降 + 匹配99(1)** 两证；自然MP回复推进基准，不用净差凑成本；单独99不确认扣费。请求、旧包、同id复用、目标移除/重入仍需共享锁/单pending/真实write/RX屏障/唯一请求与历史去重。即使之后结束45到达再晚MP确认，也只能完成历史收据，不能重开观察。

**不要等怪45开始**：807c88a–807c8d5只对target kind3发开始45。怪物终止来自`XMOB::ComSkillEffectTime@80c2da0–80c2f67`：`45 04 <id:u16> 01 <count> [skill:u8,effect:u8]...`，到期清active/skill/expiry，广播范围内客户端。27行应27/12、26行应26/11；字段没有caster/level/剩余时间。6A/6C重建实体会丢旧部分观察；现路径没有普通怪完整效果快照，不以新66补怪物旧效果/ACK。

公共随机和结果要分清：

- 26/27基成功率均100；共同CallSkill先GetRandom(100)，可能用施法者字段+5e非零对基成功率乘百分比截断，且另读+42的保底比较。result0发生在MP扣除之前，但共享CD已在807cee7写入。不能把“基100”概括为每次必成。
- BreakSkillBlock基函数默认100；因为这两项positiveEffect=2，它明确跳过positive0的目标阻挡值减法，再以rate>GetRandom(100)判断。因此**不能套4/9/10的抗性率或把14说成已知常见概率**；默认100正常随机域下该分支不失败。通用false分支807cdd0仍定义result14/不施加效果，之后MP收尾。若实际收到14，保留raw/扣MP事实并保守未确认，不猜退款或自动重试。
- 2..8等守卫拒绝、9恢复与未知结果沿现保守分类；不从静态路径制造真实样本。nominal 4/5/6秒不是本地结束计时授权。

## positive2 普通怪成功后的刷新异常（两者共同）

`XHERO::UseSkill`完整窗口80b39a0–80b3c69已归档。入口esi保存target kind，edi保存target id；kind4在80b3bd5正确获取XMOB信息，CallSkill返回1后却统一跳80b3c27：读取skillProperty+0x28等于2，接着**只以edi目标ID乘0x1da90索引全局XHERO表，加0x6c，调用XHERO::Refresh和SendRefreshSTS**，没有target kind3检查或kind4专路。

这不是怪物速度/属性权威刷新。单账号也不能假定怪id恰是本人entity来“修正”，不能用客户端绕过；该固定原路径可能对同数字id的英雄槽执行刷新。未验证当前runtime是否同源/已补丁、对未使用英雄槽的表现或任何实际副作用，不宣称已崩溃/改了存档。**仅复制4/9/10前端并放开27/26不能消除这一原服务缺口。** 此处是停止正常实服候选的具体证据，而非因未知就笼统判不可用。

## 追加检查：26 荆棘术

root在27消费结论后明确追加，仅研究26，不扩其它技能。原Property offset1128、44B：`26,荆棘术,t0000001,t0001111,targetRangeClass0,positiveEffect2,effect11,effectingStat0,maxLevel2,upgradeType3,rquireUpdateType0,learningGold15000,learningSP0`。

|等级|Data offset|MP|距离/范围|累计SP|名义持续ms|共享CD ms|
|---|---:|---:|---|---:|---:|---:|
|1|2048|50|8/0|30|4000|6000|
|2|2064|70|8/0|65|6000|8000|

同一epoch539历史完整列表仅一行`{skill:26,level:2,allocated_sp:65}`，不是fresh许可。原script270/271，描述移动速度减慢；未提取表现。kind4直接槽11存储，所以**不套本人29的11/14抵消门**。同槽覆盖、MP/99双证、45结束与共享限制同上。

26 effect函数804e2e0=level×0.25（精确二进制常量），即0.25/0.5；默认CallPESkill是乘基值并截断。XMOB::Com的真实链：

1. 80c710e先把当前移动字节`B=XMOB[+4d4]`读到bx；以embedded XHENCH_INFO+4调用IsEffect(11)，它读到正确expiry+2e8并核服务器tick。
2. 活跃分支80c7528读取槽11和**word[+52]**传给CallPESkill；+52在Create@80c3088同时被复制给普通攻击间隔+4f0，并非byte移动基值+50。
3. 80c7587仅取返回al，80c758b做`ebx += eax`，80c7138把bl写回+4d4。局部精确式为`Bnext=(B+(trunc(word52*ratio)&255))&255`，每次Com活跃都会再做；零增量也可能，无固定“减少25%/50%”保证。
4. ComPathMover@80c4b8c–80c4bab把该byte预算与余量累加，达到路径段成本即推进；加预算一般加快推进，但这里存在byte回绕，不能把全过程简单说“加速”。
5. 到期ComSkillEffectTime只清槽/发45，不把+4d4恢复默认；不活跃的下次Com沿当前byte保留。新Move/部分重新发起路径会从byte+50重置+4d4。不能用45、本地6秒或预计倍率替服务器恢复预算。

这是原源确实消费11的证据，也是其行为与描述不符的证据。**26当前不具备“正常固定减速普通怪”的可玩合同；应保留为原行为疑点，而非替它补一个理想化客户端减速。**

怪物位置、速度、停止的权威包是**0x78**，不是主人0x75/BC：`78 packedKindID:u16 budget:u8 Cx Cy Tx Ty tick:u32`共12B；Stop写C=T并带当前预算。普通6A/6C入图记录只含5位预算，78含完整byte。现`entry.entity_motion`与standalone78已接受原byte预算。26 Com改+4d4处不主动发78，首次move可先从+50重置并发包，后续内部累计未逐tick广播；不能假定每次服务内部变化已有客户端权威更新，亦不能由99/45合成78。27不触发停止，26不是槽4停止；不把恰好收到的普通移动/死亡停止归因为冰封/荆棘。

## 最小实现边界、只读查询与停止点

若将来针对**明确接受原行为且已解决/排除positive2错误刷新路由的环境**实施，最小请求/收据改动可复用4/9/10框架：独立owner_ice或owner_thorn精确profile+当前配置verified provider；固定wrapper/kind/API与技能白名单；共享两证intent；明确1..3或1..2等级；MonsterSkillObservations独立精确skill及45槽匹配；正常I/F1预览/取消零98/唯一确认。不能只扩monster_stun_profiles而继承其已核pin；不能把原候选当verified。无需新增网络格式或另一套锁/session。

但**原功能层不能直接复用4的停止或10的减攻速**。27最多是施放/部分槽观察合同；26原预算行为另有缺口。当前不建议开放两者按钮或实服首次施放；没有repo实现，更无当前部署许可。

`source.json.deployment_queries['27']`与`['26']`各提供完整未执行25列SELECT和原expected：仅固定S_Data两表；27恰3行/总COUNT3/LIMIT4，26恰2行/总COUNT2/LIMIT3；每级COUNT1、Property COUNT1；mask长度8且BINARY精确；NULL转−1。25列顺序与T959一致，学习价格与upgradeType按各自原值。禁止仅LIMIT maxLevel掩盖额外行；DB一致仍不证明进程、fresh已学或实服。查询不是学习/分配请求，不含账号字段。

最少尚缺：①当前服务执行路径是否确为本pin、positive2普通怪后的目标刷新路由是否另有部署修正；②若目标确要27减攻速，需有当前怪物槽12消费的正面证据；若要26正常减速，需有可解释且权威可同步的当前预算计算/恢复证据。它们不能靠SQL配置核同或客户端合成补足。之后才是root当前配置、fresh本人/目标/资产与唯一实服验收。这里不请求改DB规则/服务器补丁、不转研究更多图或其它技能；有限研究到此停止。

## 复现

`python3 -B /private/tmp/t984-exclusive/probe.py`重读四原源SHA、固定镜像内四技能表、两脚本行、35个有限机器码窗口及asm绝对行号，并与source原内容相等核验。公共实现引用漂移单独列working_reference_drift；不据root后续更改反写原证据。512种合成99、两种怪45结束和78字节预算仅验证既有codec，不冒充26/27产品模型或实服。

原服务ELF SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；原ASM SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。其余源、块hex/hash/行号、原expected和交付SHA见source/manifest。所有交付都在指定tmp目录，资料与repo只读。
