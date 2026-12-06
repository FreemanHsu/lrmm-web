# T129 · 主人宠物动作槽与移动接线调查

2026-12-07，源码基线 `4039a9857ce41a943f8fa6cd87698fb4dea3d50c`。只读调查及本文档交付，未修改公共源码、生成资源或 git 历史。未访问配置、system.dat、凭据、HTTP、游戏、SQL或浏览器；未操作任何宠物。

结论：**67/8F/53 的容器归约需要同时驱动独立动作槽生命周期；所有客户端引用必须使用真实 active 槽和 generation。72 对不存在的槽不发占位，但队形目标仍按真实 active 槽选择。** 当前仅把 lifecycle 接到 `world.pets` 会留下旧动作、错误外观、过期移动确认和攻击循环。8F 不携带坐标，不能把入图 `world.player.cell` 冒充召唤时服务器当前格。

## 证据与边界

已读 `docs/CONTRACTS.md` T119/T122/T125、`pet-summon-storage.md`、`pet-conversion-fields.md`、`pet-stats-delta.md`。四个原源固定为：

|源|只读路径|SHA-256|
|---|---|---|
|C|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|D|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|Z|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|A|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|

实际运行 `python3 -B tools/research_pet_conversion_fields.py --sources`：四源SHA、26映射锚、BC分派、内存损坏拒绝均PASS。另按 `research_inventory.virtual_read` 的PE/ELF地址映射读取下列新锚；服务器72跳表 `812cdd8 + 4*(72h−3fh)` 实际读得 `80887c6`，其 `80887d3` call实际解析至 `80e10d0`。这些是固定映像证据，非当前运行服务器或实包验收。

## 地址域必须分开

|概念|值/映射|约束|
|---|---|---|
|容器地址|`0:active`，active=0..2；`1:pocket`，pocket=0..19|storage不能丢失|
|主人动作槽 motion slot|player=0，pet=`active+1`|不是紧凑数组下标|
|战斗实体键|pet=`active:owner_entity_id`；player=`3:owner_entity_id`|不等于motion slot|
|sim数组|`sim.pets`可紧凑保存|每个actor显式保存`serverSlot`、`activeSlot`、`generation`，不从index反推|
|生命周期版本|`PetLifecycle.records[key].generation`|本地保守版本，不是serial；完整67也换generation，BC/BD不换|

## 8F：新增动作、初始位置和预算

原服务器 `Make_CoreToBatleHench@80b3c70`：`80b3d6c` Reset目标、`80b3d8f`复制4ac、`80b3da2..80b3db8`取主人当前格 `hero+1f/+1e` 调 `XBATTLE_HENCH::InitZonePos@8093af0`。后者 `8093b0a..8093b3e`把坐标写到多个位置/目标域，清运动字段；`8093b1e..8093b84`从B+50（H+4c，原record61）初始化运动预算并夹到31。原客户端 `8F@413fb0` 经 `413d70/413be0`复制源属性；`413c16..413c1c`复制budget到object+e5；`41404d..41405f`复制**当前角色像素位置**到新宠物，`414070→41d2d0`全选。BC/BD没有budget字段。

建议主接线处理成功归约后的8F：

1. 从新 `records['0:a']` 取generation和当前projection；删除源口袋公开槽，创建新 `latest[a+1]`，禁止复用该槽旧motion、旧deadline、旧攻击或旧路径。只依赖合法8F归约，不等待自己的6B或不存在的成功67。
2. `budget`来自继承后的`view.budget`；初始运动预算可显式采用原服务器 `min(view.budget,31)`，保留view原字节不改。若首期仅支持0..31，超范围明确禁用并列为边界，不能无声改67证据。第一条76的低5位预算覆盖actor运动预算；宠物BC不覆盖它。
3. `cell=target=spawnSeed`，清route/segment/carry/error/elapsed/action/历史移动请求；history重复seed三次。8F没有服务器tick，不伪造76或把入图server_tick当本次移动deadline；静止seed无需catch-up，deadline应为null或带明确seed语义。
4. **位置证据缺口必须显式处理。** 当前 `standalone.py:186` 取`world.player.cell`，该字段在66设定，75只改latest，不更新它。`latest[0].cell`则只是最近75报告的出发格；latest.target与经过时间也不能证明已到达，攻击追踪还可使位置失效。8F本身不提供坐标，因此无法无条件得到服务器召唤瞬间格。
5. 最小保守实现：有当前可靠的静止主人坐标（例如有效报告cell==target且没有其后使位置失效的动作）时用其副本作seed；其余可按当前角色显示位置创建**显示投影**，但须标明`position_source='owner_projection'`、`position_valid=false`，不用于距离/到达证明。网关若只能提供最近报告seed，也必须同样标为推定并由前端选择显示位置，不能称“权威初始cell”。第一条有效76校正；如产品要求精确出生点而不接受推定，则保持位置待同步/重新入图，不能猜。

这是有界接线建议，不宣称原协议提供了无法得到的坐标屏障。原客户端取当前显示像素与服务器取当前格是两条不同证据链。

## 53：立即撤动作，保留转换预像

原客户端 `53@403b10` 在 `403b30` 调450e50，`403b3e`调41b990；后者再次清运行状态并撤注册。450e50清当前选中实体指针和运动/显示字段。T122正确保留retired给8E/属性更新，这份预像**不能继续出战**。

主接线必须在同一接收事件内完成：active从公开可用容器消失、`latest.pop(a+1)`、发动作移除事件、清该generation的移动pending成员、选择、fighting、attacks键及命中特效/位置引用。8E仅建口袋视图，不再创建动作；随后67只替换口袋origin。

`standalone.py:359–380 authoritative_update` 已安排的delayed deliver只检查epoch/ready。同epoch `76旧宠→53→8E→8F新宠→旧deliver` 会污染新宠。建议捕获 `(epoch,client,world,zone,slot,actor_generation)`，发送delayed update前检查当前动作仍为同代；未知槽直接丢弃，不自动创建。最好再带每动作`motion_revision`，防较旧更新晚于同代新更新送达。完整67造成generation更替时也必须撤销旧回调；是否沿用旧运动需另有明确连续性证据，不能默认等同新宠或默认瞬移回出生点。

`pending`应存`(slot,generation,target)`；移除后将对应成员标为“actor_removed/取消等待”，剩余成员仍可继续等待。不能把53记为该移动成功ACK；空集合时终结本地等待并让旧timer失效。前端pending也必须同步清理，否则即使网关清空，页面仍永远拒绝下一次移动。

generation仅能挡**已接收、已归属旧代**的队列/任务。协议76、BC、BD不含serial/generation；槽复用后才接收到的旧代服务器包无法凭包体辨认。依赖真实接收顺序与转换前互斥，冲突则恢复同步，不得宣称本地generation解决全部网络归因。

## 72：空槽压缩，真实槽决定映射与队形

原客户端 `41c4b0`：`41c570`写72；`41c587..41c592`写角色2B；`41c597..41c5f5`以esi=0..2遍历、对象步长1f8。`41c5a0..41c5ad`跳过不存在或object+108==1的宠物；参与者在`41c5cb/41c5cf`取 `targetArray[esi]`，追加2B。esi在跳过时仍递增：**编码紧凑，队形索引不紧凑**。

服务器 `HZC_RequestMoveAll@80e10d0` 先取角色2B，再按active0/1/2检查：

|active|存在位/状态位（相对zone hero数组记录）|读下一对坐标|调用Move对象|
|---|---|---|---|
|0|+284非0、+2ae==0，80e114b..80e115b|80e129b|+280，80e12fa|
|1|+7d8非0、+802==0，80e1169..80e1179|80e1223|+7d4，80e1282|
|2|+d2c非0、+d56==0，80e1187..80e1197|80e11ac|+d28，80e120a|

存在位为H首字节，状态位为H+2a（record30=`variant`）；不是独立实体广播status，也不是hp。空槽/禁用状态不消费2B。`IsEffect(4)`在消费之后才判断，不能因为该效果自行从编码删掉参与者。

**已确认例子**：仅active2存在且state0，正文 `72 Px Py T2x T2y`，长度5；active0/2存在且state0，正文 `72 Px Py T0x T0y T2x T2y`，长度7。不能为active1补占位；不能把active2目标按第二只宠物队形格重排。76回复仍由高3位提供真实active，`decode_update`映射为active+1。

**保留边界**：客户端条件是state!=1，服务端条件是state==0；非0/1值并未闭合，首期拒绝此不一致状态的共同移动并要求同步。不得用hp>0、数组长度、全部latest或UI选择代替服务端消费集合。未知状态不按其它版本解释。共同72与独立选择移动协议不在同一范围；本任务不开放新独立移动opcode。

`protocol.movement`当前只是1..4对坐标的无槽序列化器，可继续作为底层codec，但调用方必须先由权威active构建有序参与者快照。建议纯接口 `build_move_plan(records, actors, target_by_motion_slot) -> {actors:[{slot,generation,target}], payload}`；只生成player加active升序且state0的坐标，拒绝缺失/多余/未知代target。

`standalone.py:394 send_move`当前以`sorted(latest)`验证长度、zip匹配pending，`636 /api/stop`也直接序列化全部latest：两处必须共用同一move plan。写前guard还要核对参与集合/各generation；仅检查epoch/client/world/zone/ready不足以挡同会话53/8F或状态变化。构建到真正write之间不要让旧集合进入网络。前端请求建议带`actors:[{slot,generation,target}]`或`roster_revision+targets`，网关验证后只编码坐标，**绝不把本地generation写入72**。

## 前端最小接线表

任务所称liveState/requestMove在本基线对应`hydrateLive`与`command`/`LiveConnection.move`，不存在这两个同名字面函数。

|源码锚|当前行为/风险|最小调整|
|---|---|---|
|`web/world-player.js:62–70 hydrateLive/liveUpdate`|snapshot按latest排序压紧sim；保存serverSlot，但未知更新fallback到u.slot数组index|建显式motion slot→actor映射；找不到或generation不符就丢弃，绝不fallback到数组index|
|`web/world-player.js:152 actorDraw`|`pet(a,sim.pets.indexOf(a))`|改按`a.activeSlot`/`serverSlot−1`取对应投影，并校验generation|
|`web/gameplay-ui.js:244 pet`|按`0:index`查外观和`index:owner`动作键|例如active0/2存在时第二只sim应查`0:2`与`2:owner`，不是`0:1`|
|`web/gameplay-ui.js:234 pos`|`sim.pets[kind]`定位己方宠物|按真实active键映射，否则命中线、血条/战斗位置错位或消失|
|`web/world-player.js:200 command`|按紧凑i取prior，active2补前槽后队形漂移|生成3个真实槽队形目标，参与者取`prior[min(activeSlot,last)]`；编码再压缩|
|`web/live-connection.js:14–16 sync`|slots/targets/motion只在完整snapshot重建|新增/移除动作事件原子更新slots、targets、motion、pending及generation；SSE事件白名单也要接入|
|`web/live-connection.js:70 event`|任何同epoch update可重新motion.set，不校验存在代|先查当前actor代、motion revision，再更新/删除匹配pending|
|`web/gameplay-ui.js:43 event('pet')`|仅upsert，无法清旧容器槽、不能增删sim actor|新增明确容器/动作delta或一次owner-pets state事件，不伪造pet67；先应用整批，再paint|
|`web/gameplay-ui.js:75 attack`|await角色攻击后循环宠物，循环内await时槽可能被收回/复用|捕获world/epoch/操作代及各pet generation，每次发前复核当前存在且同代；53失效该参与者后停止发送旧意图|

网关`standalone.py:624`攻击当前只检查`0:actor`存在，槽复用后旧UI请求仍可能攻击新宠。请求同样带expected generation并在write guard复核；不因8F自动继续旧攻击。现有UI“全宠攻击”使用hp>0只决定攻击选择，不能拿来决定72是否消费坐标。原8F全选行为与现有勾选框不是同一选择模型，首期应明确支持范围。

推荐一个窄的原子owner事件包含`epoch, lifecycle_revision, records_delta, actors_added, actors_removed`；动作字段含`slot,active_slot,generation,seed/budget/position_source`。完整快照带同样身份字段。BC/BD只更新projection及HP，不能重新初始化actor或改变其generation。数据依据仍来自PetLifecycle，不另造一套独立可漂移容器。

## 有意义的后续离线测试（本文未实施）

1. 8F从pocket7转active2：源消失、仅动作slot3新增；无成功67/自己6B仍能显示；预算独立于主人，origin/raw_hash不变，BC不重置路径。
2. 移动过后召唤：world.player.cell故意保持旧入图点，latest0为别处；测试不得返回旧入图点为精确权威seed。移动中/攻击位置失效时seed标为推定，deadline不沿用旧宠。
3. `76(g1)→53→8E→8F(g2)→deliver(g1)`、active67换代、同epoch同slot复用、旧epoch：旧更新不能重建actor、覆盖g2或清g2 pending。
4. 53移除唯一pending宠与移除多成员之一：浏览器/网关两边等待一致终结或保留剩余；旧超时器不会错误重连，取消不显示为移动成功。
5. 对全部8种active占用子集，比较合成72与上述服务器顺序模型；包含state1跳过、未知state拒绝、effect阻止执行但仍消费坐标的向量。target值各不相同，避免相同坐标掩盖错位。
6. active0/2分别用不同resource、budget和combat键：第二只sim必须绘active2，命中位置映射active2，76高位slot2只更新slot3；未知slot更新零变更。
7. 有洞队形：active2始终取第三个前驱目标；空槽出现/填补不改变其槽意义。`/api/stop`和普通move必须使用同一紧凑编码计划。
8. 构建请求后、获取发送锁前收到53/8F或variant变化：写前guard拒绝旧plan且零write；攻击循环await中撤除/复用不攻击替代宠物。
9. 53后BC/BD只改retired预像，不渲染/移动；8E继承最新属性；8E缺67保留partial；8F缺完整属性不把BD数量当屏障。

未运行live脚本或新增执行测试。上述单元应使用合成包、假client与受控timer；前端可用现有离线JS harness，不需要浏览器或真实账号。

## 本轮新增机器码定位锚

每项12字节，地址为VA，已按四源校验后实际读取；语义依赖前文控制流。

|源|VA|机器码|
|---|---|---|
|C|0041404d|`a1f01789008986586e89008b`|
|C|0041c5a0|`8a8714ffffff84c07441803f`|
|C|0041c5cb|`8a4cf4148a44f4106a028d54`|
|C|00403b30|`e81bd304008b042450b97017`|
|C|00413c16|`8a87e50000008886e5000000`|
|Z|080b3da2|`0fb6461f894424080fb6461e`|
|Z|08093b0a|`8883b10400008883ba040000`|
|Z|080e114b|`80b88402000000740d80b8ae`|
|Z|080e1169|`80b8d807000000740d80b802`|
|Z|080e1187|`80b82c0d000000748480b856`|
|Z|080e129b|`e870c0feffa1dc051009c684`|
|Z|080e1223|`e8e8c0feffa1dc051009c684`|
|Z|080e11ac|`e85fc1feffa1dc051009c684`|

仍未知：非0/1状态的可靠客户端/服务端兼容行为，8F出生瞬间坐标的无条件权威观测，槽复用后才到达的无代际旧包归属，完整独立选择交互、所有运动效果与真实时序。它们都不通过猜测其它版本补齐。

## root复核
独立读取固定四源SHA、13新增机器码锚和72服务器跳表/call目标，全部PASS；未执行原二进制或真实宠物控制。后续先T131共同移动计划与T132稀疏显示修复，再由root接主人容器/动作及操作。
