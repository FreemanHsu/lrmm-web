# T719 · 角色治愈自有出战宠物的原版表现最小契约

2026-12-08；受托基线 `9562ed3`。有限只读研究完成，可供 root 实施；只写本任务文件、未提交。没有登录、SQL、API、浏览器、缓存构建、进程或配置操作。复用 T709、T064/T068/T070/T074、CONTRACTS 固定自疗表现和现有原资源；T716 actual02 的业务成功与恢复证据不重做。

**可直接复用 spl154 / ef140 / 0095.wav；需要把角色施法姿态、目标宠物姿态、目标特效三个表现对象分开。** 本次新增确定差异是：角色 action3 朝向目标格；宠物保持自身方向并播放 action2；ef140 挂在同一代际宠物的脚点，走宠物后绘制层。不能只把现有 self-heal.draw 的坐标换一下后宣称完整。

## 已有成功与范围

T716 `docs/evidence/t716-pet-heal-actual02/report.json` 的 `cast_receipt` 已是 pet_heal / 6lv5 / confirmed，目标 slot1、generation2、resource2035，三证均 true。这里仅将其作为已通过业务路径、目标资源和后续离线回放来源；不把该次自疗 renderer 未接的界面当作宠物原表现已验。后续 root 正常新操作须重新绑定 fresh 目标，不能使用历史 generation2 授权。

本契约只涵盖角色施放到自有存活 active 宠、固定6lv5。其它技能、宠物施法、其它玩家目标、Windows实时逐帧/声画对照仍在范围外。

## 原调用与方向

- `41aa80`按技能/等级先取得脚本154，与 target kind 无关。`41ab7d–41abd5`对 kind0..2 使用各自可见宠物表 `19ec79c + kind*12`、以 target owner entity 查对象；找不到直接退出。随后与角色目标共用 `41ac25`及默认成功效果分支。`spl154+27=0`，不会进入宠物的 `417a30`附加受击/数字处理；不能按99.value画治疗数字或伤害。
- `41ac25–41ac76`读取 caster `+b0/+b4` 和 target `4504e0`返回的 `+b0/+b4`，按 **目标格－角色格** 调用4483b0，将结果写入caster方向。`450410`用同一两个原字节格坐标调用44e450，后者恰为现有 gridToWorld `(x+y+1)*32,(y-x+1)*16`；所以这里是格差，不是画布像素atan2或镜头坐标差。
- 固定格差的原方向表如下；无需按距离大小调角度。相同格返回0。方向只在开始时确定，不随随后目标移动持续重算；宠物自己的方向不被此调用重写。

|dy\dx|负|零|正|
|---|---:|---:|---:|
|正|0|1|2|
|零|7|0|3|
|负|6|5|4|

- `41aee7`创建一次 `437910(caster,target,trigger1,type1)`，之后 `41af11`调用caster状态3。角色继续用当前装备/颜色组合 action3；现支持type0的20步、50/25ms交替、750ms复用，不改变 pack 的原方向0资源声明，而是运行时 pose 提供0..7方向。不要把宠物方向或方向0强写给角色。

## 目标宠物姿态：必须与自疗区分

`436531`读取槽+58=1后按对象类型分流：角色type1（+48=1）调用state0；**宠物type2/3则在非state5时调用state2**（43656d–436586）。宠物基础构造417912/41793f写虚表51ba88及type2；其虚表+28为416a70。该setter保存原状态、将state置2、step/counter归零，保持已有方向；416b90把state直接映射INA action2。

这段是目标受到治疗的本地姿态，不是攻击请求或战斗成功。不得通过写 attacks/fighting 或伪造 combat 事件来触发。现 `GameplayUI.sprite()` 的战斗450ms近似窗口不适用于这里：应用一个独立、一次性且绑定目标代际的 pose override，用现有 resource 的 action2 clip，从step0按原宠物speed2每步50ms播放，达到完整步数后撤销override。原416c26–416c6f在step达到count时对state2..4调用state0，不循环action2。

已有可直接使用的资源（只读原INA与已构建clip核对，无重建）：

|resource|原Monster SCT sprite|原 action2 步数/默认时长|INA事件|
|---|---|---|---|
|2035（T716目标）|mh731|21 / 1050ms|五事件字段每步均-1|
|2034（同历史会话另一宠）|mh735|13 / 650ms|五事件字段每步均-1|

mh731/mh735均8方向，现gameplay-assets已含对应clips。不要统一写750ms/450ms，也不要对所有资源猜1050ms。未检查其它目标resource的action2声音事件；其它资源可复用确定的通用姿态机制，但未读其INA不能声称其声音与本两种完全相同。若首批实现只完成ef140与角色动作而尚未接目标action2，应明确标“部分表现”。

## 特效位置、层级、声音与时间

spl154唯一active槽仍为trigger1、attach2、pass1、action0、speed2、stationary0、target posture1、offset(0,0)、sound95、resource140。不存在另外一套“宠物治疗光圈”。

- 437a73把目标指针传给436330；静止附着每次更新取target屏幕世界位置 `+30/+34` 加(0,0)。web绘制使用**目标 actor.pos**减camera再加原AN frame anchor，跟随目标的渲染位置，不用caster、不固定发送前格位置、不加宠物身高或es017的+85。
- pet attach走417af0的宠物效果链表；417600为宠物本体绘制，417620调用4175b0后绘制pass，按effect.f4<=1画。本效果f4=1应在**目标宠物本体之后、该目标所属正常y排序位置内**绘制，不放角色draw之后或全场最后的HUD层。首帧[-36,-174]、71×71，包络[-73,-204,66,8]及精确marked565/keep30混合沿T068包。
- ef140方向始终0，不能与角色八方向一起旋转/镜像。42步21图；25ms tick、2tick/步，2050ms完成并重置frame0、下一25ms tick删除；宠物4177a0也先看completed再update，因此与角色自疗同一末帧/下tick清理模型。无需另造目标动画时钟。
- sound95在437a88创建附着之后立即触发一次，仍为原0095.wav，约2.239274秒；不等待750ms或1050ms姿态结束，也不按HP增长才播放。2035/2034 action2没有额外INA声音，故这两个目标只需现有0095音轨。播放失败不改变业务结果；已开始声音正常结束，不为配合2075ms视觉寿命截断。现renderer的迟到音频防护、用户开关/音量可沿用。

## 开始、取消及恢复边界

原native本人成功99入口调用上述表现，不等待own9A；目标未找到则不构建替代对象。网页继续沿已通过的更保守三证confirmed事件时开始，与native99触发存在收包/分派时差，不宣称逐tick等时。满HP同值成功仍播放。

网页最小开始守卫：当前live ready / 同world、epoch、stream generation；kind=pet_heal、skill6、level5、status=confirmed、非prior_session、唯一request_id；target slot/generation/resource必须与当前world.pets及渲染actor一致。slot是0..2；当前sim actor.serverSlot是slot+1，不能用sim.pets数组下标匹配。检查缺失或歧义则不播放，不借用其它宠物或本人作为目标。snapshot/HTTP终态/历史重登记录不重播。

- 选择/取消、发出98、单一BD、pending/unconfirmed/rejected均不启动成功表现。发送后本地取消不撤回请求、不退款。
- 同一目标继续移动：原静止效果跟随目标，不因caster开始移动就删掉ef140；caster新移动/战斗/死亡可沿现cancelSkillPose撤销caster pose，目标姿态被目标新动作打断时仅撤销其pose。后续正常动作优先，不重启本次动作时间线。
- 目标撤回/替换/代际变化时清除该目标效果和目标pose，不把效果转到占用同slot的新宠；原宠物析构4176cc/4176d3销毁效果列表支持对象消失清理。网页同时停止该实例待播放声音，已播放声音是否在对象移除即截断属网页清理选择，不冒称原声卡按对象停音。
- 新epoch、换图、stream重置、非online、pagehide等沿现reset清全部实例/音频；恢复只同步真实状态，不能倒填旧成功或补播放。目标死亡时至少不覆盖死亡姿态；原已附着光效是否随死亡立刻消失本轮无证据，不能把“死亡即删光效”标成原行为。

## root 可直接实施的接线范围

1. 复用 SelfHealPresentation 的既有pack、blend、timer与sound生命周期，新增固定pet_heal入口/实例或显式模式；无需新图集、SCT解析器、协议、泛化技能引擎。分开caster pose（direction参数）、target pose（resource clip/action2）与target draw。去重/上下文守卫保持，不能让新增pet入口削弱self_heal旧限制。
2. world-player `skill_operation`已有当前context门禁；pet_heal成功分支需先绑定真实pet actor并计算格差方向。现 `if(selfHeal.observe(...)||selfEvasion.observe(...)) sim.player.direction=0`只适用于旧自用技能，不能吞掉新方向。重新快照只reset。
3. `actorDraw(character)`仍提供caster action3。`actorDraw(pet)`当前 `gameplay.pet()`成功就提前return，目标后效必须在这个真实宠物分支返回前绘制；不能只放在generic fallback尾部。GameplayUI.sprite增加独立可选pose输入或等效明确接口，按已知clip时间override，不能写战斗map。动作和效果检查slot+1/generation/resource。
4. 有意义的有限离线验收：九格方向；目标2035 action2 1050ms及角色750ms独立结束；同一tick效果只挂一个宠物；移动跟随/遮挡层；同slot换代不转移；重复/旧epoch/snapshot/未确认零播放；有开始音频/迟到音频清理；自疗旧路径不退化。root可回放T716已有真实confirmed和快照，不需为研究重发经济操作。

## 证据与未验证

本轮重新匹配原EXE与原线性反汇编整文件SHA；有限读取上述函数地址。6个T064关键已归档机器码窗口逐字节对同SHA EXE匹配；11个新增窗口直接从原EXE提取并在本文件归档。Monster SCT原SHA匹配已有source pin，2035→731、2034→735与现有pack一致；两份原INA只读确认步数、方向、事件并记录SHA。没有运行默认全项目测试、复跑已通过经济验收或生成任何var产物。

尚无Windows宠物治愈逐帧/音频测量；原实际tick相位、末尾frame0可见性、动态speed、原对象移除对全局声音的影响、其它resource INA事件不能推断。它们不阻碍上述2035有限表现接线；真实表现验证由root统一安排，T716业务成功/恢复不必重验。无独有临时证据需要保留，本单交付即停止研究。

<!-- T719-ARCHIVE -->
```json
{
  "source_sha256": {
    "client": "666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a",
    "client_asm": "baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e",
    "monster_sct": "accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820",
    "mh731_ina": "f033f225747744863fea084c6ef52c9686ad7a582ddf61fb010d9a63da1fd905",
    "mh735_ina": "e26b03ca2517dfd691d36745d9890dd4fda8be617ea3f66295a901da3f5bc5e4"
  },
  "reused_T064_anchors": [
    "skill level lookup and script enabled",
    "single effect then actor action3",
    "direction for zero delta",
    "effect instantiation trigger attachment sound",
    "effect target posture handling",
    "effect follows target"
  ],
  "anchors": [
    {
      "label": "pet target lookup by active kind and owner",
      "va": "0x41ab7d",
      "end_exclusive": "0x41abd5",
      "hex": "3c0277540fb6c08d34408d4c2444518d542418c1e602528d8e9cc79e01e82126ffff8b003b86a0c79e010f84e50300008b70108a83cf76980084c0746b8b44244c8b4c24486a006a0050516a006a028bcee85dceffffeb50",
      "sha256": "3214164f40ea8a31c1c30d7442645dea21d503efd65b0c49d3ca0f2580c4fff8"
    },
    {
      "label": "caster direction from native cells",
      "va": "0x41ac25",
      "end_exclusive": "0x41ac7c",
      "hex": "8b8fb40000008b87b00000008d542414894c2428528bce89442428e89b5803008b08894c241c8b50048d4c241489542420e8156d03008b5424288b4424208b4c241c2bc28b542424502bca51e83ad7020088878e000000",
      "sha256": "0016e6b939322c4a457cc4c1f3a15a4a348ad3365cdf899a6bc743bebda6a3b0"
    },
    {
      "label": "native grid position accessor",
      "va": "0x4504e0",
      "end_exclusive": "0x450501",
      "hex": "518b91b00000008b44240889108b89b4000000c704240000000089480459c20400",
      "sha256": "40b34e3b40507a09175345883ad65d87efb2a70fe7906da49c904471859f4eaa"
    },
    {
      "label": "pet constructor type2",
      "va": "0x417912",
      "end_exclusive": "0x417957",
      "hex": "c70688ba5100e803f9ffff894704895f088dbefc0000008bcfc644241801e82bf9ffff8b4c2410894704895f08b80200000088464866894644889e88000000889e8e000000",
      "sha256": "a0b61615d64ec06585962646696f5106af7454749de583074bcde878c24f7778"
    },
    {
      "label": "pet posture setter",
      "va": "0x416a70",
      "end_exclusive": "0x416b1c",
      "hex": "660fb6818e0000008a54240480fa0466c7414402006689414675128a81880000003ac2751f889188000000eb2d80fa0275168a81880000003ac27563889188000000eb163c0274548a81880000008881e00000008891880000008a818800000033d23c0275086689513e668951423c0475086689513e668951423c05750e66c7414005006689513e668951423c0375086689513e668951426689513ec204003c0475a5c6818800000002ebae",
      "sha256": "0b4f8615065c988078ba15972de4084cfac0d2877edadc3d9f5abc104aaed6f0"
    },
    {
      "label": "pet action timer including INA sound and end",
      "va": "0x416b90",
      "end_exclusive": "0x416c80",
      "hex": "53568bf18a868800000033db3c0574170fb6c866394e40740866895e3e66895e42660fb6c0eb05b805000000660fb6968e0000008b4e24668946406689564639190f84a700000066ff4642668b5642663b56440f8c8f0000008b09578b79283bfb0f84800000000fbf4e3e69c94a0100000fbfd08b8497800000008b90880000000fbf840a400100003bc37e0950e8bdac000083c40466ff463e0fbf4640668b4e3e8b9487800000008b3a0fbfc13bc77c318a86880000003c0272233c0476173c05751b495f66895e42889eec00000066894e3e5e5bc38b16538bceff522866895e3e66895e425f889eec0000005e5b",
      "sha256": "aa8a04ef0dc2ef296297de2f2e3e87347fc3f0894ac2f94508a2fc0cc76d31b1"
    },
    {
      "label": "pet effect foreground pass",
      "va": "0x4175b0",
      "end_exclusive": "0x4175f2",
      "hex": "578bf98b870401000085c074318b8700010000568b303bf07423538b5c2410908b4e0883b9f4000000017f068b0153ff50148b363bb70001000075e45b5e5fc20400",
      "sha256": "7ab7271c9fcdeae679532c72e6315a53dc105d951995b7fca51ba84844178882"
    },
    {
      "label": "pet body and post body virtual passes",
      "va": "0x417600",
      "end_exclusive": "0x41763b",
      "hex": "56578b7c240c578bf1e8d2feffff578bcee82a9d03005fb0015ec20400cccccc56578b7c240c578bf1e832fdffff578bcee87affffff5f5ec20400",
      "sha256": "8c0379f531f123993edf213ffb262db7b7a5c61aac7873f76c7d5c573f926158"
    },
    {
      "label": "pet effect update and delete",
      "va": "0x4177a0",
      "end_exclusive": "0x417821",
      "hex": "51568bf18b860401000085c074708b8e000100008b013bc18944240474608bff8b48088b91f400000085d2742283fa01741d83fa0274188a91e000000084d2742f8d442404508bcee833fcffffeb218a81e000000084c0740e8d4c2404518bcee81bfcffffeb098b11ff52088b4424048b003b86000100008944240475a25e59c3",
      "sha256": "b50b72d7bfd8dbdb57e4d92d7dd123efedd8c13b6883b43f62fb4d1f8aab2bc1"
    },
    {
      "label": "pet destructor clears effects",
      "va": "0x4176be",
      "end_exclusive": "0x4176d8",
      "hex": "c70688ba5100c744241402000000e8cffcffff8bcee8c8fdffff",
      "sha256": "89605ca227fcac24bf12f282855bd4b0f22bdde45d94a59c36eb88dbf02035c4"
    },
    {
      "label": "pet virtual table",
      "va": "0x51ba88",
      "end_exclusive": "0x51bab4",
      "hex": "907941001004450030784100906b4100906e41000076410020764100a0714100c072410060774100706a4100",
      "sha256": "0c3e75dedc85028d055e48479713886c30d388cb34f946b548e4b3e0e32c84b8"
    }
  ]
}
```
