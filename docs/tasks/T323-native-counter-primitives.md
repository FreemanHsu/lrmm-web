# T323 — 共享主计数与 channel0 次计数纯原语

2026-12-07；隔离工作树 `/Users/jun/.codex/worktrees/t323-native-counter-primitives/lrmm-web`，分支 `codex/t323-native-counter-primitives`，基线 `714887f346d3d22e568703015dbed81812f5c2ab`。主代理先批准 API 后实施。范围仅 gateway/map_regions.py、新 tests/unit/test_native_counter_grid.py、本文、自有忽略的 var/t323；交付本地提交后停写待主验收。没有实服操作权。

## 已批准并实现的有限 API

原位扩展 RegionGrid，继续使用现有 EE parser/apply 和三条共享 primary，未建立另一套 EE 引擎。旧构造函数1..256尺寸、EE校验和有序访问合同保持；**所有新增 native 原语和查询仅接受256×256**。小网格可继续进行T321 EE计算与快照，但不能使用新原语，不能按小图尺寸重新夹NPC边界。

`NativeCounterOperation(kind, x, y, value=0)` 为 frozen/slots dataclass，精确六种kind：

| kind | value | 单次调用效果 |
|---|---|---|
| primary_in | 原u8 mask，只低1/2/4有效 | 选定格三共享主计数按mask各+1，255→0 |
| primary_out | 原u8 mask，只低1/2/4有效 | 选定格三共享主计数按mask各-1，0保持0 |
| npc_place | 必须0 | 实际placement的x/y各±1、夹0..255、含端点，mask7共享主计数各+1 |
| channel0_switch | 原u8开关 | 只写channel0，不清次计数，不重新扫描实体 |
| channel0_in | 必须0 | switch非0时，secondary_0加1并byte回绕 |
| channel0_out | 必须0 | switch非0时，secondary_0减1，0保持0 |

`apply_native(operation) -> operation` 只接收精确 NativeCounterOperation，重验全部字段后检查固定网格；完整验证均在任何写入前。kind为精确str，x/y/value精确int且0..255，拒绝bool、float、子类、未知kind、非零未使用value和篡改后的无效dataclass。操作只修改分离工作缓冲，完成后替换私有缓冲；拒绝、分配失败、工作副本途中异常均不提交。没有批量/生命周期入口。

NPC无幂等中心集合、身份、来源保护或自动移除补偿。同一实际调用重复交付仍重复增加；调用者必须在未来接收适配中保证原真实调用映射与一次交付。静态、EE、NPC和直接primary原语写同一数组，因此EE clear可消耗NPC或静态计数；不能再用独立OR层覆盖这个结果。

`channel0_counter(x,y) -> int` 只返回当前 `primary_1 | secondary_0`，不是求和，也不检查switch。关闭switch留下的次计数仍影响返回值。它是**部分当前计数查询，不是可行走许可**。严格拒绝越界；原查询越界返回1的回退未开放。没有flags/navflags接口。

`snapshot()` 使用命名构造 RegionSnapshot，保留现有channel0（switch）、三primary及属性，在attributes后/scope前新增**必填**secondary_0 bytes；实际快照长度始终width×height，不用默认空bytes冒充零网格。全部缓冲分离为bytes/tuple，旧快照与实例独立。scope现为 `shared_primary_channel0_secondary_attributes_partial`，未实现项明确为channel1/2次计数、NPC/实体生命周期映射、玩家反应、完整碰撞、区域同步完成。原T321历史报告保持原文；旧测试随导入常量核新scope且原行为全部通过，无需修改其源。

## 原证据与 switch 初始化

已读 README、ARCHITECTURE、CURRENT、CONTRACTS、更正后的T319、T320、T321及map_regions现有代码/29项unit。只读取已归档有限原窗，不运行原程序或新全量反汇编。以下地址是客户端布局，服务端switch偏移不同，未混用。

| 原窗口/用途 | SHA-256 |
|---|---|
| T319 `44fc12..44fc66` 静态格初始化 | `4eaa18f7d3b6b3f8f4e3c008b902e6b6f08e2a273ce28c8d333348d481b7d34d` |
| T319 `42ca65..42cac1` post-load switch初始化调用 | `2a56a3292eab0e5a322da226bd8bae4212fd7715cbd2856747199239b0d1ebe6` |
| T319 `44eef0..44efa3` 区域switch写入 | `4bcf96299d624c638a68fb8a07d9862dc735e756e4a5980d5543470f5c575da3` |
| T320 `44e6f0..44e754` secondary in/out | `cc5aba7c8669a32aee59c3be559fca1e0c4fd7e866237bd4bdd721d679790de5` |
| T319/T022 `44e5f0..44e66a` primary increment | `4042cbc31bf4b4954e0c69d5a1482c5cdccedb850abcb8d5a3e6e9ec263d7f5f` |
| T320 `44e2a0..44e2d7` primary decrement | `7407f96262abf728857c7e42f7b0c3fb31bfc080d363ee45b7fed6b3dac5aba9` |
| T320复用T022 `41e5d0..41e64a` NPC placement | `44f9e81bb9de3f240d85437389bfea0516ceb992fa8fa87cb3672463d84426a4` |
| T319/T022 `44e8d0..44e919` primary OR secondary查询 | `dea019755a29759770abe2b7b12ee8438c376c90b9d390bb87e7d02f5cc4ef21` |

初始化窗口由flag对ESI/ESI+3/ESI+6三主计数递增可定位ESI=cell+1；cell+0/+2/+3/+5/+6/+8均清0。`42caaa`读取static_label，非0才调用`44eef0`，写匹配区域cell+0=1；0不匹配label0作初始化。新secondary_0从0开始是**新grid初值**，不代表当前服务器实体完整状态。初始化独立测试从原flag/属性/矩形字面逐格推导，涵盖static_label0、匹配/缺失label、重复矩形、signed16属性边界；原初始化三个窗口均钉住原hex SHA。

`44e6f0/44e720`以x*256+y定位，只在组首switch非0时改组+2，关闭开关不清旧值，之后out同样被关闭门禁阻止。`44e8d0`直接OR组+1/+2，不检查switch。T320服务端SetCollision `80bf6d0`也仅写switch，作为对应机制佐证，未把其偏移当客户端布局。

`44e5f0`和`44e2a0`按低三mask增byte/减0，无来源标签。NPC `41e5d0`先u8上下界夹0..255，然后以整数EDI/ESI循环，`44e920→44e5f0`使用mask7；角4格、边6格、内部9格，包括254邻域。此处没有把服务端byte边缘循环行为推为实测结论。

T320已更正EE handler构造局部5400后清空且未发送。本模块没有发包或自动反应。实际54 01属于另一个未完整接入的6E状态分支。

## 检查一：新增原语与独立 oracle

Python3.14.4，21项全部通过，1.857秒，`var/t323/unit-01.txt`。独立literal模型从显式flags/attrs/regions构造65536格状态，逐原语和逐EE record/矩形/x/y执行，不导入研究函数或使用生产span/计数helper；固定seed323混合60步，每步比较全部格及属性，然后256次NPC和EE clear再比较。

固定测试另含NPC重复与重叠、四角/四边/254邻域、NPC与EE enable/disable及静态/属性共享消耗、全部256mask与switch值、主/次byte回绕与零下限、关闭switch残留、重新打开不补扫、显式old out/new in、OR非sum、所有新原语的小尺寸拒绝、未知kind/未知channel/移除/批量拒绝、严格字段/篡改重验、快照/输入/实例隔离。

故障注入在NPC工作副本第五次写入抛错，另对六种原语分配抛MemoryError，逐次核快照不变。纯导入与所有原语在open/Path读取被禁止时运行，AST确认唯一导入仍为dataclasses。fixture只在测试内钉SHA，生产不依赖研究/fixture/资源路径。

## 检查二：既有 EE 与相邻研究回归

T321原29项全部通过，0.356秒，`var/t323/t321-unit-01.txt`；包括原176的41矩形独立oracle、最大5596B/1398 records、65536格/255重叠、全部mode、严格parser、属性非对称clear和失败原子性。T320原18项全部通过，0.006秒，`var/t323/t320-unit-01.txt`。`git diff --check`通过。

复验命令均不需要网络/账号/原程序：

```sh
python3 -B -m unittest discover -s tests/unit -p test_native_counter_grid.py -v
python3 -B -m unittest discover -s tests/unit -p test_map_regions.py -v
python3 -B -m unittest discover -s tests/unit -p test_region_collision_reaction.py -v
```

未跑默认全量/浏览器/资源测试；这些纯模块的验证不代表其他系统或完整碰撞验收。

## 未验证与明确未接入

原尺寸小于256的NPC边界、全部NPC/角色/怪物/宠物生命周期调用映射、channel1/2次计数、完整碰撞/同步完成、当前部署、Windows/浏览器/实服均未验证。没有session、实体packet、UI、导航、资源/MAPS、共享cache、配置、journal或公共文档改动，没有联网、SQL、SSH、账号、服务/端口操作。

调用方仍需证明每个packet是否触发真实placement/out/in、原顺序和entry/context/rx身份；旧SSE恢复或可见NPC集合不能重新驱动原语累加。不能新增pre69 EE屏障或把static_label0/secondary初始0当同步完成，不能发自动54。接口仅提供可审查的纯状态步骤，不是完成会话接线。

## 源与结果指纹

原固定MixMaster.exe SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`、client-disassembly SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` 继承T320已主审证据；本轮核对归档窗口及归档hash，不声称重新读取整个原二进制。精确产物SHA见下表和忽略的 `var/t323/fingerprints.json`；该JSON同时记录基线、Python版本和范围。var不入Git。

| 文件 | SHA-256 |
|---|---|
| gateway/map_regions.py | `f8dbbf95c47ead4aa28fa54f5fb006c2677a0e6b13b69b3acd9ab2f395e9c79f` |
| tests/unit/test_native_counter_grid.py | `40777f463ffdeb49e320d3d7e6dcb2fbc3bec18caf0b4ee654ada4094ad8c80e` |
| tests/unit/test_map_regions.py | `b19b5164b4e62dd976319adbaa429369b8435449918b151de982f4b70048aa9b` |
| tests/fixtures/map-region-1707/evidence.json | `53b5507b81e42a9e3e5028d31ee4cb2a53e7fa09dfc9d8d9f640487ea0b56797` |
| tests/fixtures/region-collision-1707/evidence.json | `c82a6b53d81e8a8c75cb28573ef26245779007d581f0041f2b28ca42b4856558` |
| tools/research_npc_approach.py | `afd589995e70e08a24f0a6e4da2c3d3bcadecdb623a734e9ddeea509750698d1` |
| var/t323/unit-01.txt | `0bcbe1efc10d613816d1dfd869ce779dedff23cd587b6415d3f17ed7e9c8e65b` |
| var/t323/t321-unit-01.txt | `b5206f6534e1c6310187b997f576d6d5397b748df2b0a330c8424878583a3368` |
| var/t323/t320-unit-01.txt | `2db9b7db43c4e94a3381bc8a62fa86ee75151ade9ef4220b9c478e87e5a893e5` |

## 主 agent 验收
root逐读生产改动，独立21unit/1.804秒通过，已集成82bff80。T325跨模块测试scope按已批准扩展更新，同时新增原语前secondary_0全65536格零值断言，原主计数/属性oracle不变。原语未接导航不作可玩验收；下一步直接现有四图接线。
