# T223 — 宠物真实等级只读字段

2026-12-07；root 分派共同基线 `e60684c`，本任务未运行 Git 核基线。只修改 `gateway/entry.py` 的 `pet_entry`，新增本报告、`tools/research_pet_level.py`、`tests/unit/test_pet_level.py`。已读 README、CURRENT、CONTRACTS、T201/T206/T219/T213、starter-source-evidence.json 与 entry/PetView。映射证据先报 root 后实施；未改 PetView 或其他公共文件。

## 已闭合的字段链

**67 去掉 opcode 后，零基 record35 的 u16LE 是当前宠物等级。** T201 的服务端 H+0x2e、客户端对象 +0x146 与 T219 原客户端基础费用读取闭合，不能使用相邻 record33 或 stats 推算。

|环节|固定地址与证据|
|---|---|
|服务端封包|T213 保留 `08095210..0809531b`；`0809528b movzx eax,word [esi+2e]`，`0809529b mov word [ebx+23],ax`。23h 是十进制35；宽度两字节。|
|客户端67入口|沿 T206 已核 opcode67 stub；`00414989→00402ef0`。`00402f0a` 读0x78字节，`00402f16..27` 复制0x1e个dword，再 `00402f2e→0041d360`。|
|栈内记录|T213 原窗口 `0041d360..0041d4c2`：`0041d373..38a` 将0x1e个dword复制到 esp+0x10。storage/slot和先前record30的映射也使用此基点。|
|客户端等级|`0041d4a7 mov dx,word [esp+33]`；新增窗口中的 `0041d4c4 mov word [ebp+146],dx`。33h−10h=23h=35；中间 push0 在读取之后，不改变已在dx的值。|
|相邻字段排除|`0041d49c mov cx,word [esp+31]`，`0041d4b7 mov word [ebp+144],cx`。31h−10h=21h=record33，目标不是146；服务端该字段来自H+30且封包限200，不能把这个上限套到等级。|
|费用读取交叉核对|T219 保留 `00481e00..00481e23`；`00481e04 movzx ecx,word [eax+146]`。本任务只核字段对应，不实现或运行费用算法。|

等级语义仍以 T201 的 H+2e 供 GetBaseExp/RefStat 使用，以及 T206/T219 两端费用读取为依据；不是凭两个相等样本猜字段。没有用奖励资源或 AddHench 第三参数预填任何等级。

## 有限证据与可复验性

新增工具在代码内保存三个固定客户端窗口，共86字节：

|VA范围（末端不含）|字节数|SHA256|
|---|---:|---|
|00402ef0..00402f33|67|c599e06bd9c6cf69ae8cf9e3164d276305f019c266c6c4694b2cf505f4a3af50|
|00414984..0041498e|10|a7e967b243838b52d621c242ef7841c5724a91e732a1300fb23dc904dace8cb4|
|0041d4c2..0041d4cb|9|617961e2d602849b3257a5c0a960219a0ea530b21757f728c42f3b9b1268efed|

默认只认证仓库 T213 整档及原窗口、T219 归档与35B费用读取窗口、上述新增固定窗口，再检查11个机器码锚和3个相对call；不需要临时原源，不产生临时文件。不修改历史归档或预期hash。新增窗口中最后9B补足 T213 恰好止于0041d4c2而未包含的等级写入。

显式 `--full-source` 仅认证 T213 列出的四个精确源及其已固定 SHA，并通过原 PE/ELF 映射逐窗口交叉核对：

- `/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe`，SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`。
- `/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`，SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`。
- `/private/tmp/lrmm-growth.eTFN7n/ZoneServer`，SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。
- `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。

完整源只用于认证；反汇编核读限于既有67入口/初始化字段、已知服务端封包函数附近窗口，未扫其他系统或搜索替代源。两种模式均不执行原二进制，不模拟完整控制流，也不证明实际等级域、当前部署或存档。

## 实现边界

`pet_entry` 增加 `level=int.from_bytes(b[35:37],'little')`。原121B长度、67 opcode、storage/slot校验不变；record_hex/raw_hash仍基于实际完整120B记录。原始u16的0、200以上、65535原样保留；这里只报告字段，不把可解码值视为合法可报价等级，也不夹到200或猜成1。

PetView 已从 pet_entry 建立视图，其派生方法复制整个view，因此无需改动便保留level。A4、转换8E/8F、BC/BD及owner state不会提供等级，本实现不把它们解释成升级通知；新完整67可替换等级并建立新的origin。本任务没有证明其他等级更新opcode、长期最新性或报价可用性。未来报价仍需当次可靠等级及完整价格算法、税和意图契约，不能把历史67的派生保留等同任意时刻等级新鲜。

没有计算价格、开放API/按钮、发送9F、自动复活/召唤、伪造等级更新消息或生成新的67证据。没有领取奖励、游戏、联网、SQL、console、浏览器、进程、Git、缓存或秘密文件操作。

## 实际检查

环境：当前 macOS 本地 `python3 -B`，纯离线单元测试；没有启动应用或使用实服样本。

- `python3 -B tools/research_pet_level.py`：PASS；archive-only，原源重新认证数0，新增3窗口/86B、11锚/3call。
- `python3 -B tools/research_pet_level.py --full-source`：PASS；固定四完整源SHA和对应窗口一致。
- `python3 -B -m unittest discover -s tests/unit -p test_pet_level.py -v`：6项PASS。覆盖原offset及u16边界/大小端、相邻所有非等级记录字节、record33与stats隔离、所有截断/错误opcode/追加、A4/转换/BC/BD/state继承、origin不变、新67替换，以及绕过checksum层后的字段锚破坏拒绝。
- 既有 `test_entry`、`test_pet_view`、`test_pet_entry_session`、`test_pet_lifecycle`：52项PASS。
- 既有 `test_pet_revive_update`、`test_pet_state_projection`、`test_pet_snapshot`：41项PASS。

合计99项定向unit通过。没有重复全系统或live检查，不把合成测试当实际等级/付费复活验收。

交付源码指纹（报告写入前）：`gateway/entry.py` SHA `67ee30db5af32a22e77a837bb4e3900ac36f1823c20d1647e39db9d9d682dd60`；`tools/research_pet_level.py` SHA `b1f9714b0ff907e333c971c9a3d5154267d6f5e09a2f48bce064ec8462389ad4`；`tests/unit/test_pet_level.py` SHA `0b0fb10239350f3fa057f47f77d0ac6c68e7a5cb0f21565ca7aeb19096bc4e13`。

有限实现交付完成，停写等待root独立验收。

Root独立复验：显式full-source四固定源、3新增窗口/86B/11锚/3call通过；重跑上述99项定向unit通过。未将等级可解析值视为可报价或长期新鲜。
