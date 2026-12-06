# T021 · 宠物口袋完整快照屏障

2026-12-06，任务基线 `dbbbf37`。有限静态调查完成，待主 agent 审查；本轮没有实服、控制台、登录、请求、缓存或数据库操作。只写本报告、`tools/research_core_entry.py`、`docs/tasks/T021-core-entry-delivery.md`。共享工作树的公共代码变化不归本任务所有。

**结论：在本 SHA 服务端的正常、未中断入图序列内，从新 `66` 开始清空并收集所有合法 `67`，成功解析随后第一个 `68` 后，可以置 `pets_snapshot_complete=true`。这不要求收到任何一条67，覆盖0..3出战、0..20口袋；没有收到的口袋槽才可判为空。** `68` 是发送顺序屏障，不是自身携带宠物数量的协议。只在当前连接/当前入图 epoch、已见有效66、前序67全部解析成功、没有边界失效时成立。全局 `ready` 仍须等待其他入图要求，不因这个结论提前发69或开放拾取。

## 来源与指纹

| 来源 | 路径 | SHA-256 |
|---|---|---|
| ZoneServer | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| 服务端反汇编 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| 1707原EXE | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| EXE反汇编 | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| 历史入图fixture | `tests/fixtures/entry-packets.json` | `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a` |

本轮已读T020报告与交付、`gateway/entry.py`、`gateway/standalone.py`、`gateway/client.py`和指定fixture。阅读时公共文件SHA：entry `7e1f040de8489446b48b417cc86e657b14bbbbc3e641efd299a74073466b4726`；client `b1387f67d52f164029aed265d866edaec627602e4c874c93095c57c603551929`；standalone `1780ab1fa9b9893e15f54b0ffeefa91f2db5572ee76d7331376a34a5d24b18c9`。现服同SHA依据沿用T020与主agent已有指纹，本轮只校验本地副本。关键摘录和机器码在本报告及工具内持久归档；默认复验不依赖临时目录。

## 完整枚举证明

实际调用链为 `DB_Handle_MyGameData@08087320 → SetHero@080b4ff0 → SendInitData@080b4410`。`SendMyHenchData@0809d370` 本身含相同3+20枚举，但本反汇编没有到它的直接call/jmp引用；**SendInitData内联了枚举，不能把辅助函数名当作实际call证据。**

`SendInitData` 的正常控制流如下；地址按控制流而非文本布局排序：

| 阶段 | 地址 | 证据 |
|---|---|---|
| 角色66 | `080b4443/080b445c` | `XHERO::MakeMyInfoPacket@080b4240`，随后入同一发送队列 |
| 任务日志43 | `080b4474/080b448d` | `MakeQuestLogPacket@0809d2e0`，其中 `0809d303` 写43；该包不构成宠物屏障 |
| 出战槽0..2 | `080b449f/080b44b9/080b44cc` | 分别读hero+218/+76c/+cc0 occupied，独立判断；非空走469e/46e0/4722，每次MakeMyInfoPacket及入队，然后继续下一槽 |
| 口袋槽0..19 | `080b44dc–080b4537` | edi=0；每槽检查hero+1214+slot*4ac；非空才构造67并入队；空/非空都edi++；唯一正常退出为edi==14(hex)，没有按已有数量提前退出 |
| 普通物品68 | `080b454d` | 只在上述循环退出后调用SendMyItemData@0809f7a0；其 `0809f7bf` 写68，空背包也写两个数量字节并于 `0809f924` 入队 |
| 后续入图段 | `080b4567/080b4640/080b464e/080b4667/080b4680` | 可选F4时效物品→4a→46→44→ce；这些路径不再返回宠物枚举 |

因此，对于任意合法占用位组合：每个出战槽判断一次，每个20槽口袋位置判断一次，所有已占用槽各产生一条67，所有空槽不发67。零口袋时也经过20次判断；满口袋时发20条后才发68；有洞时不会在第一个空槽停下。0、1、2、3出战均合法。`080b46b1/46f3/4735` 在反汇编文件里排在68之后，但它们是前面条件跳转的冷块，返回口袋循环之前，**不是尾随67**。

`SendInitData` 本体在68后只有可选F4、4a、46、44、ce及析构，没有另一条入图67尾部。这不意味着整个游戏会话不再产生67：T020拾取、`AddMyPocketHench@0809e7c0`、`SendRefreshPocketHench@0809d4a0`等均会发67。完成后67应按槽整条替换/增量处理，不能再次清空或误算成入图数量，也不能把每条新增67归因于某次拾取。

## 排队与TCP顺序证明

`AddTo_ZC_SendQ@080e47c0` 写目标连接编号、更新包头；`080e4801–080e481d` 在mutex保护下push到全局 `091005cc`。`XQUEUE<XPACKET>::push@08056380` **复制0x100e字节**到新节点，追加tail；不会保留指向反复复用的全局packet的裸指针。`pop@080562f0` 取head并推进next。

`ZC_Sender@080e6520` 从该队列pop，按目标连接发送；`080e670e–080e6758` 循环发送同一frame剩余字节，成功写完才处理下一包。不能只用“TCP有序”忽略其背压分支：

- `080e66f6` 检查该连接延迟队列；已有延迟包时，`080e6814–080e6832` 将后续包追加该队列，禁止越过旧包直接send。
- send返回EAGAIN时，`080e6895–080e68b9` 保存已发送偏移并排入延迟队列。
- `ZC_DelaySender@080e4ec0` 从该连接队头取包，继续偏移；再次EAGAIN于 `080e50ce–080e50f2` **push_front** 未发完包，保持队头。
- `ZC_RecvSend_Proc@080e9150` 同一循环顺序为Receiver→DelaySender→Sender→UnRegist (`080e9192–080e91a5`)；异常/队列过大走断开，不能继续沿用完整标记。

在这条存活连接的有效frame流中，68不能越过先前67。网关 `Connection.recv` 用readexactly依次读取完整frame，`GameClient.connect` 逐包 `await on_packet`；故完成68处理时先前67已经完成解析/应用。多个TCP段、合并读取和短写不改变这一结论。结论不覆盖遭破坏的服务端内存、未知版本或绕过当前队列的外部改包。

## 初登、同zone与跨zone恢复

此处“同zone”指同一ZoneServer托管地图之间切换，不是停留原地图的移动。

| 路径 | 静态调用链与边界 |
|---|---|
| 初次登录/断线完整重登 | `HZC_Login@080e1400`→管理确认 `HGMS_GMS_ZS_Chk_Login@0808cad0`→`0808cca7 AddTo_DB_QueryQ`→`HandleQueryPacket@080874f0` 对DB内部66在 `0808751e` 跳到 `DB_Handle_MyGameData`→`080874cc SetHero`→`080b6c45 SendInitData` |
| 同ZoneServer换图 | `MoveClient_ToZone@080d4060` 于 `080d41af` 排B0；`IsExistenceZone@080d41b7`真分支于 `080d41e7` 设reason6、`080d4209 SuccessMoveZone`；后者将新地图/坐标写入角色并排UnRegist/保存。`ZC_UnRegist@080e68f0` 的保存链→`DB_Save_MyGameData@08086ec0`→`FinishUserState@08086a50` reason6分支 `08086b82` 置state2，构造DB内部66并于 `08086bf4` 排DB队列→同一个装载/SetHero/SendInitData。保留TCP但重新枚举，不能保留上图空槽结论。 |
| 跨ZoneServer换图 | B0后不存在本地目标，`080d4226`向管理服发移动请求；`HGMS_GMS_ZS_Alarm_MoveZone@0808ce30` 成功在 `0808d018` 调SuccessMoveZone，保存结束经 `FinishUserState` reason1分支 `08086b25` 发B1成功及新endpoint信息。客户端换socket，目标服务器65→64→管理确认/DB装载→相同SendInitData。旧连接的完成标记无效。 |

这里DB内部66与网络角色66仅数值相同，**不能混同消息空间**。以上只证明成功路径最终共享完整枚举；失败、超时、重登拒绝必须保持未完成。`SetHero@080b6b85` 设客户端state3，`080b6c3a`先OnEndGameDBLoad再发整套入图；`Handle_Client_Packet` 对state3仅接受69入图确认（`0808852a`），不能在68时提前发拾取。

## 原客户端对应逻辑

原EXE两级分发表为 `00415024[opcode]`→`00414e3c[index]`，工具直接读取PE验证66/67/68的目标分别 `00414975/00414984/00414993`。

- 66→`0040c2f0`；`0040c37a` 调 `0041dae0` 重置角色/容器。`0041dbb2–0041dbce` 重置3个出战结构，`0041dbd0–0041dbee` 重置20个口袋结构。
- 67→`00402ef0`；`00402f0a` ExtractStruct(0x78)，`00402f2e` 调 `0041d360`。后者按record.storage选择容器：0至角色+5668的出战数组、1至+5c50口袋数组，索引乘1f8。67处理函数没有全量计数或“收到6条”的判定。
- 68→`0040d750`，分别读物品口袋/装备数量和记录；没有宠物总数，也没有在68处理里额外发67请求。
- 客户端入图完成发送69的位置为 `00480819`，发送调用 `00480834`。本轮没有穷尽原客户端GUI加载状态机来声称它显式使用68为宠物完成位；网页的显式完成位依据上述服务端枚举+队列证明，原客户端只提供清空/逐条填槽/后续69的交叉证据。

## 建议最小状态契约

1. 新会话开始、新TCP连接、断线/失败/登出、B0/B1、任意新66（包括意外重入同地图）都先失效旧 `pets_snapshot_complete`、入图收集标记和资产pending。标记绑定 `{connection_generation, entry_epoch}`。新66清空宠物字典并开启收集；没有66的67/68不能认证空口袋。B0与紧接B1可共享一次transition epoch，但不能保留完成位。
2. 在该收集阶段只接受精确121字节67，storage0/slot0..2或storage1/slot0..19，逐槽存完整记录；不合法、截断、重复槽冲突或解析错误则 fail closed，不能因为之后出现68自动恢复完整。上限23条不是固定期待数；空口袋可为0条。重复/冲突属于本地校验策略，正常枚举不产生重复。
3. 当前epoch第一个合法68成功解析/应用后，若收集状态仍有效，置完成。`68`裸opcode入seen不够；必须解析成功，不能从重连前seen继承。此刻可以计算 `empty_slots = set(range(20)) - storage1_slots`。选择核心新增拾取仍须全局ready、当前epoch、单一资产在途及T020其余约束。
4. 当前 `REQUIRED` 已包含68，所以在遵守顺序且所有67有效的正常运行中，ready晚于宠物枚举结束；但目前没有独立完成位和storage/slot校验。实现应把证据显式化。出战槽来源 `client.character['pets']` 是管理服登录列表，跨图后可能陈旧，不能拿它作为口袋完整性依据；本轮不更改出战ready策略。
5. 完成后合法67是整槽更新，完整位可维持；未经支持的删除/转移/storage类型或容器状态无法解释时，应禁用依赖空槽的操作并重新取得完整快照，不能以未知91等消息静默推断。不得自动重放已发但结果未知的拾取。

### 原始记录保留

准确术语是 **121字节正文 = opcode67 + 120字节record**。建议保留 `record_hex=body[1:].hex()`（恰240字符），`raw_hash=sha256(body[1:])` 并明确hash范围；若保留整个121字节正文，应另命名 `packet_hex`，不可混用偏移。完整记录可用于同槽旧值检查及区分同resource样本，包含当前未解析字段；不应从现有显示字段重建。hash不是宠物永久ID/序列号，也不证明持久化身份：HP、成长、时效等可变字段更新会改hash。epoch/槽/本地revision仍需参与身份与并发检查；若以后只需排除HP漂移，应单独设计语义比较，不删掉raw原件。本轮不展开成长字段。

## fixture、缺口与最小后续测试

历史fixture仅有 `66,67×6,68,4a,46,44,ce,6a×5`，六只为 `(0,0,1318),(0,1,2035),(0,2,2034),(1,0,543),(1,1,543),(1,2,543)`。它验证已知解析与相对顺序，不代表空/满口袋或其它出战组合实测；没有取得新核心。服务端实际还无条件发43、可选F4，fixture未包含，说明它不是完整opcode录音，不能据此断言43不存在。完整性依据控制流而非“六只都看到了”。

离线工具默认明确archive-only：检查归档锚点存在、指定fixture SHA/布局/67在68前、3360组纯合成解析向量（8种出战位组合×21种口袋数量×20个旋转空洞分布）。这只是已归档循环契约的模型与解析回归，不是二进制执行或所有2^20位图穷举。显式四路径模式再校验源SHA、机器码锚点、客户端跳表和关键直接引用集合。工具没有网络、游戏连接、子进程、配置读取、写入或pycache。

主agent实施后建议单独测：0/3出战×0/1/19/20口袋和洞槽19；每个67前后与68前后断线；B0→66及B0→B1→新65/66；重复66、旧epoch/旧socket迟到67/68；非法storage/slot/长度、冲突重复槽和坏68；68后正常增量67；TCP分段/合包。应验证未收完时不能选择空槽、重连不重放、完整位只由当前合法68建立。这些网关状态机测试尚未实现或执行。实服自然新核心的成功/拒绝/持久化样本仍缺；不通过消耗或移动六只既有宠物制造边界样本。

复验：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_entry.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_entry.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' \
  --server '/private/tmp/lrmm-growth.eTFN7n/ZoneServer' \
  --server-asm '/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm'
```

## 持久归档：原始机器码锚点

| 文件 | VA | hex |
|---|---|---|
| server | 0x080b44dc | `31ff` |
| server | 0x080b44f0 | `83c70181c6ac04000081c3ac04000083ff14743580bb141200000074e3` |
| server | 0x080b451b | `e87013feff` |
| server | 0x080b4532 | `e889020300ebb7` |
| server | 0x080b454d | `e84eb2feff` |
| server | 0x0809f7bf | `c744240468000000` |
| server | 0x0809f924 | `e8974e0400` |
| server | 0x080958bf | `c744240467000000` |
| server | 0x080958d3 | `c744240878000000` |
| server | 0x080563b1 | `c74424080e100000897c2404891c24e80367ffffc78310100000000000008b460483460801899810100000895e04` |
| server | 0x08056347 | `8b8710100000836e08018906` |
| server | 0x080e480a | `c70424cc051009e86a1bf7ff` |
| server | 0x080e66f6 | `85c00f8516010000` |
| server | 0x080e689f | `0fb745ee66897df08d0480c1e0020305a47b250883c008890424e8c2faf6ff` |
| server | 0x080e50d8 | `0fb745ee668975f08d0480c1e0020305a47b250883c008890424e849b2faff` |
| server | 0x080e9192 | `e899bfffffe824bdffff8d742600e87bd3ffff` |
| server | 0x08086b82 | `c6470102` |
| server | 0x08086bf4 | `e887f7fcff` |
| server | 0x08087512 | `3c667511895d0883c4045b5de9fdfdffff` |
| server | 0x080874cc | `e81fdb0200` |
| server | 0x080b6c3a | `e8e15effff8b5508891424e8c6d7ffff` |
| server | 0x080d41b7 | `e844cffbff84c07466` |
| server | 0x080d41e7 | `c744241406000000` |
| server | 0x08086b25 | `c7442404b1000000` |
| client | 0x00402f0a | `6a788d44240c50e84ae80400` |
| client | 0x00402f2e | `e82da40100` |
| client | 0x0040c37a | `e861170100` |
| client | 0x0041dbb2 | `8dbe68560000bd03000000` |
| client | 0x0041dbd0 | `8dbe505c0000bd14000000` |
| client | 0x00480819 | `6a69` |

## 持久归档：关键反汇编摘录

下列为原始文本选段；省略段落在正文按控制流解释，不能按冷块文本顺序推断发送顺序。

```text
 8086b82:      	mov	byte ptr [edi + 0x1], 0x2
 8086b86:      	mov	dword ptr [esp], esi
 8086b89:      	call	0x80cc790 <XPACKET::Clean()>
 8086b8e:      	mov	dword ptr [esp + 0x4], 0x66
 8086b96:      	mov	dword ptr [esp], esi
 8086b99:      	call	0x80cc7d0 <XPACKET::AddByte(unsigned char)>
 8086b9e:      	movzx	eax, word ptr [edi + 0x2]
 8086bdd:      	mov	dword ptr [esp], 0x8247c0c
 8086be4:      	call	0x806ac90 <CMutex::lock()>
 8086be9:      	mov	dword ptr [esp + 0x4], esi
 8086bed:      	mov	dword ptr [esp], 0x8247c00
 8086bf4:      	call	0x8056380 <XQUEUE<XPACKET>::push(XPACKET*)>
 8086bf9:      	mov	dword ptr [esp], 0x8247c0c
 8086c00:      	call	0x806ac70 <CMutex::unlock()>
 80b449f:      	cmp	byte ptr [edx + 0x218], 0x0
 80b44a6:      	mov	word ptr [ebp - 0x102e], ax
 80b44ad:      	jne	0x80b469e <ZC_CLIENT_DATA::SendInitData()+0x28e>
 80b44b3:      	mov	eax, dword ptr [ebp - 0x1034]
 80b44b9:      	cmp	byte ptr [eax + 0x76c], 0x0
 80b44c0:      	jne	0x80b46e0 <ZC_CLIENT_DATA::SendInitData()+0x2d0>
 80b44c6:      	mov	edx, dword ptr [ebp - 0x1034]
 80b44cc:      	cmp	byte ptr [edx + 0xcc0], 0x0
 80b44d3:      	jne	0x80b4722 <ZC_CLIENT_DATA::SendInitData()+0x312>
 80b44d9:      	mov	esi, dword ptr [ebp + 0x8]
 80b44dc:      	xor	edi, edi
 80b44de:      	mov	ebx, dword ptr [ebp - 0x1034]
 80b44e4:      	add	esi, 0x127c
 80b44ea:      	jmp	0x80b4504 <ZC_CLIENT_DATA::SendInitData()+0xf4>
 80b44ec:      	lea	esi, [esi + eiz]
 80b44f0:      	add	edi, 0x1
 80b44f3:      	add	esi, 0x4ac
 80b44f9:      	add	ebx, 0x4ac
 80b44ff:      	cmp	edi, 0x14
 80b4502:      	je	0x80b4539 <ZC_CLIENT_DATA::SendInitData()+0x129>
 80b4504:      	cmp	byte ptr [ebx + 0x1214], 0x0
 80b450b:      	je	0x80b44f0 <ZC_CLIENT_DATA::SendInitData()+0xe0>
 80b450d:      	lea	eax, [esi + 0x4]
 80b4510:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b4518:      	mov	dword ptr [esp], eax
 80b451b:      	call	0x8095890 <XHENCH_INFO::MakeMyInfoPacket(XPACKET*)>
 80b4520:      	movzx	eax, word ptr [ebp - 0x102e]
 80b4527:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b452f:      	mov	dword ptr [esp], eax
 80b4532:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80b4537:      	jmp	0x80b44f0 <ZC_CLIENT_DATA::SendInitData()+0xe0>
 80b4539:      	mov	edx, dword ptr [ebp + 0x8]
 80b453c:      	movzx	eax, word ptr [edx + 0x2]
 80b4540:      	mov	dword ptr [esp + 0x4], eax
 80b4544:      	mov	eax, dword ptr [ebp - 0x1034]
 80b454a:      	mov	dword ptr [esp], eax
 80b469e:      	mov	eax, dword ptr [ebp + 0x8]
 80b46a1:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b46a9:      	add	eax, 0x280
 80b46ae:      	mov	dword ptr [esp], eax
 80b46b1:      	call	0x80957e0 <XBATTLE_HENCH::MakeMyInfoPacket(XPACKET*)>
 80b46b6:      	movzx	eax, word ptr [ebp - 0x102e]
 80b46bd:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b46c5:      	mov	dword ptr [esp], eax
 80b46c8:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80b46cd:      	mov	eax, dword ptr [ebp - 0x1034]
 80b46d3:      	cmp	byte ptr [eax + 0x76c], 0x0
 80b46da:      	je	0x80b44c6 <ZC_CLIENT_DATA::SendInitData()+0xb6>
 80b46e0:      	mov	eax, dword ptr [ebp + 0x8]
 80b46e3:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b46eb:      	add	eax, 0x7d4
 80b46f0:      	mov	dword ptr [esp], eax
 80b46f3:      	call	0x80957e0 <XBATTLE_HENCH::MakeMyInfoPacket(XPACKET*)>
 80b46f8:      	movzx	eax, word ptr [ebp - 0x102e]
 80b46ff:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b4707:      	mov	dword ptr [esp], eax
 80b470a:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80b470f:      	mov	edx, dword ptr [ebp - 0x1034]
 80b4715:      	cmp	byte ptr [edx + 0xcc0], 0x0
 80b471c:      	je	0x80b44d9 <ZC_CLIENT_DATA::SendInitData()+0xc9>
 80b4722:      	mov	eax, dword ptr [ebp + 0x8]
 80b4725:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b472d:      	add	eax, 0xd28
 80b4732:      	mov	dword ptr [esp], eax
 80b4735:      	call	0x80957e0 <XBATTLE_HENCH::MakeMyInfoPacket(XPACKET*)>
 80b473a:      	movzx	eax, word ptr [ebp - 0x102e]
 80b4741:      	mov	dword ptr [esp + 0x4], 0x82509c0
 80b4749:      	mov	dword ptr [esp], eax
 80b474c:      	call	0x80e47c0 <AddTo_ZC_SendQ(unsigned short, XPACKET*)>
 80b4751:      	jmp	0x80b44d9 <ZC_CLIENT_DATA::SendInitData()+0xc9>
 80e50ce:      	lea	eax, [ebp - 0x101a]
 80e50d4:      	mov	dword ptr [esp + 0x4], eax
 80e50d8:      	movzx	eax, word ptr [ebp - 0x12]
 80e50dc:      	mov	word ptr [ebp - 0x10], si
 80e50e0:      	lea	eax, [eax + 4*eax]
 80e50e3:      	shl	eax, 0x2
 80e50e6:      	add	eax, dword ptr [0x8257ba4]
 80e50ec:      	add	eax, 0x8
 80e50ef:      	mov	dword ptr [esp], eax
 80e50f2:      	call	0x8090340 <XQUEUE<XPACKET>::push_front(XPACKET*)>
 80e66f6:      	test	eax, eax
 80e66f8:      	jne	0x80e6814 <ZC_Sender()+0x2f4>
 80e66fe:      	movzx	eax, word ptr [ebp - 0x101a]
 80e6705:      	xor	edi, edi
 80e6707:      	lea	esi, [eax + 0x3]
 80e670a:      	test	esi, esi
 80e670c:      	jg	0x80e6723 <ZC_Sender()+0x203>
 80e670e:      	jmp	0x80e6548 <ZC_Sender()+0x28>
 80e6713:      	add	edi, ebx
 80e6715:      	cmp	esi, edi
 80e6717:      	jle	0x80e6548 <ZC_Sender()+0x28>
 80e671d:      	mov	ecx, dword ptr [0x8257ba4]
 80e6723:      	mov	eax, esi
 80e6725:      	sub	eax, edi
 80e6727:      	mov	dword ptr [esp + 0x8], eax
 80e672b:      	lea	eax, [ebp - 0x1017]
 80e6731:      	add	eax, edi
 80e6733:      	mov	dword ptr [esp + 0x4], eax
 80e6737:      	movzx	eax, word ptr [ebp - 0x12]
 80e673b:      	mov	dword ptr [esp + 0xc], 0x4000
 80e6743:      	lea	eax, [eax + 4*eax]
 80e6746:      	mov	eax, dword ptr [ecx + 4*eax]
 80e6749:      	mov	dword ptr [esp], eax
 80e674c:      	call	0x804ce38 <send@plt>
 80e6751:      	cmp	eax, 0x0
 80e6754:      	mov	ebx, eax
 80e6756:      	jl	0x80e677f <ZC_Sender()+0x25f>
 80e6758:      	jne	0x80e6713 <ZC_Sender()+0x1f3>
 80e6814:      	lea	eax, [ebp - 0x101a]
 80e681a:      	mov	dword ptr [esp + 0x4], eax
 80e681e:      	movzx	eax, word ptr [ebp - 0x12]
 80e6822:      	mov	word ptr [ebp - 0x10], 0x0
 80e6828:      	lea	eax, [eax + 4*eax]
 80e682b:      	lea	eax, [ecx + 4*eax + 0x8]
 80e682f:      	mov	dword ptr [esp], eax
 80e6832:      	call	0x8056380 <XQUEUE<XPACKET>::push(XPACKET*)>
 80e6837:      	jmp	0x80e6548 <ZC_Sender()+0x28>
```
