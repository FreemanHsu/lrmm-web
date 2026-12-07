# T320 — 原 1707 区域、NPC 碰撞计数及 0x54 反应

2026-12-07；root 分派基线 `6b0f2e1`（分派值，本任务未操作 Git）。仅新增本任务 tool/unit/fixture/doc/var；原客户端、原服务端 ELF 和既有反汇编只读。没有网络、SQL、实服接口、凭据配置、runtime authlogs/journal、游戏操作、原程序执行、新全量反汇编、公共代码或缓存改动。**离线交付后停写，供 root 审查。**

两项核心合同：**NPC 放置和 EE 操作2共用主计数，不能用独立 NPC OR 层接 EE disable；原固定 SHA 的 EE handler 只构造 `54 00` 后清空包，没有发送。** 后者纠正 T319 正文把“构造”推成“发送”的过度结论，原 T319 报告与 fixture 不改写。0x54 服务端确实有处理器，但不能因此补造原客户端未发送的请求。

## 既有研究与证据边界

已读 CURRENT、CONTRACTS、T317、T319、T080、T106、`research_npc_approach.py`、`navigation_blocks.py`、`standalone.py` 和 `web/navigation.js`。当前仓库 T080 是商店 transport，T106 是背包前端，并非原 NPC 碰撞研究；实际等价证据为 T022 / `docs/research/npc-approach-block.md` 与 T026 的既有放置契约，另复用 T085 的到达矩形及 T020 的切图保存链。不重查 EE 格式、176 map.sct、原出口或脚本。

fixture 新增36个有限代码窗口、4593B原机器字节、3个跳表常量；直接引用 T022 的20个已存窗口，并钉住旧工具整文件SHA。每个新窗口保存原 hex/SHA、地址和既有反汇编；不复制整个原 EXE/ELF。默认只验证跟踪归档，显式4个原源参数才验证原文件和机器字节；新窗口逐行核对既有反汇编。引用旧窗口的原机器字节也在显式验证内，旧格式反汇编沿用 T022。

| 原源 | SHA-256 |
|---|---|
| `MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| `client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| 原 `ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| `ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |

路径见本文复验命令与 fixture。全部是离线固定版本，不宣称当前服务进程/配置、176启用、城战数据或某次实体状态相同。

## 检查一：NPC 与动态实体对计数的贡献

客户端每格12B，三个通道每组3B；以下偏移均相对格首地址。

| 通道 | 碰撞开关 | 主计数 | 第二计数 |
|---|---:|---:|---:|
| 0 | +0 | +1 | +2 |
| 1 | +3 | +4 | +5 |
| 2 | +6 | +7 | +8 |

T317/T319所谓 cell+0 的初始 label 状态，现可进一步定位为**通道0的动态实体碰撞开关**：`44e6f0` 与 `44e720` 用 `3*channel + 12*(x*256+y)` 定位，先检查选定组首byte，非零才增/减组+2。`44e8d0` 则直接返回组+1 OR 组+2，查询不再检查开关；开关本身不是阻挡计数。服务端布局不同：每组依次为primary、secondary、switch（格+0/+1/+2，第二组+3/+4/+5），符号 `CTileMoveInfo::InTile/OutTile/SetCollision` 及 `CTile::GetBlock` 提供相同机制的独立对应，不能拿客户端偏移直接读server。

### NPC 放置

复用 T022 直接链：6A kind5分支 `411d4d..411e70` 创建NPC并设坐标，`411de1→41e5d0→44e920→44e5f0`，中心周围x/y各±1、含端点、mask7；每次实际调用将三个**主计数**各加1。没有检查碰撞开关，第二计数不变。server `XNPC::Create@80caca0` 同样mask7调用 `XMAP::OnBlock@80bf780`。静态flag、静态属性>=101的附加通道2计数、EE主计数、NPC的主计数都无来源标签。

因此重复调用不幂等、重叠NPC逐来源累加、255+1变0。减计数为已0保持0，否则减1，不按来源扣除：NPC已给channel0加1，若随后收到匹配该格的EE disable且此前无对应enable，该计数仍会被减为0。相反，NPC1＋EE enable1再disable1会留1。将“动态region flags OR NPC mask7”放在查询端，会在前一种情况下与原客户端不同。静态计数也没有特殊保护；不能把来源隔离当作原行为。

原客户端 `41e5d0` 先以u8边界截到0..255，随后用EDI/ESI整数循环，角点(0,0)/(255,255)各4格，(254,254)仍9格。这里明确为**原固定256网格**，并不按任意width/height截断。server T022窗口的循环变量含byte回绕，上界255有不终止风险；本工具不模拟该循环、不执行边界试验，也不把客户端整数循环的安全性外推为服务端实测。

### 可见移除与服务状态

原客户端6D kind5移除 `42b220` 只移除容器/析构，`41ee70→41ed20→4503b0` 及已存基类析构链无九格减计数。server `UnRegistMyNpc@80d32d0` 广播6D；`Destroy/Reset@80caac0/80c7e90` 清对象字段；`OpenNpc/ClosingNpc@80c8030/80c8060` 仅服务计数及状态广播。这些有限路径都不清主计数。地图重载重新初始化格子是另一生命周期。

6B kind5分支创建NPC但 T022 已查窗口没有 `41e5d0`，因此**不能给所有6A/6B/6C/78/6E都统一“每次加一次”**；也不能由“未清主计数”推导普通动态实体从不移出第二计数。完整NPC移动/重载/同槽重用的创建调用次数与状态同步仍需独立会话映射研究。

### 动态实体第二计数

`44e6f0`：开关非0才 `inc byte +2`，255→0。`44e720`：开关非0且计数>0才减1；0不下溢。只关闭开关不清既有第二计数，之后out在开关0时也不减；重新打开不自动扫描现存实体。查询仍OR，所以“关闭开关等于立刻清障碍”不成立。

已定位的客户端可达路径：

- kind3角色容器 `19ec148` 的注册 `42d1b0` 若已有同key先 `42af60`；注册本身对当前格channel0先out再in。不能把它简化成无条件+1。
- 角色坐标虚函数 `418950` 对旧格channel0 out，调用基础坐标setter `450410`，再对新格in；每帧 `41a270` 在运动前out、运动后in。格移动时计数随位置迁移，主计数不动。
- 角色移除 `42af60` 在容器删除/对象析构前对channel0 out；6E kind3状态1分支 `40de8a..40dedb` 还存在按地图字段排除101/102后out的路径。
- server符号 `XHERO::SetZonePos@80a23c0` in(channel0)，`ComPathMover@80a24b0..80a2521` old out→写新坐标→new in，`RemoveZonePos@80a1f20` out(channel0)，与客户端机制相符。

本轮有限直接引用搜索，客户端 `44e6f0/44e720` 调用使用的channel均为0；尚未证明所有间接调用或所有怪物/伙伴生命周期。不能让每个可见kind或每只宠物无条件写channel1/2，更不能把三个第二计数当作三个实体类别。176初始label0意味着已证初始化不打开通道0开关；未据此把当前会话第二计数或所有地图的开关默认“确定为0”。

## 检查二：EE 后的 54 00 实际没有发送

对完整 `405ba0..405ce7`、调用者及四个相关helper作原字节核对：

| 地址 | 事实 |
|---|---|
| `405c40..405c78` | apply==1（mode0/1）时，处理完所有条目后取得本角色格，查询channel0；count0仍可走这一分支 |
| `405c80`、`405c93`、`405c9e` | 分别调用451530构造包、4515c0追加54、4515c0追加00 |
| `405ca3..405cb4` | `lea ecx,[esp+0xc]`；清EH状态；直接call451910；**没有push packet/call4141e0** |
| `451530..451540` | 仅将包的两个u16计数清0 |
| `4515c0..4515d0` | 仅将byte写到局部buffer并增加长度 |
| `451910..45191e` | 仅清两个u16并ret，无call、无网络或队列操作 |
| `414d2b..414d39` | EE handler返回后直接跳公共epilogue414dee |
| `414dee..414e3b` | 调4010b0（opcode==65才设状态byte）和451c50（仅查队列非空），不取得/发送上述局部包 |

关键17B `405ca3..405cb3` 原hex：`8d4c240cc684240016000000e85cbc0400`。不是反汇编漏行、不是跳过未读窗口，也不是析构隐式发送。包已留在handler栈上并被清长度，调用者没有得到它。本版本可精确表述为“**EE受阻检测构造了一个未入发送队列的54 00局部包**”，不能写“原版自动发送54 00”。不推测这是补丁、死代码还是历史设计原因。

真正发送的对照是 **6E→4149de→40db60 的54 01**：10B状态记录kind3、对应本机ID、status0、全局byte8919d8==1、消息坐标处channel0 OR结果非0时，`40de48`追加54、`40de5e`追加01，`40de69..40de6e` push packet并call4141e0。`4141e0`构造发送包络，经`41434f→414180→451cb0`加入发送队列，然后才清局部包。54 01不能替代54 00；此状态分支涉及UI清理和地图101/102特殊分支，尚未交付完整6E状态机或开放这个自动动作。

## 检查三：原服务端 opcode54 的规则、结果和限制

server分派基址 `812cdd8`、索引 `opcode-3f`；54的单项地址`812ce2c`原值`25870808`→`8088725`，`8088732 call80e1da0 C_ZS_Request_Warp`。不是 `HZC_Request_Dead_Return`。外部分派需client state4、CheckClientInfo通过，并受`+1d8a5==3`、`+1af43==1`等既有状态门禁过滤；这些状态字段本轮保持原偏移，不凭名字猜语义。

处理器只ExtractByte一次；原窗口未检查剩余长度，研究不将此宽松行为放入生产parser。两个已知body结构为54+mode，无客户端指定目标图、坐标、代价或请求ID。

| 分支 | 原行为 |
|---|---|
| mode0 | 目标取client+90，即hero+24；与`XHERO::WarpToReviveZone@809d180`读取的字段相同。可称角色记录的revive-zone字段，不等于要求角色已死 |
| mode1 | 目标取client+88（当前角色地图字段）；与6E受阻54 01分支区分 |
| mode>=2 | 原分支将目标ESI置0后继续；未强制拒绝。后续MoveClient_ToZone拒绝目标0，但缺配置可能更早发断开包；生产不应据此开放未知mode |
| 目标字段>255 | 静默return |
| 目的图owner guild等于角色guild | arrival side=0 |
| 不等且GetGuildInfo失败 | side=1 |
| 不等且GetGuildInfo成功 | side取返回结构+2 byte |
| `GetArrivalLayer` | side只接受0/1，查城战配置目标图，有则取对应u16到达layer；缺目标或side>1返回false |
| layer取失败 | 调`Make_ZC_Disconnect(client,0,7,7)`，该函数入队body **07 07 00**，不是54专属ACK，也不是“稍后重试” |
| layer取成功 | 调MoveClient_ToZone(client,target,layer低8位,false,0,0)；layer原为u16但callsite用movzx byte截断。无客户端坐标 |

`MoveClient_ToZone@80d4060..80d4226`还要求state4、目标1..255、地图配置启用、角色level不低于目标下限；不满足这些条件静默false。高于目标上限时入队单byte **CC**后false。进入切换时state=5、UnRegistClient(reason2)、向客户端排 **B0**，随后同服务分支SuccessMoveZone(reason6)，异服务分支走GMS（T020已有交接/保存链，不重做）。54 handler不消费此bool结果，也没有独立成功确认；发出请求绝不表示已经到达。

坐标复用 T085：arrival layer送入后续CheckArrivalPosition/GetRandomLayerXY，按目标图同label矩形随机选矩形，再在含端点x/y范围选点；本任务没有目标城战配置或实际运行落点，不能给176/任何目标指定固定坐标。层字段0及配置缺失后的其它arrival分支不作新增断言。

**代价边界：** 54 handler及所查通用move入口没有直接扣GP、扣物品、恢复HP、删除宠物或修改经验的调用，也不检查当前位置确实被阻挡。只能说明这段静态路径没有显式货币收费；不能把未检查的部署配置、通用注销/保存、目的图装载及脚本后续副作用概括为“完全免费且无资产影响”。没有执行任何54请求。

## 给 T321 和后续会话/界面的接线合同

T321纯region引擎可保留现有范围；本任务不要求它立刻接NPC或动态实体。进入完整碰撞整合阶段必须保存统一主计数与第二计数及开关，查询从当前计数投影；来源标签可以用于诊断，但不得改变原无来源保护的加减、重叠访问、uint8回绕或顺序。不能将 T321 独立region flags结果和现有NPC OR flags合成后声称native一致。

当前`remember_npc_block`按坐标去重并永久保留本epoch中心，`apply_npc_block`与前端`setNpcBlocks`均3×3 OR；6D移除不清中心。这套表示保留了T022普通场景的有限阻挡，却丢失重叠次数、同一实际创建的重复调用和EE交叉减计数，且把不同包来源合流；不能只在现有中心集合上加一个“可逆EE层”。不要回放中心集合造成又加一遍；旧SSE实体事件也不能重新驱动累计计数。

建议下一独立接口分两层：

1. 原接收适配层明确识别原opcode、kind、实体生命周期及“是否实际发生native placement/out/in”，按entry内接收序号顺序应用一次；保存epoch/client/zone/world/entry_generation和资源generation，拒绝旧上下文。状态应明确`npc_placement_history_complete`、`entity_collision_supported`等范围未知，不能以当前可见集合冒充完整server地图计数。
2. 导航与界面只接收带epoch/revision的完整计数投影/flags派生结果；SSE恢复替换快照，既不重施历史EE，也不重新枚举可见NPC加计数。受阻提示来自投影，角色坐标与切图结果仍由服务器更新。

**不得因EE受阻自动新增54发包。** 本固定客户端的该分支不发送；可提供诊断`region_reaction={constructed:'5400',enqueued:false}`，但不是动作接口。若以后恢复6E的原54 01自动反应，须另审完整状态机、当前部署目标配置及切图上下文；用其自身被动事件条件，不提供通用任意mode/目标传送入口，不通过人工发54试探。不以一次发送或B0当资产/到达确认。

## 离线测试与复验

18项纯unit通过；全部格/包/城战配置向量合成。覆盖NPC边界、重叠/重复计数、EE disable消耗NPC同计数、主/次uint8回绕、零减保护、逐通道开关、关闭开关不清旧计数、旧格out/新格in、OR非sum、全部256 EE mode始终不enqueue、54目标/side/缺配置/低byte截断、输入校验、不修改输入和导入无读取。不是Windows、真实会话或当前部署测试。

```sh
python3 -B -m unittest discover -s tests/unit -p test_region_collision_reaction.py -v
python3 -B tools/research_region_collision_reaction.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm
```

默认不读取原路径，显式完整4源验证通过：36新代码窗/3常量/20复用机器码窗及调用边一致。工具只stdout，不写原资源，不导入配置或网络。`var/t320/capture_evidence.py`是本轮有限提取记录，不是接受任意未知原源的入口。

| 产物 | SHA-256 |
|---|---|
| tool | `1cae7f26d89c543a34c814aeebbf8e0f2011948e885dfd5f3c0ad35170f40002` |
| unit | `5d6234f6202cceee2292cf343614240718089475cf47edfad936bad0e14d298b` |
| fixture | `c82a6b53d81e8a8c75cb28573ef26245779007d581f0041f2b28ca42b4856558` |
| `var/t320/unit-01.txt` | `2db9b7db43c4e94a3381bc8a62fa86ee75151ade9ef4220b9c478e87e5a893e5` |
| `var/t320/original-review-01.json` | `3b2c45e81f654aa10f0f553c649cf8a593df73a1302c633835d972e7e8e50f20` |

仍未闭合：6A/6B/6C/78完整创建/复用差异、全部动态怪物/伙伴/间接调用、NPC服务端边缘循环实际运行结果、当前服务器城战arrival配置、54真实流量/副作用、完整地图同步完成屏障和176实际移动。以上不阻止交付本有限原机制合同，也不冒充T321已具备完整生产碰撞能力。

## 主 agent 验收
root在569c3ee基线上独立18unit/0.006秒通过，原四源/36新窗4593B/3常量/20复用窗一致；逐读451530/4515c0/451910及dispatcher epilogue确认无发送。归档evidence/t320-root-original.json SHA3b2c45e81f654aa10f0f553c649cf8a593df73a1302c633835d972e7e8e50f20。T319文字已明确更正，历史证据不改写。验收仅原静态机制与纯离线模型，生产碰撞/实际EE未验。
