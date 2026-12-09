# T883 · 技能13原表现的有限增量契约

2026-12-09；受托基线9deea8d1。只读固定原客户端、T766/T770/T869/T875机器归档及现low-fireball实现；只写本报告、T883任务单与var/t883。无实服/API/SQL/Chrome/凭据/进程/公共缓存操作，无提交。**最小资源与时序已足够实施；不是网页表现、原Windows或技能13实服验收。** 原伤害/MP/随机结果语义完全沿T875及root当前实现。

## 立即可用的结论

1. **spl230的全部六槽×十二字段与spl170/171逐项相等；spl231与spl172/173逐项相等。** 四份旧SCT和三份新SCT均对固定源重新核SHA/解密/比较，首行projectile speed都为15。因而13/lv1可复用现低火球`families['1-2']`的槽与ef002三action；13/lv2复用`families['3-4']`的槽与ef011/ef010。只复用表现矩阵，不把13等级、消耗或收据改成8。
2. 两级中心均另建spl232/ef296：slot0 `[1,1,2,0,4,0,2,0,1,0,219,296]`，其他五槽全部0。是**立即建立的有限地面层**，不等飞行命中，不是持续伤害/范围倒计时；原spl230首行45也不产生持续机制。
3. **219不能仅因0219.wav存在就播放。** spl232在创建时请求219，ef296 INA第18步另含219事件；但固定Sound.sct的189行没有slot219。现固定原加载路径不加载它，mixer缺槽即返回。最小实现保留这两个原字段，关闭中心219的可听播放，不补加载表或凭文件存在创造声音。85/86/87继续逐槽播放。

## 逐目标、中心与动作

T875原`41ae7e–41aeaa`：对每个可查到对象的实际95行先创建本级脚本trigger1，再比较该行kind/id是否都等于包中心；相等才立即再建232。T869的完整`41aa80–41af1f`窗口已经包含共享查找/方向/caster动作，本次复验原字节，不重新研究整套95。

- 中心是同一实际行的附加效果，不是额外补一个名单外对象；空名单、中心未在名单或中心对象查找失败均不补232。目标未绑定/换代只报告服务器行，不从范围预览生成演员。
- 每个有效目标有独立槽链、时钟、完成标记、声音调用。**lv1的N个有效目标原路径会在同一caster上各创建一个ef002蓄势槽并各尝试85**，不是一条蓄势后扇出N个目标；不可为“去重”合并为一个槽或一次声音。lv2每目标立即创建ef011并尝试86。中心另有232，但不多建一条目标链。
- 依T766：lv1蓄势450ms后飞行，飞行同格判定后命中750ms；lv2立即飞行、命中350ms。飞行时间不固定，完全沿既有整数脚点/速度15/轴误差/残余步/地图投影/目标实时位置规则。到达tick仍执行原移动和timer；有限末步归0/下一owner清理沿现实现。
- 蓄势在caster本体后；飞行和命中在各target本体后，保留owner的Y排序。多个目标实例不能共享一个`current`槽链，否则后行会覆盖前行。caster state3可在展示层保留一个pose，方向按有效服务器行顺序取最后一行，沿type0交替50/25ms共750ms；不能永远朝所选中心。
- 命中posture2请求目标action4。只复用T770已核419空闲目标的12步/24有效tick/600ms与攻击、死亡优先规则，粒子结束不截断pose。其它怪物action4不能仅凭图集存在标完整支持。**中心232 posture1对怪物请求state2/action2，并非idle**：原436363置bl=1，436544比较actor class+48；class1的posture1走436569请求0，class2/3走436582请求2（同T750已有说明）。因此不能把T869正文“posture1要求0”泛化到怪物。中心此前的state2尚未结束时，随后飞行命中请求4须按T770拒绝，不排队补播；非中心目标没有这条232带来的state2。
- 中心action2只能复用已有受限原动作覆盖及其已核目标clip/事件；不能套600ms action4或悄悄丢掉action2的原事件。若首批不接完整中心pose，明确标“中心姿态部分支持”，不要强加idle、伪称全动作一致，也不要无条件创建与state2相冲突的action4。所有pose不改变网络位置/HP/action，不强盖死亡；完整多效果动作仲裁仍是欠项。
- 原13分支没有额外行result门，抵挡行另有公共抵挡表现。当前最小适配先对已支持总1/行1绑定目标播放；行14保留服务器文字结果与“抵挡视觉未验”，不标完整原表现，不借本任务扩展etcspl007。failed/random0、拒绝、冲突不启动成功效果。
- 可信同代对象HP0仍可保留粒子/中心，死亡pose优先；不能因为95前已到6E就把整个成功表现删除。对象实际移除或换代立即清理，绝不移挂到同id新怪。

## 新中心资源：ef296

|字段|固定值|
|---|---|
|脚本/槽|spl232 / slot0 / active1 / trigger1|
|附着/绘制|attach2 target / pass4 / offset[0,0] / motion0 / posture1|
|INA|action0、direction0、bank0、单启用layer0、flags32、无旋转|
|AN|13帧、562739稀疏写像素、marked0x7531、全部payload/行结束边界闭合|
|联合范围|`[-214,-145,199,195)`；最大单帧402×340，沿原锚点，不裁成固定半径|
|时钟|真实25ms阶段；阈值2；pass4每tick两次timer，所以每INA步25ms|
|完成|56步；到step55立即归0并completed，名义1375ms；后续目标清理阶段删除|
|后继|无启用trigger2，不创建第二段|

完整帧步表按帧0..12重复次数为：`[4,4,4,6,5,4,4,4,4,4,4,4,5]`。由于末索引立即归0，正常可见各帧持有毫秒为`[100,100,100,150,125,100,100,100,100,100,100,100,100]`；最后一个声明步仍应保存在资源，不削掉原数据。完成到清理间可短暂画归零帧；不要承诺精确1400ms删除，pass4背景更新和owner清理的场景先后仍沿T869限制。以上是静态计数推导，非原Windows收包到像素的测量。

`step18.events=[219,-1,-1,-1,-1]`，其它55步全部五个−1。必须原样保存，不套area-heal全步无事件的断言。已核effect timer `436180`只推进/完成，不读取INA事件；本任务没有增加一个通用INA事件播放器，也不从此元数据推定在450ms再播一次声音。

中心pass4在地图后、普通实体前绘制，更新跟随同代target当前脚点(0,0)，不能固定点击位置、加85偏移或随方向旋转。pass4双timer、背景注册/层次、owner清理复用T869；多目标普通槽仍保持T766每tick一次timer，不因同一技能将所有槽加速。

现`decode_marked_an(bytes,max_frames=13,max_pixels=562739)`可直接使用，默认尺寸上限512足够；无须改公共decoder。keep0..30均存在，其中keep30为17676像素；白底通道溢出17358像素。继续现OR后word原混色：逐通道`s+floor(d*keep/30)`，再`((((r<<5)|g)<<6)|b)&0xffff`，不作通道饱和、不删keep30、不改PNG alpha。保留完整13帧、原锚点、稀疏像素与逐帧decoded hash。

## 219声音的有限源核查

固定声音表SHA沿T766；`4212f4–421345`第二列同时决定slot和`.\\data\\effect\\%04d.wav`。固定反汇编中`453ee0`唯一直接调用在421340；它把加载句柄写到指定slot。`45418e–45423f`分配并清零声音槽；`453f60–453fa2`先检查设备/容量/槽句柄，空slot在453f94直接退出，**没有“未加载就按文件名即时加载”的回退**。这是当前固定普通加载路径的结论，不宣称全部外部修改/其它版本/间接调用都已排除，也没有Windows听测。

0219.wav确实存在，SHA `fea46702c3981fa82ac113796f584bf57ae03f942dce526683a1546143880f15`，PCM mono/16bit/22050Hz/22048采样帧（约0.999909s），长度44322B。只作为来源元数据；**首批运行资源不必发布0219.wav，不调用Audio播放219**。manifest可记`requested_sound:219,loaded_by_sound_sct:false,playable_sound:null`，与原脚本sound219及INA event并存。未来若有原运行时确实加载219的新证据再单独调整，不阻塞当前表现覆盖。

目标声音85/86/87及其mono/stereo、时机和自然结束沿现low-fireball包；逐槽一次尝试、用户后来开声音不追补。网页上下文失效释放音频仍是现安全生命周期规则，不把播放失败变成技能失败。

## 最小实施接口建议

本段供root冻结公共契约，不自行修改CONTRACTS或共享代码。

- 新固定profile建议`area-damage13-low-fireball-ef296-original-v1`；目标资源引用已校验`LRMM_LOW_FIREBALL_ASSETS.resources`和85/86/87，不复制/重解旧33帧；新包只含固定spl230/231/232映射、ef296原13帧/完整56步、来源SHA及219未加载元数据。若发布自包含包，也须逐项复用已核旧资源，不放松旧技能8的validPack/收据门禁。
- 新`AreaDamagePresentation(lowPack,areaPack,options)`接`observe(operation,context,bindings)`、`step25ms(bindings)`、`drawBackground`、`drawCasterAfterBody`、`drawTargetAfterBody`、`casterPose/targetPose`及retain/reset/destroy。复用低火球纯运动/混色/槽时钟逻辑，不能把area_damage收据伪装成fireball或把level2伪装成8/level3。现LowFireballPresentation只有一个current且校验skill8，不宜直接当群伤实例入口。
- observe接受可信live `kind:area_damage,skill:13,level:1|2,status:confirmed,raw_result:1,mp_observed:true,area_observed:true`，非prior/snapshot；消费一次context+request_id，逐results顺序建同代kind4/行1绑定链。冻结操作等级、目标kind/id/resource/entry_generation与真实actor/caster引用。死亡对象不等于换代；未绑定行仍消费，未来对象出现不补播。
- bindings沿现低火球提供整数actor.pos/caster.pos、地图宽高、owner/target格、target当前方向/死亡/有限action4信息及单调`logicTick`。统一25ms阶段分发：同/旧号忽略、跳号不追补、draw不推进/建后继。每行独立槽状态与target pose；caster方向最终按实际有效行序。中心232的state2须进入展示动作仲裁，不能只读网络actor.action而忽略同组件刚请求的state2；未实现这一层时将中心受击pose保留部分支持。
- 中心实例只在该行等于operation.target且同代绑定有效时建立；EF296的生存不依赖该行飞行链是否完成。地面阶段独立调用两次timer，正常owner阶段负责完成清理。最小网页可明确固定为“完成后的下一有效阶段清理”，并保留原同tick调度相位未测说明。
- 观察确认比原客户端95即播略晚，保持现可信回执门而不为视听再施放一次。动画永不再次扣HP/MP、不等飞行才确认伤害、不产生active_skills13/撤销包/重发。world/epoch/generation/map切换、离线、pagehide和destroy清理，历史收据不补播。

有限验证只需本批增量：两级映射/目标多链不覆盖；lv1重复caster槽和逐槽声音；中心只在真实行且立即创建；中心56步/55完成/双timer/原事件保留/不播219；中心state2优先及后续state4拒绝（若实现pose）；pass4层次及跟随移动；同代死亡保留粒子、换代清理；空列表/未绑定/重复/历史不补播。已验低火球整数运动、混色和419动作直接复用既有测试证据；不因显示资源变更重跑已验经济流程。真实13经济、随机失败及恢复由root当前任务单独闭环。

## 可复跑证据与停止边界

运行：`python3 -B var/t883/verify_source.py > var/t883/source.json`。最终exit0：22源SHA；T766 27/T770 3/T869 19/T875 4个既有客户端窗口原字节相等；新增5个声音有界窗口；两组脚本全槽等价、中心常量/skill13映射、ef296完整INA/AN稀疏解码/keep/overflow、189行声音表及0219完整PCM长度核对通过。

- `source.json`：202546B；SHA256 `62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839`。
- `verify_source.py`：SHA256 `85d032cc1c6a01b080ec8a951d882066ea3652d5d52f6eed8cf508373c84495b`。
- ef296.an：`eae9b27ceaba791a3e74632d1343df947a1d241f098ed633ca9ec773d6500dde`；ef296.ina：`0447ae00f0efc5fe3aa49c0b421338a3f572cd29eadca1b3fcdcbd98365e8725`。三个新SCT和完整旧源pin均在JSON。

初次探索的宽上限触发公共decoder既有cap；probe随后按实值调用。归档T770窗口使用start而非va、路径格式为Windows反斜杠均已按原值修正；“所有INA事件为−1”的研究假设被step18原事件推翻并写入契约。这些是研究脚本/假设修正，无产品代码改动。最终通过后不再扩研通用音频/动画框架。

root验收后需先归档`var/t883/verify_source.py`和`source.json`再清理该var（本单脚本当前仅在该目录，不能先删除）；无子worktree/分支/会话/进程遗留。尚未验：原Windows逐帧/设备混音、罕见动作调度、14抵挡表现、远端/非怪物、多角色完整动作；网页集成待后续实施。本研究已足够，至此停止。
