# T169 · 原创建页完整人物的有限静态重建

2026-12-07；共同基线 `6ba1487`；仅离线、待 root 主审。承接 [T163](character-head-assets.md) 的头发调色，组合原 body、he、hh 三层，覆盖四类型 × 三原始 `avatar_head` 候选。没有用其他肖像、装备目录或假图替代原资源。

## 代码与资源闭环

精确读取已知 `MixMaster.exe`（SHA-256 `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`）、既知 `client-disassembly.txt` 有限地址窗、四个 hg INA 和每类 hb/he/hh 的十二个 AN。沿用 T147 的 ASM 身份 `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`，本批没有重新全量散列 ASM。构建器显式传 `--client-root`，不读取配置、账户、日志或 `system.dat`；不导入 `build_avatar.py` / `decode.py`，不运行原程序。

|原 VA|本次核实的规则|
|---|---|
|`424538–424569`、`51bf00`|`hb%d%02d` 按 type、0..19 加载；创建取各 type 的第0 body。|
|`4932a5–493321`|取 type 对应 INA；清 layer0、layer1；layer4 tint=`avatar_head`；向 layer1 注入 `550278+type*0x50`；启用 layer2/4；绘制 action0/dir0/step0。|
|`458e40–458ed9`|注入层对象清零，动态标记与 enabled 置1，resource 指针写 `+0x38`；复制 layer2 的 stride `+0x3c` 与 banks；tint=`0xffff`。|
|`45b328–45b388`|INA enabled 层才分配对象；初始 tint=`0xffff`。四个 INA 原 enabled 均仅2/4，故其他层不是待补的资源。|
|`45b8d7–45b96c`|按 order0..7，每次扫描八层找首个匹配；在查找之后才检查对象/enabled/resource。动态层用 layer2 timeline；排序仍用目标层。不能用通常的稳定排序替代重复 order 语义。|
|`45b972–45ba46`|direction offset、rotation、banks 反射、stride、frame 解析。当前四类三层均 frame0、无mirror、flags32、aux全0。|
|`458f9b–458fbb`、`4550a5–4550af`|dir0 的 aux参与原点调整；当前均0。普通 blit 将 AN 的有符号 x/y 加至人物原点。|
|`45ba85–45bac5`|显式tint走着色 blitter；`0xffff`走普通无着色 blit；普通源像素覆盖目标，透明run不写入。|
|`45ac19–45ac58`、`454ca0–454d3b`|显示模式1先将原555普通AN变换到565：`(r5<<11)|(g5<<6)|b5`，绿低位不补1。其余模式保留555。|
|`4543e0/454610`|头发按源 B5 强度乘三个5位 tint 通道再整数除31；555/565分别打包。沿用T163的精确着色函数。|

构建每次核验17个完整源文件指纹、原24字节候选表、4个资源路径/格式常量和21个PE代码窗（T163已有11+本次10）。代码窗清单、长度与 SHA 存在工具常量及manifest，全部按PE section映射VA。

## 实际四类组合

每类顺序都是 **layer1 hb → layer2 he → layer4 hh**；layer1 的 timeline_layer=2。INA 原 layer1 未启用且没有文件名；不得将它误写成原 he 层。四类三层的 stride=46、banks=5，当前均取各AN首帧，源frame offset=4。

|type / 名称|body xy/wh|he xy/wh|hair xy/wh|组合 bounds / anchor|
|---|---|---|---|---|
|0 迪特|(-19,-59)/41×66|(-16,-88)/33×38|(-16,-88)/33×32|[-19,-88,22,7] / [19,88]|
|1 简|(-18,-59)/39×67|(-17,-82)/34×32|(-17,-82)/34×27|[-18,-82,21,8] / [18,82]|
|2 芬莉|(-22,-58)/43×63|(-15,-79)/27×31|(-15,-79)/27×47|[-22,-79,21,5] / [22,79]|
|3 波伊|(-23,-43)/46×50|(-19,-66)/38×31|(-13,-66)/26×31|[-23,-66,23,7] / [23,66]|

所有矩形取原AN并集，无裁透明边、居中、缩放或额外美术。alpha为0/255；null透明，word0是不透明黑。后层的不透明像素覆盖前层，透明像素保留前层。PNG转换各通道 `floor(channel*255/max)`，565绿 max63，因此31映射到62/63而非满绿。

新增八个AN源 SHA-256如下；四hg与四hh指纹见T163及manifest。

|文件|SHA-256|
|---|---|
|he000.an|`eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3`|
|hb000.an|`b3295a93eeb0978b8f2a9603e1041be04f982b43b9d3576c0935cb96e4e66337`|
|he100.an|`8820850bd9e472c0635c47002912783d30d8d07836aa1135871077ba01197b6e`|
|hb100.an|`6b892d4eff1627bc45a4dfe7c2fe05ee61beec55bd3c280a6447456c3dd5b132`|
|he200.an|`ad43f2a9fb0a06f811151d71874130ebb50fa9307dcac7d246eced2d942a6a2d`|
|hb200.an|`2b0cbdeb8547d1819239a2c5ff24953ddbc9db1b4a358f36ec050a9d8627dc9c`|
|he300.an|`fa8abd042d05e5f1c1facefe0f211afe276788c35601ce7868728a195a08552d`|
|hb300.an|`15683eadb3919731aa535946a6f08943870e97b2d5b60f21a9c5141513117af5`|

## 输出契约与边界

输出仅 `var/t169-creation-preview` 或其子目录。manifest `character-creation-preview.json` 的 profile=`1707-creation-figure-a0-d0-s0-v1`；包含12候选的 type/head/option/control_id、独立双模式图片路径、atlas裁片、bounds/anchor，以及每类型的三层 source hash、帧/时间轴/排序引用和全部产物hash。另有源word快照、build-report与138×380的两套图集。图集槽46×95仅为打包间距，消费应按各candidate.crop及anchor，不可把它当原控件尺寸。

失败先撤销旧manifest并写失败报告；无源/变源列出固定文件名，不补图。临时目录发布资产与报告，最后发布manifest。旧PNG不构成有效构建。默认unit导入和失败构建路径不需Pillow，只有通过全部源指纹与代码验证后才加载PIL。

在此 **action0/dir0/step0 原创建状态**，没有真正未解图层；0被原代码清除，3/5/6/7未分配，manifest显式记录inactive与空unresolved列表。这不表示其余动作/装备/状态全部支持。没有Windows运行画面、控件原位置/大小/屏幕裁剪/背景或显示模式证据；没有网页接线、实服、创建或保存验证。root后续可据manifest拣选生成web资源，须保留这些边界。
