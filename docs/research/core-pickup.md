# T020 · 核心掉落/拾取的有限静态契约

状态：**静态调查完成，待主agent审查；没有新增随机核心样本，没有核心拾取实服验收。** 日期2026-12-06，主仓库HEAD `081fe823711906cd70847b462ed9523b562c35d4`，共享工作树已有NPC等未提交改动。本任务仅写本报告、`tools/research_core_pickup.py`、`docs/tasks/T020-core-delivery.md`。没有网络、控制台、登录、攻击、拾取、缓存或DB操作；旧项目只读；六只既有重要宠物完全未操作。

结论：地面kind1核心同样发送 `81 drop_id:u16LE`，**只发送0..255的裸地面槽ID，绝不发送kind打包后的0x2000|id**。服务端将完整核心复制到20槽宠物口袋的首个空槽，发送121字节 `0x67`（storage=1），随后广播 `0x87` 并移除地面槽。核心不是普通item，不增加80槽背包的count，不进入出战栏，也不需要先召回任何既有宠物。归属保护失败为单字节 `86`；满核心口袋、距离太远、死亡等主要拒绝静默返回。**不能仅靠87或地面消失报告已取得核心。**

## 来源与指纹

本轮已读CURRENT、CONTRACTS、FEATURES D01–D03、gameplay/entry/standalone，以及inventory-operations、feature-audit、combat-packets-evidence与历史pickup证据。现服映像与副本相同的事实引用主agent已归档的 `docs/evidence/current-server-fingerprint.json`；本任务没有再次连接实服。

| 来源 | 路径 | SHA-256 |
|---|---|---|
| 1707 EXE | `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe` | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| EXE反汇编 | `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt` | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| 带符号ZoneServer副本 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| ZoneServer反汇编 | `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm` | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| 历史入图包fixture | `tests/fixtures/entry-packets.json` | `b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a` |
| 历史战斗/物品fixture | `tests/fixtures/gameplay-fixture.json` | `94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f` |
| 历史首次拾取报告 | `docs/evidence/pickup-first-probe.json` | `9ee01851ba1a56a59621cd1f421057c665e735e9ee71e7ef6e75decaf5851723` |

阅读时公共文件SHA：gameplay `4fb4befbc921839a4e6ef6802a382d0c7af3d947108d3dcd4f71453b8efcd351`；entry `7e1f040de8489446b48b417cc86e657b14bbbbc3e641efd299a74073466b4726`；standalone `6d4c2184f9e7c230f2dc9962cd75c8af3a98854c1c2bdaff28b6d629ee7d13b2`。共享文件后续变化不归本任务所有。

## 原EXE调用与服务端请求入口

EXE `0x0041bad0` 是共用拾取发送函数；`0x0041bb36` AddByte(81)，`0x0041bb4f–5b` 从函数参数取地面ID并AddWord，`0x0041bb64` 发送。`0x0041cb93–9c` 直接传目标结构+0x28的ID；`0x0041c9df` 距离≤1走该分支；较远先寻路，`0x0041dd39–6c` 到达后再次取该地面对象并调用共用发送函数。发送函数没有kind字段或核心专属opcode。`+0x268` 为1时不发送、为2时显示提示后不发送；本报告不凭这两个数字替它们命名。

服务端原始ELF表 `0x0812cdd8 + 4*(0x81-0x3f)` = `0x0808886f`；该分支 `0x0808887c` 调 `HZC_Request_Pickup_Item@0x080e0560`。入口ExtractWord；>255走 `Make_ZC_Disconnect(client,1,7,7)`，所以带kind的0x2004会落到非法请求路径。合法ID索引地图共享地面数组 `zone+0xc0010 + id*0x4e4`；kind在服务端槽内决定，不由请求声明。

所有下述字节均是解密正文，不含现有GameClient处理的长度/序号/加密封装；多字节整数均LE。

| 消息 | 精确布局 | 核心语义 |
|---|---|---|
| 地面出现70，11字节 | `70 packed:u16 resource:u32 variant:u16 x:u8 y:u8` | packed高3位kind，低13位地面槽；本服务端槽0..255。kind1的resource为核心种类，不是物品表ID。variant来自核心内部单字节+0x2a，零扩展成u16；**不是堆叠数量**，业务名称本轮不定名。 |
| 请求81，3字节 | `81 id:u16` | 核心和普通物品完全相同，无数量、目标宠物槽、请求ID、资源ID。 |
| 个人核心记录67，121字节 | `67 record120` | 新取得核心storage=1，slot=0..19；整条替换，不能累加。 |
| 拾取广播87，5字节 | `87 actor:u16 id:u16` | actor高3位为3，低13位角色实体/连接编号；id裸地面槽，无kind。观察者也会收到，并非私有成功ACK。 |
| 归属失败86，1字节 | `86` | 无地面ID、原因参数或事务ID；一次只允许一条资产拾取在途才可有限关联。 |
| 地面移除71，3字节 | `71 id:u16` | 已有解析路径；消失不证明归本角色，可能超时、回收、别人拾取。 |

合成例（未发送）：kind1/id4/resource419/variant1/(45,166) 为 `70 04 20 a3 01 00 00 01 00 2d a6`；请求 `81 04 00`；角色22拾取广播 `87 16 60 04 00`。variant0同样是核心，不应因为“count=0”丢弃。

### record120与容器边界

下表偏移相对于67之后的120字节记录。`MakeHenchPacketData@0x08095210` 先清零0x78字节，`MakeMyInfoPacket@0x08095890` 写67再AddStruct(0x78)。已有 `pet_entry` 的121字节长度和以下已解析字段一致。

| 记录偏移 | 类型 | 已证实含义/保留方式 |
|---|---|---|
| 0 | u8 | storage，拾取固定1；0为既有出战记录。 |
| 1 | u8 | slot，storage1范围0..19；storage0范围0..2。 |
| 2..3 | u16 | resource，等于地面核心种类。 |
| 4..28 | bytes25 | 原始名字区域；显示可按gb18030至首个NUL，保留原字节。 |
| 29..60 | bytes32 | 本轮不展开成长/经验字段；必须保留，不拿部分字段拼造新记录。偏移30来自内部+0x2a，可与地面variant做静态一致性辅助检查。 |
| 61 | u8 | 已有解析器budget。 |
| 62..89 | 14*u16 | 已有stats；HP索引10、maxHP索引12。 |
| 90..119 | bytes30 | 其它宠物字段原样保留，本轮不做宠物系统/合成解码。 |

服务端 `PickupFieldItem@0x080bbaf0` 核心分支复制完整内部0x4ac字节宠物，不是拷贝12字节item。扫描 `hero+0x1214 + slot*0x4ac`，首个occupied=0的位置，最多20个；数量计数 `hero+0x1210` 加1，记录内部storage=1/slot=目标槽。可选 `AddHenchDuration`（种类表duration-type=2）后MakeMyInfoPacket并入发送队列。随后87广播，再RemoveFieldItem。故个人正常静态发送次序为 **67 → 87 → 地面移除逻辑**；不能将时效字段硬编码或从模板构造。

`SendMyHenchData@0x0809d370` 入图先发送最多3只出战记录，再逐槽发送口袋0..19的占用记录；没有单独“空槽67”或67总数包。`SendRefreshPocketHench@0x0809d4a0` 非空发67，空槽发 `91 slot:u8`。91与本次新增核心成功无关，不开放召回/移动/删除来探测它。仓库存储和所有其它storage取值未在本轮展开，不能把1叫仓库。

现有world.pets已经按 `storage:slot` 分键，且仅storage0进入movement slots，这个区分应保留。现有pet_entry没保留全部120字节、没验证storage/slot范围；本轮只交契约，不修改它。未来接入需新增独立核心容器视图和原始记录/指纹，不能通过 `world.inventory.pocket` 或物品总量守恒判断核心取得。

## 条件与拒绝：静态事实，不是实测覆盖

| 条件 | 地址与行为 |
|---|---|
| 不在可处理会话状态 | `Handle_Client_Packet@0x08088330` 先做状态/会话验证；81不在特殊状态放行白名单。`+0x1d8a5==3` 或 `+0x1af43==1` 会在分发前拦截；业务名称不扩写。 |
| 地面ID>255 | `0x080e057b–81 → 0x080e05f7`：断开，无普通拾取错误包。仅离线测边界，禁止实服试错。 |
| 槽已空 | `0x080e05a7–aa`：静默返回。 |
| 距离>1 | `0x080e05b9–e1` 调xGetTileDistance；`0x08090ee0` 为max(abs(dx),abs(dy))，即含对角的一格。角色坐标来自内部当前位置，不是网页未到达的目标格。静默返回。 |
| 死亡等非正常生命状态 | `0x080bbb03`：hero+0x1aed7非0静默返回。`XHERO::Dead@0x080acca0` 于`0x080accfc`置1，`Revive@0x080a0d60`于`0x080a0d6e`清0，证实包含死亡。其它非零状态不杜撰名称。 |
| 归属保护 | 地面+0x4dc为归属u32，+0x4e0为归属角色槽u8；前者0直接允许，否则必须同时匹配客户端+4和+8，或经过保护时段。不是87里的可见实体ID，也不是70中的字段。 |
| 非归属且保护未过 | `0x080bbb40–50`无符号(now_tick−drop_tick)≤0x752f(29999)时转`0x080bbe3d`，只发送86；≥30000 tick允许。主循环tick来源及实际调度须现服样本确认，不从浏览器首次看见时间精确倒数归属。 |
| 核心口袋20槽均占用 | `0x080bbbda–e6`扫描结束静默返回，地面保留。不使用背包80槽容量或出战3槽容量；不自动替换/合并同种核心。 |
| kind不为0或1 | `0x080bbb90–92`静默返回。 |

kind0非金币分支 `0x080bbe95 → AddMyPocketItem@0x080a3ff0`，其物品槽刷新用85；金币分支resource=0刷新BE余额；kind1分支用67。三者都可能发87，因此“普通pickup81→87/85”的历史现象不能套给核心。86只证实归属保护拒绝，不代表通用“满包”。本轮未证实队伍共享归属、特定地图额外规则或所有时效核心条件，不在UI虚构理由。

## 随机掉落路径与样本缺口

`XMOB::ProcDeath@0x080c67a0` 在`0x080c6ad3`调用 `DropCore@0x080c5260`。DropCore要求排序贡献记录首项>0；由怪物内部+0x4b8和全局浮点倍率得到阈值，还受角色+0x1af64倍率与角色等级相对种类表等级差影响。`0x080c52fa–315` 调Dice(1,10000000)，比较 threshold > dice−1；不能仅据公式给当前怪物的实际掉率。

成功分支 `0x080c5390–5403` 构造XHENCH_INFO，分配serial，按怪物resource等参数MakeMeCore；失败返回。`0x080c54a7` AddFieldCore接收核心、怪物坐标、贡献者归属u32/角色槽。`AddFieldCore@0x080d56a0` 写kind1、当前tick和归属，调用AddMyFieldItem。后者kind1分支 `0x080d5660–7d`：resource来自内部核心+0xe，variant来自+0x2a，地面packed OR 0x2000，发送70。地面ID循环0..255，已有槽可能被移除后复用（`0x080d53ad–be`、`0x080d5582–99`）。**同一epoch的drop_id也不是永久身份，须绑定本地generation/首次出现序列。**

本轮未读现服掉率表/全局倍率/怪物启用配置，没有权限用攻击寻找样本；配置如需核实只能由主agent另行只读安排。没有声称某只怪必掉、掉落有效期或当前一定能得到核心。随机生成记录与持久化serial不等于67可见resource，不能用resource唯一标识单只宠物。

可用历史非认证样本：

- `entry-packets.json` 有六条121字节67， `(storage,slot,resource)` 为 `(0,0,1318),(0,1,2035),(0,2,2034),(1,0,543),(1,1,543),(1,2,543)`。只能证明入图容器布局；绝不是本轮拾取产生，三个同种543也必须分开保留。
- `gameplay-fixture.json` 有普通物品 `7000001218000001002ea6` 与 `8716600000`，没有kind1的70或核心67取得链。
- `pickup-first-probe.json` 旧快照 `world.drops['4']={id:4,kind:1,item:419,count:1,cell:[45,166]}`（约984行），只能证明历史核心地面曾出现。该JSON沿用了通用字段名count；不能视为堆叠数量或完整原始70，更不能补造67/87当实测证据。

**仍缺：新随机kind1原始70 → 唯一81 → 新storage1的67 → 自己的87 → 下线/重登入图与持久化对照。** 归属86、满槽、死亡和距离拒绝也都没有本任务真实样本。

## 可实施的有限状态契约（尚未实现）

1. UI保持核心拾取关闭，直到纯协议/状态模块与离线回归通过并由主agent登记首个真实样本窗口。只添加“拾取核心”，不连带开放合成、召唤、收回、丢弃、转移、仓库。
2. 意图至少携带epoch、request_id、drop_id、预期kind/resource/variant/cell及本地drop_generation。网关在共享资产锁内重验ready、当前client、完整核心快照、HP状态正常、已实际到达一格内；明确kind1、ID整数0..255（拒绝bool），当前drop版本未变，storage1有空槽。不能把合法variant0当空核心。
3. 一次仅允许一个拾取/背包/药水/其它资产操作；NPC未决也阻止发送。记录原始全部核心记录与空槽集合、预期drop、本角色entity_id；发送前置pending，采用全会话请求ID去重。同ID异参拒绝；完成/超时ID都不复用。请求只发一次81，HTTP返回pending，不本地新增宠物。
4. 67按(storage,slot)原子替换并产生宠物事件；核心成功确认要求同epoch、发送后观察到**原空口袋槽的新完整67**（storage1、resource匹配，variant映射仅辅助），同时观察到本角色的匹配87，且原有六只记录/位置不受意外修改。记录和广播允许按状态机乱序接收；第二次相同67只替换，不能再加计数。67单独存在只表示权威状态已更新，不能强行归因该拾取。
5. 87若actor是别人，地面照常移除，自己的操作标“未取得/需核对”；自己87而没有67不能成功。71、视野裁剪77、重新出现同ID、超时都不等于取得核心；若drop_generation已变化则禁止旧pending确认新对象。
6. 86必须严格1字节。其无关联ID：在单一在途拾取且没有矛盾核心变更时记录“服务器拒绝归属”；无在途时仅系统提示，不改资产。若同时看见新增记录/广播矛盾则结果未知并同步，不能清空新核心。
7. 超时、发送异常（含部分写出可能）、断线、包形态错误或冲突时保留权威已收到资产，阻止继续资产操作并走已存在受控重登入图；不得盲重发81、不得回滚宠物、不得用非法请求骗取全量。新epoch重新建容器，从入图记录完成快照后再开放，旧67/87/HTTP不得完成新请求。仅HTTP state读取不是向服务器请求全量。
8. 首个真实验收需特别核对入图67序列的完成屏障：现在ready只检查必要opcode和出战movement slots，不单独证明20槽核心口袋枚举完成。实现前须证明TCP发送顺序/入图终点，不能仅“看到6只”推断完整快照。空槽91全量管理及其它storage暂不纳入新增拾取授权。

建议离线用例：精确3/121/5/1字节边界；0/255/256/bool ID；kind1 variant0；满20核心而80物品包空、物品包满而核心空；旧epoch、同ID复用、同request_id防重；67先到/87先到/只有其一/别人87；86无pending；截断包、重复67；发送失败与超时无二次81；已有六只宠物与storage0运动槽完全不动。以上是实施回归清单，不冒称已经运行整个新状态机。

主agent后续真实验收必须只用自然新掉落样本；先保存六只原始宠物记录、物品/装备全量、地图epoch和新核心可见版本；确认空口袋槽后一次拾取，白名单记录70/81/67/86/87/71。成功后正常下线/重登与只读持久化核对；不能通过丢弃、转移、合成、召回旧宠物制造样本或空槽。未出现新样本就报告“缺随机核心样本”，保留未验收，不用合成包代替。

## 永久归档的关键摘录与机器复验

以下为所读反汇编的地址/关键指令摘录，省略无关栈操作；与解释分离。临时副本删除后仍能审阅推导，完整源校验需重新提供同SHA文件，不将archive-only模式冒充二进制复验。

```text
0041bb36 push 0x81
0041bb4a call 0x4515c0          ; AddByte
0041bb4f mov eax, [esp+0x15fc]
0041bb56 push eax
0041bb5b call 0x4515e0          ; AddWord
0041bb64 call 0x4141e0
0808887c call HZC_Request_Pickup_Item@080e0560
080e0576 call XPACKET::ExtractWord
080e057b cmp ax,0xff
080e0581 ja 080e05f7            ; Make_ZC_Disconnect
080e05a7 cmp byte [ecx],0
080e05d8 call xGetTileDistance@08090ee0
080e05dd cmp ax,1
080e05e1 ja 080e05ac            ; return
080e05f2 jmp XHERO::PickupFieldItem@080bbaf0
080bbb03 cmp byte [edx+0x1aed7],0
080bbb0a jne 080bbb82           ; return
080bbb2d mov eax,[ebx+0x4dc]
080bbb33 test eax,eax
080bbb35 je 080bbb56            ; no owner
080bbb37 cmp eax,[edx+4]
080bbb3a je 080bbe7f
080bbe7f movzx eax,byte [ebx+0x4e0]
080bbe86 cmp al,byte [edx+8]
080bbe89 jne 080bbb40
080bbb40 mov eax,[0x91005f4]
080bbb45 sub eax,[ebx+0x4d8]
080bbb4b cmp eax,0x752f
080bbb50 jbe 080bbe3d           ; single-byte 86
080bbe49 mov dword [esp+4],0x86
080bbe58 call XPACKET::AddByte
080bbe75 call AddTo_ZC_SendQ
080bbb90 sub al,1               ; kind1 branch
080bbbda cmp esi,0x14
080bbbdd je 080bbb82            ; full core pocket, return
080bbbdf cmp byte [eax+0x1214],0
080bbbf1 add byte [edx+0x1210],1
080bbc28 mov byte [ebx+0x10],1   ; storage
080bbc2c mov byte [ebx+0x11],cl  ; slot
080bbc5d call XHENCH_INFO::MakeMyInfoPacket@08095890
080bbc7a call AddTo_ZC_SendQ
080958bf mov dword [esp+4],0x67
080958d3 mov dword [esp+8],0x78
080958db call XPACKET::AddStruct
080bbdbf call MakeCreturePickupItemPacket@080ce320
080ce32e shl eax,0xd
080ce331 or ax,word [ebp+0x10]
080ce34b mov dword [esp+4],0x87
080bbe0c call X_ZONE::SendPacketToCompanySubZone
080bbe2d call X_ZONE::RemoveFieldItem
080accfc mov byte [ebx+0x1aed7],1 ; XHERO::Dead
080a0d6e mov byte [ebx+0x1aed7],0 ; XHERO::Revive
080c6ad3 call XMOB::DropCore@080c5260
080c5309 call Dice(1,10000000)
080c5310 sub eax,1
080c5313 cmp esi,eax
080c5315 ja 080c5390
080c53fc call XHENCH_INFO::MakeMeCore
080c54a7 call X_ZONE::AddFieldCore@080d56a0
080d575f call X_ZONE::AddMyFieldItem@080d5380
080d5660 movzx ecx,byte [edi+0x56] ; field.core(+0x2c).+0x2a
080d5664 movzx edx,word [edi+0x3a] ; field.core(+0x2c).+0xe
080d567a or ah,0x20
080d567d jmp 080d5607              ; 70 common record writer
```

原始机器码锚点（按VA读取，不把文本反汇编当可执行字节）：

| 文件 | VA | hex |
|---|---|---|
| client | 0x0041bb36 | `6881000000` |
| client | 0x0041bb4f | `8b8424fc150000508d4c2404e8805a0300` |
| server | 0x080e0576 | `e805cefeff663dff0089c1` |
| server | 0x080e05d8 | `e80309fbff6683f80177c9` |
| server | 0x080bbbda | `83fe1474a380b8141200000075e0` |
| server | 0x080bbc28 | `c6431001884b11` |
| server | 0x080bbe49 | `c744240486000000` |
| server | 0x080958bf | `c744240467000000` |
| server | 0x080958d3 | `c744240878000000` |
| server | 0x080d567a | `80cc20` |
| server | 0x080accfc | `c683d7ae010001` |

复验工具默认只读本报告锚点存在性、仓库fixture SHA、现有解析器和合成向量；显式传四个路径额外校验所有源SHA、PE/ELF机器码锚点和81 jump-table。不会搜索账号配置、不联网、不启动进程、不写pycache/文件；输出仅选定非认证元数据。默认模式不依赖/tmp。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_pickup.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_pickup.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --client-asm '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' \
  --server '/private/tmp/lrmm-growth.eTFN7n/ZoneServer' \
  --server-asm '/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm'
```

本次结果由交付单记录；任何静态PASS均不表示真实随机掉落、核心拾取、拒绝或持久化已通过。
