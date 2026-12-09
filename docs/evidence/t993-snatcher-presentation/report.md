# T993 · 原 skill5 主人 → 普通怪物的有限视听证据

**7级成功为 spl146 → ef230.ina → ef230.an，一个附着于目标的有限粒子，创建时请求一次声音94；没有额外主人吸血粒子。名义粒子1850ms完成、1875ms清理，0094.wav为1833.786848ms。主人type0施法action3为750ms；目标受击action2须按实际物种。** 七级均已核真实客户端入口、脚本加载与逐帧资源，不仅从skillinfo行号推断。随机失败0不进入这些表现。以下都是离线静态证据，不是实服或Windows验收。

委托基线948a7d8c。只读主库 `/Users/jun/Repos/lrmm-web` 和 `/Users/jun/Documents/lrmm`，所有写入仅 `/private/tmp/t993-exclusive`。未联网、SQL、配置/凭据、账号、Chrome、运行原exe或控制进程；没有产品修改或共享资源生成。祖先与两研究根递归索引未发现适用AGENTS.md；已读README、ARCHITECTURE、CONTRACTS当前索引、T991报告/source及T977、T955原表现/工具链。T991的HP吸取及服务器合同沿用，不重做或修改。

## 原包与实际函数入口

原PE完整SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；原ASM SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。source保存24个原文件SHA、47个有限PE窗口的准确end-exclusive/文件偏移/hex/SHA/ASM绝对行号。

- 主分派通过 `415024+opcode` 一字节索引和 `414e3c+4*index` 指针。99索引76→414ba0→call404090；9A索引77→414baf→call40f4b0。探针对原字节指针及相对call目标均有断言。
- **本人99**：404099读7B正文；caster kind3时4040c9–4040d8通过41bd90取主人当前已学等级。404112–404139查本级脚本冷却；result0/1/14会写原本地冷却。404177调用401470；只有1与14返回1，才能在4041b7调用41aa80。0走消息ID0x90并返回0，故不创建skill5粒子、不请求94、不由本入口设置施法姿态。2..10分别走提示，11..13及其它值返回0，255有提示；消息文本/字形未研究。
- **周围9A**：40f4b9明确读10B正文；`9A casterPacked:u16 targetPacked:u16 result:u8 skill:u16 tail:u16 level:u8`。两packed各为高3位kind/低13位id。401470同一结果门但提示参数为0；caster kind3在40f5c0–40f608查实际角色并调用41aa80，等级来自正文末byte，不从本机主人技能猜。这里确证共用表现入口，不证明当前本机实际是否同时收到99/9A，也不替网页规定远端去重。
- 原ASM从40f4b5起出现跨函数错位。PE真实起始 `83ec18 8b4c241c 53 57` 为 `sub esp,18; mov ecx,[esp+1c]; push ebx; push edi`，40f4b7后重新对齐。source同时保留原ASM和这个明确勘误；跳表区按数据读，不能把线性反汇编的伪指令当代码。
- 41aab7按 `skill*50+level` 查 `d2cb8c`，script索引×0x278进入9876a8脚本数组，并查active。kind4在41aafa–41ab25解析当前怪物对象，缺对象直接结束。成功1会以99/9A尾在41ab33–41ab4c更新原客户端怪HP；脚本header+27为1又进入417a30数字对象路径。这里只记录该调用，不重做T991伤害合同或宣称已还原浮字颜色/字体。
- **skill5真实跳表项** `41b028+(5−2)=41b02b` 原字节`0a`；指针 `41affc+4*10=41b024` 原值`41aee7`。该分支不含按级别额外生成或随机附加：使用本级EBP脚本，在41aef1恰好调用一次437910。
- 41ac25–41ac76计算主人至目标格方向并写角色朝向；41af11–41af17统一请求caster state3。效果自己的direction在435d18初始化0，与角色面朝目标不是同一字段。

## 七级脚本加载与字段

skillinfo原行5明确max7及140..146。**机器码加载链**424c58打开skillinfo.sct，424d66按skill×0xc8定位行结构；424dbe指向`d2cb90+skill*0xc8`并循环写七个dword。因此level1在`d2cb8c+4*(skill*50+1)`，与施放查表表达式独立一致。424aca以9876a8为首、0x278为步长调用436b00，type1按spl格式加载；436c30的有限排除表不包含140..146。436d71等读header，436e6a–4374e4逐行转置六槽。source保存每份完整解密文本与解密SHA、六槽值；中文乱码是旧韩文脚本字节按既有GB解码的显示，不据此猜译原名。

|等级|script|唯一启用资源|AN帧数/像素数|INA步序|完成/下阶段清理|
|---|---|---|---|---|---|
|1–3|140–142|ef210|28 / 100809|0..27各一次|1350 / 1375ms|
|4–5|143–144|ef220|18 / 60239|0..17各两次|1750 / 1775ms|
|6–7|145–146|ef230|19 / 123701|0..18各两次|1850 / 1875ms|

每级slot0为 `[1,1,2,0,1,0,2,0,1,0,94,resource]`，其余五槽12项全0。12项依次映射脚本内+38 active、+3c trigger、+40 attach、+44保留、+48 pass、+4c action、+50 timer、+54 motion、+58 posture、+60 Y偏移、+64声音、+68资源。+5c为构造器默认X偏移0，不是丢失的一列。source中slot0_dwords_hex是依据原文本与原loader重建的字段存储形式，**不是声称这些运行时槽字节原本就在PE文件内**。

437990只取active且trigger1；attach2在437a73选择target，monster对象沿437ade→417af0尾插自己的列表。effect+f4=pass1，4175b0在目标附加绘制阶段处理；沿已有T955原绘制链属于目标本体后的Y队列，不是全屏HUD层，不是给主人附着。motion0在436870跟随当前目标位置、offset[0,0]；不依据吸血概念创造飞向主人的第二层。

## 原图序列、混合与有限时序

ef210/220/230的INA只启用layer0、names均精确同名AN、bank0、direction1、action0；所有步flags32、五事件均−1。并非套数字命名猜测：45b38a读取名称、45b677只处理启用层、45aa43格式化`%s%s.AN`；同名是本批原文件事实。三AN全部marked RGB565，逐帧原边界、锚点、尺寸、payload SHA、解码XY/keep/RGB555 SHA已完整核。沿fireball_effect现有纯decoder逐帧解析；ef210有28帧，逐帧分包是为遵守公共parser上限26，不修改公共parser。没有预览PNG或alpha化输出。

混合仍为原稀疏写、背景×keep/30加源贡献、shift/OR后uint16截断，不能用普通alpha或通道饱和近似。INA逐步帧引用都在原AN范围内；没有额外INA音效。

436180每有效25ms阶段计数、阈值2推进一步，步数到`INA总步数−1`即归0并435ee0完成。4177a0先查completed，下一次目标阶段移除。故不是“总步数×50ms”：

- 7级tick0为frame0；tick72/73为step36/frame18；tick74（1850ms）归step0/completed；tick75清理。frame18有一次50ms显示区间，step37不获得额外完整50ms。
- ef210的最后frame27只在最后INA索引，正常有限路径到该索引立刻完成，不能强迫额外播出；ef220最后frame17和ef230一样已有前一个重复步的50ms区间。
- 完成函数尝试下一trigger；437ff3将1加到2，但六槽没有active trigger2，无新效果、不循环等待HP/服务器状态。完成归frame0后的同tick真实绘制相位没有Windows实测。

## 主人、目标动作及声音

主人type0 `hg000.ina/action3` 20步，50/25ms交替共750ms，五事件全−1；面向当前目标，保持当前装备avatar组合。这里只核type0动作序列，不把750ms泛化其它主人类型。动作不是HP恢复，也不会生成主人额外粒子。

posture1在436531对目标monster class2/3请求action2，已有state5死亡时不替换死亡。实际kind4不是物种号，目标action2长度和声音不能统一。仅重核T955已用的**resource1→mh001.ina**作为例子：18步、名义900ms，step2的第一事件148在离开step2时触发，即第6阶段150ms；0148.wav元数据与PCM哈希固定在source。其余普通怪物action2/音轨明确欠项，不无限展开。

437a88在每个启用槽创建后调用4218e0一次。本批唯一slot0音94，Sound.sct真实行`83\t94`；0094.wav PCM22050Hz/stereo/16bit/40435采样帧，1833.786848ms。4218e0先核原音效开关和音量，再送原mixer；粒子结束不在本有限路径停止声音。1–3级声音比粒子长约484ms，4–5级长约84ms，6–7级略早于粒子完成约16ms；不应强制裁成相同时长。没有听测Windows混音器或声道增益。

## 失败14与其它未知

原客户端把14与1都送到正常skill5单次创建，然后41aefa–41af0c额外创建type2脚本指针985850。`(985850−984708)/278 = 7`，原**etcspl007 → ef308**，attach2/pass1/action0/timer2/posture1、声音0。ef308普通RGB555 9帧4792像素、INA30步，前17步引用空frame0（flags32但零尺寸/零像素），850ms首次出现非空frame1，1450ms完成、1475ms清理。这个附加层和本级主体同时创建，不串行等主体完成；14仍有本级94声音和caster action3。

T991固定普通怪skill5路径的默认block100不预期14；本报告仅证明客户端如何处理14，不把它变成应追发制造的实服样本，也不擅自开放网页14确认。普通0才是本范围自然随机失败；99失败尾仍不作HP/收益解释。

41af1f–41af92成功还会置原客户端目标flag5；这不是服务器effectIndex或持续效果合同，不得据此创建服务器active5或等45。没有研究全部界面图标消费者。

未知账：实际Windows逐帧相位/声卡/混音；其它主人类型；除resource1外目标受击动作/声音；浮字字体颜色；移动/死亡/移除打断精确画面；9A实际广播去重与网络序；正常0/14实服样本与现配置/角色许可。产品接入仍须T991专属收据、当前身份、HP权威更新和生命周期保护；历史/snapshot不补播是网页策略，不是原包自带request_id。

## 可复跑交付

`python3 -B /private/tmp/t993-exclusive/probe.py` 默认只读，固定24原文件/原ASM/五纯工具依赖/三参考证据SHA，重新解析七级脚本、四效果、47窗口并与source逐字比较，核manifest交付SHA。`--write`也只允许本独占目录，仍须通过固定输入SHA。source中synthetic_trace是依据原计时转写的离线模型，绝不标成原exe运行轨迹。

交付 `report.md`、`source.json`、`probe.py`、`manifest.json`，另存verification.json。探索中一次查找不存在的spl文件名子串触发StopIteration，仅终止该只读小探针；随后直接核原格式字符串窗口。最终重建/只读重跑通过。未导出资源到公共目录，未运行全量产品测试，完成即停止。
