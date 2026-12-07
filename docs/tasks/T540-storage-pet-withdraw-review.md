# T540 宠物取回单证恢复有限独立验收

2026-12-08。只新增本文及 `docs/evidence/t540-storage-pet-withdraw-review.json`；root 负责提交。结论：**接受 T539 的真实目的单证切断与恢复范围，无阻断项**。经济旧收据仍未确认；这不是双证取回确认、网页验收或取回后数据库验收。

## 依据与方法

读取 CONTRACTS 宠物/T530、T530/T539 任务、T539 probe/wrapper（含原包白名单修复）、生产 owner 派发与顺序收包实现、T535 有据前像、T538 已有范围。对 `var/t539-pet-withdraw-recovery-01/{report.json,cut.json,events.ndjson}` 作独立 JSON/原始字节断言，未构造 Probe、联网、访问 game/SQL/Chrome、registry/凭据、进程或 cache，未改生产/原件/Git。

三原件 SHA256 分别为：

- report：`ea1a3029ccfb0111e68bbfb8b65675d27629f51384b5c25119e0b2d516042f4b`
- cut：`7d732aea572a214039b189b16564a0b2ca26db6177385158c3c86b779baf0aa5`
- events：`a05b973f4efa91f096906c74928fe71ad5468a790d473c81f8d6e6fcb7b4f000`

report 内嵌 cut 与独立 cut 完全相同；140 项 source start/end 相同，逐项对本地原文件和只读 `git show f157f6275ac801614994bb879012f9e4992050b8:<path>` 重算 SHA，全部吻合；规范排序紧凑 JSON 的总 digest 为 `d9b7f8bb3a8ee57023513837951d723a6446c5b176cf172149d3bbc996122445`。7 项历史 pin 也复核一致。没有重跑 25 项专项、全默认或原版研究。

## 当前源与生产切点

唯一新经济 UUID `baad66be-c3e4-4e75-b9e8-7831e691ba6e` 为合法 UUID4，排除五个已消费旧 UUID。143 当前明确08之后的新03响应是唯一 `F8070800 + 原120B`，RX18、库2/0，详情 revision2。intent 的 epoch/session/generation/revision 与当前详情一致，源 raw/hash 全字节精确；源 SHA 为 `c953dd5f5bc808ec06dfc9b8feb275f0251a684e3fdfa7382480be219931fa4d`。

143 初入为66/五条67/68；经济操作单独一条67，不混入 entry。该真实 `67 01 05` 在生产 `Standalone.on_packet` 及 owner lifecycle 归约后成为 owner/pocket5，RX19 > barrier18，world/owner 原文与目的收据一致。切点收据 pending、source=false、destination=true；库源仍为原完整详情，去掉新增目标后的公开资产与切前完全相等。

T539 调用生产 on_packet 返回后写 cut，再仅 abort 自有 zone 并抛 ConnectionResetError。生产客户端逐帧 await 回调，故后续同 buffer 帧没有继续分派；37 条 observed packets 中无 F80700。此结论是未分派源 ACK，不能推断 OS/TCP 缓冲中从未到达相关字节。

## 原文边界与资产

逐120B比较：源到目的仅 offsets0/1/96 不同，地址严格2/0→1/5，96..99为 `28 00 00 00`。严格核对其余114字节（包括92..95、装备及未知字段）；没有重编码、归一化 raw/hash 或把96..99例外用于源身份。目的完整原文 SHA 为 `05d4560b565d7706959df9fb3bc4e3f67140194d9912b9446a2082b4d9aacf65`。

独立从字节解资源/名字/等级/性别/variant/record91/stats/budget/synergy/装备字段并核公开投影，HP/maxHP亦对应实际stats。目标 resource278、普通无装备；完整 owner 业务投影与 T535 cut.source_public 中有据原目标一致。其余五只宠物 raw/hash及完整公开行均保持，背包、装备、金币、技能/SP、任务、位置和全部所选非目标公开字段精确相等。

## 恢复、预算与正常关闭

仅一次同角自动重入144/retry1，有新66/六条entry67/68；新08响应 RX37 是真实空库，库金4199999900、物品空、容量60保持。恢复目标完整raw与当前源仅地址0/1不同，96..99回0。初五宠保持原文；新快照及空目录均不补旧 ACK。

重入68后、空目录后、晚 timer 后及正常关闭前，旧收据完整等于切点收据加 `unconfirmed/incomplete_evidence/prior_session`，source=false/destination=true及首次目的原文保持；当前操作数组为空。events 的唯一经济 UUID 只经历 pending无证→pending目的单证→unconfirmed→prior_session，未出现confirmed。

F7写入/完成发送均为2次open、1次03、1次withdraw；69两次，zone动作预算无其他项。恢复后的观察窗口3232.828ms，前后 packet_counts 不变、旧收据和资产不变，无重发。源码消费尝试在 await 前，guard于发送锁内重验，旧 UUID 禁用与一次性预算未放松。

正常 close144 完整关闭 login/manager/zone；最终 offline145/retry1，ready=false、connected=false、world=null、zone_connections=0，无 cleanup/boundary 错误。terminal_state 与 final_offline 快照仅 bridge_ms 相差9.321ms，所有业务及关闭字段一致。wrapper3207退出0为 root 提供的外部执行记录，三原件不含该执行器退出结果，本验收不冒称独立验证。

## 归档及范围限制

37条 observed packets 中，19条仅限66/67/68/F8/91白名单保留body_hex；另外18条只有opcode/epoch/entry_generation/phase/sequence/time/size，无body_hex。原文长度/opcode和记录元数据相符，没有认证或未知包原文扩档。

现有 T538 是取回前 offline142 的五口袋/库0所选 SQL 与 serial 连续性。不能据此声称取回后的 SQL、永久serial、全部持久化字段、save barrier或崩溃耐久已核。本次也没有验证网页交互、其他宠物/装备/时效、真实拒绝或随机结果；这些限制不阻断本次有限恢复验收。

两份文件交付后停工，不改原失败报告、不补ACK、不申请再次经济操作。遵循当前推进重心，复用已验依据，后续以玩家入口/服务器结果/相关异常闭环组织任务。里程碑由 root 在验收集成、核停用和无未保存成果后，先归档本次仍在主树var中的三原件及必要复现材料，再清合格任务worktree/临时分支；保留main、主集成、用户、活跃及待验成果，不改main推进方式或推送。
