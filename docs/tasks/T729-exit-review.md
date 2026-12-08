# T729 · 111 出口与 T728 driver 有限只读复核

2026-12-08；实际基线 `7ce101309c24bf1d71605f5245aa9fa8b47a53b4`。只读取既有文档、地图资源、产品代码及 T728 actual01 产物，使用无文件输出的离线 Python/Node 核算；未操作 API、网络、SQL、游戏、Chrome、服务进程或共享缓存。唯一写入为本报告，未提交。root 唯一实服权。

## 结论

**111/(209,120) 是已有证据支持的有效普通出口格；actual01 存在 driver 到路径终点立即抛错，以及两只远处宠物不满足原服务端出口距离门禁两项具体问题。** 后续有限读取既有反汇编确认出口在角色 Stop 中触发，出战宠物距离需≤5；不能把加等待当作唯一修复，也不能假设登录于出口格会自动转区。保留原 failed 结果，不改地图，不把本次当火球失败。

## 出口格与实际碰撞投影

- 复用 `docs/research/return-to-ordinary-shop.md` 的 T085/T088：普通有向出口为 **111/attr152 → 112/layer101**；111 触发区 x208..214/y118..132（103/105 可走），目标落点矩形 x25..29/y174..182。T088 已有现服六条 gate 核对；本任务不重复查库。
- 本次直接读取原 `client-test/猎人mm客户端/data/map/111.xmp`，SHA256 为 `1379048beba7012b73763738d78d15cd41c95b00e3d2dc78f3c6c7401707cc76`，与 T085 相同。按 `tools/build_world.py:29` 的 x-major `<BHH>` 格布局，偏移 `21+5*(x*256+y)`：207,120 为 `(flag0,attr0)`；208,120、209,120、210,120 均为 `(flag0,attr152)`。
- 当前 `web/maps/111/world.json` 的 flags_b64/metadata_b64 对上述格与原 XMP 一致，宽高256×256。
- actual01 `failed_current.world.map_collision` 为 active、map111、epoch341、revision3，同一 map_sha256；207,120 为 flag0/attr0，208,120 和209,120为 **flag4/attr152**。这不是角色通行阻挡：`gateway/map_regions.py:226` 按静态 attr101..32767增加 primary_4；`web/navigation.js:47` 的角色 walkable 使用 mask1。无需清掉出口属性或改成 flag0。
- 用上述实际快照 flags 和现有 `Navigation` 离线求解，`walkable(209,120)=true`，A* 与 native 都返回 `207,120 → 208,120 → 209,120`，status=ok。未新建研究工具或改资源。
- 历史 `docs/evidence/gameplay-crosszone-validation.json:on_111.transitions` 已记录111→112：epoch9→10、落点26,180，handoff从 started_ms 到 completed_ms约579.624ms。它证明既有路线曾有效，不等于当前必定成功或固定等待时长。

## actual01 的确切时序及 driver 缺口

来源 `var/t728-fireball-actual01/report.json` 与 `packets.ndjson`，原包 SHA核对与报告一致。共9次 `/api/move`、0次 `/api/skill/fireball`、1次 `/api/logout`；normal_close_verified=true。

| 观察 | bridge/received 毫秒 | 意义 |
|---|---:|---|
| 最后75 `75cf78d178e8f1be13` | 2167407993.068875 | 起点207,120、目标209,120，服务端起始tick331280872 |
| 77 `771a0f` | 2167408146.797708 | 可见区26,15；不是精确到位或转区ACK |
| normal_move_111_9 快照 | 2167408344.528041 | epoch341、ready/online、map111，transition=null |
| failed_current | 2167408409.936916 | 距最后75仅416.868ms，仍同entry |
| terminal_state | 2167408530.566583 | 距最后75仅537.498ms，已正常退出 |

failed_current 的权威 latest 仍为 `cell=[207,120], target=[209,120]`，不是 `cell==target` 的到位报告。CONTRACTS 的 T039 已说明75字段deadline是移动起始tick，不能当到达保证；77在 `gateway/standalone.py:592` 只用于8格可见区域裁剪，不更新精确角色cell。不能把模拟路线完成写成服务器已经到达209,120。

基线 `tests/browser/test_fireball_live.py:walk` 的具体控制流：

1. 浏览器等待 `ready && !pending && 所有actor无action/route` 后，PLAN依据模拟player.cell求路径。
2. 模拟已在目标格时 PLAN 返回 null，立即执行 `require(transition is None, 'Reached exit without server transition')`。
3. 原本已有的40秒 `complete(s) && map==transition` 等待仅在移动后快照发现 epoch变化时进入。当前服务端B0/B1尚未来到，epoch没变，因此跳过等待并在finally正常logout。

失败快照没有B0/B1接收计数，transport.handoffs=[]、zone_connections=1，只有最初一条66。B1含认证信息，不在raw白名单内；本报告据packet_counts/transition/transport判定未观察到交接，不能仅凭raw无B1下结论。`gateway/standalone.py:367` 在B0/B1开始交接并递增epoch；`gateway/client.py:370` 才据成功B1更换连接。现有证据没有显示该生产交接处理被调用后失败。

## 最小修补建议

仅改 driver：transition目标已配置且 PLAN为null时，进入有界 `x.wait`，等待新epoch、`complete(s)` 且 map==目标112；保存entered_112快照再继续。等待期间不发送移动、技能、resync或任何业务请求；超时保留unknown/原始快照并正常退出。可复用当前已有40秒交接预算，不以历史579ms作为硬阈值。

同时让转区等待优先于当前entry的complete/epoch断言，覆盖B0/B1在循环开头或页面等待结束之间到达的正常竞争窗口。交接成功后仍要求目标地图完整快照；不接受“epoch变化”单独作为成功，不沿用111旧坐标/怪物。必要的专项检查只覆盖延迟handoff、等待超时零重发和转区期间非ready，不重跑整套地图研究。

上述等待适用于实际移动后等待交接，不能用于无限等待登录出口。root补充actual02新entry343已在209,120，四actor均在该格，零移动；此时可按下节原行为正常移动到另一个已核出口格211,120，再有界等待，不需要为了已重新集结的宠物另做召回。209/210/211,120的原flag均0、attr均152；是否实际可走仍取root本次fresh碰撞与路线。

## root追加复核：Stop触发与远宠门禁

本节在root明确追加“只读确认调用时机及距离字段”后形成。只读取既有 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，未重新反汇编；本次SHA256核实仍为 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

1. 全文件只有一处直接call `ClientMoveZone`：`XHERO::Stop@080a23a7`。`ComPathMover@080a276f..2783` 比较当前格与目标格，相等后调用Stop；`Stop@080a212a..2131` 若移动active为0直接return。`InitZonePos@080a23cf..244e` 将active清0，写当前/目标位置，最后只调用XMAP::InTile，不调用ClientMoveZone。因此“已登录在出口格，仅等待”没有这个已证触发链；不将有限直接引用检索说成排除全部间接调用。
2. `Stop@080a229a..22a3` 读取当前位置GetAttr，signed attr>100才进入出口段；`080a22b0..22b7` 还有攻击预约非零则return（字段语义复用T039）。
3. 随后的三个出战槽依次检查occupied、状态是否1，存在且状态非1时取宠物当前x/y与hero当前x/y调用 `xGetTileDistance`，结果>5直接return；全部通过才call ClientMoveZone。距离函数 `08090ee0..0f37` 为max(abs(dx),abs(dy))。
4. 字段已交叉核实：`SendMyHenchData@0809d3ff/436/46d` 分别将hero+214/+768/+cbc传给 `XBATTLE_HENCH::MakeMyInfoPacket`；三实例间隔554h。`XBATTLE_HENCH::Stop@08092fc7..2fe8` 将自身+4b1/+4b2当前坐标重复写入76的cell和target，因此hero+6c5/6c6、+c19/c1a、+116d/116e确为三宠当前坐标，不是旧目标。occupied在实例+4，状态在+2e。

关键原窗口按原指令摘录，保留全部三个分支地址以便复现：

```text
80a212a cmp byte ptr [ebx + 0x1aed4], 0x0
80a2131 je 0x80a22a5                         ; idle直接return
80a229a call 0x80bfa90 <XMAP::GetAttr(int,int)>
80a229f cmp ax, 0x64
80a22a3 jg 0x80a22b0
80a22b0 cmp byte ptr [ebx + 0x1d783], 0x0
80a22b7 jne 0x80a22a5
80a22b9 cmp byte ptr [ebx + 0x218], 0x0
80a22c0 je 0x80a2300
80a22c2 cmp byte ptr [ebx + 0x242], 0x1
80a22c9 je 0x80a2300
80a22cb movzx eax, byte ptr [ebx + 0x6c6]
80a22d2 mov dword ptr [esp + 0xc], eax
80a22d6 movzx eax, byte ptr [ebx + 0x6c5]
80a22dd mov dword ptr [esp + 0x8], eax
80a22e1 movzx eax, byte ptr [ebx + 0x1f]
80a22e5 mov dword ptr [esp + 0x4], eax
80a22e9 movzx eax, byte ptr [ebx + 0x1e]
80a22ed mov dword ptr [esp], eax
80a22f0 call 0x8090ee0 <xGetTileDistance(int,int,int,int)>
80a22f5 cmp ax, 0x5
80a22f9 ja 0x80a22a5
80a2300 cmp byte ptr [ebx + 0x76c], 0x0
80a2309 cmp byte ptr [ebx + 0x796], 0x1
80a2312 movzx eax, byte ptr [ebx + 0xc1a]
80a231d movzx eax, byte ptr [ebx + 0xc19]
80a2337 call 0x8090ee0 <xGetTileDistance(int,int,int,int)>
80a233c cmp ax, 0x5
80a2340 ja 0x80a22a5
80a2346 cmp byte ptr [ebx + 0xcc0], 0x0
80a234f cmp byte ptr [ebx + 0xcea], 0x1
80a2358 movzx eax, byte ptr [ebx + 0x116e]
80a2363 movzx eax, byte ptr [ebx + 0x116d]
80a237d call 0x8090ee0 <xGetTileDistance(int,int,int,int)>
80a2382 cmp ax, 0x5
80a2386 ja 0x80a22a5
80a23a7 call 0x80d44d0 <X_ZONE::ClientMoveZone(unsigned short)>
```

actual01最后原包（ndjson零起始索引130..133）明确显示actor2/3立即停回175,126：

```text
2167408010.135958  7625af7ecf78e8f1be13   ; actor2:175126→207120
2167408011.038166  7645af7ece78e8f1be13   ; actor3:175126→206120
2167408012.233458  7625af7eaf7ee8f1be13   ; actor2:175126→175126
2167408013.201125  7645af7eaf7ee8f1be13   ; actor3:175126→175126
```

两只均是当前出战variant0、HP65535；其175,126距主人出口209,120为34格，超过5。结合原门禁，这是有具体依据的转区阻碍，不再写“无其它阻碍”。本次不扩大追踪为何普通跟随在175,126停止：该问题单列为跟随/路线欠项，不能用转区driver绕过门禁或默改服务器规则。

root实际补充（本子任务未操作/未独立重取actual02）：正常重登后四actor在209,120的新67/owner_stationary_report表明已重新集结。此时另一个正常两步移动211,120可触发Stop出口链；这是一项新鲜状态支持的有界正常移动，不是自动重发旧未知移动。仍须等待服务器真实112新66/完整快照，不保证结果。

## 尚未知与停止边界

- actual01 未等待正常handoff，且存在原版远宠门禁阻碍；不能将过早退出认定为唯一根因。当前进程内执行瞬间未直接观测；不是已确认的地图坏格或handoff传输缺陷。
- 本次没有核对当前服务端进程内地图、出口热状态或额外限制；既有T088与原资源证据足够支持先做最小driver修正，未出现必须重查全部地图的具体线索。
- 末段两只宠物仍在175,126不改变主人的有效出口格，但与原Stop距离门禁相冲突；跟随为何停下仍未在本任务展开。
- 火球尚未请求，其MP/随机伤害/恢复验证仍属于root的T728后续有限流程；本报告不宣称技能验收。

证据指纹：report.json SHA256 `c2d61dfe5024f5c149e26e184d6b7adc0d14eab0a1d7dc9123172a7826afd12d`；packets.ndjson SHA256 `a05fe0d502fe8a36ebc2a3d3317c9b848abe96bba1516bdb4a1b3391fcc1c80e`。有限复核完成，停止，不触发后续真实操作。
