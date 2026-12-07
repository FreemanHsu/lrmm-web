# T288 — marked 地图物件绘制调用链有限研究

2026-12-07；root 分派，接收主库基线 `11fd96f`，配合隔离树 T286。完成限定研究，待 root 验收。已读 T284、T281、T283、native-behavior、effect-format、effect.py、effects.js、world-player.js drawObject、build_world.py 和 INA resolve；未发现适用 AGENTS.md。

**结论：实际 228 图的 marked 对象全部无 fade、无 mirror；T286 的正常非镜像 RGB565 子集足以处理这些组合。透明入口虽接收 128，但 marked 分支不把它传给像素函数；因此原版 marked 不额外应用 128/255 混合。原生镜像函数存在，但本批无镜像样本，不据静态函数存在扩大生产支持。**

本任务仅新增独立工具、测试、有限 fixture、本文及 `var/t288-*`。未修改生产 renderer、build_world、effect、公共文档、Git 或原目录；未访问 HTTP/SQL/实服/控制台/凭据、执行原程序、管理进程、生成图片或缓存。报告不代表 Windows 视觉、浏览器画面、地图启用或真实入图验收。

## 实际组合及优先级

重新读取实际 `data/map/` 直属 228 个 XMP，全部 138,377 个对象经现有 parse_map；仅进一步读取 T284 四份固定 SHA 的 AN，以及四份固定 SHA 的 INA。没有扫描未知资源或使用 MAPS 当地图清单。完整 JSON 保存全部 XMP SHA 和每个 marked 对象 map/id/action/step/direction/frame/mirror/fade/category，避免分组丢失身份。

| 资源 | 对象数 | 关联图数 | fade_enabled=true | mirror=true |
|---|---:|---:|---:|---:|
| ob881 | 97 | 8 | 0 | 0 |
| ob900 | 220 | 41 | 0 | 0 |
| ob901 | 497 | 65 | 0 | 0 |
| ob902 | 749 | 64 | 0 | 0 |
| 去重合计 | 1,563 | 73 | 0 | 0 |

合计 178 初始引用组；类别 0/1/2 分别 226/1,245/92 对象。四 INA 均 570 字节、仅 enabled layer0、directions=1、banks全部0、action0仅一个step，解析帧均0。因此本批不仅初始帧无镜像，其四 INA 声明动作空间也没有其它 step/direction/mirror 组合。不能推论其它资源或未来动态替换永远不镜像。

优先级：先验收前三份资源的 814 个正常稀疏绘制对象，再验收 ob902 的 749 个明确零写入对象。淡化与镜像没有当前数据需求，可以继续显式拒绝；不为不存在的组合阻塞 T286，也不静默把它们当普通全透明 PNG。

INA SHA-256（AN 沿用 T284 四个固定身份，fixture 同时记录）：

| 资源 | INA SHA-256 |
|---|---|
| ob881 | `32211f137b7c47da35f002ecba04c5e512ce8af99246cb46789d8cbf786ea953` |
| ob900 | `f66d9c0108726c47ed3b979158095d572c1ba20bfb414bcbe19176472a80d3be` |
| ob901 | `b760e60e54105b6692ca8cca35a804ae31259b8c8cbd2cc74b53d7c004d7af49` |
| ob902 | `c86f804d3ebaba271e7247207fd721258817f26af6f9a6bd4353a8497dd54970` |

## 原版调用链与 alpha 参数

依据当前原 1707 `MixMaster.exe` SHA `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；旧反汇编 SHA `baf6da4632682219be218b9c93bc0eec3509d4d57eb50c6ababb8c4647518f0e` 仅提供对应指令文本。先核完整源身份，再通过 PE 节表提取固定窗口。fixture 保留原机器码、VA 和窗口 SHA，绝非重新运行原 EXE。

1. `41b370..41b446`：基础可见性检查通过、对象 `+3C!=0` 时，取当前图像偏移和宽度，对本地主角脚底做四个严格不等式检查；符合写 `+80=128`，否则 `255`。这是已有 native-behavior 的触发规则，本任务复核了原字节，未扩大到宠物或实际非透明像素检测。
2. `41b4c0..41b54e`：对象有效且可见后，`+80<255` 进入 `45bb40(x,y,action,direction,step,alpha)`，正常为 `45b870(x,y,action,direction,step)`。此处 x/y 已减相机；INA helper 还可处理层位移，低层像素函数参数不能未经核对就等同原始对象坐标。
3. 正常入口 `45ba5a..45ba83`：读取 **AN 整体 byte0 marked 标志**；marked 时按 INA 反射结果，非镜像调用 `456050(x,y,frame)`，镜像调用 `456460(x,y,frame)`。普通分支另走普通图像/颜色处理，不消费 marked 的三字节记录。
4. 透明入口 `45bd1f..45bd48`：同样读取 AN marked 标志，同样只 push frame/y/x 调用上述两个函数。`45bd4c` 才在**普通分支**读取调用方 alpha；普通非镜像/镜像分别为 `4552a0`/`455680`。marked 分支提前跳到 `45bd67`，完全绕过这个参数读取。

因此不是“先混合 marked，再把结果按 128/255 合成一次”，也不是“keep 再乘 alpha”。对于已核 marked 分支，透明入口与正常入口使用相同像素函数。若未来另行接入 fade，应保留触发状态和选入口事实，同时避免为 marked 添加 Canvas globalAlpha；此次只报告证据，未要求 T286 放开 fade。

## RGB565 写入公式及镜像边界

`45ab5d..45ac80` 重核 marked loader 与显示模式分流；`454d40..454e05` 保留 keep，磁盘 RGB555 贡献转换为 `(R5<<11)|(G5<<6)|B5`。RGB565 分支分别在 `456050`、`456460`，每个记录像素对各通道：

```text
s = RGB555 源贡献的 5 位通道
d = 目标 RGB565 的 5 位通道（R>>11、G>>6、B；绿色最低位丢弃）
k = 原 keep（四样本均 0..29）
out5 = s + floor(d*k/30)
out565 = (outR<<11) | (outG<<6) | outB
```

源贡献不再乘 alpha。skip 不写目标；有记录黑色仍写入混合。保留 T284 对每个 source/keep 在任意目标下不溢出31的验证，不新增推测饱和规则。测试对全部32×30个目标/keep组合模拟 signed multiply-high 除30与后续移位，再核对现有 `effect.blend_rgb565`，并非以 Canvas 输出充当原版像素证据。

反射由 INA 的 direction/offset/rotation/banks 路径生成，不是 XMP 的独立 mirror 位。正常路径 `45ba04..45ba26` 与透明路径 `45bcc9..45bceb` 均可设置反射标记；两条路径都支持分派到 marked 镜像函数。

有限低层定位结论：令 `(X,Y)` 为**已到像素函数的参数**，帧 anchor 为 `(ax,ay)`，原记录像素坐标 `(px,py)`。非镜像写 `(X+ax+px,Y+ay+py)`；镜像 `45648a..45649c` 从 `X-ax` 起步，skip 向左，`45666d..456684` 每次先写当前像素再减2字节，故写 `(X-ax-px,Y+ay+py)`。EOL 使用记录中的 row_width 恢复下一行。这个低层镜像结果与惯常 `dx=-ax-width` 后翻转图像得到的 `X-ax-1-px` **差1像素**；不能顺手复用现有普通 atlas 翻转假定。未做完整 INA 层位移、裁剪、镜像 fade 触发矩形或 Windows 镜像画面对照，因此镜像仍不授予生产验收。

## ob902 的 0×0、零记录

原 ob902 仍为单 marked 帧：anchor=(-256,-128)、width=height=0、payload长度2、记录数0；不是 `0x7530` 空标记，也不是缺文件或构建器补的像素。loader 并未因0宽高改写成1×1。

两个 marked 函数都先做指针/位置边界检查；在到达 RGB565 记录路径时，`456124` 与 `456534` 检查记录数，0直接跳到 `456443` / `45683f` 成功尾声，没有任何像素写入。若此前裁剪拒绝同样不写像素，但返回值可不同，不能笼统断言所有位置都返回成功。零宽度也无法满足淡化判定的严格左右界。以上只证明绘制零写入，不解释 ob902 的业务、碰撞、事件或地图用途。

## 有限窗口、工具与复验

10窗口总共2,739原字节（所有右端不含）：

| VA | 范围意义 |
|---|---|
| 41b370–41b446 | 淡化触发、128/255赋值 |
| 41b4c0–41b54e | 地图正常/透明入口 |
| 45b972–45bac5 | 正常方向/镜像/marked分流 |
| 45bc37–45bd67 | 透明方向/镜像/marked分流、普通alpha传递 |
| 456050–4562b8 | 非镜像边界与RGB565稀疏写入 |
| 456443–45644f | 零记录成功尾声 |
| 456460–4566c4 | 镜像边界与RGB565稀疏写入 |
| 45683f–45684b | 镜像零记录成功尾声 |
| 454d40–454e05 | marked颜色转换器 |
| 45ab5d–45ac80 | marked容器读取与颜色转换分流 |

`native-windows.json` SHA：`4993b05050ba42d8c6404cee0987416fc02080537e6e6f5e19e4c452e5eb67f1`。`inventory-summary.json` 是本次精选结果，完整对象及地图身份列表在 var 报告。默认 unit 只依赖有限 fixture 与合成字节，不要求原资源。

```sh
python3 -B -m unittest discover -s tests/unit -p test_marked_map_draw.py -v
python3 -B tools/research_marked_map_draw.py \
  --client-root '/Users/jun/Documents/lrmm/client-test/猎人mm客户端' --verify-exe
```

13项通过，日志 `var/t288-marked-map-draw-unit-02.txt`；覆盖固定窗口完整性、真实相对call目标、alpha仅普通分支读取、零记录跳转、镜像先写后退、960组除30公式、变更源身份拒绝、合成fade/mirror真值、对象身份/分组、多层/帧越界/截断/symlink拒绝，以及import不读源或mkdir。合成mirror=true测试仅保证盘点不会硬编码假值，不充当原资源镜像验收。

两次 CLI 报告 `var/t288-marked-map-draw-01.json` / `-02.json` 均439,459字节，逐字节相同，SHA `f05edc3197e5d04ba780e269927426dcdee31e1aa4cfc1272204f76c232f03c0`。工具仅stdout输出，不提供任意输出路径；来源路径逐组件拒绝symlink、每文件上限16MiB、最多512张地图，固定四INA/AN及EXE身份变化即拒绝。地图本身逐份记SHA，不将当前文件存在解释成服务器启用。

未核边界：RGB555运行分支、其它AN/混合marked容器、未知source/keep溢出、动态换动作、完整镜像坐标链及裁剪、原Windows画面和浏览器视觉。T286仍可限定4固定SHA、非镜像、fade未启用与显式零写入profile；本任务不放宽生产接入权限。

交付后停止写入，待 root 审查。

root验收：独立原EXE10窗口及实际228图/四AN+INA复跑，13 tests通过；报告439459B/SHA与agent最终报告相同f05edc3197e5d04ba780e269927426dcdee31e1aa4cfc1272204f76c232f03c0（var/t288-root-marked-map-draw-01.json）。已将1563对象无fade/mirror事实协调给T286；接受限定静态路径/实际资源组合，不授予镜像或Windows视觉验收。
