# T761 · 角色死亡与回城复活的有限原版契约

2026-12-09，共同代码基线 `08447d9`。本次只读原1707客户端、已归档同源ZoneServer及现代码；无游戏、网关、联网、SQL、Chrome、配置或缓存操作。**普通地图角色死亡后的手动回城复活已足够实施：单字节 `C0`，沿既有服务器切图/新入图完成；不新增付费报价，不把重登恢复当旧请求成功。** 特殊地图101/102、原地复活和完整原窗口时序不挡本批最小流程，也不标完成。

## 来源与复验

- C：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`，SHA256 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。
- CA：`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`，SHA256 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。
- Z/ZA：主库 `var/milestone-archives/t570/ZoneServer{,.asm}`，SHA256分别 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`、`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。沿既有 `docs/evidence/current-server-fingerprint.json` 的历史映像同源证据，本任务没有重新核现服。
- SCT文本用已有 `protocol.crypt(raw,123,TABLE[500])` 解密，不运行资源构建。`gamemessage.sct` 行/ID25、26、27分别为“距复活还剩%u秒”“要在复活点复活吗”“（小退时自动到复活点复活）”。
- 运行 `python3 -B tools/research_hero_revival.py`，只生成 `var/t761-revival/report.json` 与 `source-excerpts.txt`，校验上述四源、C0分发表、float常数及三条原文。当前产物SHA256分别为 `cd72a8edb9c565fa4da1e239fa929dad02f452f6963b5d240f2bea633aa8abeb`、`0a859d519ba60f8c1732428f00d330b24a6c8d287abeeaff17912844114cf327`。root归档时保存两文件；没有其它独有产物或任务worktree。

## 正常入口、死亡与请求

原客户端自身收到状态1：CA `40dd96–40ddf2` 比较本人ID，`41bbb0`记录本地死亡时刻，调用窗口相关函数 `46bfd0/46bfe0/46bff0`；`46bff0`查找UI ID `0x12e`并置可见。原有 `data/interface/gotovillage.an` 资源仅证明图形存在，本轮不凭文件名猜其UI绑定或像素。

CA `460a70–460b09` 为原复活确认回调：参数等于1才构造单字节C0并发送，其它参数零发送。因此可以提供明确确认与不确认/取消；取消不会复活。CA `48c33c–48c3a7`另有正常UI动作路径：关闭 `0x13d`，仅本地角色动作字节 `[8917f8]==5` 时发单字节C0，再隐藏 `0x12e`。原文/回调证明有询问流程；完整弹窗自动打开时点、按钮布局、Esc/X行为及重复显示仍未验，网页可先做普通可操作面板，不冒称原窗口完全复刻。

**30秒不是本批发送门禁。** CA `41bbd0`仅在死亡字节为1时返回倒计时值：elapsed≤30000时返回31000-elapsed，否则返回1000；`46eb72–46ec3d`把它用于上述原提示。该显示函数不发C0，也不能据此宣称30秒后自动发送。已查手动动作路径只有动作5检查，确认回调只有参数1检查；Z的C0处理没有等待秒数。是否还有其它原客户端调度触发回调仍未知，不由网页猜补自动请求或倒计时锁。

|事件|原协议/依据|本批语义|
|---|---|---|
|本人死亡|Z `Dead@80acca0` 先 `SetAsyncSTS(10,0)`、`(11,0)`，置内部 `+1aed7=1`；`80acf34`广播6E|权威HP/MP归零，状态1；死亡可能先有属性和经验包，不能等待UI预测|
|状态广播|`MakeCreatureChangeStatePacket@80ce2b0`|11B：`6e identity:u16LE status:u8 x:u8 y:u8 tick:u32LE budget:u8`；identity=`kind<<13 | id`，角色kind3，state1死亡，state0恢复普通态|
|手动死亡回城|C三个发送点 `40dee9/460aaf/48c363`；Z分发表 `812cdd8+4*(c0-3f)`→`8088ac5`→`HZC_Request_Dead_Return@80df3f0`|正文恰为`c0`，没有角色ID、目标地图、确认码、金额或交易ID|
|处理前置|`Dead_Return@80a3430`|只有内部死亡字节等于1才继续；非死亡静默返回。函数先清内部本次损失记录`+2c/+30`，不能用存活乱发探测拒绝|
|正常结果|`80a3460–80a34e9`|清死亡字节，HP=`maxHP`、MP=`maxMP`，然后调用`MoveClient_ToZone`；不是原地Revive调用，没有专用C0成功ACK|

普通最小流程只接受当前本人真实6E状态1及完整一致的HP0/MP0状态。HP0单独不应被提升为C0可发送证明；若字段到达顺序尚未收齐，界面显示同步中。原地复活的BD+6E0正常同步可以沿既有状态处理接收，但不视为本C0成功。

## 地点与代价

`Dead_Return`先取当前区 `hero+1c`，查 `map[current].flag & 0x04`。置位时保留当前区，否则取角色 `revive_zone_idx`（`hero+24`，命名沿既有角色创建研究）。目的入口层取目的地图配置 `map[dest]+0x1a`（全局`874f69a+68*dest`），传给 `MoveClient_ToZone(client, dest, layer, false,0,0)`。**目标坐标由原服务器选，不发送/硬编码057、出生坐标或当前坐标。** 当前角色复活区和当前部署地图flag没有被本任务新查，UI可显示“返回服务器设定的复活点”，不伪造预报地点。

`MoveClient_ToZone@80d4060`仍有客户端状态、地图启用、等级范围等检查；部分失败静默，等级过高分支可发CC。C0在调用前已经清死亡及补满内部HPMP，不能把超时/CC解释成“全无变化”或安全重试。正常路径 `80d4155–80d41af`先注销原区并排单字节B0，然后同服务进程 `SuccessMoveZone`，或跨服务走既有交接。新66和后续完整入图屏障是最终当前状态依据。

**同区同样必须换entry。** mapflag0x04不是原地6E0路径；仍执行上面的B0/入图流程，即使新旧map字符串相同。确认应看真实发送后B0（或已确认同源的交接）与后继新entry_generation的完整66/ready，不要求map ID改变，也不拿旧world的HP>0充确认。现 `begin_transition` 已支持B0和新66；需使复活操作跨这次预期换代保留上下文，不能被通用非online钩子提前清成不可确认。

死亡经验代价见Z `80acd1c–80acd32`、`80acfb7–80ad036`，以及同算法 `DeadPenalty@80a5610`：

- 地图flag0x02置位或level≤15：不扣经验。
- 其它普通分支：`loss=min(uint64(float32(float32(next_threshold-base_threshold)*0.1f)), current_exp-base_threshold)`，保留原float32舍入/截断，常数原字节`cdcccc3d`，不以十进制定点模拟权威结果。
- 直接从当前累计经验扣loss，最多扣本级已积累部分，随后 `SendRefreshExpPercentData@809cb10` 发 `B6 03 exp:u64LE`，此路径不降级、不扣属性或SP。`MakeHeroPacketData@80b416e–80b418f`把current/base/next映射至66 record26/34/42，可供恢复对照。
- 代价发生在死亡时，**C0不再扣GP、消耗道具或销毁装备**；已查普通Dead/Dead_Return无此类扣除调用。交易/攻城/特殊模式清理存在，不能据此宣称全模式资产绝无变化。正常道具时效仍须独立解释，不能误报死亡损失。

## 退出与异常恢复

原文“小退时自动到复活点复活”有Z交叉依据：`UnRegistClient@80d3ca2 → 80d3fad–80d4046`，以及 `CheckLogoutArea@80cda50`，死亡时按flag0x04决定是否改now_zone到revive_zone，写入口层并补HP/MP至最大；原`Reset@80afd3e`清死亡标志。该退出分支的入口层读取沿revive区，特殊flag0x04与手动路径的细微差异不在本批泛化。实际保存/重登结果仍须root验证，不能用静态代码代替数据库持久化证据。

因此收到死亡后断线、手动退出、发送C0后结果不明再恢复，均可能看到服务器已存活/回城，**不能反推旧C0确实执行**。同角色恢复仅展示最新真实地点/HPMP/经验和旧未确认记录，零C0重放。原死亡前像、C0写入屏障、B0是否观察、新entry来源分别保存。新认证连接的新66不是旧事务ACK。若没有完整入图，保持未就绪；旧epoch/不同角色/迟HTTP不污染新世界。

## 现实现缺口与最小接口建议

现代码事实（不是原协议结论）：

- `gateway/standalone.py:538`已解析11B6E并设本人status、死亡hp0，但未把状态携带的cell/tick/budget同步给本人运动模型；`stats[10]`与顶层hp的临时不一致、死亡后待移动/战斗状态须明确终止。不能为了C0要求旧combat目标或pending移动永远归零而把玩家锁死。
- `gateway/entry.py:map_entry`解析全106B record，却尚未公开record26/34/42的三段经验，且不带独立死亡state。新66不能继承旧status1，也不要把未知状态猜成原死亡；实际全量HP/MP与新entry足够用于本批回城后态。
- `web/gameplay-ui.js`已处理entity_state与HP0文案；`web/world-player.js:actorDraw`已有HP0→动作5。没有C0入口或角色复活操作；地图模拟仍须在死亡事件立即停本人路径、取消本地技能pose，不能预测复活。
- `gateway/client.py`已有B1交接，`Standalone.begin_transition`已有B0/新66换代；复用，不另造登录/切图工具或发送69之外的新握手。

建议接口供root冻结，非已实现公共约定：`POST /api/player/dead-return`，严格`{epoch,request_id,expected:{death_generation}}`；death_generation由网关在当前本人真实死亡事件建立，不能由浏览器提交map/actor/HP/价格。独立operation `kind=hero_dead_return`，状态至少pending/transitioning/confirmed/unconfirmed/conflict，保存原本人/连接/zone/world/entry、写入RX屏障、实际B0与后继entry依据。唯一请求同ID同语义返回原记录，异语义拒绝，一次写C0；发送锁内重核死亡代次/身份/当前状态。共享资产意图存在未决时先按其真实状态处理，不能绕过保护；也不能复用要求alive的经济gate。

玩家可见流程：权威死亡→回城复活面板/代价说明→确认或取消→明确发送中→服务器B0/完整新66就绪→显示实际地图、满HPMP、权威经验；只在实际新后态确认后开放操作。同图也按新entry。超时/断线只恢复当前状态，旧收据不自动确认、不退款、不重发。可保留只读恢复核对入口，明确其可能触发原版小退复活，不能把它宣传成无状态影响的“查询”。

## 本批有界验收与欠项

root可用当前已知Lv15、无装备、六宠全口袋角色做首个普通地图自然死亡→取消→唯一C0→正常新entry→实际移动→正常退出/重登核对。沿既有登录/原包/快照/退出/所选保存工具，核GP、背包、技能/SP、宠物归属不变，HPMP与地点按服务器，Lv15经验不扣预期有原据。实际操作方式与资产前像由root当次决定，本报告没有执行或授予额外操作。

相关必要离线/异常检查：重复按钮/同ID零重发、活着/旧死亡代次门禁、死亡时运动/技能停止、B0同map新entry、迟HTTP不覆盖终态、B0前断线保持未确认且恢复零重放。可在后续有界实服批次选择一个C0未决切点，不为低风险文案反复整套经济回归。

验收欠项单列：101/102原客户端收到死亡状态自动C0分支（CA40de95–40df40）的完整本人归属/模式规则；30秒提示与原弹窗完整调度；原地 `OnReverse`、`OnResurrection`（后者先PenaltyRecovery）、复活物品/技能；地图flag0x04特殊路径；Lv>15浮点扣经验及偿还机制；真实拒绝、其它断线切点、原Windows视觉与存档持久化。以上未知不补猜，也不阻塞已证普通手动回城实现。
