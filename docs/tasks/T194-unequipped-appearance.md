# T194 · 未装备普通 type0 的条件外观与头发染色纠正

2026-12-07；状态：静态研究完成，待 root 独立验收；分派基线 `4e08ee6`（未运行 Git 核验）。仅写本文件与 `tools/research_unequipped_appearance.py`，没有修改生产代码或旧报告。

**原版普通 type0 在武器字段=0、铠甲字段=0时，用 `hg000.ina` 的 layer1=`hb000.an`、layer2=`he000.an`、layer4=`hh000.an`，关闭武器 layer0/5。8569 染色目标是 layer4 头发，而不是 layer1 身体。** 这是真实原文件静态分支及资源结构结论，不是新角色 `1707120701` 已经没有装备的证明。其尚未进入 Zone，本任务没有游戏、HTTP、SQL、Chrome、进程、配置或缓存操作；未读 `system.dat`、未知旧目录或任意二进制。

## 条件及资源映射

必须先证明进入普通人物路径：基础对象/动画存在、没有其他外观装备使 `0x418a50` 选择变身或隐形分支。该函数会按铠甲对象 `+6`、附加字段 `+0xc/+0xe` 顺序考虑 item 图像；不能只凭 slot1/3 空就宣称全部外观状态已知。`+0x14=1` 在 `0x418b90` 转到变身路径；`+0x14=2/3` 涉及已知隐形条件，仍不纳入本任务普通可见人物结论。

|层|未装备普通 type0 来源|时间轴 / stride / banks|颜色与方向|
|---|---|---|---|
|0、5|不绑定武器|不绘制|所有8方向均关闭|
|1|`hb000.an`|继承 layer2 / 46 / 5|未施加 head8569；所有8方向|
|2|`he000.an`|layer2 / 46 / 5|未施加 head8569；所有8方向|
|4|`hh000.an`|layer4 / 46 / 5|head8569；所有8方向|

动态 layer1 的帧号、rotation、flags 来自 layer2，但排序位置来自目标 layer1。`hg000.ina` 原本仅启用 layer2/4；仅将 hb 文件名填入原禁用层而不继承时间轴会漏画。方向/镜像沿原 INA，镜像源锚点需 `x'=-x-width`。本资源三个可见层的 order 分别固定1/2/4，但实现仍应读取目标层 order，不扩大为其他资源的固定排序契约。

### 零武器与默认身体的直接分支

|VA|原指令或运算|推论|
|---|---|---|
|`418bab–418bbf`；`418bf4–418bfd`|按方向选择分支，但两边均调用 `458ee0(0)`、`458ee0(5)`|先清两层，不保留上一人物武器|
|`418bc4–418bcb`；`418c02–418c09`|读人物 word `+4`，`test ax,ax; jle 418c37`|武器0在读 item 表之前跳过绑定；此处是有符号判断，不借机支持异常高位ID|
|`418bd6–418bde`；`418c14–418c1c`|已存在武器的 image_number=0也跳过|不等同于缺失 item 表行，也不能在网页把未知物品当0|
|`418c37–418c51`|清 layer1；启用 layer2/4|恢复普通身体基础层|
|`418c56–418c5d`|读人物 word `+6`，`test ax,ax; jbe 418cee`|铠甲0直接走默认身体，未查 item[0]|
|`418cee–418cfd`|取 `[550278 + type*80]`|每type20个指针，取该type第0个body|
|`424538–424569`；字符串 `51bf00`|循环序号0..19，格式 `hb%d%02d`|type0第0个是 `hb000`|
|`418cfe–418d02`|`push 1; call 458e40`|默认body注入 layer1|
|`458e5e`、`458ea3–458eb4`、`458ecf–458ed2`|目标指针表 `+0x40+layer*4`；复制layer2 stride/banks；颜色初设 `ffff`|body保持无显式染色的默认参数|
|`45b900–45b96c`|按目标layer order；动态层标志为真时取 timeline2，检查帧与flags|默认body与已装备body共享动态帧机制|

已有普通铠甲 `item_type=1 && image_number!=0` 仍在 `418c72–418c92` 取 `hb{type}{m}`；`item_type=5 && m!=0` 关闭layer2/4再换body，不纳入普通未装备支持。其他落到 `418cdc` 的路径也会选第0body，这是原版条件回退，不授权把未知/损坏/未同步的网页状态视为“未装备”。武器图号非零按 `m-1`、方向0层5/其他层0的既有契约未变。

## 关键纠正：+0x50 是 layer4，不是 layer1

世界与创建页取得同一类型动画指针后，使用相同指针表：

```text
00458e5e  8b449e40    mov eax, dword ptr [esi + ebx*4 + 0x40]
0045b924  8b44ae40    mov eax, dword ptr [esi + ebp*4 + 0x40]

00418d07  8b4e50      mov ecx, dword ptr [esi + 0x50]
00418d0a              mov dx, word ptr [edi + 0x10]
00418d0e              mov word ptr [ecx + 0x40], dx
00418d12              mov eax, dword ptr [esi + 0x50]
00418d15              mov byte ptr [eax + 2], 0

004932cd  8b4e50      mov ecx, dword ptr [esi + 0x50]
004932d0              mov dx, word ptr [0xd25a86]
004932d7              mov word ptr [ecx + 0x40], dx
```

指针表基址为动画 `+0x40`，每层4字节，故 `(+0x50 - +0x40) / 4 = 4`；layer1应是 `+0x44`。`418d07` 的 esi 在 `418b9b–418ba0` 来自基础人物资源对象 `+0x28`，并直接作为 `458e40` 的 this，期间没有指针基址调整。创建页 `4932b4–4932bd` 同样取得这个动画。原 INA 第4层名为 `hh000`，这一结论不依赖可视猜测或变量命名。

`418d07` 位于普通分支默认/普通/类型5铠甲绑定汇合点之后，没有按“未装备”另选染色层；因此这个错层问题也影响旧的已装备普通 type0 组合，不能只为新角色修正。`418d15` 还把该头发层 byte+2置0；本任务保留这个原状态变化，不把它称为身体标志。

旧结论与新证据的准确对应：

|现存位置|现存结论 / 行为|T194判定|
|---|---|---|
|`docs/research/appearance-mapping.md:57`|把 `418d07` 称为“本体层”|指针层号解释错误，实际layer4|
|`docs/research/effect-timing.md:67`|把同一写入称为“本体动态层”|沿用了错层解释；颜色算术不因此自动无效|
|`docs/tasks/T012-avatar-tint-delivery.md:11`|明确仅染layer1，layer4原色|与原指针运算矛盾；旧测试通过仅证明实现符合当时错误契约|
|`tools/build_avatar.py:155`、`:184`|从body资源生成 tinted_body，`if layer == 1`才染色|生产错层，需要root独立源审及后续修改|
|`docs/research/character-head-assets.md:18`|创建页 `[esi+0x50]` 为layer4|与本次世界分支和通用指针表一致|
|`tools/build_character_creation_preview.py` 的 `creation_mapping/compose`|只染layer4|其单帧结论不能单独证明世界所有动作；本次补齐世界调用和全部资源引用|

8569=`0x2179`，RGB555输入通道 `(8,11,25)`，普通精灵显式染色用原word低5位强度，通道 `floor(tC * I / 31)`；RGB565打包 `(R<<11)|(G<<6)|B`，RGB555打包 `(R<<10)|(G<<5)|B`。这些算术沿T010/T163既有固定绘制窗口；本次新增的是**实际世界目标层的纠正**。`ffff` 是该层无显式染色哨兵，透明skip仍透明，有记录word0仍不透明。实际Windows显示格式、未染色层的格式转换与完整画面像素一致性不在本次验证内，不能把T012旧body染色图当正确参照。

## 全动作与8方向的有限离线验证

`python3 -B tools/research_unequipped_appearance.py` 已执行 exit0。脚本仅导入无副作用 `ina.parse_ina_bytes`，使用独立AN/RLE校验和帧选择算式，不导入会读取配置/创建目录的 build_avatar/decode，不生成图片或缓存。

- 固定五个原文件全部匹配既知SHA；严格解析3个AN各230帧，共690帧，核全部普通RLE行宽/行数/数据边界/EOF。
- 9动作×8方向=72个clip条件组合；每层1224引用，共3672；每层索引范围0..224，197个不同源帧，495次镜像引用。全部引用合法且有不透明像素；没有缺帧、空帧或跳过。
- 9动作每方向步数：`0:15, 1:24, 2:18, 3:20, 4:18, 5:1, 6:19, 7:21, 8:17`。每个可见timeline辅助偏移均为 `[0,0,0]`。
- 用户关心的action0/1/2分别每层120/192/144引用，合计三个图层1368引用，均覆盖方向0..7。其余动作同样完成结构检查；不凭动作ID猜所有服务器状态语义或实时速度。
- 没有合成像素图集、裁切边界验收、浏览器展示或Windows对照。结构完整不是最终视觉验收。

复验原指令摘录：

```sh
python3 -B tools/research_unequipped_appearance.py
python3 -B tools/research_unequipped_appearance.py --excerpts
```

第二条也已exit0，返回8固定窗口的1442字节原hex和474行ASM；默认只输出窗口元数据与资源结果。工具没有任意路径、地址、扫描或输出文件参数。

## 固定窗口与源指纹

所有地址是PE VA、结束地址exclusive；工具从PE section换算原文件偏移，并额外核四条指针索引指令的原字节，不把VA直接当偏移。

|VA区间|原文件起始偏移|SHA-256|
|---|---|---|
|418a50–418b7d|18a50|`2b015cf17c2ea3adf8c1baf5a048f2b143cffb7a52e2fd8abd0e3ef7ff9bf3c1`|
|418b80–418d1b|18b80|`b60edc0501b0dc3d57c2f55d554532e35530c62f3629f8098064953a6f46ea81`|
|4244b0–42457e|244b0|`ffd111dd860e607e6989f2c5a66251efa7194a969171db2f2761c1c60ccc04d1`|
|458e40–458eda|58e40|`74f49efa0dc255fe6d4eff1b59fb2bb814771c2046d25eab22dbf65facb0bbe0`|
|458ee0–458f34|58ee0|`e2445166969ddac899b8b6c0b50cf9074ddb56bbd88ed05abdb31b1b97582e3c`|
|45b900–45b972|5b900|`e6648013000e8522e89ae06f15a3fe288bda248af038d63206e788bb731ca14d`|
|4932a5–493326|932a5|`0188fd8771b42cddd0f2b269278956e1cec90bd4e381f59a988b2059f63a5706`|
|45ba85–45bab0|5ba85|`464baa71ada44539e8ada18fc9876feca76d6f5885c8fb6d19fbfd8af906c54c`|

原根：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端`；ASM唯一来源：`/Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt`。

|源|SHA-256|
|---|---|
|MixMaster.exe|`666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`|
|client-disassembly.txt|`baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e`|
|data/sprite/hg000.ina|`74dcc73d1018e4aab721c11658884b0132ac4e6fe229131e312e893996d70e6a`|
|data/sprite/hb000.an|`b3295a93eeb0978b8f2a9603e1041be04f982b43b9d3576c0935cb96e4e66337`|
|data/sprite/he000.an|`eb5fd77ac1fcb47d1a565fd7790cd2c62b06ee9d73d071c0c1286adbd7066bd3`|
|data/sprite/hh000.an|`2614e00acc4ef4153492d62cba0643b80faf4c416154d8aa0dab399ab7e63417`|

## 可实施范围与仍需证据

后续可单独支持“已完成权威装备快照并明确slot1/3缺席”的普通type0组合，空武器不读hw、不读item[0]；空铠甲明确选hb000。部分空槽组合也有以上分支依据，但本次未构建/渲染混合组合。未知item、未完成快照或未知特殊外观必须继续明确unsupported，不能将 `None`、缺字段、0物品和真实空槽混为一谈。新缓存契约还须包含空装备身份、类型、颜色及修正后的渲染版本，避免复用旧错层缓存。

`build_avatar._equipment` 仍只接受非零普通装备，本次没有放宽；也没有把研究结果伪装成新角色可用缓存。下一实现至少需要独立原word像素验证头发染色且body保持对应无染色格式、实际缺装备映射、所有clip合成/锚点边界和旧组合回归。root应复核后再修复公共契约和生产代码，历史报告保留原事实并新增纠正引用。

新角色初始装备/金币/宠物/技能、实际世界head/color、外观效果ID、特殊装备优先级、隐形/变身/坐骑、实时速度与显示格式仍无本任务实证。SQL出生配置bonus item=0只说明配置值，不证明首次Zone全量装备为空；本研究没有将这些缺口标成已验证。
