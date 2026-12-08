# T766 · 火球1–4级有限原版表现契约

2026-12-09，共同基线53afc37。只读原客户端固定SHA与既有T735/T749/T752依据；本单仅新增报告和probe、更新本任务，生成资料仅`var/t766-fireball-level`。无实服、网关、SQL、Chrome、原程序执行、进程控制、配置、共享缓存、生产代码或公共文档修改。**已经足以实施两个低级表现族；不是原Windows、网页或低级真实施放验收。** 5级完全复用T735，不重解其资源。

## 最小实施结论

1–2级共享三槽，3–4级共享两槽；两对SCT的完整12行×6槽数值逐项相同，只有首行成本/SP/CD等业务参数不同。原`41aab7–41aafa`按skill/level查脚本，8分派表确实到`41acc2`；该分支只创建trigger1，且仅level5再追加spl175。因而可以用两个固定asset profile覆盖1–4级，同时保留现有5级profile。不能仅放开5级门禁、同时创建所有槽或让客户端任意选择施放等级。

低级确有飞行段。飞行槽属于目标效果列表，但从创建当刻施法者脚点出发；没有5级ef020全场背景pass。需要增加真实caster引用/脚点、原25ms显式更新和地图像素转格函数；业务API、MP/99确认、权威伤害无需改变。**后继创建发生在前槽有限完成或飞行同格判定时，声音随各槽创建，命中姿态要求action4而非现有5级action2。**

## 精确槽矩阵

slot从0计。资源均单方向0、bank0、只启用layer0；INA层rotation均0、aux均0、所有有效步flags32、全部5个事件字段-1。无方向镜像，不旋转飞行图。

|等级→脚本|slot / trigger|资源 action|attach|原pass|step阈值|motion|posture|offset|立即声音|结束条件→后继|
|---|---|---|---|---:|---:|---:|---:|---|---:|---|
|1→170、2→171|0 / 1|ef002 action0|1 caster|1|2 tick|0|1|0,0|85|有限step9归零→trigger2|
|同上|1 / 2|ef002 action1|2 target|0|3 tick|1|0|0,-20|86|两像素位置投影同格→trigger3|
|同上|2 / 3|ef002 action2|2 target|1|2 tick|0|2|0,0|87|有限step15归零→无active后继|
|3→172、4→173|0 / 1|ef011 action0|2 target|0|3 tick|1|0|0,-20|86|两像素位置投影同格→trigger2|
|同上|1 / 2|ef010 action0|2 target|1|2 tick|0|2|0,0|87|有限step7归零→无active后继|
|5→174+175（复用）|两个独立trigger1|ef021 action0 + ef020 action0|2 target|1 + 4|2 tick，各1/2次timer|0|1|0,0|94 + 0|T735既有850/375ms及清理规则|

槽字段顺序保持原12行：`active,trigger,attach,raw44,pass,action,ticks_per_step,motion,posture,y_offset,sound,resource`。script初始x offset为0；本调用额外高度0。`raw44`在飞行槽为1，静态为0，保留原值但不擅自赋业务名。action值同时复制到effect+f8；**motion=1分支以+f8是否非零选择ping-pong/循环**，所以不能让“飞行统一循环”。首行第9字段15经loader写script+2b，`4364da→43652e`读入effect虚表+2c→450540，设置移动速度byte+ac=15；与step阈值2/3是不同字段。

1–2级三槽数值分别为`[1,1,1,0,1,0,2,0,1,0,85,2]`、`[1,2,2,1,0,1,3,1,0,-20,86,2]`、`[1,3,2,0,1,2,2,0,2,0,87,2]`。3–4级两槽为`[1,1,2,1,0,0,3,1,0,-20,86,11]`、`[1,2,2,0,1,0,2,0,2,0,87,10]`。全部剩余槽active=0，不能从资源名猜槽。

## 时序、绘制与继承

原40Hz逻辑沿T064，effect虚表51c700的+8=436870、+c=436180、+14=436160、+2c=450540，probe逐指针核对。低级pass0/1每owner tick仅一次update→timer，无T735 pass4双timer。

|资源 action|完整INA frame序列|运行规则|
|---|---|---|
|ef002/0|0,0,1,1,2,2,3,3,4,4|每50ms一步；到step9立即归零并complete，名义450ms，随后创建飞行槽|
|ef002/1|5,5,6,6,7,7,8,8,9,9,10,10|每75ms推进；motion且action非零，原step序列0→1…10→10→9…0→1…，不得播到step11后才反向；到达判定独立终止|
|ef002/2|11,11,12,12,13,13,14,14,15,15,16,16,17,17,18,18|每50ms一步；step15立即归零complete，名义750ms|
|ef011/0|0,1,2,3,4,5|motion且action0：每75ms推进，到step5立即归零；运行循环0…4，原文件frame5仍应完整保存|
|ef010/0|0,1,2,3,4,5,6,7|每50ms一步；step7立即归零complete，名义350ms；原文件frame7仍完整保存|

以上时间均从该槽创建计，不是收包到命中的固定时间。第一个逻辑tick/同tick后继是否已经执行一次owner更新取决于原场景阶段，未Windows实测；网页必须明确选用既有实际25ms阶段，不能在补帧时伪称原阶段已执行。完成tick归零可短暂画首图，下一实际owner completed检查才删除旧槽；创建后继和删除旧槽不是同一动作。

`435ee0`先置completed，再按type1检查下一槽trigger与当前是否不同；`437ea0`重新查caster和target，任何查找失败即返回；`437ff3–438013`读取当前槽trigger+1，再由`437990`的active/trigger精确门创建。不能通过对象销毁触发后继；飞行移动目标须同代原对象，网页更严格保留epoch/world/stream及entry_generation，禁止重新挂到同id新怪。

pass0与pass1均由owner的`f4<=1`绘制分支输出（怪物4175b0、角色419b00），在各自本体后的既有Y排序位置。蓄势画在施法者body后，飞行和命中画在目标body后；**飞行图不按自己的y另建全局前景/背景队列**。既有FireballPresentation只画target，不能直接承载caster蓄势槽。完成时可能同一阶段存在旧槽首图与新槽，不能用单一`currentEffect`覆盖而声称精确等价。

## 飞行的原整数规则

`437a73`传target作为owner，但仍把caster+30/+34当作初始化的起点参数。`4363f3–4364aa`得到：

```text
P = casterFootAtSlotCreation + (0,-20)
D = targetFoot + (0,-20)
error = 0; speed = 15; residual = 0
```

静态motion0每tick跟随所属actor当前脚点+offset。飞行motion1的436913每tick重算D，P持续保留，不因caster后续移动重置；用最新同代target渲染脚点追踪，不能冻结创建时目标位置。

`436964–4369d8`先调用44e4f0把P、D分别转地图格；相等就complete并触发后继。随后仍走4507a0和本tick timer。**到达是同格而非P==D，更不是服务器伤害时刻**。44e4f0的整数公式（除法向零截断）为：

```text
cellX = trunc((x + 2*(16-y))/64)
cellY = trunc((trunc(x/2) + y - 16)/32)
cellX = clamp(cellX, 0, mapWidth-1)
cellY = clamp(cellY, 0, mapHeight-1)
```

4507a0不是归一化欧氏向量。每tick先取`dx=abs(D.x-P.x),dy=abs(D.y-P.y)`和两轴符号；保留跨tick整数error，执行至多`speed+residual`个子步。x主轴与y主轴分支的比较**不对称**，须按原指令保留：

```text
if dx > dy:
    if P.x != D.x: P.x += signX
    error += dy
    if error > dx:
        if P.y != D.y: P.y += signY
        error -= dx
else:
    if P.y != D.y: P.y += signY
    error += dx
    if error > 0:
        if P.x != D.x: P.x += signX
        error -= dy
```

每子步若P==D便退出、error清0、residual按原byte写入`(speed - iteration) & 255`；未到精确点时本tick末residual清0。初始residual0来自movement子对象构造。普通飞行大多在下一tick的同格检查提前结束，仍不应悄悄用距离/15或线性插值替换这些分支。地图边缘clamp、移动目标与同格起点保留同样逻辑。

飞行timer会将到D的负角度写effect+4c；但本effect虚表draw=436160→451340，实参只有action、direction、step、camera-relative x/y；该路径不读取+4c。INA direction恒0/无bank，无旋转或镜像。原线性反汇编在436160入口失步，probe保存完整30字节并固定核对：实际是`cmp word [ecx+126],0; jne 43616f; xor al,al; ret4`，不是“资源≤5不画”。不得照错误线性行解释ef002不可见。

## 像素和声音

共33原AN帧、160270稀疏写像素。ef002 19帧/76606像素，ef011 6帧/22606，ef010 8帧/61058；全部0x7531 marked、完整文件/行/EOL边界闭合，尺寸<512。保留原锚点和每步flags；所有帧布局、payload/decoded hash附在机器证据中。ef011的action0 step0禁用层1…7的order原值均0，其他步按层号；这些层frame=-1且enabled0，不能误判原文件坏损或把它们启用。

沿T735 RGB565逐通道相加后移位OR、最终u16截断，不能用alpha、饱和或删除keep30。白底overflow：ef002为0，ef011为3025像素，ef010为7428像素。现`decode_marked_an`纯函数可在独立固定profile使用max_frames19、max_pixels100000；旧5级profile与门禁不改。输出应完整保存原文件33帧，不能因最后INA步立即归零删帧。

|slot / 文件|Sound.sct原行|声道/位深/采样率|采样帧|自然时长|
|---|---|---|---:|---:|
|85 / 0085.wav|74→85|2 / 16 / 22050|4396|0.199365s|
|86 / 0086.wav|75→86|**1** / 16 / 22050|15797|0.716417s|
|87 / 0087.wav|76→87|2 / 16 / 22050|7191|0.326122s|

437a88各槽附着后立即播放其声音；1–2级85在蓄势创建、86在飞行创建、87在命中创建；3–4级不播85。不是三条音轨一起开始，且0086确实是mono，不能套用旧固定stereo断言。自然播放生命周期/用户开关/音量及迟到防护复用T741/T750；页面离线等释放是网页安全选择，未声称原Windows精确音轨截断。素材均无INA额外事件。

## 动作及事件边界

首槽创建后41af11统一要求caster state3，原装备type0 action3/九格方向沿T719/T735。1–2级蓄势posture1会先要求caster state0，随后在同次调用被state3替换，不应额外播放一次空闲动画。飞行posture0不改变目标姿态。

命中posture2经436559/436560要求目标state4；416a70 setter在目标既有state2时会拒绝state4，state5在effect调用前已排除。416b90以当前state给INA action，故静止活怪正常是action4，保持原方向，speed2。**不能套用现有目标419 action2/13步/650ms。** 本单不扩研全部目标，具体resource的action4步数、帧与声音作为实施时按现有原目标clip的独立依赖；若没有完整已核clip，可先交付粒子+caster、保留目标pose为部分支持。死亡、目标其它动作优先，不从命中动画本地推断HP/死亡。

新observe只接受既有可信live `fireball/8/level1..4/confirmed/raw_result1`，保留mp_observed、success_observed、合法damage、唯一request_id、epoch/world/stream、非prior_session及target三字段和真实actor引用；操作冻结等级，不用当前新级解释旧事件。99及模型已投影权威伤害，动画任何段都不再次扣血。不能等飞行结束才确认收据。HTTP/历史snapshot、pending、拒绝、随机0/14/未知不启动；不为了特效改业务终态。低级真正施放仍须实际已学合法等级和自然SP/MP条件，不伪填98或降级。

## 最小实现接口与有限检查

建议两个固定族profile：`fireball8-lv12-ef002-rgb565-v1`与`fireball8-lv34-ef011-ef010-rgb565-v1`；5级保留旧profile。资源包保留exact level→script、slot/trigger、原12字段、逐action/step、AN锚点/像素、sound元数据和source pins。复用当前统一confirmed入口及上下文清理，不另建技能会话或任意opcode API。

内部binding在现有target信息外增加**真实caster actor引用、整数逻辑渲染脚点、地图width/height或可信原pixelToCell**；每次实际25ms tick读双方当前脚点。网页插值坐标若有小数，须在现有原坐标/栅格化边界统一取值并写明相位，不能默默把任意浮点位置当原整数规则。保留每槽实例、completed状态和后继一次性标志。

```js
observe(operation, context, binding); // 只启动trigger1
step25ms(binding); // 同代检查、实际owner阶段、运动/计时/完成/后继
drawCasterAfterBody(ctx, binding, camera); // 仅1–2级首槽
drawTargetAfterBody(ctx, binding, camera); // 飞行及命中，目标Y排序
retainActors(binding); // 移除/换代只清理，不生成后继
casterPose(); cancelPose(); // 既有type0装配
targetPose(binding); // 只在有原action4 clip/动作仲裁时启用
```

最小离线检查：两对SCT同效且不交叉播；450ms蓄势后继、有限末步归零、飞行ping-pong和ef011循环；同格初始、两主轴/对角/移动目标与地图边缘投影；正向只触发每槽声音一次；同tick不重复推进/补播，目标已离开/换代/死亡不误挂新对象；旧epoch/快照/重复不播；33帧hash/mono86/overflow公式。资源或显示变更不要求重做已验最高级经济操作；真正低级施放、随机/拒绝、断线恢复继续验收欠项。

## 复验与归档

命令：`python3 -B tools/research_fireball_level_presentation.py > var/t766-fireball-level/source.json`。最终通过：15个源文件SHA、固定EXE/asm、27个有界PE窗口及虚表/skill8分派、四SCT两对全槽相等、5个INA action、33帧完整稀疏解码、3个PCM。无全默认/浏览器/实服测试。首轮因ef011禁用层order假设过严失败，已按原值修正；一次研究sed终点不存在导致过量输出，随后全改数值VA闭区间；系统Python无capstone后直接核固定原字节，不安装依赖。这些是研究工具问题，不是产品缺陷。

`source.json` SHA256：`912479fbbe29c527fc1768df41142620b3d1bcd3aa2b5f26c2ce1e39a8429235`，124566 bytes。下附持久机器归档保存同份原源SHA、SCT全文/槽、33帧锚点与像素hash、5 action、3 WAV及全部窗口hex/hash（省去可从固定asm取得的重复反汇编行）；var只有可由probe重建的source.json，不含唯一未保存成果。root可归档此报告+probe后清理该var；无任务分支/worktree/连接/进程遗留。

未验边界：Windows逐帧/同tick阶段、RGB555显示、真实音轨听测、低级实际施放与移动目标样本、各目标action4完整clip及声音、跨浏览器、远端9A；不把静态矩阵标成完整复现。至此研究足够，交付后停止，不继续扩研其它技能。

<!-- T766-ARCHIVE -->
机器证据已独立归档：[完整JSON与原代码窗口](../evidence/t766-fireball-level-source.json)。root复跑probe一致；报告保留有限行为结论，避免原始窗口混入后续任务上下文。
