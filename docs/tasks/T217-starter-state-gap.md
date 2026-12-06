# T217 — NPC383 奖励的任务／称号状态缺口与最小契约

2026-12-07；root 分派基线 `a0733cf`，未执行 Git 核对。只写本报告及 `tools/research_starter_state.py`，不改生产或公共契约。已读 README、CURRENT、CONTRACTS、T199/T201/T206/T213、`research_starter_grant.py`、T213归档及现有 entry/standalone/npc/dialog 实现。期间 root 接入的只读383菜单和A4改动不属本任务；以下缺口按实际读取代码说明。

## 可立即实施的结论

**任务全量包是 `43`，不是 `44`。** 最小只读实现是严格解析 **42／43／57**，从 **66角色记录 offset104:u16LE** 投影称号，维护 `world.quests`、`world.quests_snapshot_complete` 与 `world.player.nickname`。无需任务目录、任务接受/提交API或称号名称资源。383保持 `choices:{}`；本研究不开放choice2。

`44` 是 `XHERO::SendMixSkillInfo` 的合成技能数据；原有 `REQUIRED` 中44不能充当43。遵循root当前集成决策，第一步**不更改通用ready屏障**，独立完整标记仅由有效43置true；未来复合奖励gate必须另要求该标记。是否把43加入通用REQUIRED及其回归样本，另由root核实际协议后决定。

root已指出、本文也只读复算的 T212真实报告 `docs/evidence/t212-created-character-reentry-live-01/report.json`（SHA256 `1128cab2e0b281245d9ce28aeaa2c8e6af917437ae00bb2c0d8a8bc683c83203`）在 `steps[step=initial_online].packet_counts` 记录：`zone:receive:67=1`、`zone:receive:68=1`、`zone:receive:102=1`。键中数字是十进制，分别为 **43／44／66**。这证明该次收过43；报告没有43正文，**不能据此称任务全量为空**。既有精选 `entry-packets.json` 没43、capture白名单也未含43，均不能解释为服务器不发。

## 精确字段与原两端依赖

以下均为去掉传输帧／认证封套后的正文，opcode用十六进制；record偏移零基，不包含opcode。

|正文|严格长度与字段|原服务端／客户端定位|可确定的状态|
|---|---|---|---|
|`43 count:u16LE (quest:u16LE state:u8)*count`|`3 + 3*count`；空表 `43 00 00`|S `MakeQuestLogPacket@0809d2e0..0809d36c`，C 分派 `41482b→402490`|完整任务日志ID／状态表；不含完成次数、时间或任务文案|
|`42 quest:u16LE state:u8`|4B；161完成为 `42 a1 00 02`|S `SendQuestLogRefreshPacket@08072020..080720a8`（T213），C `41483a→408000`|单日志绝对状态更新；无actor/NPC/request_id|
|`57 nickname:u16LE`|3B；本脚本 `57 01 00`|S `Q_SetNicname@080a5720..080a578a`（T213），C `41491b→403c60`|当前主人称号编号绝对赋值；不是“新增一个已拥有称号”的列表|
|`66 tick:u32LE entity:u16LE record:106B …`|沿现有map_entry完整解析；`record[104:106]`即`body[111:113]`|S `MakeHeroPacketData@80b4229..80b4234`，封包 `80b427a..80b42c9`；C `414975→40c2f0→41b7f0`|新entry的主人称号基线；该字段不是后随appearance|
|`44 0a (value:u16LE)*10`|当前原服务端固定22B|S `SendMixSkillInfo@0809c0c0..0809c1fe`，C `414849→402750`|合成技能值，与任务日志无关；首期不扩展此功能|

S表示T201固定Zone；C表示T206固定MixMaster。客户端分派实读：`index = byte[415024+opcode]`，`stub = u32[414e3c+4*index]`；42/43/44/57/66的index分别17/18/19/26/2c（hex）。新工具分别保存索引字节、目标项与stub原字节，并复算call。

`SendInitData@080b4410` 在 `80b4443` 构造66并在445c排发送，`80b4474`立即构造43并在448d排发送；宠物67、背包68、技能4A/46等在后。`80b4667`才调SendMixSkillInfo发44。普通初入发43无需额外请求；本研究没有发现或建议“请求43”的新wire命令。

称号的同字段链已双端核定：服务器 `hero+1d780` →66 record+68hex（104decimal）；客户端66 handler读106B，经 `40c3fc→41b7f0`复制，`41b96f`写主人对象+150hex。57 handler `403c64`读word，`403c69`写全局 `8918c0`，恰为主人对象 `891770+150`。因此新66应覆盖旧称号，57只更新当前主人，不需要用NPC或远端entity ID猜目标。编号1的名称和所有权规则未读，不填“新手”等猜测文案。

### 任务ID、状态域、重复及容量

- wire任务ID是完整u16，state是完整u8。解析器保留 `id=0..65535`、`state=0..255` 的原值；不知道的ID或state不删、不映射为未接／完成、不按161–163过滤。脚本wrapper的quest非0校验是调用门禁，不能据此伪造wire解析域。没有2048、500或其他任务ID上限证据可用于拒绝合法数值。
- 原客户端43在 `4024f0`读u16 count，`402528..402531`每次取3B，再以ID匹配本地目录（`40253d..402554`，500条×0x10c）；未知目录项消耗正文后跳过显示。这个500是目录搜索长度，**不是wire ID上限**。网页应保留原ID，名称目录是以后独立显示工作。
- 原客户端43按count逐项处理，没有显式检测重复；相同目录ID可被多次复制进显示列表，不能以其历史行为宣称“协议规定最后值获胜”。服务器43遍历唯一键日志map；`InitQuestLog@8072e92..8072ec3`以同一ID同时构造key/value并insert_unique，已有日志返回0；`StartQuest@8072d7f..8072dc1`也insert_unique。因此给映射模型的建议是：**43同包重复ID整体拒绝，旧状态和complete均不变化，不静默覆盖**。这是网页防歧义策略，明确区分于原客户端行为；无须拒绝未排序但唯一的列表。
- `StartQuest@8072c8a`只在日志map当前size**等于200**时拒绝。装载`InitQuestLog`窗口没有同样容量门禁，43 count仍是u16；不把200硬编码成全量解析上限。现有transport `MAX_FRAME=0x15de=5598B`，纯解析可采用相同正文预算并先验 `len==3+3*count`，最多1865条是传输预算推论，不是任务业务容量。
- 原42状态2路径在 `408038..408084`更新现有本地显示项；非2路径 `4081bf…`使用本地目录建立显示项。仅以本地目录/旧显示项决定是否保存会丢掉服务器状态；网页应绝对upsert未知ID，完整标记若先前false仍为false。已完整43后的新42不会令全量失效，也不能因该ID不存在就丢包。
- EndQuest只证明已有state1→2。StartQuest窗口还证明已有非1或新建→1；未建立全枚举，故不建议codec只收1/2。重复42同值幂等，不重复触发“领取成功”或奖励通知。

## 现有实现的具体缺口

|位置|已实现|本任务发现的缺口|
|---|---|---|
|`gateway/entry.py:37` map_entry|完整读取106B、后随外观／公会／effects并finish|record末2B已读入但未投影nickname；任务无字段|
|`gateway/standalone.py:35` REQUIRED|66/68/4A/46/44/CE；有宠物与技能完整标记|没有43；44只进initial_sections，不是任务解析|
|`on_packet` 约189–224、387–405|每entry初始化world；验证技能后计屏障；有效上下文后发69|42/43/57没有分支；43实际收过但当前被忽略；全局seen记录op本身不能证明正文有效|
|`begin_transition`、`set_phase`、`run_session`|B0/B1/新66换代、world重建、旧client callback过滤|任务／称号尚无同样的上下文归属与失效处理；恢复时不能沿用旧完整标记|
|`capture_packets`白名单|已有66与背包宠物等非认证业务包|不含42/43/57；新增时只录已验证字段／有限正文，避免在验证前捕获任意大包|
|`npc.py`、`dialogs.py`|严格A6/A7；DialogSession明确received而非业务成功|不能用这个只读菜单收据承载复合奖励确认；choice2正常无A7|
|`gateway/npc_policy.py`383|root本轮仅允许open read_only，choices为空|保持现状；状态同步实现本身不是奖励开放条件|

在 `gateway/` 和 `web/*.js` 定向搜索quest/nickname未发现其他任务／称号模型。现有浏览器通过完整state／snapshot可得到新增字段，但增量事件还须显式接线或hydrate，不能把仅后端状态测试称作页面实时显示通过。首期只读数值，无须声称已有原版任务面板／称号视觉。

## 最小实现接口建议（供下一独立任务）

新增纯模块 `gateway/quest_state.py`（命名建议，尚未创建）：

```python
parse_quest_snapshot(body) -> dict[str, int]  # 43，独立结果；JSON key为十进制ID
parse_quest_update(body) -> {"quest": int, "state": int}  # 42
parse_nickname_update(body) -> int  # 57
```

仅bytes/bytearray输入、严格opcode/精确长度、43最大5598B、重复ID整包拒绝；先完整验证再任何mutation。无gateway/config/network导入，无请求编码。全量count0返回 `{}`，解析失败不等于空表。保持state和nickname原始数值；没有客户端名称/目录依赖。`entry.map_entry`只追加 `player.nickname=int.from_bytes(record[104:106],'little')`；沿原parser验证完整66，无需另接一个只截取尾部的宽松66解析器。

会话公共形状按root建议：

```text
world.quests = {}                    # 66时重置；未完整时{}不代表没有任务
world.quests_snapshot_complete = false
world.player.nickname = u16 from 66
```

本entry有效43整体替换quests并置complete=true；有效42绝对upsert当前ID，不改变false为true；有效57只更新player.nickname。建议SSE `quests_state {quests,complete}`（全量及失效）／`quest_update {quest,state}`／`nickname {nickname}`，所有事件带既有epoch；最终事件名称由root统一，不创建额外HTTP写入口。

内部归属至少固定 `(epoch,client,world,zone,entry_generation)`。新66建立归属；离开online/entry重连、B0/B1、logout令旧归属失效。初始43在ready前可合法到达，不能以ready=false丢掉；无66、旧连接或失效归属的42/43/57不得写入新world。解析失败不得先把43放进complete/seen；不要仅靠self.world仍非空接收重连期间缓存包。相同连接/epoch无线代标记的迟到包无法凭正文分辨来源，文档保留边界，禁止声称能关联业务request。

独立标记先保守接线，不修改本轮通用REQUIRED。未来383复合意图强制当前ready且quests_snapshot_complete及宠物/背包/技能等各完整基线；完整空表和未同步空对象必须可区分。页面刷新只GET现state／接SSE，不重发A6；新epoch重新加载以上基线，不能用旧entry“已同步”占位。

## choice2的后置核对与未知结果

原请求为 `A6 npc:u16LE choice:u16LE`；npc是当前0..63实体索引，383是资源号。choice2必须绑定角色、当前kind5/resource383、地图、epoch、菜单revision、唯一request_id和当前资产基线；request_id只是网页防重键，wire没有它。T213固定25次调用：三EndQuest→扣8423→物品／六宠→SetNickname(1)→MoveZone(57,254)→SetReviveZone(57)。不重述全部奖励配置，不扩展领取实现。

|发送前当前完整43中161／162／163的各自状态|执行EndQuest时无并发变化的预期|核对规则|
|---|---|---|
|不存在|不创建日志，不发42|目的43继续不存在符合静默路径；不能为“凑齐三完成任务”本地补2|
|1|该条改2并发42|观察相关42，并以目的43／重登43独立核实际最终2；缺42而重登为2可说明后态，不能伪造曾收ACK|
|2或其他非1|不改变、不发42|目的43应保留原状态；不是要求再收到42或将未知值也改2|

这个表是T201原函数条件预测，**不是网页代替服务端执行规则**。收到任何有效42仍照权威数据投影；与预期不符时保留实际状态并标记差异，不回滚服务器状态。前态不完整则不能提出三条确定后置条件，也不得执行复合意图。

57只证明称号字段通知；前态已1时也是同值通知，单靠“称号为1”无法证明本次领取。42仅含ID/state，无nonce或次数；43和66全量也不携带本次奖励事务。切图可成功而奖励部分失败，缺A7是脚本正常形状，收到A7只表明对话消息。**A7、57、B0/B1、目的66均不是总业务ACK。**

后续领取意图应在发送前保存本次前态与“未发送／可能已发送”的耐久记录，发送最多一次；共用资产锁保持到可核后态。B0/B1和新66会清dialog_session及普通inventory_requests，因此领取防重和观察记录不能仅放这些entry容器里。换代时只保留旧操作审计及阻重发状态，绝不把旧42/57写回新world或跨epoch倒填已确认。

新目的66确认地图／真实位置及称号；当前有效43确认任务表；67→68等确认实际资产。用原角色身份把这批**新快照**与保存的前态比较，并分别记录“当时增量观察”“切图后状态”“正常下线重登状态”，不要合成一个无证据的事务成功标志。发送/排队异常、超时、断线、只有部分通知时保持unconfirmed；恢复只重取状态，不能自动重开菜单／补发choice2／补发漏掉的子奖励。即使恢复状态满足所有可见条件，也只是后态一致，不能用它证明所有25调用都执行或操作已耐久。

SetReviveZone57没有出站包，66也不含revive；T201尚未闭合MoveZone后写入与目的服交接／保存先后。仅这些协议无法验证复活点，必须保留unknown，待root另获授权后用精确只读存档字段或独立有证据的原机制核对。这里不设计SQL、不读取数据库、不用死亡/复活或资产消费作试探。现有六表计数也不是任务日志逐条(id,state)及称号／revive的持久化证明。

## 下一步测试建议（不是本轮已实现测试）

1. codec字节：`430000`；三条混合state和非排序唯一ID；`42a10002`、`42a20002`、`42a30002`；`570100`。覆盖ID0/65535、state0/255、nickname0/65535；不因无名称拒绝。43缺/多字节、count不匹配、过预算、重复ID、非bytes、所有固定包截断/尾随整体拒绝，结果不共享可变引用。
2. 66使用原完整fixture作边界定位，再用**明确合成**样本只改record104/105为0x34/0x12，应读nickname0x1234且不改变appearance、公会与effects；整个66尾部损坏仍拒绝。不能把合成称号1列作领取实证。
3. 会话66→43空表得到complete=true；缺43即便一般ready也保留false；42在43前只部分更新不置complete；完整43替换而不merge；重复42幂等、未知ID/state原值保留。恶意43不改变旧map/complete。旧client／旧zone／旧epoch及transition后未66的42/43/57不污染新世界。
4. 57前后同值、66重新覆盖、跨图/重连重置；前端GET hydrate与SSE各验证当前epoch，旧stream及迟到HTTP不能回滚。只展示数值时明确未知名称，不显示奖励完成toast。
5. 合成后置：三任务不存在→零42、全1→三个42、混合状态→仅相应42；穿插不相关42；部分资产＋57＋切图、不带A7；A7孤立到达；超时后重登。所有未知分支零重发，实际状态照包更新，审计结果不伪造成功。
6. root未来已授权的T216自然登录可连带记录**验证后的空/非空43正文**及66称号基线。它是只读初态，不领取、不证明42/57真实增量。奖励增量、目的43、正常重登和复活点耐久都另需明确实服验收。

## 有限证据与本轮复验

默认优先核T213 `starter-source-evidence.json` 固定整档SHA `df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db`，含59窗口与Lua25调用；本工具不改该档。新增原字节**直接嵌入本任务专属工具WINDOWS常量**，含精确source/VA起止/file_offset/固定SHA/hex；因此无需再建第三个fixture，也不依赖临时源即可默认复验。各新窗口地址列在工具中，32窗口、2070B；原来源与T213/T206相同：

|源|完整SHA256|
|---|---|
|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|同路径`.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|

完整文件仅hash认证，语义检查限本文明确函数；客户端读取经root补充授权。新增原源限定于这些固定文件，无搜索替代；未读配置、system.dat、目录资源、其他Lua、数据库或镜像。未执行网络、SQL、console、Chrome、Git、源二进制、Lua、进程管理或资源构建。

实际运行：`python3 -B tools/verify_starter_source_archive.py`、`python3 -B tools/research_starter_state.py`、`python3 -B tools/research_starter_state.py --full-source`。默认核T213并核新增窗口、5条client分派/call、3个entry调用、7个语义锚及内存字节破坏拒绝；默认原源认证数0，显式模式认证4源并逐新窗口比对。固定源/结构PASS不是协议仿真、实服领取或持久化验证。无生产改动，未跑网关／全系统回归；实现与相关离线测试交下一任务。
