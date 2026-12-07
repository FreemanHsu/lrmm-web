# T319 — 1707 地图 region 更新协议与 176 初始配置

2026-12-07；root 分派主库基线 `ccb2f2c21d13cdfa33b93c6b254b965837dad84b`（分派值，本任务不操作 Git）。复用 T085、T281、T317，读取 CURRENT、CONTRACTS 与当前 gateway 接收/地图状态。仅新增本任务 tool/unit/fixture/doc/var；未改 gateway、MAPS、资源构建或缓存。原 Documents/lrmm 只读，无网络、SQL、SSH、认证配置、runtime journal 扫描、游戏、进程、原 EXE 执行或新全量反汇编。**完成后停写，待 root 验收。**

**已闭合：区域消息号 EE，完整 body 为 `EE mode:u8 count:u16le count×4B`；初始列表 mode0，增量启用/禁用 mode1/2。176 的客户端 map.sct 初始标签字段为 0，所以它不走地图加载后的 channel0 区域赋值。** EE 初始列表在客户端 `69` **之后**发送，空列表不发；没有已证实的“空列表/同步结束”消息。因此不能把 EE 加入现有 REQUIRED 后才允许发送69，也不能把现有 online 当成区域快照完成。

## 原来源与有限窗口

`tests/fixtures/map-region-1707/evidence.json` 保存 26 个代码窗口共 3,553B、4 个常量窗口、map.sct 的176单行原加密片段/解码原值，以及4个明确标记为合成的协议向量。窗口按 PE/ELF 文件映射直接提取，逐个保存地址、原hex、SHA及既有有限反汇编；不是新反汇编或运行观测。6个窗口复用 T317 的原证据，包括静态格初始化。

| 原来源 | SHA-256 |
|---|---|
| MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| client-disassembly.txt | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| `/private/tmp/lrmm-growth.eTFN7n/ZoneServer` | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| 同目录 ZoneServer.asm | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| 原 `data/script/map.sct`，6,238B | `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87` |
| map.sct 解码全文（仅内存） | `eb79c4e84f414f26f0cd79439ff483286984406414c34126e094ab8cb62e978d` |
| 上游 T317 fixture | `cbce9605f19955dcf4550b03f6cea28d689e6f68e64ed213f02eae51b07a7a8a` |

这是原离线副本的合同，**未验证当前部署进程/服务端配置、176实际启用或当次动态区域状态**。没有采集或声称观察到真实 EE 包；现有白名单非认证 fixture 中未找到可用 EE 样本，不由此推断运行时从不发送。

## 消息映射与完整格式

客户端 `41464b..414676` 读取opcode，用 `415024+opcode` 的byte作跳表索引。EE对应的原byte为 `6e`（110），`414e3c+110×4` 的原dword为 `414d2b`，其 `414d30 call405ba0`；与服务端两个发送函数直接写 `0xee` 一致，不靠名称或包形猜opcode。

| body偏移 | 字段 | 原证据与保留规则 |
|---|---|---|
| 0 | EE | 服务端 `80ce16c` / `80ce239`；客户端上述跳表 |
| 1 | mode u8 | `405bd9` 读取；0和1→apply1，2→apply0，其余值也保留初始化的apply0 |
| 2..3 | count u16le | `405be2` ExtractWord；不是u8、不是body长度 |
| 4+4i | label u8 | 匹配所有同label矩形；不是地图号/数组下标 |
| 5+4i | operation u8 | 1→attribute，2→三组主计数；其它值（包括0）原客户端直接返回，无格变化 |
| 6+4i | value u8 | operation1为属性，operation2仅mask低1/2/4位生效 |
| 7+4i | opaque u8 | 原44ec10没有读它；初始sender先清4B所以此byte为0，增量sender原样拷4B，不擅自将它当序号或强制所有包必须0 |

严格研究parser要求完整解密body和精确 `4+4×count` 长度，所有截断/尾随垃圾拒绝；这是有意的安全边界，不声称原Extract函数在这些窗口里有同等检查。parser报告 `mode_reviewed`，未知mode按原分支供离线比较；它不为生产接收未知流量作放行决定。支持结构性零条向量不表示原server实际发送它。无身份、目标地图、epoch、revision、事务ID或服务器序列号字段。

## 初始与增量、发送顺序

`X_ZONE::SendEnabledLayers@80ce130..80ce20e`：先读 layer manager 的u16条数；0直接ret。非0清packet，写EE、mode0、条数；按有序树遍历，每项将首2B key写入record0..1，将value写入record2，再拷4B发送给指定客户端。`CLayerManager::EnableLayer@80c3270..80c32fc` 用record首u16即 `(operation<<8)|label` 为键，已有键覆盖value，缺失插入；DisableLayer@80c3710按该键erase。初始列表是该表当时的集合，每键一项，并非过去事件日志或所有格计数的完整序列化。

`SendUpdateLayer@80ce210..80ce2a3` 写EE、调用者mode、count1、原4B。`SendPacketToZone(stLayerInfo&,bool)@80d0230..80d032d` 的启用分支向在线成员发mode1，禁用分支发mode2。另有直接调用：CreateMobs的 `80d701f..80d70d5` 先EnableLayer、SetLayer(true)，然后向成员发mode1；RemoveMyMob的 `80d753e..80d75e8` 先DisableLayer、SetLayer(false)，然后发mode2。本轮没有推断176具体怪物/脚本会触发哪些record。

| 顺序 | 原调用链 |
|---|---|
| 客户端69到达 | `8088522..808853e` 要求状态3，opcode==69，然后调用HZC_GameInReady |
| 注册当前zone | `80e1376..80e13f3` → `80e13a8 call80d5dc0 RegistClient` |
| 发送可见内容 | RegistClient内 `80d6375` 调SendMyViewData（附近subzone循环） |
| 发送对象怪物表 | `80d63aa call80ceb70 SendObjTypeMobList` |
| 发送初始区域表 | `80d63c0 call80ce130 SendEnabledLayers`；空表跳过 |
| 后续注册处理 | `80d63d8` SendOpenZoneGuildListPacket，`80d63e6` RefreshCastleEntryType |

后两者存在调用不等于必然发送一个可当区域完成屏障的包；没有将其指定为终止marker。原源证明EE在69后的注册阶段；没有采集真实包确认部署排序。`mode0` 在客户端与mode1一样增量施加，**并不清空旧格、减掉旧区域或恢复XMP**。只有地图重新加载建立基础格状态后，初始表才能作为该新地图的首次区域施加。

## 精确客户端消费与重复风险

T317已定位的 `44ec10..44ee09` 遍历所有同label矩形，四边含端点，保持矩形顺序；重叠格会被每条匹配矩形再次访问，不能先对几何取并集或按label去重。模型使用x-major布局。关键行为如下：

- operation2 / apply1：mask1/2/4分别调用增加cell+1/+4/+7的byte计数；`inc byte` 255→0回绕，并非无界整数或饱和255。apply0逐选定通道减1，已0保持0。高mask位不生效。
- operation1 / apply1：value零扩展写cell+0xa的16位属性；value≥101另增加cell+7（byte回绕）。apply0先清record.value为0后写格；**不恢复原XMP属性，也不减去以前>=101加过的cell+7**。不能用对称撤销算法“修正”原行为。
- 其它operation直接无格变化；未匹配label也是无格变化。opaque不参与上述行为。未知mode客户端对应apply0，不能猜为另一类全量快照。
- 静态初始化 `44fc12..44fc65` 设置flags的三组主计数，并写16位attr；其 `cmp ax,0x65 / jl` 是**signed16比较**，附加cell+7只在raw101..32767发生。T317正文“>=101”在raw>=32768时须作此限定。动态value仅u8，故动态101..255均满足。
- 接收handler在apply1处理全部记录后，会查本角色格的通道0（`44e8d0`读取该通道的cell+1 OR cell+2）；结果非0时构造`54 00`局部包。**T320主审更正：原文字“并发送”错误；405ca3..405cb3直接call451910清局部长度，没有入发送队列，调用者也不发送。** 原固定窗口和历史报告保留，完整helper/真实54 01对照见T320及evidence/t320-root-original.json；不得添加EE自动54动作。

模型只保存cell+0、三个主计数、attr16，不模拟cell+2/+5/+8的第二计数、其它实体叠加、路径选择或54反应，所以**不是完整碰撞引擎**。176静态label0也不等于地图无阻挡或无动态更新。

需区分三种“重复”：

1. TCP解帧后的两个完整body相同，仍是两条接收消息，原客户端会各施加一次。服务端manager按键保存最新value，并不能证明所有实时消息都是可用集合去重的幂等更新；重入初始表还会丢失历史重复计数信息。不能根据body hash/label/op通用去重，不能把mode0收到第二次当自动覆盖。
2. 本地异步任务对**同一接收事件**重复投影，可由本地entry内单调rx序号防止；这是投影交付防重，不是对协议内容去重。rx序号不是新增服务器事务ID，不能解决网络未知时序。
3. 旧entry、旧client/zone、旧资源异步返回的事件，必须由入口捕获的上下文拒绝；不能套上当前epoch重新投影。收到新66/切图/重连时重建基础格及该entry状态，不能重放上一个entry的区域事件。

## 176 配置来源与值

启动路径 `42f4f0 call425460`。425498..4254a2打开常量 `51c01c` 指向的 `.\\Data\\script\\map.sct`，mode `rb`；创建解码器时设置250，425525使用nonce123，446920据此使用既有512B cipher table 的index500/247和位置相关项。解码整表后，4255a0以mapID×0x94索引，逐字段写入全局表：

| SCT字段（从1） | 目标偏移相对于62dc00+mapID×94h | 176原值 |
|---|---|---|
| 1 mapID | +01 byte，同时+00置1 | 176 |
| 2 name | +02 NUL字符串 | 奥特佩斯 |
| 3 | +84 dword | 0 |
| 4 | +88 dword | 0 |
| 5 | +8c word | 3 |
| 6 初始region标签 | +8e byte（42563c） | **0** |
| 7 | +8f byte | 1 |
| 8 | +90 byte | 6 |

除已确认的初始标签外不给其它字段补业务名称。原第146行，解码byte offset4317，文本 `176\t奥特佩斯\t0\t0\t3\t0\t1\t6\r\n`，原GB18030行字节/加密片段均在fixture。位置相关解码须使用原绝对offset，不能把片段当文件从0解码。

地图加载后 `42caaa` 读mapID×94h+62dc8e，非0才以该label和value1调用44eef0写所有匹配矩形cell+0；因此176跳过此写入。第7字段1属于另一偏移，不能误用成176的初始label1。T317的41矩形/background0/无suffix保持原结论；本任务没有查看服务器当前地图配置、动态layer manager或注册176。

## 当前 gateway 差距与下一有限实现接口

按fixture钉住的四文件hash审查：`gateway/standalone.py` 的on_packet无EE分支；EE只能经过seen.add，不能影响地图、primary counters或属性，也不在非认证捕获白名单。REQUIRED为66/68/4a/46/44/ce。达到已有屏障后读取静态flags_b64，用NPC中心3×3 mask7 OR叠加，然后发69，设loaded/ready并emit snapshot。`navigation_blocks.py` 只保存这层OR效果，不能在EE减计数时作为一个可逆计数来源。`run_session` 已有client身份绑定callback；新区域状态仍需entry/world/zone/generation隔离，不能仅依赖client保持不变。

**下一实现建议是单图176离线区域状态与会话接收投影，生产接入由root另行批准/集成；本任务没有接生产。** 可审查的接口：

- 资源输入：固定XMP SHA、width/height、原flags/attr16、有序regions、map.sct SHA与初始label0；不改静态共享数组。必须带来源和固定profile，不允许任意地图默默当已支持。
- `new_entry(context, resource)`：context包含epoch、client对象、zone连接对象、world对象、entry_generation、地图资源generation；初始化独立主/次计数与属性状态，标`initial_region_status=not_observed`。不能以静态0或不存在EE补成完整快照。
- `receive_region(context, rx_sequence, decrypted_body)`：先严格解析、确认捕获context当前有效，再按顺序施加一次；保留mode/count/4B原值及本地序号。相同body不同序号正常处理，旧context拒绝。mode0更新`initial_list_observed`；没有mode0时仍可能是合法空表，状态不能凭超时升级为已确认空。未知mode保留原分支诊断并由明确生产策略处理，不能静默解释成幂等快照。
- 输出：当前entry的region revision、源SHA、已观察初始列表标志和主/次通道/attr投影；SSE恢复发送**完整当前投影**并带epoch/revision，前端用快照替换，禁止把历史EE事件重新施加到已更新网格。实时delta事件也必须绑定投影revision/stream，旧异步资源加载不能覆盖新状态。
- NPC/动态实体与region需要统一计数来源。旧OR flags不得被EE disable清掉，也不能靠重新从XMP加当前enabled字典来重建而抹去原客户端历史计数效应。地图属性与出口判断同时消费当前attr；不能仅更新画面或只处理mask1。

**入图初始化仍有明确剩余：** EE不能加入pre69 REQUIRED。需要另查可靠的post69顺序/完成边界，或诚实保留“原服务器允许空列表不发，因此无法从EE单独区分空与尚未到达”的状态。不能凭延迟、一次online或发送69成功，宣称动态区域同步完成。该边界未闭合前不应以本研究为176真实移动/出口或全碰撞验收。

## 离线测试与复验

```sh
python3 -B -m unittest discover -s tests/unit -p test_map_region_research.py -v
python3 -B tools/research_map_region_updates.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm \
  --map-sct '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/script/map.sct'
```

不带参数只验证跟踪fixture、原协议cipher table及合成向量；不隐式读原EXE/server/config。可选参数明确核验整文件SHA、全部窗口与176单行；仅stdout输出。capture脚本在var/t319保留研究过程，不是自动接纳未知原源的入口。

18 unit通过，`var/t319/unit-02.txt`：EE完整格式与全部截断、opaque、零条、全部256 mode分支、静态label0/1、signed16阈值、mode0重复叠加、重叠含端点重复访问、低3mask、减0、uint8回绕、属性覆盖/禁用不恢复、未知op/no-match无变化、坏geometry拒绝、不修改输入、SCT绝对offset、导入不读盘/配置/网络。全部向量合成，未发包。`var/t319/original-review-01.json` 完整5原源/26窗/4常量/176行复核通过。

无原Windows、浏览器、像素、实际EE会话、当前服务端或176入图测试。真实完成屏障、54反应、完整第二计数与动态实体生命周期、出口/arrival和地图可达性仍待；T085的gate来源与T317的背景/opaque边界不被本研究覆盖。

| 本次产物 | SHA-256 |
|---|---|
| `tools/research_map_region_updates.py` | `ab70211af4bc6ca5a617ea1630b0953ce9918b499c271e0d72a00f772ee6d40f` |
| `tests/unit/test_map_region_research.py` | `959fd2724bf8ef3435c895ddccb24842e30905ec7bde29bd322bd2ca4244a60b` |
| `tests/fixtures/map-region-1707/evidence.json` | `53b5507b81e42a9e3e5028d31ee4cb2a53e7fa09dfc9d8d9f640487ea0b56797` |
| `var/t319/unit-02.txt` | `d80714028691ec036a788d0c205c08122cf1b8975071b5b514530f896a5f8a8e` |
| `var/t319/original-review-01.json` | `b881508a43f6a593c1dd96c764cd56076b93562dfb6cee7f018d6b5dfcc20c45` |

## Root主审与集成回归

root审查177行研究工具、消费handler及派发表/时序证据后，独立完整原5源/26窗口/4常量/176 SCT行复验退出0，报告SHA与交付相同b881508a43f6a593c1dd96c764cd56076b93562dfb6cee7f018d6b5dfcc20c45，归档docs/evidence/t319-root-original.json。本批默认sh scripts/test.sh退出0：2636 Python/64.937秒及全部配置JS通过，无资源跳过，var/t307-319-integrated-default-01.log。只接受原协议/区域子模型与配置依据，生产EE/完整碰撞/54反应仍未实现。
