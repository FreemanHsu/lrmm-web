# T949 · 角色10束缚术的有限原证与接口合同

基线 `a5ac29937743bba78d827e52774aa1891b524163`；2026-12-09；本交付只有离线研究。**10可沿现4/9单目标共享会话及高级学习服务扩展；不能称与4/9的效果完全相同。** 10同9有即时伤害分支，效果7延长攻击间隔。未查询当前部署、未登录、未施放、未修改产品代码。

## 原表、目标与学习

原客户端 `skillinfo.sct` ID10明确“束缚术／减弱攻击速度的技能”，五级脚本190..194；这不是限制移动的定身术。原表Property offset396/44B，解码全文与原块、四表SHA在[source.json](../evidence/t949-owner-bind/source.json)。

|Property字段|原值|
|---|---|
|skillIndex / name|10 / 束缚术|
|targetClass / pkTargetClass|t0000001 / t0001111|
|targetRangeClass / positiveEffect|0 / 0|
|effectIndex / effectingStat|7 / 10|
|maxLevel / upgradeType|5 / 3|
|rquireUpdateType / learningGold / learningSP|2 / 70000 / 0|

mask字符位置按T933原loader/relation guard解释：普通关系只允许index6怪物；PK mask允许3..6。首批只开放当前普通kind4怪物，不能由PK mask泛化玩家／宠物。服务器资源禁用位、目标活性、同图、射线、切比雪夫距离≤8等仍权威；不把mask许可说成所有怪物必可施放。

|level|Data offset|MP|maxDistance/range|累计SP|名义持续ms|共享CD ms|
|---|---:|---:|---|---:|---:|---:|
|1|832|40|8/0|5|5500|6000|
|2|848|50|8/0|15|6000|6500|
|3|864|60|8/0|25|6500|7000|
|4|880|70|8/0|40|7000|7500|
|5|896|80|8/0|55|7500|8000|

五行各16B按原`<6BHII`独立核对，不从9或lv3推算。SP是累计升级门槛，不是施法消耗。

NPC256选择之镜、057/(85,118)、type51沿T935原NPC证据。`quest33.luac` SHA `69be2f9a03f083cd2ca2749b8e0cc9f90b3fe6239ef26175eb408582509870b1`：top PC5/7绑定child1→NPC_QUEST_256，child1 offset5809/248指令。10的表项在PC9–15（name/id10/70000/need/desc，键23）；PC60提供高级菜单3、PC86提供23，PC129保存所选upvalue、PC140/142给202/203，PC151–156唯一LearnSkill读取已选id。精确链 **1→3→23→202**；203取消、3返回。NPC267初级列表不含10。不要将choice23误成技能23或用资源256代替当前kind5实例id。

原学习条件沿同LearnSkill@080b91a0及group2原行：任意1回避lv7、2强击lv7、3反击lv5、5抢夺lv7、7遮蔽lv5、27冰封lv3即可，精确level==maxLevel，不需六项全满、不消耗前置技能。自身upgradeType3不是学习前置2；无额外职业、角色等级、物品要求的证据。学习得到10lv0/allocated0，GP−70000、SP不变；必须另经普通SP分配到至少lv1才可施放。原46/BE/49+A7学习收据、48→47/46分配、共享锁/资产守卫及恢复应复用。

同高级Lua余额不足分支PC217–219误用`skillinfo[req=202].price`的nil索引疑点仍存在；未执行Lua，不称已实服触发。仅文案不构成权威拒绝收据；遇未知不能重发。256的202是确认，267的202是取消，必须按服务绑定区分。


### group2勘误：菜单文案不是完整前置集合

初版沿T935菜单“回避／强击／抢夺／遮蔽”四项文案，错误地将其当完整group2。root首次实际配置查询01中10五级25字段全匹配，但group2实际多出3反击术；旧LIMIT5恰好截断，还无法显示27冰封术。不能把此失败称配置漂移，不能仅补3后仍用LIMIT5。原01失败报告由root保留，本次未改写它，也没有执行新SQL。

原Property共1408B，源SHA保持`412ff925becf4b2eaf231577a8010a6d890b8f8efa10dc5dfc21d304918afea9`。探针现在逐块完整解码后按upgradeType=2筛选，不写死技能ID白名单；归档完整小表原字节，默认核验也能重建组。六个块offset分别0/44/88/176/264/1172。3原名反击术，44B块SHA`76832cef38395a24f0b87bd6327f974f9cd9676dd1d77fc52d70e6d59fff5aa4`；27原名冰封术，44B块SHA`0b7d8c8a3afc6d754321cb079b280410fa33f37dc48cdbd6eefa9dec41c4b4d3`。

loader08083ef3–08083f24将字段8/9分别置maxLevel+0x2b、upgradeType+0x2c，字段10置rquireUpdateType+0x2d。LearnSkill080b91e4读取前置组；080b9374–080b9380遍历全部32已学槽；080b9382检查已学活动位，080b938b比较组，080b9393–080b93a0比较level==maxLevel，任一满足立即进入GP/SP检查。没有服务特定ID排除；Lua PC13的need只是文案，PC151–156直接传所选id调用同一LearnSkill。此规则也意味着T935的四项只构成充分子集，不能当完整原前置；公共候选修复由root负责。T937历史3lv5和27lv3也均满级，但不替代fresh完整技能列表。

## 10自身效果与共享98/99/45

源码SHA：ZoneServer `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，asm `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。本次14个有限窗口（初版12个，勘误增补2个学习字段/循环窗口）带机器码、VA和反汇编；T933/T936/T700共有窗口逐VA重新核固定ELF，未重做全量反汇编。

- success槽+0x50→0804df40基础100；共同随机/修正仍保留0，不承诺必成。
- immediate槽+0x150→0804e0c0为`80*level+100`，lv1..5名义180/260/340/420/500，与9函数机器码相同但地址不同。effectingStat10沿T936的0807cbfd→0807d229→ApplyDamage。因此不是纯无伤害减益；名义函数值不能当实际伤害，也不能凭99成功本地扣HP。
- effect槽+0x350→0804e250返回`1+(level+3)/20`，原常数1.0/20.0已核；lv1..5名义1.20/1.25/1.30/1.35/1.40。9对应除数−20，效果6降低攻击力，不能混用。
- monster效果数组base+0x244，每槽16B，effect7为+0x2b4。`XMOB::ComAttack`080c420b–080c4339将基础间隔先经effect6槽+0x2a4，再经effect7槽+0x2b4，再经+0x304槽的既有规则，最终与当前tick−lastAttack比较；`CSkillDriver::CallPESkill`0807ab00只在expiry>tick应用，按stored skill找默认数学槽，0804e380将输入×存储float后截断。因此10可延长这条攻击等待，**最终间隔受其它有效效果、浮点存储、整数截断影响，不等同直接减20–40%攻击频率**。本次未观测实服攻击节奏。
- ApplySkillEffectiveTime共用逻辑保存skill10/level/effect7/expiry/ratio；已有更晚expiry时可拒绝刷新而最终仍99成功，不能宣称重新持续完整名义时长。

请求严格11B：`98 03 0a 04 <monster_id:u16LE> 00 00 00 00 00`，ID≤1023、没有level字段。尾零是kind4忽略私有身份的规范编码，不声称原EXE尾必零。目标、技能、cost、CD、持续时间都不接受HTTP直接指定；HTTP只能沿正常受控目标模型。

99严格8B，packed=`3<<13|4<<10|id`，skill为u16的10；没有level/request_id。只匹配当前唯一pending、相同epoch/world/client/zone及目标generation、RX发送水位之后的回复。**相邻本人stat11精确扣当前级MP＋匹配99(1)**才能确认；允许顺序反转与自然MP回复；先99可记录成功指示但不等于收据已完整。99尾不解读、不公开、不当伤害；9A仍是远端广播，不完成本人pending。

|结果/场景|沿现4/9保守合同|
|---|---|
|1|等待上述双证；不是效果完整刷新保证|
|2..8|未见MP或成功时rejected；已有任一证据则conflict|
|0|共同CD已进，公式未生效；沿当前9策略unconfirmed并恢复，不自动重发|
|14|抵挡分支跳过效果但仍可能扣MP；unconfirmed并恢复，不当免费拒绝|
|9/未知/缺证/超时/换代|unconfirmed；终态锁存，恢复不补98|
|同代先死亡|只记录death_observed，允许后到MP/99完成旧pending，不复活、不把死亡归因当前技能|

本范围不改4/9对0/14的既有产品策略；真实样本另验。共享CD对0/1/14沿当前会话锁定，不设独立10冷却或pending。

kind4没有目标本人45开始。结束包为`45 04 id:u16LE 01 count:u8 (skill,effect)*`，10正常结束对为(10,7)。怪物原客户端按skill10清显示槽；同代匹配action1结束，不按effect7把其他技能清掉。状态仍`complete=false`，只表示“服务器成功指示／观察到结束”；不能按名义timer清除、不能假造权威active或attack_speed属性。新入场/连接清为未知，同网关刷新保留观察但不重播；66只恢复本人效果，不能当怪物完整状态。

## 下一实现的最小合同

建议在当前共享4/9机制加入严格第三个profile条目10，而非复制一套会话。当前树实际没有`gateway/owner_weaken_skill.py`，实际入口为`owner_weaken_profiles.py`、`owner_weaken_intent.py`、`monster_stun_session.py`及`skill_cast.py`/`client.py`；须以这些为准。

拟定公共命名（本任务未实现）：`owner_bind` / `/api/skill/owner-bind` / `owner_bind_capability`。POST精确`{epoch,request_id,expected:{skill:10,level,mp},target:{key,resource,entry_generation}}`；level只能等于fresh完整skills中唯一10的当前1..5级。profile固定`{skill:10,level,target:'monster',mp_cost,max_distance:8,duration_ms,cooldown_ms}`，由独立部署核对启用，无默认已核许可。

纯收据沿9，仅kind/skill替换为owner_bind/10：request_id、level、target、expected{mp,cost}、status、mp_observed/success_observed/death_observed、匹配后raw_result。无damage/value/HP/攻速或剩余时长。可将9的纯意图抽为内部严格9/10共用帮助器、保留原9包装/API；必须显式固定skill，不能用`skill!=4`自动进入9。主会话当前二分支profile/validator/intent/kind/sender、历史kind白名单、观察(4,9)白名单都需显式拓展，未知skill必须拒绝。

学习候选沿`advanced_skill_learning_family.py`追加10，服务`(256,(1,3,23),202,203)`、同六个前置与独立学习配置；当前原9-only tests必须调整而保持9原链。既有SkillLearningSession/UI/normal NPC policy只增加精确服务绑定，不泛开202、不能在已学10时再次学习。施放复用正常MonsterStunUI参数族与I/F1、standalone profile/provider/HTTP/state/SSE能力投影、LiveConnection/quickbar现有受控路线。新增固定sender `owner_bind_request(id)` 和 `send_owner_bind_guarded`，共享client guard；正常99/45 decoder无需扩格式。

原表现不能借9或4动画冒充：只有目录映射190..194已知，未核具体SCT/INA/AN声音与帧；先如实保留无原特效欠项。当前没有任何10实服成功、取消、拒绝、恢复、保存或音画验收结论。

## 当前部署与历史边界

[deployment-query.json](../evidence/t949-owner-bind/deployment-query.json)给root两条固定只读SQL和精确期望，**本任务未执行**。第一条只取skill10所有Data（LIMIT6）join唯一Property，25整数列含Data八列、Property id/range/positive/effect/stat/max、双mask长度及BINARY相等、逐级/Property唯一计数、学习group/GP/SP、自身upgradeType及Data总数5。严格5行、每项类型/值/顺序/唯一计数匹配；缺级、多级、重复、NULL−1或漂移均关闭。第二条取完整upgradeType2组LIMIT7，每行另附全组COUNT(*)，必须正好六行`[1,2,7,6],[2,2,7,6],[3,2,5,6],[5,2,7,6],[7,2,5,6],[27,2,3,6]`；第七行作为溢出哨兵，COUNT必须全部为6。重复/缺失/额外/总数不等都关闭，不能按截断结果判断完整。固定表查询不代表运行内存，也不授予当前已学权限；root按自己的单权/正常控制台退出要求执行。

较新的已提交历史：T937 actual02 `report.json steps[9].state.world`，epoch545，完整19技能，9lv1/allocated5，**没有10**；同目录`t937-learning-save-01.json` complete=true的19个技能保存行同样无10。原T933的535/539三份18技能历史可复用但非最新。证据SHA与精确投影在source.json，未复制无关资产；这仅证明历史未学，不能宣称root当前会话仍未学。下一学习/分配/施放前须fresh完整4A和当前GP/SP；预计若状态仍同历史且选择学到lv1，则消耗70000GP和5SP，但不可把历史余额当fresh前像。

## 复核、产物与未知

```sh
python3 -B docs/evidence/t949-owner-bind/probe.py
python3 -B docs/evidence/t949-owner-bind/probe.py --sources > var/t949/rebuilt-source.json
cmp docs/evidence/t949-owner-bind/source.json var/t949/rebuilt-source.json
```

探针复用原table extractor、Property decoder、Lua51Reader与现有99/45 codec；不执行原程序/Lua，不联网、不读凭据、不查询SQL。默认验证归档及引用；`--sources`另外核固定原镜像四表、ELF/asm全SHA、14窗口、复用共享窗口及前置Property原字节。首次本地探针曾因Lua字节变量被指令B字段遮蔽失败，修正后按上述命令复跑；这是新离线探针错误，不是产品或原服务错误。

明确未知：当前配置/运行装载、fresh10学习状态、真实学习/分配收据及保存、首次10 MP/99与实际伤害/45结束、拒绝0/14/未决切点/恢复、实际攻击节奏及其它效果叠加、原190..194表现与Windows对照。均不以研究或合成码向量冒充实服。
