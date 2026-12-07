# T317 — 1707 XMP 主对象表后的尾部结构

2026-12-07；root 分派基线 `33f9960`，本任务未查询/修改 Git。只新增研究工具、unit、`tests/fixtures/map-tail-1707/`、本文和 `var/t317/`；未修改生产解析器、公共文档、旧 fixture、配置、MAPS 或缓存。原 Documents/lrmm 只读；无网络、实服、SQL、SSH、凭据、journal、进程操作、原 EXE 执行或新全量反汇编。完成后停写，待 root 验收。

**176 的 412B tail 已精确解释为 1B region_count=41、41×10B 矩形、1B background_byte=0。它没有额外第二记录段。** 矩形标签既可用于服务端 arrival layer，也被客户端条件碰撞/属性更新消费，不能仅命名为“出生点”后忽略。末字节由客户端按 `==1` 判断是否加载地图背景动画，不是此 loader 的第二计数。全 228 图的离线分类并不等于全图可用。

## 既有证据与本次增量

必读 README、ARCHITECTURE、CURRENT、T281/T283/T295/T085，读取当前 `build_world.py`、`audit_map_references.py`、`research_return_shop_route.py` 与 `docs/research/return-to-ordinary-shop.md`。T281 的 228 个未解析 tail 是该扫描器的范围；T085 已证明服务端 `XMAP::Load_Map@080c0747..08fd` 读取 u8 count 和五个 16 位字段，`GetRandomLayerXY@080cf3f0` 对同标签矩形随机选择并在含端点区间选点，普通出口目标来自独立有向 gate 配置。这里复用它，不重新读取服务端/镜像/数据库，不重复路线研究。

本次补齐客户端 loader 的精确终点、背景分支、矩形条件消费和全 228 图结构覆盖。七个精选原图整文件 SHA 与原 tail 字节保存在 fixture。057/111/112 的 SHA 和已知 arrival 矩形与 T085 相符，unit 有明确断言；不推断服务器当前正在使用这些同名文件。

## 严格格式与 176 的精确布局

主表尾偏移先严格有界计算：`21 + width*height*5 + 4 + names*16 + 4 + objects*34`。研究 envelope 只验证上述边界和既有 header/dimensions 子集，不替代生产对象名字/动画解析。

| 相对 tail 偏移 | 大小 | 内容 | 原客户端证据 |
|---|---:|---|---|
| 0 | 1 | region_count，unsigned byte，最多 255 条 | `450004..45004a` 读至 map+0x24；分配 count×10B，地址放 map+0x20 |
| 1+10i | 10 | label, xmin, xmax, ymin, ymax，各 little-endian 16 位 | `450050..4500bf` 五次 2B fread，按 10B 增量 |
| 1+10count | 1 | background_byte；只有精确值 1 启用 type22 | `4500c1..45010b` 初始化临时字节0并 fread；cmp al,1 |
| 2+10count | 其余 | 当前 loader 不读取的额外字节；若存在则保留 opaque | `45010b..45012b` 直接 fclose、清理并返回 |

字段在磁盘上是原始 16 位字；客户端 membership 比较用 `movsx`，工具以 `<5h` 保存。已观察到的全部 2,496 条均满足 label 0..255 和 `0<=xmin<=xmax<width`、`0<=ymin<=ymax<height`；这是研究工具的安全子集检查，不能声称原版实现也有这些输入校验。原 fread 返回值未在这些窗口检查，本工具不会模仿其短读/缺尾容忍，更不会填零。

label 是标签，不是数组位置、资源索引或目标地图 ID。194 张图有重复标签，另有 8 条 label0；须保持列表顺序及重复项，不按 label 去重。不同消费函数的端点规则也不同，见下表。

176 原文件 334,257B，SHA-256 `dded784ebdfed2ad09f612cbb83df5ca430d137eca163bea7bf4fc901e4d1428`；header0，256×256，tile8，secondary0，名字1、对象180。与父任务提供的 ob353/10初始组候选事实相符；本轮不重验 INA/AN 像素。

| 176 文件偏移 | 字节/内容 |
|---|---|
| 333845 | `29`，41 条 |
| 333846..334255 | 410B，41 条完整矩形 |
| 334256 | `00`，不走背景资源加载分支 |
| 334257 | EOF，无剩余字节 |

tail SHA `2199a48a277a04d8d93987f9e4797782b5842168a722060728f0ff45cac8a1db`。41 条原值、每条绝对偏移和全部 412B hex 在 fixture，不向正文抄全部记录。标签/条数为 `1:4, 2:2, 3:2, 4:4, 5:2, 6:3, 7:2, 8:4, 251:8, 254:10`。第一条 `(254,210,222,44,58)`，最后一条 `(1,157,161,115,119)`。这些标签不能仅凭数值判断用途；没有确认176的实际出生配置、出口或动态区域状态。

## 原客户端消费行为

fixture 中 16 个代码窗口共 1,940 个原机器字节，由 PE 节表 VA 映射直接提取并逐窗 SHA 核验；附有限既有反汇编，不把文字反汇编当原字节验证的替代。

| 路径 | 已确认行为 | 边界 |
|---|---|---|
| `4500c1..45010b`、`45ae87..45ae9e`、`45b26c..45b2e9` | background_byte==1 时，用 caller 传入地图号的低16位作为资源号，type22；jump table+22×4→45b26c；名字格式 `bg%03d`，目录 `.\\Data\\map\\`，交给45a9c0 | 不等于 secondary_set。未解码背景资源、未验证存在性、帧容器或缺文件行为 |
| `44e3e0..44e44c`，`44f140..44f14d` | 地面绘制入口先调用背景函数；无背景节点则返回。有节点时取当前帧、以负帧锚点调用455070，每次调用递增帧下标，到 count 后归0 | 非 INA map-object action 模型；播放节奏、像素/窗口观感仍未验 |
| `44ee10..44ee76` | 对 byte label/x/y 遍历所有同标签矩形，四边含端点，任一匹配返回1，无匹配0 | 可以有同 label 多个矩形；不把它当默认出生点算法 |
| `44ee80..44eee5` | 严格内部 `xmin<x<xmax && ymin<y<ymax`，返回顺序首个矩形的 label，无匹配返回0xffff | 当前有限搜索未定位其直接调用方；不要与前一个含端点函数合并 |
| `4263a0..4263e2` | 地图表某 byte 非零时，对实体格位置查询固定 label44，并对 membership 结果取反 | 仅证明条件查询。此地图表字段的游戏含义及176值未闭合，不命名PK/安全区 |
| `42ca65..42cac1` → `44eef0..44efa0` | 当前 XMP 加载后，读取全局地图表 `mapID*0x94+0x62dc8e` 的 byte；非零则以该 label 和值1调用44eef0。后者对所有同标签矩形的含端点格写 `cell+0` | 此字节属于 cell 的首通道状态；不是仅有初始flag网格就能还原的区域状态。176该配置来源/实际值尚未研究 |
| `405bd9..405c40` → `44ec10..44ee07` | caller 读取模式byte、条数u16，再每条读取4B并传给区域更新。record byte0选label、byte1选操作、byte2是值；byte3本函数未用。模式0/1→apply1，模式2及其他→apply0 | 这是可到达的更新路径；本轮未给它补协议opcode、实际包或部署状态 |
| `44ec10..44ed41`、`44e5f0..44e667` | record byte1==2：遍历同 label 含端点格；apply1按mask1/2/4分别增加cell+1/+4/+7计数；apply0按mask递减，已0保持0 | 是计数而非简单bool。未改网页碰撞，也未模拟所有动态对象叠加/溢出 |
| `44ed42..44ee07` | byte1==1：apply0先把record byte2清0；同label矩形各格cell+0xa写入该byte零扩展值；值>=101时还增加cell+7 | 与XMP每格u16属性及碰撞通道相关，可能改变出口触发属性，但本路径不含目标地图映射 |
| `44fc12..44fc65` | 5B格数据中flag的1/2/4位初始化cell+1/+4/+7；属性写cell+0xa，属性按signed16比较：raw101..32767增加cell+7（T319补足高位边界） | 将上述更新与初始通道/属性布局对应，不能凭矩形外观推断可走 |

T085 的服务端出口路径按当前格 attr 与独立 gate 条目匹配，然后使用 gate 的目标图/layer。tail 没有直接存放这些有向出口映射；同标签矩形也不意味着无条件免费传送。176矩形标签均非101..等值不是“176没有出口”的证明，格属性、动态更新、gate/脚本仍独立。

## 全 228 图的有界分类

在176结构和客户端消费窗口确认后，只读枚举原 `data/map/*.xmp` 全228文件；不读全部对象资源、不构建。报告逐图保存原 SHA、header/尺寸/secondary、tail偏移/SHA、全部矩形及背景字节/opaque原字节。所有矩形边界均在上述安全子集内。

| 状态 | 图数 | 严格 parser 行为 |
|---|---:|---|
| `exact_region_background_layout` | 187 | 精确EOF，末字节0或1；可解析结构，不是全机制验收 |
| `opaque_suffix` | 40 | 矩形后仍有额外字节；inspect保留原值，parse拒绝 |
| `nonboolean_background_byte` | 1 | 070：最后byte2但无附加字节；inspect记录，parse拒绝 |

187图包括header0的181图和header3的6图；背景0有115图，1有72图。全部40个opaque图均header3，额外长度恰好为 `12*background_byte`；这是文件统计关系，**未据此赋予其“第二段对象/声音/出口”语义，也未注册新格式**。070同为header3却只有末字节2、零附加记录，说明不能机械按这关系补齐。原客户端已证路径把该字节只做 `==1`，并关闭流，不消费extra；不推广成所有历史版本或所有程序均忽略。

另5张opaque图（064、069、246、248、251）的背景字节恰为1，因此此原loader会尝试type22；合计全228有77个加载分支候选，不能只按72个“无extra且值1”计数。尚未检查这77个bg资源。secondary_set是独立头字段，72张非零secondary与72张完整背景1图仅数字巧合，不能合并解释。

与当前严格接口的区分：`inspect_tail` 保留未知字节并返回明确状态；`parse_tail` 只接受完整矩形＋0/1＋EOF。既有 `build_world.parse_map` 和 audit 均未接入或修改，因此旧057等有opaque附加数据的已支持行为保持原样。本任务没有借“原版会关流”让生产通用解析宽泛跳过任意未知尾部。

## 离线验证与复验

```sh
python3 -B -m unittest discover -s tests/unit -p test_xmp_tail_research.py -v
python3 -B tools/research_xmp_tail.py \
  --client '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/MixMaster.exe' \
  --disassembly '/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt' \
  --map-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data/map' \
  > var/t317/original-audit-review.json
```

工具只向stdout输出；不读取配置、不使用Pillow、不执行EXE、不写原文件/缓存。原始证据验证可单独传client或disassembly，默认只验证跟踪fixture。目录/symlink拒绝是读盘边界保护，未引入游戏权限流程。

16 unit 全通过，`var/t317/unit-01.txt`。包括176全部412个前缀截断拒绝、原七图tail、T085三个已知arrival标签、039背景1无记录、070 byte2无补记录、057/069 opaque拒绝、重复与零标签保留、含端点与严格内部区别、负值/越界/反向矩形拒绝、尾部垃圾拒绝、巨大prefix计数/截断、合成目录分类与symlink拒绝、无图形/配置导入。原 EXE/既有反汇编完整 SHA、16窗、3常量、7精选原图逐项核验通过；228只读分类通过。没有像素、Windows、浏览器或实服测试。

| 产物/原源 | SHA-256 |
|---|---|
| MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| client-disassembly.txt | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| tests/fixtures/map-tail-1707/evidence.json | `cbce9605f19955dcf4550b03f6cea28d689e6f68e64ed213f02eae51b07a7a8a` |
| tools/research_xmp_tail.py | `72246930bdb1fd8009ecca38d37b2d070d9221150ab0f8c41879cadbfd9e022f` |
| tests/unit/test_xmp_tail_research.py | `1959d3d4a24dff3d46937f6bf97e46990016a64e1c47d8716750f37e2d159655` |
| var/t317/original-audit-01.json，804944B | `6fda57444acb643c9ed4d1eb82bd18cf409acd37fa918f325ee409c117d3b10f` |
| var/t317/unit-01.txt | `1268bf36b3eec1814afa921bf9e92407d8dce3440ba25d94f84a9c5ec4e25762` |

fixture为60,557B，包含全部精选原字节；没有复制整个原XMP或全部反汇编。`var/t317/capture_evidence.py` 是此次精简窗口提取记录，生成的跟踪fixture需人工审核和显式SHA更新，不能作为自动接纳新原源工具。

## 下一有限实现建议与仍未确认的内容

推荐下一切片是**固定176源的尾部元数据接入与离线预览诊断**，而不是全228开放：在独立输出目录导出41条有序region、明确background0/EOF和源SHA；不注册MAPS、不改当前4图缓存。输入换SHA、截断、非法bounds/label、非0背景或extra应拒绝该固定profile。保持原网格和对象初始字段，不把region填成通行格，不用label当目的图。该切片能关闭“176 tail字节不知为何物”的构建诊断，不等于动态碰撞验收。

如目标是176可实际移动/进出，先另起有限研究闭合 `mapID*0x94+0x62dc8e` 的配置来源和值，以及4B区域更新消息的opcode/时序/完整快照；匹配label的channel0/计数/属性更新须纳入权威会话状态，不能只上传静态flags。没有对应实证时保留动态区域未实现限制，不以当前区域看似未阻挡来跳过。出口/arrival继续由服务端gate和当次落点确认，不静态猜出生点或入口。

背景1图另开bg资源结构/绘制/帧推进研究，未证明全部77个背景资源可用；40份opaque附加段的历史含义另行定位，070无需人为修复。secondary、完整对象生命周期/事件/fade、叠加碰撞、Windows输出、所有地图实际启用和实服入图仍未验。本任务不重复T085已有server结论，也不将结构覆盖统计写成地图支持率。

## Root复验

root审查192行工具、格式与关键客户端消费窗口后，独立16unit/0.047秒通过；原EXE/原反汇编/16窗口3常量/7图及全228分类重跑退出0，输出SHA与交付相同6fda57444acb643c9ed4d1eb82bd18cf409acd37fa918f325ee409c117d3b10f，归档docs/evidence/t317-root-original.json。接受有限格式与消费路径结论，不接受全图支持或动态碰撞已实现。T319继续单独确认region更新opcode、入图语义与176初始配置，T085已有出口研究复用。
