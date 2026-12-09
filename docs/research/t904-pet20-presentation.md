# T904 · 宠20/lv2原表现的有限实施依据

**2026-12-09 T907/root勘误**：原source.json完整INA和字节未错；原稿把ef308首段17次frame0误计16，首次可见应为step17／34tick／850ms，非800ms，末frame8为6步。root直接重新解析原ef308.ina与归档相等；正文已校正，原archive-check/source-check报告保留，追加probe明确检查完整序列，root-erratum-check保存新增结果。无实服重放。

2026-12-09；独立基线`4c2f9349052900af22e43e9f7f7b8e0044f77585`。已完成固定原文件的有限静态确认与探针，待root验收。没有Chrome/API/SQL/游戏/联网/配置/凭据操作，没有生产、共享缓存或共享契约修改。root新取得的一次result0失败由主线独立保存，本研究未重演施法；本报告不是实服成功、抵挡或Windows音画验收。

**可直接实施：20/lv2的目标双层ef090+ef091、创建声音97及当前269宠物action3。result0没有该施法动作或效果；result14仍创建相同双层，再叠etcspl007/ef308。** 这不是服务器effectIndex6到ef006的映射，也不依赖continuityTime是否为0。目标action2及其物种声音需要按实际目标单独接入，不能把已有419受击action4套进来。

## 结果入口与脚本选择

- 原skillinfo20行明确lv1..7映射60..66；当前lv2→spl061。99的`4040de–404121`使用出战宠当前等级/15+1（上限7）；9A带level并由`40f55f–40f5b9`查询来源宠。两路最后均调用宠物专用`417ef0`，不能借用主人`41aa80`的技能分支。
- 两路先经`401470`结果门：跳表result0→401488，显示消息后最终返回0；1→4014ce返回1，14也直接返回1。因此0仍沿已有99逻辑启动本地CD，但不进入417ef0，不转向、不创建action3、双层或声音97。结果值/MP/冷却规则沿T894/T899，不用本研究重新定义。
- `41823e–418250`以skill−14索引；20的原指针位于`4184c4`，值`418370`。该分支判断level1或2，先调用本级脚本trigger1，随后立即调用地址`9a3f60=9876a8+185×278`，即spl185。**ef091与ef090同次建立，非等待前者完成的后继。** 当前仅lv2，不扩展其它等级规则。
- `418422–418435`对result14再调用`985850=984708+7×278`、type2表，即已由T750确认的etcspl007；20没有走技能15的槽1 active开关。1/14都会有061和185，14额外308，不能把14仅画成“MISS”而删掉双层。
- `41843a`最后要求caster state3；`4181d1–418238`先取来源宠+b0/+b4格坐标及目标4504e0换算格坐标求方向（4483b0）。资源319/320有特殊不转向分支，本批269/208不在其中。source是宠，不能旋转主人或播放主人技能动作。
- 99/9A共用原表现入口不意味着网页可以两包各播一次。自有宠当前任务沿唯一可信live `pet_target_operation`；未经归属的9A只作辅助证据，不能新建第二个视觉实例。

## 三个目标层的精确字段

三份SCT各只有slot0启用，完整12字段均为`[1,1,2,0,1,0,2,0,1,0,sound,resource]`，另五槽全零。依既有loader契约：active1、trigger1、attach2目标、pass1、action0、timer阈值2、motion0、posture1、offset[0,0]。

|脚本|资源/格式|声音|INA步/图帧|名义完成|
|---|---|---:|---|---:|
|spl061|ef090，marked RGB565|97|42步/21帧|82个25ms阶段，2050ms|
|spl185|ef091，marked RGB565|0|38步/14帧|74阶段，1850ms|
|etcspl007，仅14|ef308，普通RGB555|0|action0共30步/9帧|58阶段，1450ms|

- 均在目标本体后、该目标正常Y队列内绘制，非全局覆盖/背景pass4；按创建顺序090、091、如有308入列表。`417af0`尾插，`4175b0`顺序遍历pass≤1。三个实例独立存在，不能用单current槽覆盖前层。
- 都是静止附着，无飞行或源端粒子。沿目标当前脚点−camera＋原AN每帧锚点；无目标身高附加偏移。本路径调用高度参数0。`4363e7`静止方向置0；090/091只有1方向，308虽然INA声明8方向，启用层bank0且本调用固定方向0，不按目标朝向旋转。
- 090所有步flags32，frame0..20各重复2次。091前10步flags0/frame0隐藏，之后frame0..13各2步/flags32，因此第20个有效阶段（名义500ms）开始可见。隐藏期间已经存在且请求目标姿态；不可到500ms才创建。
- 308 action0所有步flags32，frame0重复17步，再frame1..7各1步，frame8共6步。**frame0真实是零宽高空帧**（anchor[-30,-100]、payload2B），所以第34个有效阶段（名义850ms）才显示frame1。普通帧1..8都是54×16，锚点Y从−26到−97，不能删掉空帧、把“立即创建”误写成“立即可见”。INA其它action1..8不是本调用所选动作。
- 每25ms目标阶段一次timer，达到2推进步；推进到末索引立即归step0并completed，之后目标completed-check清理。090完成瞬间可短暂画首帧，091归0是隐藏，308归0是空帧。没有启用trigger2，不产生后继。上述时间是有效阶段计数，不是Windows收包到像素实测；新建同tick是否已消费一次timer仍沿旧研究限制。
- 全部三个action0无INA事件。服务器45、continuity0、效果截止tick与该有限粒子独立；不能等45删除或据粒子完成清服务器状态。场景/代际失效清表现属于网页生命周期，不伪造网络效果结束。

原两marked文件完整解码35帧/52429稀疏像素（29423+23006）；`decode_marked_an`用固定caps21/29423和14/23006即可，无需扩宽公共解析器。继续LowFireball helpers.drawFrame原RGB565写法，保留keep30及word截断，不改成PNG alpha或通道饱和。308用普通AN路径，9帧4792非透明像素；不能喂marked decoder，也不能用marked混色绘制。probe内纯普通解码避免导入会读取config的tools/decode.py，严格核边界/行宽/像素hash；后续构建可沿已有普通图集逻辑显式使用原源目录，不把空帧转换成可见占位。

## 宠物动作、音效及目标姿态

原vtable51ba88+28→416a70、+0c→416b90。setter请求3时把阈值置2并清step/timer；timer每25ms推进一次，到2先读当前步声音事件再step+1，到完整INA步数回0。**宠物是每步50ms；不是type0主人的交替50/25ms、750ms。**

|活动宠资源|原sprite|action3|声音事件（0起步）|名义整段|
|---|---|---|---|---:|
|269|mh137，启用层0，stride21/banks5/8方向|8步|step5→190，在第12阶段离开该步时请求|400ms|
|208|mh067，启用层1，stride27/banks5/8方向|12步|step2/6/10→148，在第6/14/22阶段请求|600ms|

两种action3的direction_offsets全0；逐方向frame/mirror已在source.json `actors.*.resolved`由现ina.resolve计算。不能把mh067启用层1当层0。原AN/INA完整hash已钉；269已有`build_gameplay_assets.py`的SYNTHESIS_RESULT_ACTORS与全action0..5导出路径，可复用原图集，不重建全部演员。208并不在当前DEFAULT_ACTORS，不能因协议允许208便称已有完整可用表现。此研究不读/改共享缓存或补208图集像素验收。

0097在061实际创建时一次请求（437a88），Sound.sct行`86→97`已加载；PCM22050Hz/stereo/16bit/52754帧，约2.392秒，正常可长于2050ms粒子，沿现音轨自然结束策略。190与148也在Sound.sct（152→190、110→148）；0190为22050Hz/stereo/16bit/8829帧，0148为mono/16bit/9637帧。不能只播放97就声称宠物音效完整；也不能额外播放091/308的sound0。原普通actor timer确实读取事件首字段，粒子timer不读INA事件，这两条路径要区分。

三个槽posture1每次创建均对怪目标请求state2/action2（436531–436589）；当前目标死亡state5守卫不请求。不是idle，也不是action4。当前GameplayUI仅允许pose.action2或特定419 action4；pet action3尚无受控override入口，world-player的pet绘制目前只传petHeal.targetPose。实施需新增严格当前宠3姿态通路，保留死亡/换代/攻击冲突的优先级，禁止顺手放开任意远端action。目标action2的帧数与声音因怪物而异，本任务不普查；首批可明确“目标姿态部分支持”，不要强压idle或借未核音轨。正常动作不得改actor网络action、位置、HP/MP、状态或驱动物理攻击。

## 一个可分派的实施单

建议独立固定`pet20lv2-ef090-ef091-v1`资源包和`PetTargetPresentation`，首批269；14可同单增加普通308，208只有在显式导出其精确源后启用动作。输出新的独立资源目录，root按原缓存政策发布。无需改API/原技能请求/经济模型；源清单完整见source.json的20项，最小269成功包需要原PE/skillinfo/monster/Sound、061/185、090/091 AN+INA、0097/0190以及mh137 INA动作元数据；抵挡增加etcspl007/308 AN+INA，208增加mh067/0148。

- 复用LowFireball.helpers的drawFrame、direction及同代演员判定模式；AreaDamagePresentation的多实例、25ms单调logicTick、当前context/声音生命周期是结构参考。不得将pet_target伪装成area_damage/fireball，也不复用主人casterPose的750ms函数或pass4双timer。
- observe仅可信当前live `kind:pet_target,skill:20,level:2,status:confirmed,raw_result:1`且模型MP双证；如支持14，仅`status:resisted,raw_result:14`及原模型MP证据。0/拒绝/未决不播。唯一request_id+world/epoch/stream去重，snapshot/history/prior_session/HTTP不补播；两种终态都保留原业务文案，不由动画升级为成功。
- binding须冻结活动slot/generation/resource/level与当前真实宠actor引用，目标kind4/id/resource/entry_generation与真实actor引用；来源脚点必须来自该宠，不用主人脚点。换宠、目标换代/移除、离线/换图/pagehide销毁。目标同代死亡可保留有限粒子，但死亡动作优先；缺绑定消费事件而不等未来对象出现补播。
- reset/observe/retainActors/step25ms/drawTargetAfterBody/casterPose/destroy和现声音开关可复用接口形状；render不推进计时，不用墙钟catch-up。三个目标槽按原创建顺序叠画，无drawBackground、drawCasterAfterBody粒子。caster pose独立400ms，97自然结束独立；目标姿态未完整接入时显式保留局限。
- 增量验证聚焦：0零动作/零效果/零声音；1双层同时建；14三层；091隐藏500ms、308空帧850ms；82/74/58阶段归零及下一清理；269八步/第12阶段190；更换演员/重复/历史不重播；不改权威资产。原经济、随机结果、恢复继续复用主线证据，不为补视觉要求实服重复施法。

## 归档、复跑及停止

证据目录`docs/evidence/t904-pet20-presentation/`：source.json含20原文件SHA、19有界PE窗口hex/SHA/必要反汇编、三SCT全文/槽、完整三INA及帧元数据/像素hash、两宠action3与方向解析、三WAV元数据；不是全PE或大规模反汇编副本。关键PE SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；原路径沿research_inventory与T894；source.json SHA `9756fcf5133471ae1931da9bd3bb22da44902daf1bafb2a08081c6eee065f48f`。

```
python3 -B docs/evidence/t904-pet20-presentation/probe.py
python3 -B docs/evidence/t904-pet20-presentation/probe.py --sources
```

默认只核归档/合成，不读原源；--sources另重新读取20项原文件、固定ASM及限定既有代码/证据依赖，完整重算等于归档。分别结果archive-check.json与source-check.json均passed；source_checks分别not_run/passed。没有原Windows/真实视觉或生产测试通过声明。一次探索错误给公共decoder过大cap被拒绝，修正为实际上限；随后普通308首帧零尺寸推翻“所有帧正尺寸”的脚本假设，按原精确空帧修正。均为探针假设问题，无产品缺陷或重演游戏。

未知/欠项：真实1/14样本、Windows同tick动作与音频设备混音、目标物种action2/声音、208图集可见验收、远端9A独立展示及完整并发姿态仲裁。当前依据已足够分派有限表现实现，不继续普查技能。没有独有var、缓存或外部产物；全部必要材料在跟踪目录，提交后停止，仅待root验收。
