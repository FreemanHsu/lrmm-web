# T028 纯宠物核心拾取意图交付

2026-12-06；基线 `1a3c727b8b6520becd77a2d943f6bf9a4777b1ad` 加共享 checkout 的 T025 完整记录契约。环境 Darwin arm64、Python 3.14.4。本任务仅新建 `gateway/core_pickup.py`、`tests/unit/test_core_pickup.py`、本交付单；未修改公共文件或既有接口，未提交。

## 实现范围

- `core_pickup_request(drop_id)` 只编码 `81 bare_id:u16LE`；严格接受 int 0..255，拒绝 bool、浮点、字符串及 packed kind ID。
- `CorePickup(request_id, drop, pets, actor_id)` 验证 kind=1、裸 ID、resource/variant 的 u16 边界、两个 u8 坐标、正整数 generation 和 13 位 actor ID。request ID 的格式与去重归外层。保留原始 drop 深拷贝；`public()` 始终返回原始 `{kind:'pickup_core', request_id, drop}` 的深拷贝。
- `pets` 接受现有 `world.pets` 的 `storage:slot` 字符串键映射；重新调用现有 `pet_entry` 校验每条完整 record_hex，与 storage/slot/resource 和该存档记录的 raw_hash 对照。BD 等消息可能已更新 world 的 stats/budget 等可变投影而未替换上次67原始记录，构造器不要求这些投影等于历史67；允许额外 world 字段（例如 hp/max_hp）。保留初始口袋记录及不可变的初始占槽集合，20 槽全占则拒绝构造。
- `observe_pet` 仅接受刚完成 `pet_entry` 解析的完整67记录，所有解析字段必须匹配 raw；该入口与构造器的历史 world 投影校验不同。storage0 不参与候选；初始已占 storage1 槽的 HP、经验、名字、未知字段和 raw_hash 更新均不构成成功，resource 被替换则冲突。原空槽 resource 匹配后保留整条候选深拷贝；同槽后续刷新替换候选，不重复计数。非匹配新增、第二个候选槽或候选槽换 resource 均冲突。
- `observe_pickup` 只把目标 drop、kind3、本 actor 的广播记为 own ACK；目标被其他 actor/kind 拾取则冲突，不相关 drop 忽略。候选完整记录加 own ACK 双证才 confirmed，顺序不限。单一证据和重复同类证据保持 pending；没有以地面消失或超时推断结果的入口。
- `reject_ownership` 仅供外层已证明全局唯一拾取时关联无 ID 的 86。无候选/ACK 才 rejected，任何单侧成功证据已出现则 conflict。confirmed/rejected/conflict 均锁存，所有后续观察和拒绝调用直接返回原终态，不被 late 事件改写。

模块不写 world、不发送、不恢复、不回滚、不伪造宠物结果。输入的完整 120 字节（含名字 NUL 后字节、未知字段）原样保留；重解析是校验，不从显示字段重建宠物记录。

## 静态事实与 variant 核对

必读来源为 `docs/research/core-pickup.md`、`core-entry-barrier.md`、`gateway/entry.py`、`pet_snapshot.py`、`consumables.py`、`docs/CONTRACTS.md` 与 `CURRENT.md`。T020 的裸 ID、20 槽、67/87 双证和 86 无 ID 契约，与当前 T025 解析结果一致。T021 的 68 完成屏障属于调用者前提，不在此纯模块内重做。

追加只读核查同 SHA 的本地服务端反汇编，确认以下正常拾取路径：

| 位置 | 静态事实 |
|---|---|
| `AddMyFieldItem@080d5660` | 读取 `field+0x56 = field.core(+0x2c)+0x2a` 的单字节并零扩展为地面 variant。 |
| `PickupFieldItem@080bbbb4/080bbc1a` | 两次 memcpy 复制完整 0x4ac 核心，随后仅在 `080bbc28/2c` 写目标 storage/slot。 |
| `080bbc35/3c → 080bbf79` | duration-type=2 才调用 `AddHenchDuration@0809e6e0`，随后回到 `080bbc42` 构造 67。 |
| `AddHenchDuration@0809e734/73c/75c` | 依次 CheckDurationToType、GetDurationCheckType、PushHenchDurationList。前者 `08094710` 的记录写入仅 +0x54/+0x58，后两者分别只读 duration 和写入另分配的时效列表节点；没有改 +0x2a。 |
| `MakeMyInfoPacket@080958af` | 调用 MakeHenchPacketData；后者 `08095268: movzx eax, byte [esi+0x2a]`、`0809526c: mov byte [ebx+0x1e], al`，最终 record[30] 同源。其余完整函数输出写入未覆盖 record[30]。 |

因此所核正常拾取分支保持该字节同源，不能给它猜业务名称。实现仍遵循本任务的 resource 候选条件，将 variant 原样保留为辅助信息，**不强制 candidate.variant 等于 drop.variant**，也不把 variant0 当空核心。静态同源不提供跨消息永久身份或真实样本认证；若外层未来增加严格比较，应保留这条具体证据边界。

本地 `ZoneServer` SHA-256 为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`，对应 `.asm` 为 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，与 T020/T021 归档一致。本次对这些原件做 SHA 核对及反汇编文本阅读，未运行原二进制，也未把 archive-only 工具视为独立机器码认证。

## 外层集成责任

主 agent 负责 epoch/current client/ready/pets_snapshot_complete、统一经济操作锁、request ID 去重与 expected 对照、地面 generation、角色生存状态、实际一格距离、发送一次和断线不重发。所有宠物和地面事件仍由外层按服务器权威更新；冲突或缺证不能删除已收到的核心记录。构造时口袋映射必须来自已完成的当前快照，observe_pet 必须只交成功解析的当前事件。参数或记录校验抛 ValueError 时，由外层停止该不明操作并按既有受控路径同步，不能将错误转换成成功。

## 离线验证

所有 Python 测试/研究命令设置 `PYTHONDONTWRITEBYTECODE=1`。

| 命令 | 结果 |
|---|---|
| `python3 -m unittest discover -s tests/unit -p 'test_core_pickup.py' -v` | 26/26 PASS。双证两种次序、单证/重复、自己的/他人的/不相关广播、storage0、满20/稀疏/空口袋、旧记录变化、BD后stats变化但raw保持的初始world、换种冲突、参数边界及 bool、variant0、完整120字节和输入/输出隔离、86混合证据、所有终态锁存。 |
| `python3 -m unittest discover -s tests/unit -p 'test_pet_snapshot.py' -v` | 12/12 PASS，T025完整记录与初始屏障纯模块回归。 |
| `python3 tools/research_core_pickup.py` | archive-only PASS：11个归档锚点存在、六条既有宠物fixture及合成协议向量；无原二进制重新执行或核心取得实测。 |

未联网、登录、移动、战斗、拾取、使用控制台、管理服务进程、改缓存或数据库；没有新增真实随机核心、归属拒绝、满口袋或持久化样本。网关生命周期、HTTP/SSE/UI 集成和真实服验收不包含在这 38 项纯模块测试内。

## 文件指纹

| 文件 | SHA-256 |
|---|---|
| `gateway/core_pickup.py` | `aa8832545a2fc2b7e4366702f689673cece09d3f7b6a55c590a023268b55acac` |
| `tests/unit/test_core_pickup.py` | `5f7af51ec5b752334766225d86ac347c244d259f53a6cec8c055c0c1ed4f968f` |
| 只读依赖 `gateway/entry.py` | `a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49` |
| 只读依赖 `gateway/pet_snapshot.py` | `52729815508c0db783c58859d7996a1fff9d9817c708832f356681ef04e1c6aa` |
