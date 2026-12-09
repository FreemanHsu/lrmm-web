# T960：正常移动后主人4/9/10施法门有限研究

结论：**现成链路没有可把普通长段走完升级为“服务器已站定”的严格 arrival 证据。可做的最小产品修复，是为固定4/9/10增加“当前已报告剩余运动全程在技能范围内”的资格分支，不改写 cell/target，不把模拟完成或旧75叫站定。** 这一分支能解决末段起点与目标均已足够接近的正常移动后施法；旧报告起点仍很远的长段仍保守拒绝，不能称所有移动后施法已解决。

基线 `/Users/jun/Repos/lrmm-web` HEAD `852526b0`。主树只读，未运行其回归、实服/API/浏览器/SQL、凭据/配置读取、进程操作。仅写本目录。适用 `/Users/jun/.codex/AGENTS.md` 当前为空文件；已读 CURRENT、CONTRACTS 当前索引及相关移动合同、T948/T941/T039及原证入口。任务中 `monster-target-ui.js` 的实际文件是 `web/monster-stun-ui.js`，内部为共享 `MonsterTargetUI`，服务4/9/10。

## 1. 已证原因与原服务端位置

- `monster_stun_session.py:169–219` 逐个要求 owner 和 monster `cell==target`；实体静态6A/6B可只有cell。owner有 `position_valid` 和未污染仍不够。正常75起点保留会永久挡住同一报告。
- `web/monster-stun-ui.js:73–90` 重复同一静止门，三技能共用。`test_owner_weaken_live.py` 经 `test_return_scroll_live.owner_motion` 同样拒绝；T948随后调用正常resync。该恢复不是技能本身要求，且会触及尚未解决的宠物vital回退，资产停止必须保留。
- 原 `Move@080a1f60` 的 current 为 hero+1e/+1f，stored target 为+1aeda/b，moving 为+1aed4，queued 为+1aed5。75尾在 `080a1fe0–2001` 取当前全局tick，不是整段到达截止时间。
- `ComPathMover@080a2450` 累积速度/余数，阈值后 `080a24e7–24f8` 才推进current；正常抵达调用Stop。`Stop@080a2120` 在target==current时 `080a2142` 跳过75，随后清moving/queued。重复当前目标72在已抵达时可直接return，无确认；在途中可排队到下一格才处理。`/api/stop`沿此72机制，不能生成站定证明。
- `GameProc@0808a730` 先处理客户端包，再按25ms门槛推进对象；时钟经过/RTT/客户端步进次数均不证明服务器已执行足够轮次。

新增有限原证：`HZC_Request_Use_Skill@080dfee0` 的owner3路径调用 `XHERO::UseSkill@080b39a0`，再进 `CSkillDriver::CallSkill@0807bb70`。已提取完整这些函数及 `chkPrecondToUseSkill@080a37a0`；它们无直接+1aed4移动门、无Stop调用，未要求current==target。`chkPrecondToUseSkill` 检查的是+1aed7等其它状态，不能误认作moving。`GetCreatureInfo@0807a460` 的owner分支从client+8a/+8b（即hero+1e/+1f）读取当前格，`0807c2a9–2ba`对当前两实体格点做距离比较并以3拒绝超距。**因此“所有主人技能必须先取得静止75”是当前网关保守条件，不是本次核到的原98接口条件。** 这是有限静态结论，不保证每次动态施放成功，也不豁免原地图、关系、MP、效果与冷却规则。

## 2. 可复用的完成链路与不能复用的证据

`navigation.js.partyMoveProgress`核原plan、slot/generation、action/route/segment全空及每个原endpoint。`world-player.js.trackPartyMove/moveProgress`另绑定epoch、live.generation、world/sim/nav引用、flags、collisionRevision/current、travelGeneration、actor引用及variant；这些是很好的正常UI动作生命周期门。T941已正确避开因普通宠HP/MP更新而变的ownerRevision。

但这个reached仍只指本地模拟。模拟applyUpdate可保留8格内本地位置，stepper会catch-up并修改共享clockShift，hard reload也会从旧motion按接收时间补跑。`live-connection.js`的当前连接/流时钟隔离修复应保留，但它不提供server-update轮数。离线使用生产Simulation得到 `partyMoveProgress='reached'`，同时原wire仍 `[100,100]→[104,100]`。不能把该结果POST为trusted arrival，不能通过向latest写target或设置position_valid解决。

真正可复用的权威位置仅新66入图静止记录、真实停止75(C/C)、后续75报告的新当前格；第三项只证明采样时current，若target不同仍不是停止。无需为这项任务再造whole driver或无限反汇编。

## 3. 几何界：复用reported_near，不能仅验两个端点或矩形

设当前75为C→T，当前静态目标怪格为M，D为Chebyshev距离。原finder评分 `S(P,T)=D+abs(dx)+abs(dy)`（D>1），否则S=D；每一步候选必须可走且score严格降低，否则Stop。由T039完整原证及本次函数摘录复核：

- D(C,T)<=1：唯一可接受下一格是T，阻挡则留C，所以检查C/T均距M<=8即可。
- D(C,T)>1：令S0=S(C,T)，B=floor(S0/2)。以后任意格P均满足D(P,T)<=B；因此 `D(T,M)+B<=8` 是保守充分条件，另保留端点整数/边界/可走/范围检查。这正是现 `gateway/movement_guard.reported_near` 的长段分支。
- 不能只检查两个端点在8格内；也不能用端点包围矩形。示例C=(0,0)、T=(4,0)，候选(1,1)的score7<8，可在最优候选被挡时离开y=0矩形。旧函数的score子水平集界不是端点矩形。
- 动态阻挡会删候选、改变路线或停步，但不会允许score增大；上述数学界不依赖当前精确路线。A*只用于客户端选择最终72终点，线包没有A*路线，原服务器仍用native finder。不得用A*轨迹或目前一条native轨迹代替全程界。
- 地图退出是独立边界。当前路线上“没有出口”不等于动态备选路线无出口。若新分支要保证完整同图运动范围，最小保守实现再要求整个可能格集合 `S(P,T)<=S0`（相邻段只C/T）位于地图内且当前attrs<100，沿既有INTERIOR_PARTY标准。可更保守检查T为中心B正方形；不要仅检查端点或一条路线。当前collision投影明示complete:false，不能把它扩大成未观察动态世界的完整证明。

## 4. 建议root实施的最小公共方案

只扩4/9/10共享门；保留其它技能/经济/宠动作门。**目标怪物维持现有静态或C==T条件及完整生命周期，移动怪不在本补丁范围**；它可能在请求后移动，仍由原服务器结果负责，不能把owner界套给未知未来monster路径。

后端在 `monster_stun_session.py` 加一个固定公共owner位置资格helper，结果区分 `reported_stationary` / `reported_motion_envelope` / `unavailable`。先保留所有现有ready、owner generation0、position_valid===true、motion_proof、!attack_tainted、pending空、combat空、完整角色/宠前像、技能能力、MP、冷却、目标身份/存活/静止门。stationary沿旧逻辑；非stationary仅以**当前实际latest**调用reported_near(radius=profile.max_distance固定8)，再核同图范围；不接收调用者给坐标、完成时间或“已经到达”布尔。current.positions仍保存实际报告C与M，新增冻结proof记录实际C/T及来源，不把T塞成权威当前位置。

补齐证据生命周期：

1. 给所有普通72/stop/attack/自动动作统一单调motion-command generation，任何新意图在await前使旧位置资格失效；保留已有攻击污染只能新66清除的边界。不得让迟到旧target相等75重新授信。无明晰命令归因/可能有未决不同queued目标时拒绝新分支；same-target72发送成功本身不授信。
2. 冻结epoch、client/world/zone对象、entry_generation、owner motion_revision、最近issued/acknowledged generation、目标完整前像、collision_move_token。request_lock内选择并在现send_guarded的最终write gate再次重验；任一变化必须零98，不从旧frozen重新派生“新位置”。所有延迟回调复用现有epoch/client/world/zone/entry/generation/revision隔离。
3. collision revision变更清旧proof；可以在新当前状态重新计算几何资格，但不能让旧异步选择/旧UI预览静默继承。若移动期间碰撞变更使normal move invalidated，先沿现正常完成/有限重规划流程，原endpoint未达保持停止；不为该补丁豁免旧碰撞门。

UI在world-player宿主提供只读 `ownerMonsterRangeGate(target,8)`（名称可调整），供三个MonsterTargetUI实例共用；返回mode及绑定版本，不写latest。仅当前同stream/world/map、无pending、已有普通移动经moveProgress==reached，或旧reported_stationary，才开放正常选择；normal move仍moving/invalidated/stalled拒绝。UI计算同一严格score界与内图界，后端独立重算；不信任HTTP UI proof。选中/确认之间任一运动generation、owner revision、碰撞版本或目标前像变化应取消预览，要求当前重选。连接与SSE流切换清空本地资格；刷新不能从历史reached恢复。提示改为“当前报告运动范围满足8格”，不要显示“服务器已站定”。

API现固定4/9/10请求形状可保持，若要暴露资格供测试/页统一读，可加只读状态投影，必须携带上述当前版本且客户端只作显示；不要新增arrival确认POST。driver只调用正常公共UI与读当前资格，不能自算另一套放行；其它return_scroll等仍要静止的helper不要全局放宽。未知施放结果仍一次发送、原双证/拒绝/恢复处理、资产守卫不变。

## 5. 明确剩余未知与验收边界

当最新报告C在8格外而T在8格内，即使local reached，reported_near必拒绝。这是本次最小未知：**缺少一个同连接、同移动代次、不改变位置/不触发恢复、能够在正常到达无75时取得新current或证明服务器至少执行到该格的协议证据。** 72重复、stop、固定sleep、serverNow均没有此性质。不要把本方案称全面arrival修复。

产品后续可以有界普通调整位置，收到新的75当前格后重新计算范围；但不能循环同target等待不存在的ACK，也不能暗中resync或忽略宠vital。此任务不实施额外自动接近策略。现有两个端点/score界不足时保持明确不可用，root决定有限后续体验。

最小必要测试：实际Simulation reached而latest不变；合法envelope放行唯一98；远C近T、两端近但score界超8、目标移动/换代、未决queued72、A/B/A迟到、stop未授信、攻击污染、碰撞变更、出口在备选范围、旧地图/epoch/流/连接、发送锁前new move全部零98。原4/9/10 MP+99双证、重复ID、防重、0/14/unknown和完整资产门保持。无需本子任务运行完整回归或实服。

## 6. 本次离线产物与复现

`PYTHONDONTWRITEBYTECODE=1 python3 -B /tmp/t960-move-cast/probe.py`

15项有限检查通过；其中生产navigation重放1项、实际reported_near正反例5项、214,552个score子水平集点的界枚举、端点矩形反例，以及原ASM精确SHA/指定函数检查。后者是有限静态证据，不是运行服务端。source.json保存19个主树源指纹、原EXE只读hash和10个完整原服务函数摘录；原ASM SHA与T039 pin一致。checks.json保存逐项结果。未写主树，未把候选方案标作已实现或实服通过。
