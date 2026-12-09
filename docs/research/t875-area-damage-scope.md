# T875 · 爆裂火焰13两级群体伤害有限契约

2026-12-09；受托基线ba9f946，共享代码只读。已读CURRENT、CONTRACTS、FEATURES C04、T773、T859及其源码归档、现area_skill/area_heal_codec/fireball_intent。仅新增本研究、独占任务及var/t875；无网络/API/SQL/Chrome/实服/凭据/进程/共享缓存操作、无提交。**静态证据已足够立即实施13/lv1–2普通怪物中心、一次98及实际95多个目标伤害；当前DB、fresh持有和真实13结果尚未核。新增的随机失败必须在本批实现为明确终态。** 不扩全部技能，不等待全量特效。

## 精确profile与最小当前配置核查

原skillinfo13：`13 爆裂火焰 2 230 231 -1 -1 -1 -1 -1 0 0 0 1 1 0 0 0 0 1 指定区域内使用的喷火攻击技能`。客户端目标仍是实体，不从说明推导空地坐标施法。

|skill_index|level|consumedMp|maxTargetDistance|targetRange|requireSP|continuityTime|coolTime|
|---:|---:|---:|---:|---:|---:|---:|---:|
|13|1|70|8|4|15|0|6000|
|13|2|100|8|4|45|0|4500|

property：`skillIndex13,targetRangeClass1,positiveEffect0,effectIndex0,effectingStat10,maxLevel2,targetClass='t0000001',pkTargetClass='t0000111'`。静态MYD data两16B offset960/976；property offset544/48B，type03/payload43/padding1，零位图0c02省略positiveEffect/effectIndex/learningSP。原data字节分别`ff0d014608040f000000000070170000`、`ff0d026408042d000000000094110000`。不沿12猜13lv2冷却；原spl230头部continuity45与服务器data0不同，以已核服务器规则为准，不创建45状态或持续伤害。

root当前DB最小查询复用既有20字段schema：8个data数、6个property数、两个mask的LENGTH与BINARY相等、data键COUNT、property键COUNT；每级唯一、NULL失败、LIMIT2。只查13的1/2级与property13，不查账户/存档或全表。预期两行：

```json
[13,1,70,8,4,15,0,6000,13,1,0,0,10,2,8,1,8,1,1,1]
[13,2,100,8,4,45,0,4500,13,1,0,0,10,2,8,1,8,1,1,1]
```

`tests/fixtures/entry-packets.json` index8完整4A的第11项13/lv2/allocated_sp45只是历史持有。新会话必须fresh完整4A取当前唯一合法级，profile不可由HTTP选低级；98没有等级字段。

## 只复用已证区域与请求

沿T773/T859：单中心、服务器枚举名单、source/list packed13位、center独立kind/u16，半开`cx−4 ≤ x < cx+4 && cy−4 ≤ y < cy+4`、副目标关系/PK/可受技能检查、中心切比雪夫距≤8和射线。13普通mask只允许怪物关系6；PK mask允许4/5/6，不能因为中心kind4就假设所有服务器行都是怪物。正常入口仅当前普通怪物，不开放PVP/陌生玩家测试。

请求11B：`98 03 0d 04 <monster_id:u16LE> 00 00 00 00 00`。kind4忽略的5B尾规范化为零，不声称原EXE尾必为零；与12自有中心私有身份尾不同。HTTP仅中心`{key,resource,entry_generation}`、epoch/request_id/expected13/currentlevel/mp，不接受坐标、目标数组、raw或自由skill。正常静止/锁/CD/完整状态、写前复核沿现怪物技能门禁，保持服务器最终权威。

95严格`12+6*N`：header source/center/total_result/skill13/level1或2/N；每行`raw_result:u8,packed:u16,value:u16,repeated_result:u8`，末结果必须相同。按本次冻结source/center/level归属，不要求中心一定在名单、不造100上限、不补名单外对象。已知空列表仍可耗MP并95总1。

## 13真实增量：随机失败、伤害与失败行

成功公式13调度`804d4d3→GetSuccessRateByHolyfire@804df50`，基础`40+10*level`，即50/60；共同公式`804e650`仍含属性修正和随机，**这不是当前实际成功率或测得概率**。不同于11/12基础100；不能假定这次必成功，不在网页重算随机。

伤害调度`804d5dc`的slot+0x168→`GetDamageByHolyfire@804e100`；原基础式按施法者stats向量word+4和word+6计算`level*(45+3*floor(2*(word2+word3)/9))`，经共同公式转u16。此式只用于解释源，客户端不得用它造伤害或要求所有行同值。共同公式先算一次，再逐目标BreakSkillBlock/ApplyDamage；原14分支还会将共享局部伤害word置0，后续行可受影响，因此绝不能用第一行填充后续行。

**kind4行1的95.value是服务器实际传给XMOB::Damage的施加量，未按目标剩HP夹值；可称“服务器伤害”，不能称净HP减少量。** 原链`807b945–b997→ApplyDamage@807a2a0`，kind4`807a400–a453`返回传入量；`807b52c`存局部−0x10，`807b5e0`入node+0xb，T773 writer`807cff7b`输出u16。怪物`80c6c70–c7c`非致死直接减内存HP，没有BD HP/7B ACK；致死夹0。原客户端95 reader→`41aa80`，行1 monster在`41ab28–ab55`作`max(0,HP−value)`，其余行不扣。这与12名义治疗量且必须另等HP BD不同；13怪物不等HP包，也不能把95只当动画。

|结果|源规则|客户端最小终态/投影|
|---|---|---|
|匹配95总1，行1/14，MP相邻扣70/100|区域已处理；行1按实际value，行14阻挡|confirmed表示施放处理确认；逐行保留实际结果。kind4可信同代行1仅一次扣血，14不扣；空名单显示0对象|
|匹配99(0)，无MP扣费/95矛盾|明确本次随机失败；无区域HP伤害、无MP消耗、无95；CD已写|新增failed/raw_result0/reason random_failure（具体枚举root冻结）；无需强制恢复，不重发，继续共享CD|
|匹配99(2..8)，无成功/扣费矛盾|复用已证前置拒绝|rejected，勿把失败尾作伤害；不猜每个码都是某一UI门禁|
|匹配99(9)|技能无有效等级/状态需同步|unconfirmed及技能恢复，不重发|
|95总非1、行非1/14、99总14、重复身份/矛盾|13固定区域成功路径未证这些正常含义|保守unconfirmed/conflict，保留结果诊断，不能把总1继承到未知行|
|已见扣MP/有效95之后又99(0或2..8)|与正常固定源路径冲突|conflict，恢复不重发，不能称未消费|

99(0)完整控制流：合法caster3走`807c2ce→807cee7`先写主人CD时长`+18b0c`和起点`+1d874`，再`807c317→c35a`；`804e6f2–e70b`公式失败返回0，`807c38b→bca7→bcc8`直接return0，跳过`807c474`名单/逐目标伤害/`807c677→ca02`主人MP/`807c8d5`95。UseSkill`80b3a7d–ad6`将非1返回发99。合法角色/怪物kind排除了`807be53`和`807c12b`针对无效kind的其它0路径；已证角色前置沿T773返回2/4/6/9，怪物前置5/7。匹配99(0)不要求同值MP包来证明失败，也不把环境自然HP/MP改变当本技能消耗；若已观察本操作精确扣费则冲突。

**99失败尾仍未初始化**：UseSkill局部−0xe只作为CallSkill输出指针传入，失败跳过写回；不能把共同公式内部局部−0x10已初始化混同输出指针。99(0/2..9/14/未知)尾全部保持清零脱敏，不返回damage。95记录则逐行明确初始化，1/14的value均有界：14初始value0且不应用伤害；capture可保留已校验13总1的kind4行1伤害和行14零，未知结果行value清零。kind0..3同通用记录也有明确初始化证据，不能称未初始化；但宠/角色ApplyDamage另有减伤分支，首批不扩其HP语义，建议这些行公开value=null、capture该值清零并注明未支持归属，仍保留kind/id/result。未知skill/畸形包不得raw dump。首次实服14及混合行仍是欠项；原14负向阻挡主要宠物分支，不因存在代码就保证普通怪物能抽到14。

## 死亡、归属、取消和恢复

`XMOB::Damage@80c6c00`非致死返回，致死先status1/HP0，必要78停止移动，再`80c6dbd`构造6E/`80c6e01`广播，随后ProcDeath（经验/掉落等），才返回区域循环，全部处理后才主人MP和95。因此**中心或副目标同代6E死亡先到不能取消pending，也不是施法成功证据**；死亡可能另有来源。继续等待MP+95，已有HP0不再减成负数；6E仍是死亡状态权威，不凭95预测掉落/经验/战利品。

发送时冻结当前可见怪物`key/resource/entry_generation`映射，接收实际95行时只绑定同world/epoch、同代、同resource的现存对象。6E保留同代，不要求95到达时所有目标仍存活；当前世界仍保留的同代死亡对象HP0可绑定。6D移除/6A重入或resource变化失去归属，不把旧伤害扣新怪。中心移除/换代可关闭为unconfirmed；副目标失去归属仅保留服务器结果与target=null，不制造实体或把它当失败。没有冻结的非怪物/新出现/远端行仅报告，不从value写自有宠/角色HP，不要求收集那些owner的BD。

即时正常95行1可在严格当前pending上下文中按原序一次投影（不等动画/HTTP，MP随后补确认）；公共收据终态重复、重复95、恢复snapshot/history不得再次扣HP。重复相同95幂等；同pending不同名单或value须conflict，不覆盖第一证据。若只收95未收MP，真实伤害观察仍保留而施放收据未确认，不回滚权威投影。不要由纯意图/UI直接写world。

预览/取消零POST，发送后没有13撤销包、不能撤销服务器伤害或退费。普通停止攻击72不是技能撤回。未知发送/断线/超时只恢复，不重发；新入图快照/新怪HP不补旧ACK。随机失败是已决失败，恢复不得重发或把它改成未决；保留失败receipt和共享CD。正常恢复/退出核本人MP、技能、GP、背包、装备、口袋/活动宠，战斗带来的权威经验/掉落/HP变化单独列明，不能用“所有数值不变”否定合法战斗。

## 可立即实现的最小接口

可信profile：`{skill:13,level:1|2,target:'monster',mp_cost:70|100,max_distance:8,target_range:4,cooldown_ms:6000|4500,duration_ms:0}`。独立固定provider、codec、纯AreaDamage、会话、AreaDamageUI；复用已有共享锁/CD/恢复/RX水位，无通用任意skill发送，不改11/12语义。POST `/api/skill/area-damage` 沿area-stun的epoch/request_id/expected/target。正常I/F栏选13→地图当前怪中心→预览（不列虚构命中名单）→取消或确认→实际各目标伤害/抵挡/未归属，以及明确随机失败文字与冷却。

纯状态建议`kind:'area_damage',skill13,level,target,expected:{mp,cost},status,mp_observed,area_observed,results,raw_result?`；行保留`kind/id/raw_result/value`及会话赋的`target:null|冻结怪身份`、`death_observed`（仅观察不归因）/`damage_applied`（只标本地一次投影，不当实服额外ACK）。匹配source/center/level与barrier，共用单调RX水位/坏输入原子性；观察接口沿area_stun并加同代死亡观察，不能套area_heal的目标HP义务。failed枚举及history/UI结束条件由root统一接线，不能局部新增后遗留忙锁。99(0)在同pending且没有MP/95矛盾时直接failed；0不是“服务器拒绝前置”，保留单独原因便于真实验收。

有限新增离线检查：正常多行/空名单/1与14混合/不同value；MP前后序/缺MP；同代6E先到和对象移除换代；重复不双扣/不同名单冲突；匹配99(0)明确failed/CD保留/不读尾/不等BD、不自动恢复重发；99(0)与已有成功矛盾；旧epoch和恢复零重放；正常UI取消零POST及真实多行展示。共享源已可信的98/95基础不重建全套harness。

root实服：先两级当前配置与fresh4A/正常静止当前怪物，优先当前可见多个普通怪的自然场景，取消一次、确认一次，按实际99(0)或MP+95收束。为补成功与失败可设明确有限尝试预算、每次等待原CD且完整核回执/资产，绝不自动循环追概率、改DB/GM或伪造结果。一次名单一行只验单对象范围协议，不称真实多目标；未取到的分支列欠项，不拖住新覆盖。

## 表现只列增量

原13分发表指向`41ae7e`：每个实际目标播放其等级spl230/lv1或spl231/lv2，行对应中心时另建spl232（立即数9ab368相对9876a8、stride278）。230资源槽ef002、声音85/86/87；231资源ef011/ef010、声音86/87；232资源ef296、声音219。它们部分与低级火球资源复用，但13中心ef296额外，不能直接把整个火球表现冒充群伤。三个完整解密脚本已存source.json；没有解码图像/音轨、没有确认Windows/完整tick/目标动作，表现另排有限实现，不阻塞可玩伤害。

## 可复跑源与停止边界

`python3 -B var/t875/verify_source.py > var/t875/source.json` exit0；原PE/ELF及两个ASM整文件pin匹配，复验T773 25与T859 13窗口，新增17有界窗口，两data/一property完整原字节、四SCT hash及原行、历史4A index8。复用证据的hash和窗口数写入JSON，不复制旧整套研究。

- source.json 118706B，SHA256 `a126a7c0225905c7287fe1b4773473055d1304ecc571e2bea567f94e700d0f16`。
- verify_source.py 5482B，SHA256 `ae0537b491a262bcdaa82af09acb05dff9f68038e4769563cdb7c43fcce620f3`。
- 两data SHA `fe5849f15e40ca60d6932bffecc0d30e0d49db40275738f38e25ccfd2a2ece3d`、`c020db1d79318102bb8322b6ee9370d592209cdfb63913d57ed65df8439d39b0`；property SHA `da294af9dab71ecd407c1c089d0db4bb09233ba2912d25eb2fb96c1dcd4ca815`。

root应归档source.json和verify_source.py再清理var；脚本支持移入docs/evidence/t875-area-damage-source后的ROOT定位。read_scope.py仅阅读助手，无唯一证据。当前DB/fresh/任何13真实包均未取；真实随机失败/成功/实际多目标/致死/拒绝/未决恢复、lv1正常持有、PK/远端、原表现/Windows均未验，不能标C04完成。证据已足够实施，研究到此停止。
