# T003 · 1707 背包操作协议与最小实施契约

> 主agent后续核验（2026-12-06）：当前两个ZoneServer运行映像SHA与该参考副本完全一致，见[evidence/current-server-fingerprint.json](../evidence/current-server-fingerprint.json)。此前NPC“字段宽度差异”是关联到错误处理函数：0xA6分发表跳到HZC_Request_NPC_Quest@0x080dcc70，连续读两个u16，符合1707；读两个u8的Npc_Contact是0x9B。见[npc-dispatch-evidence.txt](npc-dispatch-evidence.txt)。下文保留首轮调查过程，不能继续把此线索当版本不一致证据。


状态：**待验收**。2026-12-06，基线 `143063a1a999fe590d74010ddf374dbb3346bd84`。本次只做本地静态读取和合成字节检查；未登录、访问网关、移动资产、使用物品、修改旧项目或核验实服。

建议首实现：**将一个完整堆移动到当前空背包槽**。1707 原客户端独立证实请求为 `83 00 src dst countLE16`；本地带符号服务端副本证实相同布局，以及源槽、目标槽依次发送 `0x85` 的实现。请求本身无流水号、物品 ID 或前置版本，不能靠它实现幂等。交换/拆分/合并均共用此请求，但首实现不开放。

## 证据来源与版本限制

| 来源 | 位置 | SHA-256 |
|---|---|---|
| 1707 原客户端 | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| 该客户端既有反汇编 | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| 本地带符号服务端副本 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| 该服务端既有反汇编 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |

旧项目 `resource-lab/WEB-CLIENT-TASK.md:45` 指向此服务端副本。本轮未连接远端校验正在运行的服务端哈希；**不可将副本等同现服**。T001 已发现该副本 NPC contact 布局与1707实测不同。因此本报告请求布局以原 EXE 独立发包证据交叉确认；副本的拒绝、刷新次序及内部状态语义仍须实服验收。没有将符号名称当成版本一致性证明。

已读任务要求的 README、ARCHITECTURE、PROGRESS、VALIDATION、CURRENT、CONTRACTS、`gateway/gameplay.py`、`gateway/standalone.py`、`tests/unit/test_gameplay.py` 与 `docs/research/combat-packets-evidence.txt`。现有 `inventory_delta()` 已支持本操作需要的0/1模式，`on_packet()` 已按槽替换；尚无移动接口、操作待确认状态或恢复契约。

## 原客户端独立发包证据

UI 总处理函数 `0x0048a520`。背包拖放分支在 `0x0048b8df` 开始相关检查，`0x0048b9a1–0x0048b9d2` 拒绝源目标相同或任一槽的待处理标记为1。普通整堆分支：

```text
0048bb9b push 0x83               ; AddByte@4515c0，opcode
0048bbb7 push ebp                ; AddByte，背包分支 ebp=0
0048bbc6 mov cl,[0x19ec198]       ; AddByte，拖动源槽
0048bbd9 mov edx,[esp+0x10]       ; AddByte，落点目标槽
0048bbea movzx eax,byte [0x19ec198]
0048bbf6 mov cx,word [eax*8+0x891ce0] ; eax=src*3，源槽数量
0048bbfe jmp 0x4910d4
004910d4 push ecx
004910dc call 0x4515e0           ; AddWord(count)
004910e9 call 0x4141e0           ; 发送
```

`ebp` 在 `0x0048a58f` 清零，该背包分支沿路径保持零；另一独立宠物移动分支 `0x0048b5b4` 写83、`0x0048b5d0` 显式写1，不能把它当物品请求。`0x004515c0` 向 packet payload 写一个 byte 并长度+1；`0x004515e0` 写 x86 little-endian word 并长度+2，排除“源目标是u16”的误判。合并容量分支 `0x0048ba94/0x0048baed` 同样写83，选择可容纳数量或源数量；数量输入分支 `0x0048defd` 同样写83，写源/目标以及选择的word数量。

服务端副本交叉证据：`Handle_Client_Packet@0x08088330` 于 `0x080885bd` 做 opcode−0x3f，查表 `0x0812cdd8`。读取 ELF 原始 jump table 得 `opcode83 → 0x0808889d → ZC_Request_Move_Pocket_Object@0x080dc560`。此函数依次 ExtractByte(type)、ExtractByte(src)、ExtractByte(dst)；type=0 才 ExtractWord(count)，调用 `MoveMyPocketItem@0x080a6940`；type=1 调用 `MoveMyPocketHench`，不读取 count；其他 type 静默返回。

## 精确字节契约

以下均是交给现有 `GameClient.send(body)` 的**解密正文**，不包含 TCP 封装、序号、长度、加密头。沿用当前 `gateway/protocol.py`，不另造封装。

| 偏移 | 字段 | 类型 / 取值 |
|---|---|---|
| 0 | opcode | u8，`0x83` |
| 1 | object_type | u8，普通物品固定 `0` |
| 2 | source | u8，`0..79` |
| 3 | destination | u8，`0..79`，必须与source不同 |
| 4..5 | count | u16LE，首实现取当前源槽**全部数量**，`1..65535` |

合成例：槽5×1移到空槽79，正文 `83 00 05 4f 01 00`，Python `struct.pack('<BBBBH', 0x83, 0, 5, 79, 1)`。此例未发送，不代表当前槽5或槽79的实际资产。

服务器权威响应沿用已实现格式：

| 消息 | 布局及语义 |
|---|---|
| `85 slot 00` | 清空槽。移动成功的源槽可用此模式。共3字节。 |
| `85 slot 01 record12` | 用12字节记录完整替换该槽。共15字节；不是数量增量。 |
| `85 slot 02` | 带移除效果的清空；本移动函数传 false，不预期产生此模式，现有解析器已支持清空。 |
| `68 np (slot record12)*np ne (slot record12)*ne` | 全量替换背包、装备；可由拒绝恢复产生，也用于入图。不是“操作成功” ACK。 |

`record12`：item:u16LE、count:u16LE、option:u8、option_level:u8、duration:u32LE、synergy:u8、synergy_level:u8。`0x0809f940 SendRefreshPocketItem`、`0x0809f6a0 MakeItemPacketData` 与已有 gameplay 解析器相符。原客户端 `0x00403500` 读取slot和mode；`0x0040354d` 消费12字节并替换 `0x891cdc + slot*24` 的物品/数量/选项/时效；模式0清空，2/3执行提示后清空。本项目不应据此扩展接受未经服务端证实的模式3。

## 服务端状态改变与拒绝语义（副本静态事实）

`XHERO::MoveMyPocketItem@0x080a6940`：

| 条件 | 定位 | 行为 |
|---|---|---|
| src或dst>79 | `0x080a695e–6967` | 静默返回，无刷新。 |
| 源槽不存在 | `0x080a6980 → 6b4d` | `SendMyItemData`，发送0x68恢复视图。 |
| count=0 | `0x080a698d → 6967` | 静默返回。 |
| hero内部标志+0x1aed7非零 | `0x080a6992` | 静默返回；此标志业务名称未定，不标成交易/死亡。 |
| hero内部状态+0xb8非零，或count大于源数量 | `0x080a699b–69af → 6b6b` | 发送0x68；未找到独立错误码。 |
| 源/目标item索引>19999 | `0x080a69c8–69df` | 静默返回。 |
| 目标为空 | `0x080a6a3e–6ab6` | 拷贝源记录到目标，目标数=count，源数-=count；源归零清occupied。支持整堆移动和拆分。 |
| 目标占用且item不同 | `0x080a6b97 → 6baf` | 交换完整记录；count不控制交换量。即使count小于源数量也可能整堆交换。 |
| item相同，表内堆叠上限=0或目标已达上限 | `0x080a6d57–6d72` | 走完整交换，而非保证合并。 |
| item相同，可堆叠，count及目标+count不超上限 | `0x080a6d78–6dc2` | 目标+=count、源-=count，源归零清occupied。 |
| 可堆叠但请求超剩余空间 | `0x080a6d7c/6d90 → 6aca` | 数量不改变，但仍走后续双槽刷新；“收到两包”不等于完成期望移动。 |

正常完成共同出口 `0x080a6b15–6b48` 调用 `SendRefreshPocketItem(source,false)`，然后尾调用 `SendRefreshPocketItem(destination,false)`，顺序为源→目标；**无独立成功码**。时效类型2还会执行 `CheckDurationToType` / 移除与重加duration索引（`0x080a6cd9、6dc7、6e4a、6e67`），所以不能以原时效字节绝对相等作为通用确认条件。

同槽请求在本函数内没有专门拒绝路径；原客户端有同槽过滤。网关必须拒绝同槽，不向现服探索其行为。相同item的合并条件没有逐项比较option/synergy；不能假定同ID的不同属性记录可以安全合并。以上是拒绝分支及静态控制流，不是实服错误覆盖报告。

## 可直接实施的最小网关/UI契约

1. 仅新增“移到空槽”意图，例如 `/api/inventory/move`。浏览器携带 `epoch, source, destination, inventory_revision`；count由网关读取，避免浏览器伪造拆分。revision是本地网关序列，不是线上字段。布尔、字符串、浮点都不接受为槽位或revision。
2. 在 `request_lock` 内重新检查epoch、ready、world和client；80槽边界；源非空且数量合法；目标为空且不同源；revision匹配；没有另一个背包操作或拾取待确认。锁前检查不够，排队期间可能换epoch。先实现稳定、非时效样本；若UI不能判定物品是否时效，不伪造限制名称，至少选择已核验样本做首验收。
3. 记录单个pending：本地operation_id、epoch、source、destination、源记录、revision、sent_ms、已收到的相关槽。**在await send之前设置**，防止快响应丢失；HTTP只回“已发送/等待确认”，不修改资产。网关任何send异常均不能断言没有发出，转结果未知并重新同步。
4. 每个0x85仍立即按服务器替换槽位并增加revision；待确认不要求包内容发生变化，因为重复刷新也合法。只有在同epoch、发送后，两个相关槽都收到，并且源为空、目标item/count/option/option_level/synergy/synergy_level与源预期一致时，才结束为已确认。首次只测稳定时效物品；duration按服务器值保留，不自行推算。如果两包到达但状态不匹配，结束为“服务器状态与请求不符/需要同步”，不能报成功。
5. 0x68到达时完整替换视图、增加revision：若结果满足上述后置条件，可报告已同步且移动结果成立；若仍为前置状态，可报告未完成并显示服务器实际状态；其他结果标未知。不要把0x68出现当作成功或已知错误原因。缺少服务器事务ID，不能严格归因是哪次请求造成该状态，UI措辞应反映这一点。
6. 超时阈值（例如3秒）只是本地等待策略，非协议拒绝；pending转“结果未知”，保持资产操作锁，不自动重发、不回滚权威槽位。重新读取HTTP `/api/state` 只能刷新网关视图，不能触发服务器全量。当前无已证实的无副作用“请求全量背包”opcode；应等待自然全量，或由调度者使用现有受控重连/重登入图获得新0x68。不得用非法83请求当刷新命令。
7. 新epoch/断线立即取消旧pending的确认资格并阻止新资产操作直至新0x68及入图ready；旧响应不能完成新操作。已经发送但未知的请求不得在重连后重放。UI恢复默认未选中源/目标；只能根据最新快照发新意图。
8. pending期间禁用拾取和其他资产入口，防止并发占据目标；一般移动/攻击是否允许由主agent选择，但切图必须走epoch失效。按钮不可自动连发；HTTP重复请求也必须由网关拒绝。

采用整堆→空槽时，重复线上请求通常因源空而触发全量恢复，但**这不是幂等保证**：源槽可能在期间被新物品占用。交换更明显不幂等，重复一次可换回；拆分/合并会继续改变数量。因此所有经济请求统一禁止盲目重发。

## 使用物品调查边界

原客户端使用函数 `0x0046ce20`，`0x0046cf48` 写 `0x84`，随后slot:u8、target_kind:u8；kind=4时额外写target_id:u16LE（`0x0046cf7c–8e`）。服务端 jump table `84→0x080888b4`，`HZC_Request_Use_Pocket_Item@0x080e0410` 独立印证：slot≤79、kind≤4；kind4 ExtractWord，其他kind传0到 `UseMyPocketItem@0x080bd5d0`。非法slot/kind调用 `Make_ZC_Disconnect(client,1,7,7)`，不是普通拒绝反馈。

kind0..2在使用实现中索引出战宠物，kind3走角色分支（`0x080bd908–934、0x080bdfe6`）；kind4的精确适用对象和约束本轮未完整追踪，不开放。使用效果根据物品数据分支：可出现扣数量、属性刷新、箱子产物、有效期管理等；`RemoveMyPocketItem` 调用在 `0x080bdbf0/0x080bddf5`，其他路径直接刷新源槽或添加物品。空槽/不满足前置条件可静默返回，地图限制可发系统消息，箱子背包不足可发 `cd 00`。**没有一个可通用保证成功、次数、消耗量的使用ACK契约**，不能仅凭84布局上线通用“使用”。本轮不消费药品、不使用装备、不发kind4探测。

## 离线验证结果与实施回归清单

已执行（macOS，本地Python3，工具纯标准库；工具不会读取账号配置，不写文件、不联网）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_inventory.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_inventory.py --excerpts
```

第一条已通过四项SHA、ELF83/84分发表、PE opcode原始指令检查和合成向量；第二条打印指定反汇编摘录供复审。文件路径可用命令行覆盖，哈希不符直接失败，不能把别的版本静默当1707。临时服务端副本若被清理，应从原研究来源恢复后再验证，不能假设其永久存在。

以下是**主agent实现后待执行**回归，不声称已通过：

- 正文精确为6字节，数量1/256/65535覆盖大小端；槽位-1/80、同槽、bool、float、字符串、空源、有物目标、旧revision、旧epoch、未ready均在发送前拒绝。
- 发送后资产仍不变；源清空首包到达不宣告完成；目标正确第二包到达才确认；两槽包逆序仍可按状态确认；重复0x85不叠加数量。
- 两包到齐但未改变/数量不符/物品不符不宣告成功；0x68成功后置状态、前置状态、第三种状态分别处理。
- pending期间第二次移动及拾取拒绝；await发送失败保留未知状态；超时不发送第二次83；新epoch清除旧确认资格；新快照之前不能操作；迟到旧会话事件不改新世界。
- 原有拾取与完整快照解析无回归；snapshot更新revision；测试使用mock GameClient及临时日志路径，不接真实网关。

## 实服验收步骤（未执行；仅主agent调度）

1. 登记唯一操作权，确认无原版/其他网关操作同一账号；读取当前epoch、ready、资产全量。选择一个非时效、数量和属性已记录的普通物品源槽A，确认B为空；保存背包+装备全部记录，不把历史槽5/79当现状。
2. 仅发一次整堆A→B，白名单记录83正文、随后85/68及epoch，不记录认证消息。核对源85→目标85是否与副本一致，以及所有item/count总量和无关槽、装备不变；若超时/形态不符停止下一步并重同步，绝不重发。
3. 确认新权威状态后，才发一次B→A作为独立恢复意图；再次等待双槽刷新及守恒，恢复原槽位。任何异常不得靠本地修改修正。
4. 用户允许的正常下线/重登入图后比较0x68完整槽位/物品/数量/属性；按现有只读SQL流程做持久化核对。此步骤涉及连接变更，由主agent统一排程。
5. 旧epoch、同槽、占用目标、并发重复只测**网关拒绝且未发线上包**。不要为取得错误样本向现服发送越界、空源、过量、零数量或非法84；超时/断线恢复先做离线回放，故障实测另行排程。

验收完成前：该操作仅有静态契约，尚无真实83样本、现服响应次序、持久化或恢复通过记录。交换、拆分、合并、时效物品及通用使用仍列后续研究/验收，不由本报告默认授权实测。
