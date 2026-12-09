# T859 · skill12群体治疗的有限实施契约

受托基线48fb0cc，2026-12-09。只写本任务文件及var/t859；未联网、SQL、登录、Chrome、凭据读取、原目录写入、生产修改或提交。已读CURRENT、CONTRACTS、FEATURES C04、T692排除范围、现area_stun/pet_heal纯与会话机制。任务所说“T770群体晕原证”实际对应T773；T770是低级火球目标动作，未误用。**原证已足够实施12/lv1–2同机制（首次实服代表lv2），以自己或自有出战宠为中心的一次即时群体治疗；当前DB与实服尚未核。到此停止调查，不扩13或继续全技能盘点。**

## 首批完整可玩范围

正常I技能列表/快捷栏选“群体治疗术”→选自己或当前自有出战槽0/1/2为中心→按当前已学级显示70MP/6秒或100MP/5秒、中心距8、周边范围4、共享冷却→本地取消或一次确认→显示实际95名单和自有对象权威HP→必要恢复及正常退出。满HP也可施放且耗MP，不为样本先制造伤害。

历史`tests/fixtures/entry-packets.json`完整4A确有12/lv2/allocated_sp45，T734同样归档；只证明历史持有。新入口必须fresh完整4A精确12/lv1或2及该级可信当前配置。slot2最新MP15且没12，不能拿它强行施放；root选择原已有技能的arlen1707并正常入图核验即可。98没有等级字段，不能以已学2级发送所谓1级。

首批只开放主人施放、自有中心；口袋宠、死亡/未知/换代目标、怪物中心、其它玩家中心不开放。**原规则并不限自有对象**：95可能含同队他人及其宠；不截断真实名单、不伪造其HP。第二自有账号只阻塞组队远端实际验收，不阻塞本账号自有多对象流程。首批UI和记录区分“施放处理”“自有HP已核”“远端仅服务器报告”。

## 原表、入口与等级

原skillinfo解密行是`12 群体治疗术 2 220 221 ... 使对象周边的我方回复HP`。固定PE分发表12→`0041ae4e`，逐对象调用原表现，中心匹配另用spl221；不是11的spl210/211。此任务不生成动画包，也不将6的光效直接当12的原表现。

|skill_index|level|consumedMp|maxTargetDistance|targetRange|requireSP|continuityTime|coolTime|
|---:|---:|---:|---:|---:|---:|---:|---:|
|12|1|70|8|4|15|0|6000|
|12|2|100|8|4|45|0|5000|

Property完整候选：`skillIndex=12, targetRangeClass=1, positiveEffect=1, effectIndex=0, effectingStat=10, maxLevel=2, targetClass='t1111000', pkTargetClass='t1111010'`。两mask都是8B，含前导t。当前SELECT沿`check_area_stun_configuration.py`原20列schema、COUNT唯一/NULL/长度/BINARY比较，不新增传输。固定lv2输出应为：

```json
[12,2,100,8,4,45,0,5000,12,1,1,0,10,2,8,1,8,1,1,1]
```

lv1同schema为`[12,1,70,8,4,15,0,6000,12,1,1,0,10,2,8,1,8,1,1,1]`。root决定一次核两级并同时实现lv1/2，自动取当前已学级，不要求为每级分别重做纯实现；provider不得把静态表代作当前DB或实际运行结果。

Data原MYD两16B行offset928/944。Property offset492/52B：type03、payload47/padding1；数字零压缩位图`0802`，对应effectIndex与learningSP省略为0；顺序数字skill12、range1、positive1、stat10、maxLevel2等。对照T053的同表字段顺序及`loadSkillProperty@08083e74–08083f8e`列4/5/6/7→+27/+28/+29/+2A，不误把stat10当持续effect10。保留完整行而不宣称通用MyISAM解析。

## 中心、范围与关系

`GetBattleRelation@08079d90–08079f00`：同owner同kind关系0（角色自己）；同owner不同kind时目标主人kind3关系1、目标宠kind0..2关系2。施法者固定kind3，所以本轮用0/2；**宠物目标id是主人entity id，并非宠物独立id**。不同owner会核`XHERO::IsExistenceParty@080a2ac0`→`CPartyList::IsExistence@0806f600`，同队关系3；另有阵营/城战条件也返回3，不把3简化为仅组队。普通非队友及其宠均按其owner关系返回5、任一方普通怪物kind4关系6；特殊对立关系4。12的普通mask允许0/1/2/3（自有/同队主人及其宠），拒4/5/6；PK mask允许0/1/2/3/5（额外普通非队主人及其宠），仍拒4/6；不能由PK mask宣称当前普通非队友都可选，更不能在真实陌生玩家上试验。

中心按`CallSkill@0807c0f7`关系mask和目标前置检查。self关系0沿既有自用跳过外部距离/射线；宠中心复用T709的同图、存活/可受技能、原射线与切比雪夫距离≤8。网页主人/宠权威静止、完整stats/同代与写前重核是保守交付门禁；不能用动画位置或自动接近绕过。

`GetTargetCreatureList@0807afa0`取**所选中心**坐标，枚举kind0..4并各自核前置/PK/关系mask。`GetCreature@080d0a60`本次补核宠分支`080d0b83–080d0bb2`与角色分支`080d0de0–080d0e05`，均为`cx−4 ≤ x < cx+4 && cy−4 ≤ y < cy+4`，整数半开8×8。不是含双端9×9或半径圆。副目标按自己的位置纳入；同owner并不自动使三宠/主人全部入名单，所选宠离主人较远时主人也可能不在范围。副目标不再次执行“到施法者≤8”的中心条件。几何只预览，不从几何预测实际成功列表。

收集排序、分区与原计数规则沿T773已核；不自建100条协议上限，不补齐遗漏对象，不从“未出现”解释失败。收集在应用前形成快照，网络没有目标generation；自有对象归属必须绑定本次发包前owner上下文和宠生命周期。

## 请求、95及HP权威更新

请求仍固定11B，私有GameClient内部编码：

```text
98 03 0c <中心kind:3或0..2> <当前owner_entity:u16LE> <当前private_uid:4B> <当前character_slot:1B>
```

复用T709原client`0041cc33–0041ccf2`、server`080dfee0`的target0..3身份核验；**不能复用群体晕kind4的五个尾零**。HTTP只接受用于核对的当前owner entity，不允许选择任意owner；不传uid/character slot/raw/坐标/目标数组/任意技能或等级。私有身份从同一当前连接获取，原98不得日志/SSE导出。

95编码是T773原writer`080cfe80`与reader`004103c0`相同`12+6*N`：source packed13位、中心独立kind/u16、总result、skill:u16、level:u8、N:u16；每行`result:u8,packed(kind<<13|id):u16,value:u16,result:u8`。两个result必须一致。这里只接受skill12、与本次冻结profile一致的level1或2，source=当前3/id，中心kind/owner id与本次冻结中心一致。列表kind0..2的id也是主人id；不得误把它当自有宠资源号，或因kind0..2就把别人的宠更新到自己槽。

**12区别于11：必须真正更新HP，不能只复用11的双证或45观察。** 公式初始化`0804d4e1`把12成功回调设`0804df70`（基础100），`0804d640`把12正向回调设`GetPositiveValueByMultiHealing@0804e1b0`；这个回调显式置正向标志1。共同公式保留修正/随机，网页不算治疗量。默认damage为−1→0；没有12持续effect槽。`ApplyDamageToMutipleCreatures`正向分支`0807b6ed–0807b765`累加并饱和u16；`0807ba59`宠setter、`0807ba92`角色setter再各自maxHP封顶。原setter不因同值省略发送，满HP同值有效。

|实际源包|归属与更新|
|---|---|
|BD03/BC03 index11|本连接主人MP；相邻权威下降恰100才核耗费，复用area_stun自然增长基线|
|BD03/BC03 index10|仅本连接主人HP；不从95.value反推HP|
|BD00..02/BC00..02 index10|只应用成功的当前OwnerPetSession投影，冻结slot/generation/resource，不能吸收替换后的宠HP|
|95匹配总1/行1|服务器群体处理与逐对象成功报告；列表内自有成功行另需相应HP观察|
|99|只早退/拒绝路径；成功12范围路径不要求也不产生own成功99；9A也不是确认条件|
|45|12 effectIndex0/continuity0，没有治疗持续开始/结束要求，不创建active_skills12或倒计时|

原正常调用顺序是逐对象HP setter→主人MP setter→95广播（不排除本人）；其它owner的HP只发给其owner。确认器容忍本次观察回调顺序，不能要求本连接拿到远端HP BD。95.value来自原正向量（饱和/封顶前），不是最终HP也不是实际净恢复量。root决定12安全capture保留已证value：`0807b74b–0807b754`将正向量写局部−0x10，`0807b5e0`复制到node+0xb，`080cff7b`按u16输出。可命名reported_value/nominal_heal_value，仍不得拿它改HP或标净恢复；11继续旧脱敏，未知skill/畸形包不原样dump，99尾仍沿旧脱敏。不能照11的“无即时恢复”解释12，亦不能把正常数值说成未初始化。

每行1是正常已证路径。通用行14仍有阻挡分支，但12 positiveEffect1绕过宠物负向抵挡扣率、默认break100且无12覆盖，**本轮没有12正常14样本**；首批遇14可保留“服务器返回抵挡码”并保守未确认，不把11已验范围自动授予12。总0/其它未知、重复身份、总/行矛盾仍不猜。静态空列表也可MP+95，显示0对象而不是假群体恢复。

## 最小纯状态与公共接口建议

新增固定`area_heal_profiles.py`可信provider、`area_heal_intent.py`、独立`AreaHealUI`；共享95结构可抽受限底层decoder或新增`area_heal_result`，保留旧11 wrapper严格行为与脱敏，不开放通用技能发送。root拥有公共会话/客户端/端点/投影接线。

建议POST `/api/skill/area-heal`：

```json
{"epoch":1,"request_id":"example","expected":{"skill":12,"level":2,"mp":915},"target":{"kind":3,"id":22,"generation":0,"resource":0}}
```

root统一target为`{kind,id,generation,resource}`：self为kind3/generation0/resource0；宠kind0..2/generation与resource取当前真实宠；两者id必须严格等于当前owner entity。示例只示schema，不是当前许可；同号陌生owner不通过。self代际绑定服务端entry上下文，privateidentity仍只来自GameClient。profile按已核两级取70MP/6000ms或100MP/5000ms，max_distance8/target_range4固定；不接受HTTP profile或用HTTP选择比当前低的施放等级。

纯类`AreaHeal(request_id,target,before_mp,barrier,*,source_id,owned_targets,profile)`。owned_targets为发送前冻结的本人及现存自有出战宠身份/HP/maxHP映射，最多四个；必须与会话可信上下文来自同一快照。保留`observe_owner_stats(values,seq)`、`observe_pet_stats(slot,generation,values,seq)`、`observe_area(parsed95,seq)`、`observe_alarm(parsed99,seq)`、`finish`。三个通道共用RX水位/坏输入原子性/终态幂等，跟area_stun一致。主人BC同时包含HP/MP应在同一次观察原子处理，不能同seq分两次导致HP被水位丢弃。

收到95之前先缓存本窗口各自有对象HP观察（正常HP早于95）；95到达后用**实际行1名单**确定待核集合。不要发送时按预览范围先写死必须收到所有宠HP，也不要收到95后才开始等HP。最低确认：匹配总1且行均已支持、唯一身份＋相邻主人MP扣冻结级cost（70或100）＋所有已归属自有行1的HP观察；自有行无可靠旧代归属或该行对象在窗口内移除/换代，保守unconfirmed，不能跳过后声称自有治疗全核实。空名单无HP义务；非自有行保留target=null/hp_observed=null，明确远端仅报告，不能让它错误要求本连接BD或伪造新实体。

建议public保持共享`skill_operation`：`kind:'area_heal', skill:12,level:当前1或2,target,expected:{mp,cost},status,mp_observed,area_observed,results:[{kind,id,raw_result,value,target:null|安全身份,hp_observed:null|bool}]`。HP before/after可以只取被权威更新的本次观察作文字，不算“实际恢复量”；自然回复可交错。pure不写world，真实BD/BC先走现有投影再送观察。按需要保存接收HP值作根验诊断，不能从95写HP。

会话沿area_stun共享skill_intent/请求表/CD/业务锁/write guard/RX屏障/发送异常处理，目标静止与owner_pet_context沿pet_heal；不得另造并发施法/恢复锁。精确4A/配置/主人身份及中心代际写前重核；本人或中心离开、死亡、失联关闭确认；副自有对象生命周期用上述HP归属规则。超时、缺MP/95/某成功行HP、发送不明均同步不重发，full66/67/BC恢复不补旧ACK。2/4/6复用已核早拒绝，已扣MP后拒绝冲突；0/9/未知保守恢复。

UI复用正常I/F1与自己/出战宠选择、预览、取消、确认；选择/取消零POST，结果逐行显示“HP已同步/等待HP/未归属”，远端不显示假的HP；收据/历史/迟到HTTP/旧epoch/重复回执门禁沿既有组件。无需先画全部特效才能接通新流程；原12的220/221表现另排有限资源任务，不拿6/11特效冒充。

## 有限验收与真正欠项

第一批离线只需纯codec/多自有HP先后次序/同值HP/一条缺证/同seqBC/跨owner同slot/副宠换代与正常UI取消；复用现有共享会话测试，避免复制全harness。实服由root现OwnedSession：fresh12lv2→自己为中心且至少一只正常自有宠处于周边→一次取消→一次确认→完整MP/95及实际自有名单HP→恢复零重放、必要资产核对和退出。若仅本人进名单，记单对象范围协议代表，不为追人数反复扣MP。可在后续正常流程自然补宠中心，非强迫本批两次消费。

新增覆盖：12即时范围治疗、自己/宠中心、95自有多对象HP与正常UI。欠项：当前DB/fresh持有、所有真实12结果与恢复尚未执行；lv1实际样本及正常学习；同队远端及其宠/PK需第二账号；边界格/地图射线/空名单/真实拒绝/共同随机0与14/未决切点、完整原220/221表现与Windows未验。既有T747/T751活动宠HP保存回退仍独立保留，不用一次12恢复断言解决。

## 原证复现与归档

`python3 -B var/t859/verify_source.py > var/t859/source.json` 已exit0。工具只读固定原PE/ELF/ASM、原SCT、四技能静态文件及历史非认证fixture；四原程序整文件pin匹配，复验T773全部25既有窗口（引用不复制），新增13有界窗口、两data/一property原行、skillinfo12和历史4A12。无实服/当前DB验证，也未跑全默认或重复旧实际验收。

- `var/t859/source.json` 66377B，SHA256 `cc625efc1f3cae4834ad74bec3e947d9b494e2fd71fc2cbb85dd37046d81d446`。
- `var/t859/verify_source.py` SHA256 `8fc3b14ba40556ff3db04f70a96a929c5b03a6c1c4eaa6167c20d37402dad90d`。
- 两data SHA分别`3b4b9d8ff2b5acf1f971600201bf5bef064f8203b336b247c005988b0782b9e2`、`4fe7e71d4899f37cad803e785f331300f638219bf3ead2ec921aa70ee2388f29`；property SHA `61326310d29651838a7c3471adbb6e7bed11e2fcdf2da95b4474075199b9cd71`。

必要独有产物为上述source.json与verify_source.py；root集成时应归档至持久evidence/tools或连同task保存，清理前不能仅保留本文件hash。`var/t859/read_scope.py`只是阅读助手，无唯一证据。未提交，交root统一集成；本子任务停止写入。

T869原索引纠正（2026-12-09）：此前中心spl221表述错误；220/221为lv1/lv2逐目标，中心立即数0x9a9ab8对应spl222/ef412，见research/t869-area-heal-visual.md与原源证。请求/状态结论不变。
