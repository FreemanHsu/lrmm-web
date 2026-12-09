# T965 · 28 速攻术本人 3 级原客户端表现有限契约

**固定 1707 原证支持：spl292 → ef256.ina → ef556.an，同一成功分支连续创建两份相同粒子，各自创建时请求声音237；两份均名义750ms完成。本人type0使用当前装备avatar的action3，名义750ms，目标是本人时朝向0。** 不能只画一份、不能找不存在的ef256.an、不能循环8分钟。未实施产品、未重放实服。

委托基线794e8b39。仅写本目录四个文件；原客户端与研究反汇编只读。没有worktree、网络、SQL、账号、Chrome、配置或服务器操作。已阅读T961、T959 source/report，方法参考T955/T957；服务端28机制不重做。

## 本人99成功入口、动作与两次创建

原PE SHA256 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；既有反汇编SHA256 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。source.json给全部原输入SHA、机器码hex/SHA、文件偏移和38个有界地址窗口，以下地址均为该PE VA。

- `4040c7–4040d8`在99 caster3时调用41bd90读取本人已学等级。`404177–404189`先经401470结果门，`404196–4041b7`调用本人41aa80。原result1进入；本交付仅固定result1，不开放14或其它结果。
- `41aab7–41aaf4`按skill×50+level查skillinfo脚本及active。原28行明确max3、290/291/292。3级只能用spl292；三等级视觉槽完全相同可列为原证，但不扩产品builder。
- `41abd5–41ac25`定位目标owner；`41ac25–41ac76`取caster/target格差并调用4483b0。本人对本人差为(0,0)，原4483b0–448409返回0；不是保留施法前朝向。网页应冻结施法启动方向0，保留正常权威方向，不永久改actor。
- 机器码跳表：`41b028+(28−2)=41b042`字节9，`41affc+9×4=41b020`指针41aed8。`41aed8–41aee2`以EBP本级脚本创建一次，**直接顺序落入41aee7–41aef1，以同一EBP再创建一次**。均push参数1/0/1/target/caster，没有等级特判、等待、随机或去重。两份实例的粒子素材、位置与起始阶段相同，仍应独立绘制两次，marked混合不等同一次。
- `437990`核slot active与trigger1；`437a73–437ad7`attach2选择target，本人actor类1走41a760尾插owner列表。每次`437a88–437a95`独立请求237；两次请求发生在同一施法调用中、首次绘制之前。
- posture1对于owner不是怪物action2：`436531–436569`以目标actor class1、非state5/8为条件请求state0；两次建立各请求一次0，随后`41af11–41af17`统一请求caster state3。因此本人最终施法动作是3，不要叠受击action2。web死亡/非idle权威动作冲突应优先取消pose，不能靠迟到收据复活或覆盖它。

原hg000.ina action3共20步，各步声音事件全−1。`4187d4–4188ab`player timer按步奇偶交替阈值2/1，即50/25ms×10=750ms。沿当前type0、装备与颜色avatar做pose overlay；不替换为裸人、不改服务器action。其它主人type未读，不能承诺共用750ms。

## 固定资源、绘制与声音

spl290/291/292都只有slot0 active，其余五槽全零。12列顺序对应槽+38/+3c/+40/+44/+48/+4c/+50/+54/+58/+60/+64/+68：

|active/trigger/attach|保留/pass/action|timer/motion/posture|Y偏移/sound/resource|
|---|---|---|---|
|1 / 1 / 2|0 / 1 / 0|2 / 0 / 1|0 / 237 / 256|

脚本旧业务头不作为权限、MP或duration来源；尤其spl292旧头的MP列为60，而T959/T961当前已核3级实际成本70。表现读取槽，施放资格仍走当前已核服务配置，不用原脚本头覆盖。

ef256.ina启用层0名称**ef556**，其余层关闭；`45b38a–45b3d6`读取名称，`45b677–45b6ab`把启用层名交45a9c0，`45aa43–45aa68`以原`%s%s.AN`格式装载。故实际像素文件为ef556.an，不能因脚本resource256猜ef256.an或借ef250.an。关闭层2保留少量frame0/flags32旧值，仍因enabled=0不绘制；完整原字段不清洗。INA为8方向、层0banks0、stride16、各action方向偏移0；全部方向解析到同一组图且不镜像。效果实例方向固定0，与角色动作方向分离。

ef556.an为marked RGB565：16帧、204254个稀疏写像素。source保留完整INA、逐帧锚点/尺寸/源边界/payload hash/decoded XY-keep-RGB555 hash；应用现有decode_marked_an与marked混合，保留原keep及word截断，不换普通alpha PNG。原454d40–454e06与4561b0–45627e逐通道得到 `r=((c>>10)&31)+floor(((dst>>11)&31)*keep/30)`、`g=((c>>5)&31)+floor(((dst>>6)&31)*keep/30)`、`b=(c&31)+floor((dst&31)*keep/30)`，最后 `((r<<11)|(g<<6)|b)&65535`，不饱和裁剪、不先逐通道mask；第二份必须读取第一份写完的目标像素。首图锚点[-21,-18]、46×45。绘制依附本人当前脚点、offset[0,0]；motion0沿436870更新本人位置，移动可取消施法pose但不必删除同代有限粒子。

owner列表尾插41a760；pass1在419b00按列表顺序画，41a250的后绘制入口调用它。须归属于本人正常Y队列的本体后层，不放全局HUD最上层；两次相同素材照顺序各画一遍。source没有把它标成forest pass4。

Sound.sct原`184\t237`；0237.wav是PCM 22050Hz、stereo、16bit、17640采样帧，800ms。两次独立创建请求237，不把相同ID在请求层合并，不等粒子消失才播放。4218e0遵循原音效开关与音量再交mixer。800ms音轨与750ms粒子独立结束；Windows原同音混音/是否在驱动层合并未经听测，不能把两次请求等同保证响度加倍。actor action3及effect INA没有动作声音事件。

## 有限750ms与45/66的明确边界

ef256 action0只有16步，step0..15分别frame0..15、flags32，五个事件全−1。每25ms actor有效阶段推进一次、阈值2；`4361c2–4361d1`递增后到最后索引15便归step0并completed，**30阶段=750ms，不是16×50=800ms**。step14在700/725ms可见；750ms归零可短暂显示首图；owner `419915–41997b`下次阶段先看completed再删除，名义775ms清除。render不推进阶段。source的trace是合成原计时模型，不冒充Windows逐帧实测。

两份均同步有限完成；完成路径435ee0尝试后继，437ff3递增trigger到2，但本脚本没有任何active trigger2，故没有新实例。不能把最后图持续显示至45，不能循环补足480000ms。

原packet主跳表已按实际机器码复核：45→4148a3→40d4c0；66→414975→40c2f0；99→414ba0。本人45完整有限分支40d4c0–40d69c读取目标/动作/条目，核本entity后：action0将`896958+effect×28`active置1、其skill字段更新，并将`8917ce+skill`活动位置1；action非0走结束分支清active与skill活动位。28/effect13采用共同路径。该分支没有调用437910、41aa80、owner粒子链表删除或音轨终止；**45开始本身不创建上述两份粒子，45结束不直接删它们，有限粒子完成也不清效果状态。**

原66完整角色恢复尾`40c40a–40c44c`只把每个(skill,effect)恢复到相同状态字段，没有调用施法动作、437910或声音。故“66恢复不重播本次施法粒子”有原客户端路径支持。网页request_id历史、HTTP/snapshot/prior_session排除、epoch/stream/entry_generation及终态锁存是现产品可信事件设计，不能宣称原客户端也使用这些机制。该有限研究也不声称排除原客户端所有状态图标/独立常驻装饰系统；没有另行提取其资源，更不由66状态创建此一次性粒子。

480000ms仅沿已核T959/T961服务端名义持续；不能自动等于粒子或音轨寿命。45自然结束尚未由本研究实服验证；两份750ms静态有限资源不依赖等待8分钟。

## 给root的最小可实施入口与窄复核

固定建议profile `owner28lv3-spl292-ef256-ef556-double-v1`。仅收当前live `kind:self_effect / skill28 / level3 / target:self / raw_result1 / status:confirmed`，并要求现`mp_observed/success_observed/effect_observed`三证齐全、当前epoch/world/stream与本人binding代际/actor引用一致。**原99触发视觉不等待MP或45；三证门是网页保守可信UI门，不能借原行为削弱。** 若root采用MP+99先播，也须单独产品决定并保持“效果尚未确认”，本研究不授权改变当前confirmed合同。

已有限查看现web/self-evasion-presentation.js与tools/build_evasion_assets.py：可参考其三证、expected成本/效果、reset先消费terminal snapshot、256项去重、音频迟到销毁模式，28应核expected.cost70/effect13及mp范围。其skill1严格profile、0088、21步/1000ms和单实例不可借作28，也不应放宽旧入口。独立pack必须保留本报告16步、双实例与237。

正常confirmed终态也可能来自结束45之后才补齐历史收据；该情况下不重开active，不回放过时施法。HTTP回包/snapshot/history/prior_session/66均不作为新表现触发。request_id只首次可信消费一次；缺绑定消费、重复零播放与有限去重满拒绝可沿既有模式。未知/0/14/未决/其它等级不进入本固定表现。

最小包仅spl292、ef256.ina、ef556.an、237音轨、type0现装备action3与这些源pin。290/291只在证据列出，不扩builder。两份实例各拥有阶段及声音请求，在本人body后各绘制一次；45状态独立。离开/离线/换图/换代销毁实例与迟到音频，不把旧instance挂到新actor；同代移动与权威动作只取消pose，死亡pose优先，有限粒子保留是否沿既有策略应明示。

窄复核即可：原pin/双call/INA→AN别名/16帧204254像素精确；两个实例与两次237创建请求；30tick归零31tick清理且render零推进；self方向0与type0动作750ms；重复/历史/66/错代/其它级零播放；45开始不生成、结束不直接删，粒子结束不清状态；先结束后迟到收据不重开。用合成可信事件和已有归档离线验，不为视听重复施法；正常页面目视由root后续完成。

## 复现与未解范围

运行 `python3 -B /tmp/lrmm-t965/probe.py` 只读重建并逐字比较source、检查四文件中的非递归输出SHA；`--write`只写本/tmp的source/checks。checks.json记录10原文件、38有限PE窗口与窄断言，不运行全量回归或构建。

未验Windows原逐帧同tick相位/混音器、当前正常网页集成、真实施法收据/45自然结束、其它主人类型、他人/宠物目标、远端9A、0/14、全部视觉状态系统。工具探测初次按ef256.an尝试读取正常报不存在，随后以原INA层名闭合ef556；探针首轮还发现关闭层2残留非零记录，最终按原值保留且以enabled决定可见；没有创建替代素材或改解析器。此处收束，不扩研究。
