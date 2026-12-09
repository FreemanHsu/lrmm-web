# T975 有限只读原证结论

范围：只读 T970、T969、T960 report/source、当前相关 gateway 文件及 T960 已 pin 原 ZoneServer.asm。未修改仓库、未实服/网络/浏览器/SQL/账号/进程/配置操作。主库参考基线由 root 指定 1c13a2a6；未自行切分支。原 ASM SHA256=dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea，与 T960 source.json 一致。本任务没有执行原二进制。

## 结论

1. 原1707服务器没有要求被施法怪物停止移动。主人→kind4 使用目标存在/存活/资源属性、关系、同图、射线、处理98时两实体 current 的范围等条件；移动本身不是拒绝条件。这是服务器接口的有限静态结论，不宣称已经做过原客户端UI或移动怪实服成功。
2. XMOB 的固定T native单段确实使用与XHERO相同的递减score。因此可推导“两个固定报告段均未换目标”的8格几何充分条件，包括主人也移动。
3. 但当前已收到的6C/78无法证明怪物仍在该段，更无法排除AI已经排队/生效但78尚未收到的新目标。故当前C/T + 本地接收代次 + 最终写门重验，不能升级为“98服务器执行时必定8格内”的充分条件。T970主人受自己命令代次管控；怪物AI没有相同的可控意图/确认边界。保留服务器结果处理的候选尝试策略是另一种产品语义，不能冒称严格几何授权已证明。

## 原目标检查与坐标

- XHERO::UseSkill@080b39a0，kind4分支080b3bd5–080b3c22：id<=1023，怪物存在字节+4非零、状态+2e不为1，取XMOB::GetCreatureBaseInfo；没有读moving+4c8。
- XMOB::chkPrecondSkillToBeApplied@080c10c0–080c10f8：+4存在、+2e死亡，失败7；资源+12索引0x825cffc + resource*0x98的0x80位非零返回5，否则1。完整函数不检查+4c8/+4c9/C==T。
- CSkillDriver::GetCreatureInfo@0807a460：主人0807a532–0807a545取client+8a/+8b=hero+1e/+1f。怪物0807a642–0807a665取zone+mobIndex*0x524+10e8db/c，减mob基址10e410得XMOB+4cb/+4cc，正是current，非target+4cd/e。
- CallSkill@0807bb70的kind4目标前置入口0807cf74（完整函数已提取）进入上述chkPrecondSkillToBeApplied；原主链及前置已由T960/T709/T722建立。本次检查没有发现移动门，不能由此绕过其它前置。

## 算法相同处与差异

XMOB::ComPathFinder@080c4e40：080c4eb9–080c4ee6计算baseScore；D<=1用D，D>1用D+|dx|+|dy|；080c4f7c–080c4f9c候选同式；080c5020调用GetBlock(type=2)，080c5029–080c5030要求candidateScore<baseScore。方向2/6阈值64（080c524c），其余32（080c50e2）。与XHERO::ComPathFinder@080a27d0的评分/严格递减性质相同，但不是同一函数或完全相同碰撞模型：怪物GetBlock第三参数2，主人原finder传0。GetBlock@080bf730索引type*3的阻挡计数双字节。现gateway flags不能自动宣称覆盖怪物type2全部阻挡；不过只删候选不会破坏固定T评分界。

XMOB::ComPathMover@080c4b60：080c4bc9–080c4be3将next(+4d1/2)写current(+4cb/c)；current==target抵达时080c4d1e–080c4d46只清运动状态，并不要求发停止78。Stop@080c2ca0同样在C==T时跳过78。deadline来自tick，不是到达截止保证。

对每个固定段i定义保守集合Ei：静止为{Ci}；相邻非静止为{Ci,Ti}；长段S_i=D(Ci,Ti)+|dx|+|dy|，B_i=floor(S_i/2)，Ei为以Ti为中心半径Bi的闭Chebyshev正方形。C/T端点检查仍保留，整个集合应在图内，owner继续沿T969 attrs<100边界。

两边同时移动的纯几何充分条件是max(D(p,q):p∈E_owner,q∈E_monster)<=8。两个长段可用D(T_owner,T_monster)+B_owner+B_monster<=8；相邻段应逐端点与对方集合检查，避免把“相邻只C/T”错误变成一条确定路径。静止owner退化为原reported_near形式。该数学式不含时钟/arrival，不改C/T，且仅在两边T保持不变时成立。

## AI改目标与包信息缺口（决定不能直接授信）

- XMOB::ComAttack@080c3db0会读取角色/宠当前位置（例如080c4588–080c4599读client+8a/b），按距离/攻击范围，经xReturnTargetXY@080c409c和CanGoCloser@080c40d3选择新运动终点。
- 已移动时080c4107–080c4127设置+4c9=1，写queued目标+4cf/+4d0，然后直接返回；这段没有发78。Move@080c2b70的080c2b93–080c2ba5也有相同静默排队机制。
- 下一次推进到下一格后，ComPathMover@080c4bfc–080c4cf8清moving以允许切段；080c4c76读取queued目标，080c4d62–080c4d96切target并清queued，080c4de5生成78、080c4e29广播。新段的score相对新T，旧包络不再约束。
- XMOB::Com@080c7100在080c75aa–080c75bd依次finder/mover，然后回080c7459继续随机移动/080c746a ComAttack。移动中的怪也会进入攻击AI，不可假设“只在原T到达后才重选”。随机游走ComRandomMove@080c4730在停止后还能再选新目标，不能把一次正常到达当永久停驻。
- MakeMovingMobPacket@080ce890（6C）只输出current+4cb/c、target+4cd/e、tick+4e0等状态；没有queued位/queued目标或命令代次。MakeCreatureMovePacket@080ce5e0（78）结构是kind/id、budget、C、T、tick；也没有queued信息。
- gateway/entry.py:74 entity_entry、:99 entity_motion忠实解析上述C/T/tick（字段名deadline）；gateway/standalone.py:617–632给6A/B/C加entry_generation，78更新同一实体。没有服务器运动命令generation。客户端自增receive revision可以撤销“已收到的变化”，不能观察尚未发出的queued意图或在途78；A→B→A仅按前像相等也可能遗漏本地观察变化，需要本地单调revision，但加此revision仍不能弥补服务端未知未来。

## 范围、射线与attrs

- CallSkill 0807c16e–0807c182同图检查，失败8；0807c271调用CheckSkillEnabledMap，false同样8。
- CheckSkillEnabledMap@0807a7c0的主人/宠分支0807a820–0807a865调用XMAP::IsPossibilityAttack@080bfad0并采用其返回值。
- IsPossibilityAttack沿实际两current连线采样，080bfb99、080bfc49、同点080bfc7e检查格属性word@map + x*0xc00 + y*12 +0x1a是否等于1；等于1阻挡。不是普通寻路可达。attrs<100仍允许1，所以T969 attrs门不是射线证明。
- 0807c2a9调用Chebyshev距离，0807c2b2–0807c2ba超技能range返回3；前述拒绝均在共享CD写入前。4/9/10固定range8沿现合同；不扩其它技能。
- XMAP::SetAttribute@080bf800把属性写同一word，080bf81f–080bf829仅在signed attr>100时增加type2怪物阻挡计数。现网关要求attrs<100比此阈值更保守，不能称“所有>=100都是服务器技能拒绝”。主人attrs出口约束与技能射线=1约束是不同用途。
- 即使双包络几何通过，也不保证图/射线/关系/资源属性/MP/共享CD/效果判定通过。最终仍需原99/MP与拒绝/未知语义，不能宣告施法成功。

## 最少缺什么

不是再补一个finder函数就够：本次已找到原finder、mover、AI排队及两种包编码，且包中缺queued已是正面证据。若要严格98执行时的8格保证，至少需要一个能将当前怪物运动代次（含queued或排除queued）、服务器推进/换段与后续98消费绑定的协议观察或同步屏障；或已证明该具体怪物在整个未知间隔的全部AI可达集合仍位于8格。现6C/78、tick、local reached、sleep、最终write gate均未提供此性质。不得声称已有该包；本任务未发现或发明查询协议。

如只允许“当前已报告固定段包络内可发起一次尝试，服务器负责最新判定”，则可另立明确语义和测试做工程变更，但这不等价于T970主人命令代次充分条件；本任务不提出绕过现授权门或执行修改。

## 提取产物

/private/tmp/t975-exclusive/source.json列出原ASM路径、SHA256、18个完整函数摘录的路径/hash/原始行号；同目录080*.asm为这些只读提取结果。report.md为本报告。无仓库提交或代码变更。

## root追加：原客户端有限选择/发送链

补查的原client EXE SHA256=666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a；原反汇编 /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt SHA256=baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e，均与T709/T722既有pin吻合。只读文件，没有启动客户端或走UI。

- 怪物容器由已有kind4结果链0041ab03–0041ab25定位到0x19ec178/0x19ec17c（T722同一窗口）。鼠标目标扫描00434ba0–00434c52遍历该容器，调用451180做精灵命中测试，唯一随后目标状态排除是00434c25的byte[monster+108]==1。命中即把怪物指针写选择对象+30。这里没有C==T、moving或8格检查。
- 精灵命中451180–4511f6读actor+30/+34的当前绘制位置，减相机偏移8bc6b0/4，按step/action/direction调用45a570做精灵像素命中；不是主人—怪物技能距离。该路径不读取怪物运动终点作选取距离。45a570内部仅据传入精灵帧/命中坐标作矩形/像素判断，没有实体运动状态参数。
- 当前输入循环434ee0的00434f82选取→00434fb7判断技能模式→00434fc3调用433570；433570在点击状态/技能模式满足时4335a3进入433340。433340从选择对象+30取目标；主人技能要求已学/资源有效，然后433454调用424e90检查关系mask（目标+48类型及identity；怪物对应第三类，分支424edb或424fa6取mask）。随后PVP专用检查只针对目标+48为1/2；怪物路径直达43350b，433533调用41cbc0。
- 41cbc0–41cd32只有全局状态byte[8919d8]==2的提示早退；否则写98、caster3、skill、目标+2c kind/+28 id、identity，再在41ccf2调用4141e0。整个已核选中目标→技能发送链没有两实体距离计算，没有target moving拒绝，也不先Stop目标。
- 因而可以作有限肯定：原正常已选怪物技能请求路径不以怪物运动为拒绝条件；运动中的可命中、可选且关系/全局状态满足的怪可以发起98。**在该已核客户端路径，“范围用哪个坐标”答案是没有施法范围检查；鼠标命中用本地当前绘制坐标，真正技能范围由服务器GetCreatureInfo读取双方current再判。** 未声称所有UI入口或任意状态均可施放，也未作Windows动态验收。
- “按原客户端允许发起一次请求，服务器用最新current最终成功/拒绝”与“从已收6C/78保证98执行时必定在8格内”是不同契约：前者本次有原两端静态支持；后者仍被AI未报告queued/新段与网络在途边界阻断。不能把前者包装成后者。

新增8个client-*.asm有限窗口，路径/范围/hash均写入source.json。没有扩大实现、技能或实服范围。
