# T213 — 新手静态研究的有限原字节归档

2026-12-07；root 分派基线 `bec7249`（本任务未执行 Git 核基线）。只新增本任务单、`tests/fixtures/starter-source-evidence.json`、`tools/verify_starter_source_archive.py`、`tests/unit/test_starter_source_archive.py`。已读 CURRENT、T199/T201/T206 任务与工具、既有 archive-only 模式。未更改历史工具、报告、hash、公共文档、生产代码、网关或 T211 文件。

## 交付与范围

新验证器默认 **archive-only**，仅需工具自身和仓库内 JSON；无仓库解析器依赖，不导入 gateway。固定整档 SHA、独立固定窗口清单/hash、原 Lua hash 与语义约束均在验证器代码中，复验时不从当次归档学习预期值。

|归档项目|数量/尺寸|
|---|---:|
|JSON 文件|42,725 B，硬预算小于100,000 B|
|VA 原字节窗口|59个，合计10,984 B；重叠研究范围按原清单保留|
|quest534 完整 Lua5.1 字节码|1,975 B|
|固定直接 call|24个|
|固定分派|客户端8F/A4两条，服务端8D/9F/C7三条|
|choice2 调用|25次，保留重复物品与三次208宠物|

整档 SHA256 为 `df34ed4dd2d18e7d55c7514d1e833b47c075b0936d9c00d8b686f840a130b7db`。归档保留原始hex而非反汇编结论文本；不含完整 EXE、ELF 或 ASM。任务报告不是新的完整源文件或实服证明。

T201 的14个 `RANGES`、T206 的24个 `RANGES` 原起止地址/hash均照录并经原文件复算。其外只增加未覆盖的精确直接调用、5条分派所需的索引/地址项、T206的0.5f税取整常量与C7处理函数 `080df8b0..080df950`、T199的 `Q_MoveZone@0809d110..0809d190` 窗口。每窗口保存source、VA起止、原文件offset、SHA、来源说明与原hex；正文预算不依赖压缩。

**T199仅覆盖本次允许的 Lua 与服务端机器码证据。** 未读取或新增归档 gate、NPC表、地图、SCT、原磁盘镜像或其它脚本；因此不能用本工具声称重验了140条gate、130出生矩形、NPC383位置或客户端菜单资源。历史 T199/T201/T206 工具仍保持原行为，默认入口迁移由root另行决定。

## 固定来源和地址映射

本轮完整读取下列五个精确文件只用于SHA认证与有限抽取，未搜替代路径。ASM仅认证及查看已指定地址语义，没有将其整体写入归档。

|来源|尺寸|SHA256|
|---|---:|---|
|`/private/tmp/lrmm-growth.eTFN7n/ZoneServer`|2,302,642|`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`|
|同目录 `ZoneServer.asm`|11,712,355|`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`|
|`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`|1,306,624|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`|9,761,426|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|`/private/tmp/lrmm-pets.a88Xku/script/quest534_新手村传送猪.lua`|1,975|`0c7798617daed15bc46063c96d64b811096370b86390b1ff9eb41986b68bb33b`|

这些SHA是原研究既有指纹，未改写。归档中的Lua为该非认证业务脚本的完整原字节，未运行Lua、脱壳、重编译或改变调试/字符串数据。

所有服务端窗口均落在 ELF32 little-endian 的同一 PT_LOAD：VA起点 `08048000`、原offset0、file-size1,064,852。客户端窗口均落在 PE32 `.text`：VA起点 `00401000`、原offset4096、raw-size1,155,072。归档与验证器独立固定这些映射和每窗口offset关系。显式full-source模式还从认证后的ELF program headers/PE section headers重新推导映射，再逐窗口与原文件比对；默认模式只认证归档中固定的历史映射。

## 真正进行的复验

默认首先限制文件预算并核整档SHA，再核精确清单、每窗口SHA、尺寸、来源hash、地址映射、Lua全文件SHA。即便改坏窗口后在JSON内重算其SHA，也无法更新验证器独立固定的期望。

除checksum外，还独立执行以下结构/语义约束：

- 解码24个x86 `E8 rel32`，复算绝对目标；包括物品/宠物/任务/称号/复活点调用、MoveZone交接、复活扣金币与状态恢复调用。
- 从客户端opcode到u8索引再到u32目标、以及服务端opcode到u32目标，走完5条原分派。分派值不是只与归档自填说明比较。
- 固定机器码锚校 `allow-insufficient=true`、生成variant写入及record30封包、客户端/服务端state1召唤拦截、服务端复活状态与HP/MP写入、A4 opcode及客户端归约，以及0.5f税常量。原范围仍允许独立继续反汇编；验证器不模拟完整机器码或价格计算。
- 只解析Lua5.1结构，确认顶层 `CLOSURE R0 child0; SETGLOBAL R0 NPC_QUEST_383; RETURN`、函数offset137/142条指令、参数与两条choice守卫、菜单/终止分支。
- PC19..138仅允许MOVE/LOADK/GETGLOBAL/CALL，跟踪寄存器和常量，要求每次共同actor为cnum、CALL C=1丢弃结果，逐项比较25次调用、参数和顺序。包括8423/-999、六次AddHench及重复5908/5909、末尾MoveZone57/254→SetReviveZone57；不是在JSON里写一份调用表再自证。

这些是固定字节的来源/结构复验，不能代替各奖励配置、当前Lua加载/覆盖、实际NPC身份、事务原子性、活服收包或保存状态证明。默认结果明确输出 `original_sources_reauthenticated: 0` 和 `live_or_deployment_or_persistence_verified: false`。

## 已实际运行的检查

```sh
python3 -B tools/verify_starter_source_archive.py
python3 -B tools/verify_starter_source_archive.py --full-source
python3 -B -m unittest discover -s tests/unit -p test_starter_source_archive.py -v
```

三条均PASS。显式full-source本轮重新认证上表5源并逐窗口核比，不代表以后archive-only运行也重新认证它们。没有完整源时，默认仍可用；显式模式缺源/变化立即失败，不寻找替代路径、不降级。

8个unit中包含真实独立子进程的干净副本检查：临时目录仅复制验证器和fixture，使用Python `-I -B`，audit hook仅准许干净副本及Python安装目录文件读取。原仓库与原 `/private/tmp/lrmm-*` 来源均不在白名单；结果仍是archive-only PASS、原源认证数0。没有删除或改动实际原文件来制造该场景。

破坏测试覆盖整档截断/追加、超预算、缺失文件、删窗口/换序、字节破坏后自填新hash、源hash/地址映射/offset变化、Lua变更；并绕过checksum层单独验证调用目标、两类分派、状态写入、税常量、Lua actor/分支/调用顺序/丢弃返回约定被破坏时会拒绝。有限工具没有生产改动，因此未运行网关或全系统回归。

未读system.dat、配置、全归档或其它成员；未联网、SQL、游戏、Lua执行、源二进制执行、发包、进程或Git操作。交付完成后停止，入口迁移和后续实服工作归root。
