# T957 · 角色10 lv1成功表现有限原证

**可直接实现独立 `owner10lv1-ef060-random061-063-v1`：基础ef060与随机三选一ef061/062/063同步建立，按基础→附加顺序绘制，两个创建各请求声音98；主人沿当前type0装备action3。不能复用9的固定090+091资源或单音97。** 本报告只有固定1707原客户端静态原证，没有实现、发布、缓存改动或实服操作。

基线由委托固定为主库 `a6aea1ff`。已读CURRENT、CONTRACTS当前有效索引、T953/T954、t949配置、T955 report/probe/source和保留T956任务；祖先及涉及docs/tools/gateway路径未发现适用AGENTS。已知10正常学习70000GP并分配5SP到lv1，恢复580保护资产相同，原driver在宠vital守卫停止；这不等于完整宠保存通过。**研究没有取得10实际cast收据，不宣称首次cast成功。** 9已成功的首次施放不重放。

固定原源目录 `/Users/jun/Documents/lrmm/client-test/猎人mm客户端`，反汇编 `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`。没有混用其它客户端、联网、浏览器、登录、SQL、配置、进程或服务操作；仅写本任务 `/tmp/t957-bind-presentation`。

## 精确入口与创建顺序

- skillinfo原行：`10 束缚术 5 190 191 192 193 194 -1 -1 … 减弱攻击速度的技能`。这里只启用lv1→spl190；列出的其它级映射不代表其它级表现已研究。
- `4040c7–4040d8`本人技能级来自41bd90；`404177–404189`先401470结果门，再`404196–4041b7`调用41aa80。原0不进入表现；本任务只处理正常99(1)，14不研究/不开放。网页仍应要求现MP+99双证confirmed，不能以原客户端立即播放为由放宽业务收据。
- `41aab7–41aaf4`按skill和level找脚本并核active。`41ac25–41ac76`求主人朝向目标方向，`41ac7c–41ac96`按技能跳表。已从PE机器码核 **skill10表索引5→41ace7**，不同于9的索引4→41adb7。
- lv1于`41acec–41acf0`转`41ad80`，`41ad8a`首先用本级脚本spl190调用437910。随后`41ad97`调用4f88ab，`41ad9d–41ada6`除3取余，`41adac`加基址9a6468，`41aef1`再调用437910。`9a6468 = 9876a8 + 200 × 278(hex)`，故额外脚本为200/201/202之一。两层均trigger1/type1，**不是等060播完才建立随机附加**。
- 4f88ab是全局CRT状态的LCG，返回0..32767，再取余3。不能说三选项严格等概率；更不能把服务器99尾当选项。浏览器在可信事件首次消费时冻结一个本地视觉选项，测试注入0/1/2。若要对应原分布可选 `Math.floor(Math.random()*32768)%3`，但不宣称复现原全局seed/随机调用序列。render、重复事件、刷新、恢复不能重抽。
- `41af11–41af17`共同请求caster state3。原成功活动位与粒子是不同路径；后续服务器状态仍只认已有权威收据。

四脚本都只有slot0激活，槽1..5全零；12列完整原值保存在source.json：

|脚本|active/trigger/attach|保留/pass/action|timer/motion/posture|Y偏移/sound/resource|
|---|---|---|---|---|
|spl190|1/1/2|0/1/0|2/0/1|0/98/60|
|spl200|1/1/2|0/1/0|2/0/1|0/98/61|
|spl201|1/1/2|0/1/0|2/0/1|0/98/62|
|spl202|1/1/2|0/1/0|2/0/1|0/98/63|

字段对应槽+38/+3c/+40/+44/+48/+4c/+50/+54/+58/+60/+64/+68。script业务头中的旧伤害/MP字段不用于网页权限或计算；当前已核配置仍沿T949/T953。

## 目标附着、原序列与生命周期

437990要求active且精确trigger；437a60–437ae1按attach2附着目标、请求创建声并尾插目标列表。方向固定0、offset[0,0]、motion0、posture1；在目标当前脚点加原帧锚点绘制，不朝目标方向旋转/镜像。417af0保留创建顺序，4175b0/417620在目标本体之后pass1绘制，属于该目标正常Y排序队列，不能放全场HUD最上层或forest pass4。

|资源|AN图帧／稀疏像素|完整action0原序列摘要|首可见／完成|
|---|---|---|---|
|ef060|24／113758|48步，frame0..23各两次，全部flags32|tick0／94tick=2350ms|
|ef061|13／43805|48步，下述共同序列|tick40=1000ms／94tick=2350ms|
|ef062|13／44930|48步，下述共同序列|tick40=1000ms／94tick=2350ms|
|ef063|13／47749|48步，下述共同序列|tick40=1000ms／94tick=2350ms|

附加共同序列精确为：step0..18=`frame0 flags0`，step19=`frame0 flags31`，step20=`frame0 flags63`，step21=`frame0 flags32`，step22..45为frame1..12各两次flags32，step46..47仍frame12/32。**不能把flags31改写为32或省去它。** 原45b966–45b96c以`(flags & 0xf0)>0x10`判可见，因此step19不画，step20开始画；这些原字段全部保留。各INA只有action0，所有5事件字段均−1，层0启用、其余层关闭、方向1、无rotation/aux。

每25ms有效目标阶段调用timer一次，阈值2；4361c2–4361d1到末索引47即归step0并completed，所以名义94tick/2350ms，**不是48×50=2400ms**。随后目标completed-check删除，原同tick真实相位未Windows实测。沿T956策略保留归零一阶段再清：基础归零可见frame0，附加归零隐藏。四脚本无active trigger2；通用successor尝试也不会建立后继。不得循环到45或本地5500ms。

全部四AN为marked RGB565，总63帧/250242稀疏写像素，完整锚点、尺寸、源边界、payload SHA、逐帧decoded XY/keep/RGB555 SHA及完整INA保存在source.json。白底会发生通道溢出的像素分别4094/2135/2122/3132，必须复用`fireball_effect.decode_marked_an`和LowFireball helpers原word截断，保留keep30与稀疏写，不换PNG alpha或饱和裁剪。现decoder上限26帧/100万已足够，无需改全局上限。

## 主人动作、声音、死亡与45

- 本次直接重读原`hg000.ina` action3：20步，全部动作声音字段−1。4187d4–4187f0原player timer按步奇偶从阈值2减0/1，故50/25ms交替，共750ms。复用当前type0真实装备/颜色avatar；只做独立pose overlay，不能换裸人或写actor.action。朝向九格表按dy正/零/负及dx负/零/正为`[0,1,2] / [7,0,3] / [6,5,4]`，启动冻结。死亡、非idle权威动作冲突取消施法pose；其它主人type不借用此时序。
- Sound.sct原`87\t98`，`0098.wav`为PCM 22050Hz/双声道/16bit/37703采样帧，约1.709887秒。437a88在每层创建时调用4218e0，因此基础及选中的附加**分别请求98一次**，共两次；附加1000ms隐藏期间声音已经请求，不能延迟音效到可见时，也不能因相同ID在调用层合并。Windows同音混音效果未经听测。沿现开关/音量/迟到Promise与销毁规则，音频失败不改业务结果。
- 436531–436589的posture1对活怪目标请求action2，死亡state5守卫跳过；基础及隐藏附加建立时均有这项请求。首次10实际目标未知，本研究不猜物种action2时长/动作音。最小交付可沿T956明确“目标姿态/动作音部分支持”；不能借T955 resource1的18步/148覆盖全部目标。若未来精确目标是1，T955已存在独立原证可按那一范围另接。
- 同代目标先死亡时有限粒子可保留，但不能覆盖死亡pose或复活；先到死亡并不能证明伤害归因10。目标移除/换代、离图/离线清粒子与待加载音轨，不能把实例转挂新actor。
- `40d4f3–40d54f`原45怪分支只清monster按skill索引的显示活动位，没有粒子列表/音轨删除调用。10正常结束对(10,7)仍由现权威观察处理；**45不直接删2350ms粒子，粒子结束也不清服务器状态**。T949 lv1配置5500ms不是本地表现时长，不建立攻击速度/伤害倒计时，不由99尾或动画生成数字伤害/HP扣除/攻速变化。

## 与9/T956复用边界及最小实现

可复用：T956严格当前live上下文和request_id消费/去重、fireballBinding目标键/资源/代际/actor引用、same-generation死亡保留、离开清理、owner type0 pose和音量生命周期；LowFireball marked绘制；每次25ms恰好推进一次、render零推进；45与有限粒子互不改写权威状态。T920的spl200..202、ef061..063和98原SHA及完整解析本次逐项核同，可复用原像素证明和三选一冻结机制。

不可复用：9的业务kind/skill门、090/091素材及42/38步、500ms隐藏、2050/1850ms时长、声音97/一次请求；宠21的kind/profile、宠action3时序、它的基础070/080，以及14允许门。不要改T956现owner9 strict profile来偷偷接受10，不借宠21收据伪装主人。新增独立`OwnerBindPresentation`和固定包，或内部纯helper复用而保留两个独立严格入口。

建议最小包：schema1/tick25/evidence_sha256/source_sha256、effects四个原资源、base(spl190)、random_extras(spl200/201/202)、caster(type0/action3/[50,25]×10)、sounds98。生成独立`owner-bind-assets.js`、`0098.wav`与manifest；17个原输入精确pin（包含hg000.ina），source缺失/漂移关闭。不要借整个宠包含其它级资源。随机选择只首次可信收据冻结一次，基础与选项按顺序建立各自timer/音轨；两层相同时刻开始但仍是两个独立实例。

入口严格 `kind:'owner_bind', skill:10, level:1, status:'confirmed', raw_result:1, mp_observed:true, success_observed:true`，当前epoch/world/stream一致，非HTTP/snapshot/history/prior_session，并核同代目标binding。保留缺绑定消费、有限256去重满则拒绝等T956机制。0、14、拒绝、未决、其它等级零播放；这些业务仍由原会话处理，不新增放宽路径。root在正常skill_operation live分派、reset、25ms阶段、目标本体后draw、casterPose优先级与音量入口接线。

最小验收：原17输入及63帧/250242像素/192步精确核；三选项各一次、基础先于附加、两次98且创建即请求；step19 flags31隐藏/step20 flags63可见；94阶段完成归零与下一阶段清理；750ms主人动作；重复/历史/缺绑定消费/满去重/0/14/其它等级零重播；死亡pose优先且粒子保留、换代取消、45不删视觉、视觉不清状态、迟到音取消。之后由root正常页面目视；无需为原表现研究重放9、学习/分配或追随机样本。

## 复现与未解边界

`python3 -B /tmp/t957-bind-presentation/probe.py`只读重建并比较source.json，验证report/probe/source的manifest哈希。`--write`仅重建本/tmp目录source及manifest；报告不是自动研究生成。17原输入、24有限PE窗口、完整4脚本、4 INA/63 AN帧摘要、98 WAV/PCM及hg000 action3全部有界。原JSON不嵌大量像素本体，保留完整重建所需原源pin与逐帧像素摘要。manifest不递归记录自身哈希。

初步探测曾把通用decoder参数试设max_frames100，被现有1..26边界正常拒绝；最终使用24/13精确上限，无解析器修改。初步文本查询有不存在通配路径/过量输出，均未修改产品；最终探针显式文件及数值VA有界。

未验：任何10实际cast/伤害/存活45自然结束、0/14/未决、其它级190以外的本级脚本、其它主人type、未知目标action2/动作音、远端9A、Windows逐帧同tick相位/真实mixer/全局CRT随机一致性、正常网页集成。研究不提升这些状态。有限交付完成后停止，不扩全等级/Windows/全资源。

## 原源SHA清单

source.json SHA256：`21a73b41114fb638a6d7a445453e748623746c0bdd0b6376bd5ca794300ac4bb`。

|原文件|SHA256|
|---|---|
|MixMaster.exe|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|data/script/skillinfo.sct|`ef4dcddfafb61ae594a2fdd6a4bf1a3230fa0c146be990d35b2bd3f9773d0899`|
|data/script/Sound.sct|`8dbaf3f7081f85b7051ff9511085499ecad21474d97207b295b640f2798b4872`|
|data/script/spl190.sct|`96a49baede8beb63be9059017ac9af45e883cca6be314ce35bbca65da3d54972`|
|data/script/spl200.sct|`403b27f6fdc98ade8f67f7dfed13ca90dd95f50fd7c504f8029894d3b9ff049d`|
|data/script/spl201.sct|`0d2b17da2363448f7c4d1c75eef33066d8d644ff55fe2465f83526f626c4226e`|
|data/script/spl202.sct|`101535db90d1486c1bb0cf98bce20779cd048483c29653afad32e84bbb2fac61`|
|data/sprite/ef060.an|`e5a660e06329d6982ed09363c9f2f506ce546db9f6122bb69df6c942b1b54d4d`|
|data/sprite/ef060.ina|`6451ef55cf2a86b1442ea10306c200b3fdb2ead83a9f9ecf35fea74f1f7d7ec2`|
|data/sprite/ef061.an|`55b1a9b4265133a776c40d5c978b5285652a91378e43d834f891d0dd2318a40e`|
|data/sprite/ef061.ina|`d6fc401aa5014070268eb9230ed5ee7bda28e067bef9b1dd8fbc1f06924e12bb`|
|data/sprite/ef062.an|`2de32dfcf8c60e0dfd20960905fb1462dd1d5c402c5157486feeb5a7b0e547ca`|
|data/sprite/ef062.ina|`31c06f37431df845b4a3f4ba075e9ff94d7074021942cd7a31f0b32ad2e27c8e`|
|data/sprite/ef063.an|`0e62c6cea7d69487b588105b2c4631553876b1fdd67cbf4af563cc1bb6c328e2`|
|data/sprite/ef063.ina|`8609c468c01aaf7198522d61eacce03022e8e3e59ea0329412dd2c21b6ee82b2`|
|data/effect/0098.wav|`9dc14bd9771359003a3ecc8281b5afff7be075f202e81a43c90ff9f768b610bd`|
|data/sprite/hg000.ina|`74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a`|
|client-disassembly.txt|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
