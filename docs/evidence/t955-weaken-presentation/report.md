# T955 · 角色9 lv1原视听有限原证

结论：**可接下一批固定角色9/lv1成功表现**。复用正常skill_operation/SSE、owner type0装备action3及现有原像素/25ms/声音生命周期；新建严格owner9表现profile/模块。两原粒子与既有宠20lv2素材相同，但不得直接把owner_weaken伪装为pet_target或放宽宠profile。没有代码/缓存/原资料修改，无API/实服/SQL/凭据/Chrome/进程管理。

基线aeeb81b3；已读CURRENT/CONTRACTS有效索引、T936研究、T937任务及actual07 root-review、T750/T735/T719、T864和额外直接相关T904/T906。适用父级路径未发现AGENTS.md。T937 actual07只证明唯一9lv1、915→875、匹配99(1)、同目标死亡；不证明数值伤害、存活45自然结束、原Windows音画。

## 新增原链与固定字段

原客户端固定目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，ASM `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`；不混其它客户端版本。

- `skillinfo.sct`行9：`9 虚弱术 5 180 181 182 183 184 -1 -1 …`；本次仅取lv1→spl180。
- `4040c7–4040d8`本人3通过41bd90取已学level；`404177–404189`先401470结果门，`404196–4041b7`本人调用41aa80。原0不进入视听；1/14可进入。原99直接触发，网页仍需现有MP+99双证confirmed，存在已有的有限确认延迟。
- `41aab7–41aaf4`按skill/level查script并核active；`41ac25–41ac76`按目标格求方向；`41ac7c–41ac96`分派。实际PE跳表skill9项值4→`41adb7`，不是昏迷分支。
- `41adb7–41ade0`lv1/2先437910创建本级script trigger1，再使用`0x9a3f60 = 0x9876a8 + 185 * 0x278`经41aee9创建spl185。**同调用顺序创建180/090，然后185/091；没有等待090完成。**
- `41aefa–41af0c`14额外创建type2的etcspl007/ef308；`41af11–41af17`共同要求caster state3。本任务建议首批只开成功，不改owner9原unconfirmed14业务语义。

spl180与spl185只有slot0 active，其余五槽全零。12列对应槽偏移+38/+3c/+40/+44/+48/+4c/+50/+54/+58/+60/+64/+68：

|字段|spl180|spl185|
|---|---:|---:|
|active/trigger/attach|1/1/2|1/1/2|
|保留列/pass/action|0/1/0|0/1/0|
|timer阈值/motion/posture|2/0/1|2/0/1|
|Y偏移/sound/resource|0/97/90|0/0/91|

原180槽完整12×6值与既有spl061逐项相同，已实际断言；只是script业务头不同，不能借宠物MP/CD。两者方向0、offset[0,0]、目标静止附着、目标本体后pass1。437990 active/trigger精确门，437a88创建声音，417af0尾插列表，4175b0顺序绘制；都是目标自己的Y队列内，非全局覆盖，非forest的主体前循环。posture1经436531要求活目标action2，死亡state5守卫保留死亡。

## 原资源、时序、动作声音

成功最小素材：spl180/spl185、ef090/ef091的AN+INA、0097.wav、skillinfo/Sound/EXE原pin；owner动作复用已证type0装备avatar action3（20步50/25ms交替750ms，面向目标，非宠400/600ms）。目标动作如果本批接，实际07 resource1→mh001，action2 18步、阈值2即名义900ms，step2声音148于离开该步时触发（第6个25ms阶段）；8方向/5banks/层0，完整direction frames已保存在source.json。0148.wav可复用已核素材，但目标已经死亡不请求action2/148；未来其它目标不能统一900ms或148。

|资源|AN帧/稀疏像素|action0原序列|名义完成|
|---|---|---|---|
|ef090 marked RGB565|21/29423|42步，0..20各两次，全flags32|82阶段/2050ms|
|ef091 marked RGB565|14/23006|38步，前10步frame0 flags0，其后0..13各两次flags32|74阶段/1850ms|

091创建时已存在，500ms首次可见。每25ms目标阶段只一次timer、阈值2；推进到末索引即step0/completed，后续目标completed-check清理，不能按42×50/38×50多播末步。两script无active trigger2，不产生后继；不得抄昏迷的两段串联。090归零可能短暂首图，091归零隐藏；同tick真实相位未Windows实测。

0097是创建180时一次播放，22050Hz/stereo/16bit/52754帧，约2.392s，长于2050ms粒子，正常独立播完，091无额外声。0148为22050Hz/mono/16bit/9637帧。Sound行分别86→97、110→148；effect INA无声音事件。重核两marked文件全35帧52429像素，既有builder.effect_pack对完整INA/锚点/像素hash与T904归档相等；保留原RGB565 keep/word截断，不换alpha。

14资源也有限重核：etcspl007/ef308 ordinary RGB555，9帧4792像素，action0 30步，step0..16空frame0，step17/850ms首次可见，1450ms完成，无sound。首批不因此放开14播放门。

## 99/45及正常接线建议

现`web/world-player.js:291`已具正常skill_operation live/context/epoch/stream/history门；当前仅monster_stun分支进入4表现，owner_weaken尚无专属表现。新增独立`OwnerWeakenPresentation`严格skill9/level1/kind owner_weaken/status confirmed/raw_result1/MP+success true、当前target key/resource/entry_generation和真实actor引用、request_id去重。不从HTTP/snapshot/history/prior_session重播，不要重放actual07实服行为来补视听。

复用LowFireball helpers的marked绘制、正常owner方向/pose、PetTargetPresentation双有限效果25ms生命周期结构；固定新包标spl180，不改PetTarget严格profile或monster-stun严格包。root在现reset/声音设置/cancelSkillPose、每目标body后draw、25ms loop接线；source缺失时关闭该表现。可按现fireballBinding绑定目标，包括同代死亡；死亡优先只取消目标pose，不凭死亡立即删有限粒子。离开/换代/换图/离线清实例及迟到音频，不触发后继。

原`40d4f3–40d54f`45怪分支只清monster[5e+skill]，没有效果列表/音轨调用。视觉2050/1850ms不等于原配置5500ms弱化；动画完成不清active，45不直接取消动画。T936原effect6/stat10即时damage路径仍只允许服务器更新，不解99尾、不由画面生成数字伤害/攻击下降。actual07目标死亡已证，未存活45样本不是这次有限成功粒子实现的阻塞。

建议最小实现范围：owner9lv1成功双层+97+type0 caster动作；目标action2可限定resource1且完整接148，或明确留目标姿态部分支持。无需重验原学习/资产消费。验收用合成可信收据及actual07已归档事实离线构造：同步创建/091隐藏/独立完成、重复历史零播放、45不删粒子且粒子不清状态、同代死亡粒子保留但死亡pose优先、换代取消、每音一次及迟到销毁；再做正常页面目视，不为视听重复施法。

## 证据与未知边界

`/tmp/t955/probe.py`纯只读重放通过，写出`source.json`；17有界PE窗口含原hex/SHA/反汇编，17原文件SHA，三效果完整steps与逐帧像素摘要，mh001完整action2/方向解析，两个WAV元数据。注意：source.json的effects.ef090.script保留被复用builder的spl061比较标签；角色9正式包必须用本报告已证spl180，原scripts.spl180完整槽单独保存，不能将该比较标签当owner业务引用。source.json SHA256：`9453fd5581db2e2af3b74ae6442168a0e1721d6e96b9223bb089bed47a1f7cad`。

关键原SHA：
- MixMaster.exe `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`
- client-disassembly.txt `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`
- spl180.sct `187be6c3260cccc44a1c6eba54ea32449156771746158f861f59a54e8c326da4`
- spl185.sct `eb53bfd7c5e82f44058930c7b201def6915b34615cfc9909cea503276f972ef5`
- ef090.an `63a2b7fa1f88fc7a78d3a9682d34b9a389da486a634c5d5f69220b3a7ac3e419`
- ef090.ina `b143b0d3bb4d3e42dc004bf06ecd97ad7f0cd6feb74a30ffc55cf4c229793045`
- ef091.an `9f1e82871cc84e5ba200a5a19e23b3f05fcd5c09af1125b8f001a513e28cd4ab`
- ef091.ina `ca7b4c0472570a8c69d462b8b2f7f3e2e99e92e63578724c177ca351617247a9`
- 0097.wav `b0c83fe7e3b7a503e42f72a0f3943adffc0cfc8ecc972fa82efb960acfda81f2`
- mh001.ina `f8cb777e157016200e53f56afca253ccf8648bc3d3b18aead5015b6bf8ac3515`

未知保留：Windows逐帧/原混音器/同tick相位、其它owner type与其它目标action2/声音、真实0/14/未决、存活45、数值伤害、远端9A、全部等级。本次未检查整缓存或实际画布，不声称产品已接好、当前原音画已实服验收。不跑全量回归。研究完成即停。
