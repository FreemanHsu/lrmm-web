# T034 · 原版地面核心、口袋核心与宠物头像

状态：**有限静态映射与源文件复验完成；未做实服或原版运行画面验收。** 2026-12-06，任务基线 `27a79ff`，交付时共享 HEAD 已为 `51dbb582e5cc993b7628dad90d8ba0b391708418`。本任务没有联网、登录、游戏操作、控制台、运行中进程访问或提交；只新增本报告、研究工具和交付单，参考图仅在独占 `var/t034`。共享代码、资产编译器和缓存未修改。

**地面核心与口袋20格使用 `it001.ina/an` 的种族核心图；宠物详情头像使用 `fi001.ina/an`。二者均不是 `mhNNN` 角色动画的缩略图。性别不是地面 variant。** 下文列号、记录偏移、action、step、frame 全部从0计数。

## 1. 六种资源的确切映射

`monster.sct` 列2是行走形象编号，列3是独立头像索引，列4是种族索引，列8为特殊效果编号（本任务只用是否为0判定着色分支）。SCT加载器每条记录0x34字节；0x425a45、0x425a5e、0x425a70、0x425adb分别写入表基址 `0x8a269a/9c/9e/aa`。

| resource | 名称 | 列2，仅作区分 | race 列4 | effect 列8 | 地面 variant0：it001 action2/frame | 地面 variant1：it001 action1/frame | 口袋格：it001 action0/frame | 详情头像：fi001 action0/step/frame |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 543 | 卡鲁昆 | 124 | 0 | 0 | 16 | 8 | 0 | 124 |
| 419 | 雪地狮 | 537 | 2 | 0 | 18 | 10 | 2 | 279 |
| 420 | 诡异木偶 | 539 | 6 | 0 | 22 | 14 | 6 | 284 |
| 1318 | 樱子 | 766 | 1 | 0 | 17 | 9 | 1 | 357 |
| 2034 | 异次元波伊 | 735 | 6 | 817 | 22 | 14 | 6 | 298 |
| 2035 | 异次元简 | 731 | 7 | 817 | 23 | 15 | 7 | 296 |

地面/口袋的 step 均为 race，direction=0，layer=0。543的头像索引恰好也等于角色形象编号124，这种巧合不能用于推广；419明确为 `fi001[279]`，不是 `mh537` 的首帧。420与2034同为race6，核心形状相同，着色分支不同。

`it001.ina` 2296字节，单方向、单启用层，三个action各8步；AN共24个非空帧。frame=`action*8+race`，strides[0]=24但方向0不加stride。`fi001.ina` 42454字节，action0共567步；AN567帧，所选六个frame均非空40×40，原始锚点(-20,-20)。不得沿用普通物品 `it000` 的direction1和十进制action/step拆分。

## 2. 地面核心调用链

| 原EXE位置 | 实际行为 |
|---|---|
| 0x4088d0 / 0x4088ef | 地面记录取10字节（opcode后的正文），拆 packed 的kind与ID。 |
| 0x408937–0x40897f | kind→对象+0x80，resource→+0x84，variant u16→+0x88；kind1选 `0x550f1c+4=0x550f20`。kind0另改索引2，不可共用其画法。 |
| 0x4247f9–0x424811 | `0x550f20`预载资源类别5、编号1。 |
| loader表0x45b72c，类别5→0x45b0e8 | 格式字符串0x51d290为`it%03d.ina`，因此是it001。 |
| 0x41b0da–0x41b0fa | `race=monster[resource].col4`写+0x3e(step)；`action=1+(variant==0)`写+0x40；方向+0x46先置0。 |
| 0x41b1ec–0x41b278 | 列8为0走普通INA绘制；非0走明确颜色绘制：variant非0取0x001f，否则调用0x4f88ab取随机值再模65535。 |
| 0x4089a6–0x4089ba | 初始地面逻辑像素x/y均减20；不能直接把图标居中到任意40×40框当原版世界定位。 |

地面variant1的普通核心使用灰色的action1原画，**没有额外红色着色**。口袋variant1的红色来自另一条调用链，不能反套地面。

## 3. 口袋格、详情头像、性别和颜色

口袋20格循环 `0x470722–0x47090f`：0..19，每行5个；内部宠物对象从`0x8973c0`开始，步长0x1f8，resource位于对象+0xe2。0x470751取resource，0x470758取`0x550f20`，0x470766取race，0x47080f或0x47084d调用帧选择器。四个参数为 **(layer=0, action=0, direction=0, step=race)**。格子上画的是种族核心，选中框另绘。

宠物详情 `0x470006–0x4700e3` 取`0x550f10`，查列3。0x4247a9–0x4247c1预载类别6、编号1；类别6→0x45b0f0→字符串0x51d284 `fi%03d.ina`，故头像为fi001。帧选择参数 **(0,0,0,col3)**。此处没有读取mh动画。

| 字段 | 服务端/原客户端映射 | 本任务确认的作用 |
|---|---|---|
| `67 record[29]` u8 | `SetSex@0x08092760`写内部+0x29；0x08095261–65写record+0x1d；0x41d483/496写客户端对象+0x140 | 性别，和图标variant独立。详情0x47015d–193选UI控件`0x70+sex`，隐藏`0x70+(sex xor 1)`。本任务不猜0/1对应的男女文案或控件图案。 |
| `67 record[30]` u8 | 内部+0x2a→record+0x1e→客户端对象+0x108；0x41d487/4a1 | 同地面variant，参与核心形状/着色；**不是sex，也不是数量**。业务状态名称仍保留unknown，不据颜色命名死亡、稀有或性别。 |
| `70 variant` u16 | 0x080d5660从核心+0x2a零扩展；0x408949–4e存地面+0x88 | 地面按零/非零分支。本编译契约先支持0、1；其他值明确unsupported。 |
| `67 record[91]` u8 | 0x08095314–18内部+0x52→record+0x5b；0x41d4b3/4cb→客户端对象+0x125 | 口袋variant0且该值>0时强制0x73c0着色，优先于列8随机色；未定业务名称。详情头像的所读分支不采用它。 |

历史fixture的三只543分别sex=`0,1,0`，variant和record91全部0。因此三者口袋主格都取it001 frame0，头像都取fi001 frame124；不能按sex替换成action1/2。1318、2035、2034分别sex=`0,1,1`，variant/record91同样0。这些是既有入图记录，不是本轮新拾取证明。

颜色选择精确如下（`E`表示SCT列8非0，`A`表示record91>0）：

| 场景 | variant0 | variant1 |
|---|---|---|
| 地面 | E：随机16位色；否则源像素 | E：0x001f；否则action1源像素 |
| 口袋20格 | A：0x73c0；否则E：随机色；否则源像素 | E：0x001f；否则0x7c00 |
| 详情头像 | E：随机色；否则源像素 | E：0x001f；否则0x7c00 |

地面0x41b210、口袋0x4707e0、详情0x47009f每次进入对应绘制分支均调用0x4f88ab，随后有符号除65535取余数；不是由resource、sex或服务器直接给一个固定RGB值。本报告用`rand()%65535`表示这条数据流，不声称复刻客户端全局随机数序列或视觉闪烁频率。

0x456cd0是显式颜色blit。RGB555输出分支0x456f70–0x456ff6取**源像素低5位**为强度`I`，把颜色字拆为`R=tint>>10, G=(tint>>5)&31, B=tint&31`，各分量算`floor(I*component/31)`后拼回。0x7c00为红、0x001f为蓝，0x73c0为黄绿色。不是CSS半透明覆盖，也不是源RGB逐通道乘色。原程序另有RGB565输出分支，已读但本工具只示范RGB555；随机值可能含bit15，原代码高位R并不先mask31，不能擅自丢弃。图标编译应保留源RGB555/强度信息，不能只存一次着色后的PNG。

## 4. 永久证据与复验

`tools/research_core_icons.py` 内嵌归档含 **20段机器码，共1583字节**，相邻反汇编原文、PE loader表和资源格式串、六行完整解密SCT、24个it001与6个fi001引用的INA原始头/步记录、AN偏移/原始帧头/像素payload SHA。这些都保存在指定工具文件里，默认不依赖旧工程或临时反汇编文件。默认还校验仓库历史fixture SHA并只输出六条非认证图标相关字段。

关键可直接审阅的锚点：

| 源/VA | 原始机器码hex | 意义 |
|---|---|---|
| client 0x0041b0da | `6bc034660fb6809e268a006689413e33c0663991880000000f94c04066894140c3` | kind1按race选step，variant==0→action2，否则1。 |
| server 0x08095261 | `0fb6462988431d0fb6462a88431e` | sex与variant落入相邻但不同的record29/30。 |
| client loader类别5/6 | 表项`e8b04500 f0b04500` | itNNN/fiNNN分别处理。完整表已归档。 |

默认archive-only PASS只证明归档内部索引/机器码锚点和历史fixture一致，不冒充原二进制重新认证。显式full-source模式重新读取9个命名源，重算全文件SHA、PE/ELF VA字节、反汇编摘录、SCT六行、INA索引、AN像素payload/边界，与永久归档逐项相等才PASS。全过程不导入有配置读取/建目录副作用的`decode.py`或`build_gameplay_assets.py`；不加载游戏程序、不联网、不写共享缓存。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_core_icons.py
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tools/research_core_icons.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' \
  --client-asm /Users/jun/Documents/lrmm/resource-lab/research/client-disassembly.txt \
  --server /private/tmp/lrmm-growth.eTFN7n/ZoneServer \
  --server-asm /private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm \
  --export-reference
```

两个模式本次均exit0；full-source同时完整检查30个选定非空帧的普通AN scanline像素范围。参考图`var/t034/core-icons-reference.png`已目视检查，展示由已证映射直接取出的原生尺寸源帧；图中明确注明**未应用动态/特殊着色，不是原版运行截图**。它仅用于索引审查，不是可直接发布的网页atlas；缺失该可选图不影响归档复验。

| 源文件 | SHA-256 |
|---|---|
| MixMaster.exe | `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a` |
| client-disassembly.txt | `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` |
| ZoneServer | `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb` |
| ZoneServer.asm | `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea` |
| monster.sct | `accda570e641c49c31c520dc2965e8d2e5bb0f60cb4b913b0aeee68085ea2820` |
| it001.ina | `623033560ad7a356a51d9e5e3777bd6c7837cebe6705e72391f9f5216b91a42e` |
| it001.an | `715749c85b123770b2dfe8c704948cd0a694d974703e17c1d8143b6b1c52787d` |
| fi001.ina | `3aebaf8884bb95197eb94838c34873170dcccc7aa65193ac3e21d016f1e7439e` |
| fi001.an | `9302dbf75b97fffd69be6741c87969d6d0d7ab98ffc520860c3fbd939f5f2bb9` |

## 5. 后续编译器最小契约和缺失清单

1. 分开`ground_core`、`pocket_core`、`pet_portrait`三个用途；输入resource、variant、原始sex字段和record91，查本表；输出source/action/step/direction/layer/frame、原AN尺寸/锚点、颜色规则。禁止用mh角色帧替代，禁止把sex当variant，禁止用item图标路径解释kind1。
2. 最小可先覆盖543/419/420/1318、variant0、record91=0的原色核心与头像；variant1可按表独立生成/运行时着色。2034/2035需要运行时随机着色，若只提供底图必须明确未完成；不能固定某张随机色PNG冒充原版一致。
3. 原UI格子和详情头像既有直接帧blit，地面有INA绘制及逻辑坐标偏移，两者定位不应混用；保存AN锚点及原尺寸，后续编译时单独核对目标画布定位。参考图只显示像素矩形，没有宣称复现定位。
4. sex0/1的男女名称、性别徽标美术、variant业务名称、record91业务名称仍缺独立证据。它们不妨碍本次帧选择及着色分支确定，但不得在产品文案中猜测。
5. 随机色全局序列/节奏、RGB565屏幕输出、原版窗口实际颜色和像素位置、网页适配/缩放尚未验收。尚无本任务的真实新核心拾取样本；本报告不能替代主agent自然战斗与持久化验收。
6. 当前`tools/build_gameplay_assets.py`只导出it000物品和mh演员，没有此三用途契约。本任务按授权不修改它；后续实现必须先保留此独立资源关系和动态着色缺口，再做网页视觉核对。
