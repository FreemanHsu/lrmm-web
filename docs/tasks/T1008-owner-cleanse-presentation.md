# T1008 · 主人25解毒术三级/type0，本人与自有出战宠原表现

基线 `d858e51e`，独立树 `codex/t1008-cleanse-original-presentation`。**原25三级请求两个 ef253 目标附着实例，各包含 ef552、ef553 两启用层，并请求两次声音234；type0主人施法action3名义750ms。原 ef253.ina 实际截断，末六步启用记录缺失，所以完整动画、精确终态与原Windows表现未还原，不应立即发布一个补帧版本。** 这是有限原表现研究，无产品实现、公共源码/资源/cache修改。

已核本树CURRENT、ARCHITECTURE、CONTRACTS当前有效索引、FEATURES技能队列、T999 report/source、T997任务及其builder、T993与T977原工具证据。祖先 `.codex/AGENTS.md`为空，无额外适用规则。只读指定原客户端、已有反汇编和本树原研究；未联网、SQL、凭据、运行网关、登录、Chrome、游戏/原EXE执行或子agent。T999服务端合同沿用，不重做协议推导；MP+99消费确认与8/15逐槽45结束继续分列，25:10不是清毒因果证据。

## 可复跑原证与源身份

独占 [probe.py](../../var/t1008/probe.py)、[pins.json](../../var/t1008/pins.json)、[source.json](../../var/t1008/source.json)、[verification.json](../../var/t1008/verification.json)、[manifest.json](../../var/t1008/manifest.json)。probe默认只读，重新校验12个原文件、5个纯工具、3个前序证据的固定SHA，重建45个有限VA窗口及资源摘要，与source逐字比较；`--write`仅写同目录source。未重跑全库反汇编。

```sh
python3 -B var/t1008/probe.py
```

原 `MixMaster.exe` SHA256 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；已有 `resource-lab/research/client-disassembly.txt` SHA256 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`，与T999相同。source每窗都有VA/end-exclusive、PE文件偏移、原字节hex/SHA、ASM绝对行号。9A既有线性ASM开头错位和跳表数据保留明确注记，以PE实际字节为准，不执行反汇编文本。

## 成功、失败与三级分派

99 `404090–4041f8`取当前主人已学等级，经`401470`共同结果门，1和14才调用`41aa80`。0走消息ID0x90，2..10及255走对应提示，其余失败不由这个入口创建施法姿态、ef253或234；提示中文/字形和消息音效未展开。0/1/14的本地冷却路径仍是原99共同逻辑，不能把“失败不播粒子”写成“失败不占冷却”。9A `40f4b0–40f613`也经过同一结果门，主人分支用包内等级进入同函数；实际99/9A重复接收与去重未实测。

`41aab7`按`skill*50+level`查表；25/lv3对应skillinfo行25的262，`424c58–424ded`加载布局与`436d35–4374e4`脚本字段交叉确认。**25自己的**跳表字节`41b03f=09`、指针`41b020=41aed8`：`41aee2`调用437910一次后顺落`41aef1`再调用一次，两个调用同一spl262和同一caster/target。不是从5、6或其它技能借来双层规则。

spl262六槽只有slot0启用，十二字段为：

```text
[active=1, trigger=1, attach=2, reserved=0, pass=1, action=0,
 timer=2, motion=0, posture=1, offset_y=0, sound=234, resource=253]
```

构造器默认offset_x=0，effect direction=0。其它五槽全零，无trigger2后继。两个效果是两个独立同时创建实例，不是先后串接；每个实例内部两启用图层，所以完整逻辑请求为2×2层，不能压成普通alpha混合的一张图来冒充原结果。主脚本header数字显示开关为0，本路径不依据99尾产生伤害/回血浮字或视觉强度。

原result14在这两个主体实例后还请求type2脚本`985850`，即etcspl007→ef308，一层普通RGB555、无额外创建音。该完整资源已核9帧/30步；前17步空frame0，名义850ms首次非空、1450ms完成、1475ms清理。T999固定25正常路径不预期14，客户端接受14不等于网页应把它确认成功；实际异常须保留原证，不借表现改消费/清毒判断。

## 本人与自宠的附着、动作和绘制

|项目|本人 targetKind3|自有出战宠 targetKind0..2|
|---|---|---|
|对象定位|41abd5按主人entity查19ec148|41ab7d按slot选择19ec79c+slot×12，再查ownerEntity|
|attach2实例归属|437ad7→41a760，目标主人自己的列表|437ae1→417af0，目标宠自己的列表|
|绘制阶段|419b00，41a261在主人本体后调用|4175b0，417620后的目标本体后调用|
|posture1|436531对class1请求state0，已有state5/8不覆盖|同窗对class2/3请求state2，已有state5不覆盖|
|caster最终动作|统一41af11请求state3；本人也是target，最终仍是施法动作|主人请求state3；宠state2时长和事件音取实际物种，未猜测|

motion0沿436330初始定位和436870更新，跟随目标当前位置，offset[0,0]；没有额外给主人创建的治疗光、向主人飞回的粒子或全屏层。重复创建也会重复请求目标posture，但不能凭静态代码断言Windows每次请求都会肉眼重启一整段动作。宠kind不是物种号，本任务没有拿mh001替代当前实际宠动作/声音。

主人朝向由41ac25→4483b0计算自身至目标格delta。self delta0返回方向0；自宠朝向按实际目标格。效果direction0独立于主人朝向。真实hg000.ina/action3为20步，五事件均−1；原4187d4按50/25ms交替，共750ms，保留当前装备avatar组合。这里只核type0，不泛化其它主人类型。

## 真实资源缺口、有限时序与工具复用

`ef253.ina`不是同名AN映射。header启用层 `[1,1,0,0,0,0,0,0]`，names为ef552、ef553；两个stride34，bank0，direction1，唯一action0声明34步。INA原文件2555B，声明结构需要3012B，缺457B：step27的layer6缺rotation/三个aux/flags共5B、layer7缺8B；step28..33全部缺失，共444B。严格 `tools/ina.py`在offset2553需7B报错。这不是只缺禁用层尾，不可复用ob138那种“全部启用记录均完整”的特殊许可。

可证明的启用记录仅step0..27：每步events五项−1，layer0/1 order分别0/1，frame均等于step，rotation/aux为0、flags32。source保存各记录偏移和原hex；没有padding，没有把不存在的step28..33写成frame28..33。原loader有限窗口45b3d6–45b63c包含fread/存储路径，但本任务不将截断后的内存或Windows读失败行为猜成确定动画。

两AN均完整marked RGB565，逐帧边界、尺寸、anchor、原payload与解码像素摘要已核：ef552为34帧/129552像素，ef553为34帧/54066像素。可复用 `fireball_effect.decode_marked_an`，逐帧封装调用以遵守通用26帧上限，未改公用parser。混合仍须沿marked的稀疏XY/keep/RGB555和原背景×keep/30、shift/OR/u16截断；不能当普通alpha、饱和相加或“一个效果只画一次”。AN完整不证明缺失INA引用完整。

原有限计时函数436180每25ms阶段积累到2推进一步，到`step_count−1`时归0并435ee0标记完成；owner419880、pet4177a0下一阶段先清completed再更新。**若**原loader成功建立声明的34步结构，则算术名义66tick/1650ms完成、67tick/1675ms清理，无后继；这只是附条件的代码/头部推算，不是已验证完整播放时长。已存在的两层记录覆盖名义tick0..55；tick56/1400ms开始的step28就无原记录。不得据此发布“完整1650ms动画已核”，也不截短成28步假装原作。

## 音频与25:10的关系

每次437910在437a88取234并经4218e0核原开关/音量后请求mixer，所以双实例产生两次234请求。Sound.sct对应行、原0234.wav与PCM SHA都在source：44100Hz、双声道、16bit、84031采样帧，1905.4648526ms。声音不是按粒子时长裁切；没有Windows混音/双请求声道叠加听测，也不保证网页Audio的重叠增益等于原mixer。

25:10的45开始/结束只走40d4c0状态处理。本人更新effect10 UI槽、skill25标志；宠分支不建立本人完整效果表，只清携带skill的演员标志。该45窗口不调用437910、caster state3或音频创建。反向看25创建路径也不查effect10：因此25:10不是播主体的前提，结束45不直接销毁这两个有限实例，也不能用45/66回放补播一次施法。

成功1在41af1f另有即时客户端表现旗标：目标`+75`（skill23标志）非零时，25会清它并跳出；否则末端可能置skill25的`+77`。451340绘制消费者会读`+75`并改变绘制调用分支，因此成功99可以先改变原本地施毒显示标志，不能等待25:10才承认有表现。这不是服务端effect8/15清除或因果证据；不授权网页本地删权威毒槽。其它持久图标/所有flag消费者未展开。

## 验证结论和未解项

离线probe重建通过：12源SHA、45VA窗口、25专属双call、三级脚本、28步完整启用记录、68个完整AN帧、type0动作、0234 PCM和result14独立素材。strict INA预期拒绝被明确记录为源缺口，不记为解析通过或回归失败。探索时先按同名寻找ef253.an报不存在，随后严格INA发现截断；尝试整34帧交通用26帧上限被拒后改为逐帧合法解析。这些失败均未导致猜补或修改公共工具。

当前足以约束后续实现的逻辑合同，但不足以开放完整原动画。剩余：同一原版ef253启用末六步的可信来源或原Windows读失败行为；实际自宠物种state2及事件音；Windows绘制相位、混音和移动/死亡/移除打断；99/9A真实接收去重。有限研究到此停止，不为补证联网、借别版本、复制类似6，或操作游戏。
