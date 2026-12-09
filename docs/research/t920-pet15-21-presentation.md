# T920 · 宠15/21在3级、7级的原版最小视听合同

2026-12-09，基线 `58992a43`。有限静态任务完成，待root验收；不含实服、Windows播放、产品接线或资源构建。复用T904/T906/T907原20的入口、timer、解码器与已纠正308序列；复用T750/T779后继和45原证，只补15/21必要分支、四演员action3和选中资源。没有查DB/当前配置、重算服务器公式、联网、API、SSH、Chrome、游戏或进程操作；原资料只读。

**可分派实现：15的两段目标效果，21的基础效果加一个原版随机附加效果，以及四宠原action3。两技能都不能借20双层。** 3级和7级保留独立family；不会因7级资源更大而替换3级原图。

## 结果、等级和原调用链

99 `404099–4041f8` 由当前出战宠等级/15+1取技能级、上限7；9A `40f4b9–40f5c0` 使用通知级别。两路先经401470结果门，再进宠专用417ef0。`skillinfo.sct` 原15行lv1..7为10..16，21行为70..76；本批分别取12/16、72/76。源清单和原明文在source.json。网页应继续用可信当前操作的已核skill/level，不能将原通知当新发请求权限。

`4184ac`跳表的15入口是4183e4，21是4182a1；索引为skill−14。0经401488最终返回0，不进宠表现函数：零转向、零施法动作、零图层、零声音；其冷却/MP仍沿既有权威实现。1和14均入表现函数。原15在`4183e4–418413`修改当前script的槽1 active：14→0，其它可接受结果→1，再创建trigger1。实现时冻结每个实例的allow_successor，不能改共享包全局位。`418422–41843a`仅14再创建type2表etcspl007→ef308；随后双方1/14均请求caster state3。

|技能级|result1|result14|首次创建声音请求|
|---|---|---|---|
|15lv3|spl012槽0 ef160，完成后槽1 ef161|ef160＋etcspl007 ef308；没有ef161|92；成功后继建立时93|
|15lv7|spl016槽0 ef170，完成后槽1 ef171|ef170＋etcspl007 ef308；没有ef171|92；成功后继建立时93|
|21lv3|spl072 ef070，同时额外选择spl203/204/205之一→ef071/072/073|同前，再加ef308|基础、选中附加各请求98一次|
|21lv7|spl076 ef080，同时额外选择spl200/201/202之一→ef061/062/063|同前，再加ef308|基础、选中附加各请求98一次|

**21lv7的附加项确实是200..202，不是206..208。** 4182a1先分lv1/2、lv3/4、lv5，余下（包括7）经418339/418343建立本级基础，再418350调用4f88ab、除3取余，418365加`9876a8+200×278`。lv3在418302建立基础，418319同样调用后于41832e加`9876a8+203×278`。附加选择是客户端全局CRT随机状态产生的视觉分支，不是服务器99尾字段或伤害；不解服务端随机公式。网页可在可信事件首次消费时取一个本地视觉随机值、余3后冻结选择，测试注入0/1/2；render、恢复、重复99/9A绝不重抽。不宣称能从服务端恢复原Windows全局随机状态或逐次复现同一个随机选项，也不将余3说成精确等概率。

## 资源、层级、阶段与后继

全部激活槽共同字段：attach2目标、pass1、motion0、posture1、timer阈值2、offset[0,0]、固定方向0；前层trigger1/action0，15后继trigger2/action1。原目标本体后、该实体Y队列内顺序绘制，不是背景pass4，无源端粒子/飞行。目标当前位置脚点−camera加每帧原锚点；不得按目标朝向旋转。基础、随机附加、如有308依该次原创建顺序尾插。15后继在完成调用尝试trigger+1，不能在收99时与前段一起建。

所有数字是25ms**有效目标阶段**计数推导，不是收包到像素的Windows实测。每阶段timer一次、每2阶段推进一步；到末索引立即归step0并标completed，随后owner阶段删除。后继由原435f4e/437ea0查找原caster和target后创建，两者已离开则不建；销毁不能伪装完成触发后继。完整steps/flags/事件和帧元数据均归档，不能从下表重新猜序列。

|资源|所选action／总步／图帧|首可见tick（相对该层创建）|完成tick／名义ms|
|---|---|---:|---:|
|ef160|0／18／18|0|34／850|
|ef161|1／79／11|22（前11步flags0）|156／3900|
|ef170|0／26／26|0|50／1250|
|ef171|1／79／8|30（前15步flags0）|156／3900|
|ef070|0／48／24|0|94／2350|
|ef080|0／52／18|0|102／2550|
|ef061/062/063/071/072/073 各|0／48／13|40（前20步隐藏）|94／2350|
|ef308|0／30／9|34（17步真实空帧）|58／1450|

15lv3名义串联总长190tick/4750ms，后继首可见在56tick/1400ms；lv7为206tick/5150ms，后继首可见在80tick/2000ms。完成同tick的插入/清理相位沿现模块有限策略，不声称Windows已逐tick对齐。21附加层虽隐藏1000ms，**已从初始时刻存在、请求姿态和声音98**；不得延迟其创建/音效到首可见。

12个技能特效均marked RGB565，复用 `fireball_effect.decode_marked_an` 与 LowFireball helpers.drawFrame，保留keep/原word算术/稀疏写/锚点，非PNG alpha；现上限无需修改，最大26帧、209468像素，全部尺寸小于512。普通ef308继续T906独立RGB555路径与floor(channel5×255/31)，不套marked解码；空frame0保留。13份INA所选动作均无声音事件。完整AN解码共计来源像素hash已归档，未输出产品包或替代图像。

45怪分支40d4f3–40d54f只清skill活动位；不移除有限粒子/音轨。15的观察与45结束继续用现权威路径；动画完成不清状态、45不取消有限后继，不设置本地3/5秒状态倒计时。21数值仍独立验收欠项，表现不写HP/MP/死亡或解未知尾。

## 四宠施法、目标姿态和音轨

沿T904原vtable/416a70 setter、416b90 timer：caster朝向目标，state3/action3，阈值2，事件在离开当前步时读取，到完整步数回0（与粒子“末索引即完成”不同）。四宠均非319/320特殊免转向；不旋转主人。四份INA只layer0启用，八方向offset全0；`source.json.actors.*.resolved`为每方向完整[frame,mirror]，复用已经存在的普通演员图集，不重新导出全动作。

|演员|sprite|action3步数／总tick／ms|原动作声音|
|---|---|---|---|
|327（15lv3对应现有物种）|mh160|10／20／500|step6→189，第14tick请求|
|341（21lv3对应现有物种）|mh180|12／24／600|无|
|2035（当前15lv7对应物种）|mh731|17／34／850|无|
|2034（当前21lv7对应物种）|mh735|20／40／1000|无|

`posture1`在436531–436589给怪目标请求state2/action2，死亡state5守卫不请求；不是action4。所有选中槽（含隐藏附加层和15后继）建立时都有这项请求。目标物种具体action2长度/声音本单未扩研，首批可保留明确limitation并不覆盖死亡/现有权威攻击；不能声称目标姿态完整。源自有宠action3只能受控overlay，不改actor.action、网络坐标或行为。

Sound.sct实际加载92、93、98、189（行索引81/82/87/151）。四WAV均PCM22050Hz/双声道/16bit，帧数15126/19784/37703/9565。创建声音由437a88请求；15拒绝14无93，308 sound0；21基础与附加两次98请求不因资源ID相同而在调用层合并，实际Windows混音/同音处理未听测。自然结束沿既有策略；默认关闭、玩家开关/音量、迟到Promise/生命周期释放复用T907。角色动作没有声音事件时不要借20的190/148。

## 给后续builder和模块的最小合同

建议独立固定profile `pet15-21-levels3-7-original-v1`，不修改20包和其证据：

- `schema_version:1,tick_ms:25,evidence_sha256,source_sha256`，原源精确53项取本source.json；manifest保留完整SCT/INA/帧布局与像素hash、输出hash，换源/缺失拒绝。输出只由root指定目录发布。
- `resources`键为本13个ef；字段沿T906的format、frames原稀疏像素、完整steps，不能省隐藏/空帧。格式分别marked_rgb565或ordinary_rgb555。
- `families`四键15/3、15/7、21/3、21/7，固定上表script/slot/trigger/action、active、attach/pass/motion/posture/direction/offset、ticks_per_step2、completion_step、creation_sound、successor_trigger。15 allow_successor来自当次结果；21附加候选资源与script对应固定，仅首次事件选择一次。
- `actors`四键327/341/2034/2035沿T906 actor结构，action3/ticks_per_step2/step_count/sound_events/direction_frames来自本归档；不要求重建已有普通图集。`sounds`四键92/93/98/189，自带原0092/0093/0098/0189.wav与原完整hash/PCM元数据。
- 事件入口继续仅当前可信live pet_target_operation、MP和result双证，1 confirmed或14 resisted；0/拒绝/未决/历史/snapshot/prior_session零表现。冻结真实宠slot/generation/resource/level、目标key/resource/entry_generation与双方actor引用，request去重/缺绑定消费/换代清理与T907相同。99/9A不是双播理由。
- 使用每个有效25ms logicTick推进一次；render无时钟补帧。caster动作冲突/死亡取消该实例源姿态及动作音，目标死亡保留有限粒子但不能覆盖死亡姿态；对象移除/离线/换图清实例与待加载音轨。15后继不能借旧代对象恢复。

后续有限离线验收聚焦四family×0/1/14、15串联/禁后继、21六个附加选择与只抽一次、隐藏/308空帧、动作音事件/两次98调用、阶段数/代际去重/权威不变；root正常页核新增图层及声音入口即可。不要为了这批静态表现重复既有经济恢复或追随机实服样本。

## 可复现证据、边界和停止

`docs/evidence/t920-pet15-21-presentation/source.json` SHA256 **c77037c91ac30c24dca24e50716570f44500ed8ba6c9dbeb191fa7dc7c1ade7b**：53个源文件hash、26个有限PE窗口的hex/hash/反汇编、11脚本全文/槽、13效果完整INA/帧及像素hash、四actor action3与八方向解析、四WAV与Sound引用。PE沿T904 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`，固定ASM `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。不归档全EXE/全反汇编/原图片。

```sh
python3 -B docs/evidence/t920-pet15-21-presentation/probe.py
python3 -B docs/evidence/t920-pet15-21-presentation/probe.py --sources
```

默认仅归档与合成阶段/分支检查；--sources逐字复读53个原源及固定ASM后完整collect与归档相等。两者已通过，报告分别archive-check.json/source-check.json；探针复用T904普通308解码、原PE映射、INA与marked解析器，不导入配置读取器。隔离树写入首次被sandbox路径限制拦截，随后对已授权自身文档路径的自动审查升级通过；没有其它文件写入或绕过原源限制。

明确欠项：Windows实际音画与同tick排序、CRT全局状态逐次视觉选择一致性、目标物种action2/声音、21两次98的实际mixer效果、正常页集成/所有真实0/1/14与经济恢复结果。原源静态通过不升级这些状态。没有独有var/缓存/未跟踪必要材料；必要证据全部随本任务提交。完成即停，不再扩查Windows或全部动作，由root验收、集成和里程碑清理。
