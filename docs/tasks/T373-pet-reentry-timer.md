# T373 收回后重登 record96..99 的有限静态核查

2026-12-07。**不修改T369工具、不修改原失败报告、不豁免时效、不重跑实服。** 本次只读两份既有脱敏报告、固定原始程序/反汇编与已有T116/T270记录；没有网络、SSH、SQL、凭据、进程、共享缓存操作。唯一新文件为本文。

## 已证结论

这次 wire `record96..99` **不能解释为真实宠物保存计时从3051808变成0**。同SHA服务端的 `MakeHenchPacketData` 没有读取真实 `XHENCH_INFO+0x58`，而是输出一个局部对象 `T+0x58`；该成员在此函数及其初始化调用中没有被初始化为真实H成员，也没有被保证清零。它可能保持调用栈旧字节，某些局部计时分支也可将它改为 `time(NULL)`。这属于可静态证明的未初始化读取路径；**不能仅由前后两个包确定本次到底走了哪个分支、0x002e9120来自哪条先前指令或为何本次是0**。

真实H的duration/last_check_time另有完整SQL读写链。wire96并不从该链读取；不能把wire96的0与SQL last_check_time=0画等号，也不能据此宣称数据库字段“不持久”。原Windows客户端收到完整67后将record92写自身duration域，而将自身时间域设为本地time，没有将record96写入功能字段。这提供了将**本次四字节封包差异**与已观察其他资产分开陈述的依据，不支持普遍豁免92..99、原始数据改写或整单改判成功。

## 固定实际报告复核

- T359前像：`docs/evidence/t359-pet-management-live-01/report.json`，SHA `480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0`。
- T369实际失败：`var/t369-pet-management-reentry-live-01/report.json`，SHA `81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b`；已实际重算SHA。
- 比较该文件 `prior_after_public` 与 `last_public`：只有槽0原始记录offset96/97/98分别32/145/46→0；四字节为 `20 91 2e 00`→`00 00 00 00`。其余槽0的116B和其他五宠各120B逐字节一致；offset92..95双方均 `d2 da b3 b0`。
- 除epoch、player.entity_id、generation以及由该真实原文变化带来的origin/record_hex/raw_hash外，全部公共字段精确相同，包括HP/MP、位置、GP0、12背包（8115×9）、技能/任务、屏障及全部宠物解析字段。比较仅在内存副本完成，没有改报告。
- 原报告仍 `failed`，POST只有login/select/cleanup logout，完整关闭epoch43。不能说“全120B相同”，不能说完整T369 UI验收成功；工具在select中的完整资产比较就失败，后续宠物面板截图/正常结束路径未执行。已有完整ready实际前像和正常清理关闭事实可以独立保留。

## 固定来源与完整必要窗口

只读取既有白名单源。以下四个**完整文件SHA均已重新核对通过**，ELF/PE地址使用既有 `tools/research_inventory.py::virtual_read` 的PT_LOAD/section映射，不按文本地址猜文件offset。

|来源|绝对路径|SHA256|
|---|---|---|
|服务端ELF|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|服务端ASM|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|客户端PE|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|客户端ASM|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|

为排除“短锚未展示的memset/构造/copy”而读取并核对完整函数；下列范围右端不含，直接对映射字节计算SHA：

|范围|字节数|SHA256|
|---|---:|---|
|`8095210..80957d2` MakeHenchPacketData完整主体/异常尾|1474|`347a2de0e02e9ddc663decc9634e45ba991c1bfeb4a7438539309fb21e16def9`|
|`8094ab0..8094c4c` XHENCH_INFO::Reset完整函数|412|`60795de17a200d1a1dc3dc58e12d720f295b1e4cf385d81bd6d7a57e452d1d25`|
|`80abc0d..80abc65` 收回整条H复制及撤出战|88|`c31f26918bedb515e3bf443f82ec8f8fdcb1840a75666c5a252ce19e1ce207fd`|
|`8062110..8062d48` U_Hench_Handle读库窗口|3128|`965eec1bd3c645bf4560b5c979065ef675752ee6e5306ba9e69e09c042575bf1`|
|`806a330..806a7f0` MakeUHenchQuery窗口|1216|`892215af5b58b187df7f214fd16f588d0cb9c59012f1fbc73171d285e7a0480e`|

客户端完整读取 `41d360..41d67d`；辅助初始化完整读取 `GAME_ITEM_DATA::Reset 80644f0..8064553`。辅助函数只写装备自身0..0x27内字段，不写调用方的T+0xe/+0x58。

## 封包局部对象与别名排除

这里 **H=esi（真实宠物）**，**P=ebx（120B目标）**，**T=ebp−0x4bc（栈上局部XHENCH_INFO）**。

1. `809521c/521f` 分别从两个参数装入P/H。`8095222..5235` 的memset清的是**P的120B**，不是T。`8095295` 才得到T指针edi。
2. `809531b..55dc` 是T的技能/辅助对象局部初始化；最低写域为T+0x230附近，未覆盖T+0xe或T+0x58。`80955e3..55fc` 调三个装备Reset，参数分别T+0x42c、T+0x454、T+0x47c，皆与目标两个成员不重叠。
3. `8095601..5604` 调 `Reset(T)`。完整Reset写存在位、serial、state、部分等级/属性、skill/effect等字段；唯一memset为**T+0xb0长度0x180**，三effect循环分别从T+0x332/+0x384/+0x3d6起。它不写T+0xe、T+0x54或T+0x58；其调用只给全局effect查询传全局对象及索引，不向外传T别名。没有全对象memset或H→T复制。
4. `8095609/5611` **只**将 `H+0x54` 写入 `T+0x54 = ebp−0x468`。完整函数从未出现对真实H+0x58的读取；也没有将H+0xe复制给T+0xe。
5. `8095632` 从 `T+0xe = ebp−0x4ae` 读取资源编号再查类型。类型1/5/2的局部分支可计算局部duration，并在 `8095732..5734` 写T+0x58=本地time结果。旁路 `809565e` 则直接读 `T+0x58 = ebp−0x464`。
6. `809566a/566d` 分别将局部T+0x58→P+0x60（record96），局部T+0x54→P+0x5c（record92）。不存在回写真实H的指令。

因此可以证明“packet96不是实际H+58的确定序列化”，不能证明每次必为0、每次必为随机值，也不能将记录92的值一般性当作未变的真实H.duration（局部类型分支可能重算它）。本次record92本身确实逐字节未变。

关键机器锚如下（每行实际映射16B；完整控制流以上表范围为准）：

|VA|机器码|
|---|---|
|`8095295`|`8dbd44fbffff668943238b4634895329`|
|`8095601`|`893c24e8a7f4ffff8b46543d80510100`|
|`8095609`|`8b46543d80510100898598fbffff770b`|
|`8095632`|`0fb78552fbffff69c0980000000fb680`|
|`809565e`|`8b959cfbffff8b8598fbffff89536089`|
|`809566a`|`89536089435c0fb68630030000884364`|
|`8095732`|`89fa89bd9cfbffffe925ffffff8b859c`|
|`8056934`|`8b46588943608b465489435c0fb68628`|
|`806a51e`|`8b426089d1898424a40000008b425c89`|
|`80627ed`|`e806a1feff8943548d86e0050000c744`|
|`8062816`|`e8dda0feff8943580fb7430e69c09800`|
|`8062bf1`|`8b55c4895358e95cfcffff69c2ac0400`|

## 收回、入图、真正数据库字段分别走什么路径

**收回。** `Make_BattleHenchToCore@80abac0` 经既有时效类型门禁/必要CheckDurationToType及BattleOffHench后，`80abc21..46` 将源H整体0x4ac复制至首空口袋H。`80abc65/6d` 改storage/slot。8E仅携带三个装备duration，不携带本4B。随后 `80abd65→SendRefreshPocketHench@809d4a0→809d4e4→XHENCH_INFO::MakeMyInfoPacket@8095890→80958af→MakeHenchPacketData`，wire96在末端上述局部对象重新产生。此路径没有“收回专门给wire96赋0x2e9120”的已证固定赋值。

**入图。** `SendMyHenchData@809d370` 遍历口袋，`809d3ce..dc` 将实际口袋H交给同一个 `MakeMyInfoPacket`，仍由同一封包函数建立新栈局部对象。入图函数并非为wire96显式写0。调用栈不同可使未初始化局部字节不同；没有读取真实运行栈，因此不归因0x2e9120的具体来源。

**数据库保存。** `U_DB_HENCH::SetDBSaveData@8056810` 的 `8056934/6937` 读取**真实H+0x58**→保存结构D+0x60；`805693a/693d` 读取H+0x54→D+0x5c。`MakeUHenchQuery@806a330` 的 `806a51e..52d` 将D+0x60与D+0x5c送到sprintf最后两个u32参数。固定字符串 `0x812aa04` 的列末尾是 `duration, last_check_time`，对应格式末尾 `%u,FROM_UNIXTIME(%u)`。这条真实存档链不读取封包栈T或wire96。

**数据库加载。** 固定查询字符串 `0x8129bfc` 的列尾是 `duration, UNIX_TIMESTAMP(last_check_time)`，每个DBDATA字段占0x20。`U_Hench_Handle@8062110`：`80627cc..27f2` 从结果第46列（+0x5c0）解析→真实H+0x54；`80627f5..281b` 从第47列（+0x5e0）解析→真实H+0x58。随后只有固定时效类型2调用CheckDurationToType；出战storage0且类型1会在 `8062bf1/2bf4` 将真实H+0x58设为本次 `time(NULL)`。口袋storage1不走该“出战类型1”重置。未发现这一入图链无条件将真实H+0x58置0。

这证明真实H+0x58有持久读写用途，**与packet96缺失真实来源是两件事**。本任务未查SQL，不报告实际last_check_time的值或保存结果。

## 原客户端消费与允许的结论范围

`41d360..41d67d` 先把120B参数复制到本地record（栈基+0x10），再逐字段更新宠物对象。`41d4be` 读取 `[esp+0x6c]`，即record92；`41d4d1` 写object+0x1a0。紧接 `push 0; call 4f750d` 使用既有T116已核本地time，`41d4dc` 写object+0x1a4。此完整函数没有把record96复制或用于功能判断；stats批量拷贝仅record62..89，name拷贝止于实际名字NUL，装备从record102开始，均未覆盖record96..99。

root可在不重登入图的情况下，引用**仍failed的T369原件**和本静态复核，单独记录：“已真实正常重登入图，除未确定来源的封包局部4B外，其余完整记录及全部已解析资产精确保持；已正常关闭。” 这不是整单observed、不是全部原始120B一致、不是SQL核验。若后续T370另建严格离线桥，应固定两份实际SHA、固定目标槽0和这一次确切的 `20912e00→00000000`，不得改旧报告或开放任意时效豁免；主agent决定是否接受该有限事实。

本次到此收束。未研究更多计时模式、修补原服务器、复现随机栈值或执行新会话；不把新未知扩大为再次经济操作。
