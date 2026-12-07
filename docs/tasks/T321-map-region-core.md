# T321 — 纯 EE 解码与地图区域主计数/属性引擎

2026-12-07；隔离 worktree `/Users/jun/.codex/worktrees/t321-map-region-core/lrmm-web`，分支 `codex/t321-map-region-core`，共同基线 `6b0f2e132cb4a53a8b49282a66161a64aef0cc4a`。接口提案先由 root 确认。只新增 `gateway/map_regions.py`、`tests/unit/test_map_regions.py`、本文及忽略的 `var/t321/`。完成后停写待主审；这不是完整地图功能验收。

## 已实现与输入边界

生产模块只导入标准库 dataclasses；不读配置、缓存、原资源、研究 fixture，不依赖 tools，不读取 cipher table。资源全部由参数传入。为保持纯导入，本地 `MAX_REGION_BODY=0x15de`，单测核对现有 `protocol.MAX_FRAME`；未改公共 protocol。

`parse_region_update(body) -> RegionUpdate` 接收完整解密 body 的精确 `bytes` 类型，保留 mode、count、四字节 record、未知 operation 下标和非零 opaque 下标。body 必须以 EE 开始、长度至少4、最多5598且严格等于 `4+4*count`；由整条记录约束，最大合法为5596B/1398条。尾随垃圾、所有截断、错误类型及不相符 count 均拒绝。`RegionRecord` 和 `RegionUpdate` 是 frozen dataclass，公共构造同样严格验证；mode/count/record 字段拒绝 bool、float、负值及越界值。`packet.body` 可等值重建完整原字节。

`RegionGrid(width, height, flags, attributes, ordered_regions, static_label=0)` 建立独立状态：

- width/height 为精确 int，范围1..256；flags 为 bytes/bytearray/list/tuple、每格原u8；attributes 为 list/tuple、每格原u16。长度必须等于 width×height，布局 x-major。
- ordered_regions 为 list/tuple、最多255条，条目为精确 dict，仅含 label/xmin/xmax/ymin/ymax，值为精确 int。label 0..255，矩形含四边且必须在网格内、不反向。安全边界不声称原客户端有同等校验。
- 全部参数复制到私有状态；重复标签/重复矩形保留，不修改调用方资源。static_label0跳过 channel0 初始化，即使存在 label0矩形；非零标签对匹配格写channel0=1。动态 label0仍可匹配。
- flags低1/2/4位初始化三个主计数；raw attr101..32767才额外增加primary_4，原u16属性全部保留。高位静态flag无额外已实现语义。

`grid.apply(body_or_packet) -> RegionUpdate` 先完整验证，再在分离工作副本施加全部记录，最后提交。拒绝不发生部分写入；预构造 packet 会重新校验，包括测试中的 deliberate object-level tampering。它没有 context、revision、rx序号或去重：同body每次调用都应用，接收事件的身份隔离留给后续集成。

`snapshot() -> RegionSnapshot` 返回不可变、与当前私有缓冲分离的 width/height、channel0 bytes、primary_1/primary_2/primary_4 bytes、attributes tuple。名字中的1/2/4是原flag mask；channel0是原cell+0，不能混同primary_1。输出固定 `scope=channel0_primary_counters_attributes_only`，列出 secondary_counters、npc_entity_contributions、post_update_player_reaction_unverified、complete_collision、region_sync_completion 未实现。没有 flags/navflags/可通行判断 API。

## 原语义与压缩等价性

mode0/1启用；mode2与其余值原生clear，未知mode仍保留 `mode_reviewed=False`。op1启用写u8零扩展属性，值>=101另增primary_4；clear仅写0，不恢复原属性、不减少旧附加计数。op2仅低3mask参与：增加按byte回绕，减少到0后保持0。未知operation和无匹配标签无格变化；opaque不参与计算。mode0不reset。跨record严格保持原顺序。

为避免 `records × 重叠矩形 × 网格面积` 的 Python 逐格循环，构造时按label/列扫描矩形边界，保留每格的**访问次数**，合并相邻且次数相同的span。原有序矩形仍保存；这不是把几何去重为布尔并集。在同一条record内，重复相同属性赋值等价于一次赋值，连续inc等价于加访问次数mod256，连续dec等价于减访问次数后取0下限，op1附加计数同理。只有这个已证明的单record等价性用于压缩；不同record不交换、不合并。最多255次访问，byte translate表覆盖所有次数。

## 离线核对

29个新unit，`var/t321/unit-02.txt`，0.324秒通过。测试包括：全部256mode、全部256mask、全部未知op、所有包前缀截断、原frame上限、严格字段/容器/坐标、immutable输入/快照隔离、拒绝原子性、静态signed16边界、static_label0与动态label0、重叠/回绕/减0、属性非对称clear、mode0重复累加，以及无IO导入。

压缩实现用独立的逐record/逐矩形/逐x/y oracle交叉：固定seed下35个重叠矩形、80条各12 records的混合事件；另用T317原176的41条矩形逐格比较启用/禁用。T319四个明确合成协议向量与独立手写字段预期比较。两fixture整文件SHA均钉住，生产模块不读取它们。没有复刻研究工具调用作为唯一oracle。

邻接回归：T319 18项/0.037秒、T317 16项/0.041秒、protocol 5项/0.001秒全部通过，分别保存 `var/t321/t319-unit-01.txt`、`t317-unit-01.txt`、`protocol-unit-01.txt`。未运行默认全量缓存/浏览器/资产/实服测试；隔离 worktree无config/cache不计为回归。

## 最大输入密集性能样例

Python3.14.4，256×256、255个相同全图矩形、每包1398条/5596B；每项处理后核对全65536格精确结果。`var/t321/performance-01.json`：

| 操作 | 本机秒数 |
|---|---:|
| 构造 | 0.02659 |
| 全三主计数启用 | 0.10407 |
| 全三主计数禁用 | 0.10487 |
| 连续属性255写入及附加计数 | 0.24741 |
| 连续属性清0且计数保持 | 0.21363 |

单测同时保留最大body/最大网格/255重叠的精确回绕与clear用例。这里测的是密集重叠样例，**不是所有几何分布的延迟上界**，也不是在线性能或地图同步完成证明。未加更低count上限、丢包或静默跳过。

## 剩余边界

未接 standalone/world/SSE/UI，未改 REQUIRED 或69时序，未更改navigation_blocks；不发54或任何包，无联网、实服、SQL、SSH、凭据、journal、服务进程操作。T320正在校正更新后玩家反应证据，模块不声称存在已证实的自动54发送；快照明确标为待确认。

次计数、NPC/实体贡献与生命周期、完整碰撞、入口身份/异步资源代际、同接收事件去重、资源来源/profile验证、区域同步完成状态、出口/arrival均留给root后续协调。EE没有已证实完成marker、空初始表不发，不能把纯引擎或static_label0当作动态同步完成；不能增加pre69 REQUIRED。NPC与区域计数可能共享原槽，未来不得直接把此partial输出与旧OR flags当完整导航契约。

## 产物 SHA-256

| 文件 | SHA-256 |
|---|---|
| gateway/map_regions.py | `2a9c524cae71347a74f7865ed9d65b0d131a7f6395443ea634166f52a38dc71f` |
| tests/unit/test_map_regions.py | `b19b5164b4e62dd976319adbaa429369b8435449918b151de982f4b70048aa9b` |
| var/t321/unit-02.txt | `152d090ea1dd2a2295121101d490533e556241cf967dae22e1e09290f4e1444b` |
| var/t321/t319-unit-01.txt | `597b6c268fab2be538b132b57f0df7c5a66c6aaf45a712e503f41b82b3ab7b9e` |
| var/t321/t317-unit-01.txt | `1268bf36b3eec1814afa921bf9e92407d8dce3440ba25d94f84a9c5ec4e25762` |
| var/t321/protocol-unit-01.txt | `627b9d71055eacb02b169890ac78d3b17049ce92e25a5555c96e525be917bfdf` |
| var/t321/performance-01.json | `ac12566cb5b8c52f5e92faddc89c7004e289c096574b706ec08280bac6eb40cc` |

## 主 agent 验收
主库集成569c3ee（子提交dd6aff4）；root逐读生产代码并独立29unit/0.344秒通过，var/t321-root-unit-01.log。部分状态引擎已验收，不是完整客户端碰撞功能；T320已确认EE局部5400不发送，不增加自动动作。
