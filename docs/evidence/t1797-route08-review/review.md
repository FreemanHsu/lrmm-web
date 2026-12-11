# T1797 route08 冻结RX证据审查

**协议记录支持057→003→006→023连续三次切图，并支持城镇行进中新增NPC碰撞输入后仍有后续移动确认。** 它不单独证明“一次点击”、HTTP发送成功回执或daily completion观察器具体分支。root提供的正常UI观察与RX结果相符，应分别保留来源；不补造TX/HTTP/前端事件。

只读取指定冻结NDJSON/manifest/state及对应协议/地图源。没有读取滚动journal、访问服务/浏览器/网络/实服，未修改生产/缓存/旧报告或提交。

## 文件完整性

闭合输入 `var/daily-loop/outbound08-1038-through-1040.ndjson` 为830行，epoch仅1038/1039/1040、received_ms单调；SHA `8bebf536a53d1294b2806d997d9163847250b08609bff5afd04cb8cae65af7bc`，与outbound08-packets-manifest.json一致。四份冻结目录的state/packets逐一匹配各自manifest SHA。manifest中game_posts=0是冻结采集记录的字段，不能解释成这段游玩没有移动发送。

解析沿用gateway/entry.py的66/entity_entry、gateway/protocol.py的75/76；小审计只从原RX读取字段，未恢复缺失的请求id。原75没有HTTP request_id、entry_generation或motion_revision字段；state中的这些字段是网关投影，只能在其冻结时刻单独引用。

## 路线与切图事实

|epoch / 地图|66入图|75数量|最后75 C→T|B0及下一66|
|---|---|---:|---|---|
|1038 / 057|104,106|10|176,88→179,86|1个B0；约59.347ms后1039的66到003 24,183|
|1039 / 003|24,183|29|78,38→78,30|1个B0；约216.594ms后1040的66到006 56,215|
|1040 / 006|56,215|22|224,192→230,192|1个B0；约82.271ms后1041的66到023 28,168|
|1041 / 023（部分）|28,168|19|166,147→166,139|该冻结部分无B0，不代表此epoch已结束|

三个B0距各自最后75分别约540.513、1592.909、1111.705ms；这些是**RX到达间隔**，不是HTTP RTT或完整本地动画时长。每个epoch内本批相邻主人75的C均接续上一条T；保留原C/T，未改写成C=T。各输入76均为0，且四份state.latest只有主人；不能把该去程证据扩展成带宠整队路线通过。

1039的细分：前12条75从24,183到116,142；第13条为116,142→117,134；其后16条到78,30。第12→13条间隔36100.824ms，第13→14条间隔22691.913ms。协议支持该具体绕障步和恢复后的路线，不识别手动点击/自动选择。

root提供UI记录：003在116,142显示no-route，fresh截图后一次正常地图点击到117,134，重新开始后连续至006；城镇一次开始走10段切图、006一次开始连续到023；无画面间断停止/通行更新人工重规划。该记录与上述分段一致，但“no-route、一次点击、无frame-gap取消”依赖UI观察，不由RX独立证明。

## 新NPC与碰撞输入时序

本批没有EE。根据原gateway/map_collision.py:130–159，每个有效6A kind5执行npc_place并使collision revision+1；此处按该合同重建**输入派生revision**，不能据此声称浏览器已经收到/应用每个projection事件。

- 1038：31个有效NPC 6A。首次75前17个，与entry08冻结collision revision17吻合；首次75后又14个，其中13个处于后续75之间，1个在末75后约165.560ms、B0前。
- 10条75收到时派生revision依次17、18、19、22、26、30、30、30、30、30。最终NPC输入将派生revision推进31，但其后只有切图，不存在下一条同图75可用于证明续段。
- 13个“夹在75之间”的新NPC输入与下一75间隔约73.918–1582.332ms。具体行号、NPC资源/格子、前后75和时间差逐项在audit.json；它证明输入时序与后续确认共存，不能独立证明该更新发生在HTTP等待/本地到达/段边界中的哪一刻。
- 1039：2个NPC 6A，都在首次75前；两份003冻结projection均revision2。1040和所给1041部分均无NPC6A/EE，派生revision0。

这组城镇RX证据比仅看最终坐标强：确实存在多次新NPC输入而继续收到后续主人75。但是仍不能仅凭RX选择“无碰撞原moveProgress分支”或“daily专用完成观察器分支”，也不能验证该分支所需的原HTTP requestId归属、完整成员ACK、页面frame gap与fresh plan→dispatch guard。没有TX记录可倒填。

## 碰撞与地图资源复核

对entry08（057/17）、outbound08（003/2）、bridge08（003/2）、practice-transit08（023/0）分别从对应原地图base与该目录本epoch冻结RX顺序重放合法NPC/EE，flags 65,536字节、metadata 131,072字节均逐字节等于冻结state；revision、initial_list_observed和原map_sha也相符。这里只是离线重建内存，未改输入或生产缓存。006本次未提供对应冻结state，因此没有声称它的projection与state逐字节核同；其闭合RX未见动态NPC/EE输入。

四图world.json/world-data.js/ground-atlas/objects-atlas及注册地图manifest对集成基线f39d3b48无diff（只运行git diff --exit-code，输出assets-vs-f39d3b48.diff为空）。当前资产通过原load_collision校验；原地图源SHA如下，生成文件逐项SHA在audit.json：

|地图|原XMP SHA256|
|---|---|
|057|8d964d7ecbf035e6b6a21e9a315651bdd3f583c90d714c74da4427c1c11d7076|
|003|4ecae0ae58ca452b4b479b14e8257105f7714c0fd858c5c1a0f99d39b48603ef|
|006|8ae3ea9986139e147b5ee90ee035f687bf81fa31bb04a3e5ad9a4af3f331063c|
|023|e69a470e51a786ed31355cb2715cc2ef63bc08f2418eb1df0005a1fa0b402543|

**冻结不是原子抓取：** practice-transit08.state最新主人为C164,155/T166,147、revision18、request_id14992；同目录packets尾部比state多一条75，C166,147/T166,139，晚1707.383ms。两者各自SHA有效，不能把晚包的终点/次数写回旧state。其碰撞revision仍0，所以逐字节碰撞核同不受这条晚移动包影响。

## 可复核交付

`python3 -B docs/evidence/t1797-route08-review/audit.py`只读明确冻结路径，生成本目录audit.json/audit.log。audit.json包含每epoch原行号事件链、完整75序列、NPC前后确认时间、四快照碰撞对照、晚于state的75列表及四图资产SHA。pins.json覆盖原输入、解析器、资产及本次产物。

验收范围到此：三次协议切图、具体桥口恢复路线、新NPC输入时序及四图资产无变成立；root正常UI记录另存为操作来源。未证明返程、整队宠物、后续战斗或所有碰撞恢复分支，本轮不扩展这些范围。
