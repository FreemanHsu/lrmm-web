# T1023 · 原18Lv3宠278→本人type0有限施放表现

基线 `d9aeb5a3405c4db0f767a3cccfc2d227eed03aee`。只读1707原件与既有合同，在独占树交付builder、原证及离线资源包；没有实服、HTTP、SQL、服务、公共缓存或代码接线操作。本文的“原”指静态原资源和程序依据，不代表Windows播放或当前服务器结果。已读CURRENT/CONTRACTS有效补充、FEATURES当前覆盖与T923/T1016/T1018/T1020/T1021、T719、T904/T906/T907/T920/T921原表现与普通278图集合同。

**完整链可实施：18第3级→spl042→单层ef190、创建声音96；施法宠278→mh243 action3、声音169。主人type0是目标，不播放主人施法action3。** 没有发现此有限链缺原文件或缺字节。只导出成功表现；result14在原代码另加308，不在本资源包承诺内，不得借仅ef190把14称完整。

## 原路径和姿态

`skillinfo.sct`的18行名称遮蔽术、七级脚本40..46，第3级是42。原 `417f27..417f88`按技能和等级查脚本；`418133..4181d1`将kind3解析到目标主人对象；`4184ac+4*4`（18−14）指向 `41839a`，调用一次当前脚本trigger1，只有级别5才追加另一脚本，本级3不进入。`41843a..418443`请求宠state3；不是主人的750ms动作。原结果门 `401470..401540`仅1/14进入该表现，0/拒绝不借成功资源。

`monster.sct`278为顽皮球，普通及另一形态sprite均243，race5、原等级35。完整mh243 AN/INA沿T910既有普通图集；本包只提供action3的全部八方向引用，root复用已有278图集，不重建全部演员。layer0启用、banks5/stride26；action3基础帧为18×4、19×4、20×5、21×4，八方向bank `[0,1,2,3,4,3,2,1]`，后3方向镜像。17步，每步2个25ms逻辑阶段，共850ms；读取离开step6的事件169，名义第14阶段/350ms响一次。INA无其它action3事件。

宠物方向由原 `4181d1..41823e`使用目标格−施法宠格，按 `4483b0`的八向整数符号表确定；不是画布atan2。方向在本次开始时固定，目标主人原朝向保留。278不属于319/320免转向分支。

|dy\dx|负|零|正|
|---|---|---|---|
|正|0|1|2|
|零|7|0|3|
|负|6|5|4|

原SCT唯一启用槽为 `[1,1,2,0,1,0,2,0,1,0,96,190]`，其余五槽全0：trigger1、attach2目标、motion0、pass1、action0、阈值2、方向0、posture1、零偏移、声音96、资源190。`436531..436589`按原对象category1（主人，区别于网页角色外观type0）对posture1请求state0，守卫death5/8；宠/怪category2/3的同值则请求state2。不能混用宠受击姿态或给主人加施法action3。产品只可作为有限可取消姿态覆盖，不能改权威action、移动、网络坐标或状态。

## 原帧、透明、绘制与时序

原ef190 INA 2716字节完整，1方向、1启用层，名字ef190，唯一action0共30步；每步flags32、frame0..29，无INA声音事件。原AN 596975字节完整30帧、181373个稀疏写像素；逐帧完整边界、anchor、尺寸、payload及解码像素SHA在source.json。帧宽85..146、高65..179，原anchor x −75..−42、y −174..−43；不得统一居中或裁透明边。

AN为marked RGB565，保留原 `[x,y,keep,rgb555]` 四元组。稀疏未记录像素不写目的画面；已记录像素（包括26902个keep30）执行原加法/移位/OR和u16截断，不是普通alpha，也不是keep30透明跳过。原窗口 `454d40..454e06` 与 `4561b0..45627e`沿已有 `fireball_effect.blend_rgb565` / `LowFireballPresentation.helpers.drawFrame`，不重新实现混色。本独立builder将30帧分成有界单帧封装交既有 `decode_marked_an(max_frames=1,max_pixels=181373)`，沿T980方式，不扩大公共26帧上限、不改变其它技能。

原attach2将效果挂在目标主人脚点；`437ad4`调用主人尾插 `41a760`，主人的 `419b00` pass1及 `41a250` after-body绘制。用目标当前脚点−camera加每帧原anchor，在主人自己的Y队列、主体之后画；固定特效方向0，不随主人或宠旋转。移动时原粒子沿目标当前脚点走，姿态覆盖可单独取消。

从创建起step0可见。每2个真实25ms阶段前进1步；tick0..1为frame0，tick2..3为frame1，依次至tick56..57为frame28。原 `436180..4361dd` 在tick58到末索引29即归step0并完成；因此frame29存在且必须保留，但此静态有限路径不会常规停留绘制它。完成帧归0，主人列表下一阶段tick59先清completed再更新，名义1450ms完成、1475ms清理。SCT没有trigger2启用槽，原通用尝试后继不会创建新层。不得用动画finished清45，亦不得等45结束才删除该粒子。这里只给原逻辑阶段关系，实际Windows事件抵达/同帧排序和浏览器相位尚待对照。

|原声音ID|Sound.sct原行|WAV|PCM|采样帧数|触发|
|---|---|---|---|---|---|
|96|85→96|0096.wav|22050Hz / 2声道 / 16位|27917|ef190创建一次|
|169|131→169|0169.wav|22050Hz / 2声道 / 16位|9861|宠action3离开step6一次|

WAV全文件及PCM SHA均在原证，文件原字节输出，没有转码。沿现有玩家主动音效开关/音量，默认不开；音频ID仅本地播放索引，不发网络包。现场实际混音、加载延迟、Windows设备时序均未验证。

## 独立产物与root接口

`tools/build_pet_positive_assets.py` API `build_pet_positive_assets(client_root, output_dir)`，只允许本checkout新的 `var/t1023-*` 直属目录，拒绝已有目录、路径symlink和原源重叠，无cache入口。加载与解析前11个原源完整SHA全部匹配固定证据；schema固定，任一更改、缺原件、元数据不符失败，不留半包。

输出4文件：`pet-positive-assets.js`、`0096.wav`、`0169.wav`、`manifest.json`。JS global `PET_POSITIVE_ASSETS`，CommonJS亦导出。profile `pet18lv3-278-owner-type0-ef190-v1`，schema_version1/tick_ms25/skill18/level3/pet_level35/source_sha256/evidence_sha256；`effects`唯一ef190沿T906 slot形状，额外`successor_trigger:null`；`actors`唯一278沿T906的action3、17步、声音事件与8×17引用；`sounds`键96/169沿旧音轨shape；`target={kind:3,type:0,posture_action:0,preserve_direction:true}`。frames包含30完整原帧，没有把完整反汇编装入运行包；manifest保留metadata与三个内容文件hash，外部verification记录manifest自身hash。

root可沿PetFamilyPresentation的reset/observe/retainActors/step25ms/drawTargetAfterBody/casterPose/setSoundEnabled/setVolume/destroy接新窄模块；两者的目标身份结构不同，不直接把18送到负向PetFamilyPresentation。正向binding以当前真实主人actor与`target.kind3/id/entry_generation`为目标，caster冻结slot/generation/resource278/level35；context仍当前world/epoch/stream generation。正常画布需给已核278有限petCast action3支持，保持其它演员/普通图集不变。

建议仅本次live `pet_positive_operation` 的实际write_started_ms>0、当前epoch/entry/caster代际正确、confirmed/raw_result1/三项observed全true才消费一次。预约pending、无实写、快照hydrate、pet_positive_state恢复、prior_session、旧entry、重复request不得播。去重含epoch/owner entry/caster generation/request；context变动撤销旧资格，清理粒子/姿态/待加载声音，不能把去重缓存清空当重播授权。异常、0、14、拒绝、unconfirmed不播放此成功包；14若后续实现，须另核和提供308路径。三证门可能比原99当刻晚，这是现代客户端证据边界，不能声称零延迟Windows相位等价。

当前45仍由既有owner reducer权威处理；收据是历史事实。开始45→99→结束45→迟到MP允许历史confirmed，此时表现如被本次live门接受只能有限播施放视觉，不重新挂effect5、不生成时长、伤害或减伤收益。自然结束、覆盖、恢复均不可由本资源包推演。静态原SCT旧参数也不是当前服务器配置许可。

## 原证与验证边界

`docs/evidence/t1023-pet18-presentation/source.json` SHA256 `54fcf3034bb92acab987494462b4970a72a1b23a40d80bbd9a4f5ba91d81d28b`，包含11完整输入SHA/大小、38有限PE窗口hex/hash/反汇编、选定原表、完整ef190 INA、每帧像素hash、mh243 action3/全部方向、两声音元数据。共享解析器和复用原证的SHA亦冻结。原源只读；测试前后11文件mtime/hash相等。没有缺原件的推测替代。

原源probe通过；8项窄unit全过，包含全181373像素独立AN记录遍历（不用builder解码结果作为预期）、8×17方向公式独立预期、全源逐项破坏拒绝、截断/尾部/marker/尺寸/record损坏、完整INA拒绝、声音字节、输出隔离、两次fresh构建逐字一致。生成JS语法检查通过。初探26帧cap及方向数错误、首轮2项macOS临时路径别名夹具失败均保留，修正只收紧正确输入与规范路径；不把原失败改写为通过。

本交付不是页面已接入、真实18已发生、45自然期满/收益已实测、Windows视觉/听测或HPMP持久性通过。没有浏览器验收、默认全回归或共享缓存缺失测试；这些不属于本次窄builder边界。原资源不公开分发。提交后停止，root负责公共接线、缓存、正常页面和实服验收。
