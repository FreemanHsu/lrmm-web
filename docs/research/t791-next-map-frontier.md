# T791：113 伊斯凯森林的最小地图接入

2026-12-09，任务基线30eef2f；共享主线读取时HEAD为e605abe。本任务交付离线结构可实施结论，不是新图完整验收。只写本报告、`tools/research_next_map_frontier.py`、T791任务记录和`var/t791-research`；没有实服、SQL、Chrome、配置、共享缓存、公共注册或提交操作。

## 唯一实施候选

**新增113「伊斯凯森林」，以已支持111的普通北出口往返为交付入口。** 111已有真实到达/移动历史，T085已恢复普通出口机制，T088已核对111–114六条现服出口；无需重新研究NPC传送、付费或任务分支，也无需先导出114。T791重读原gate固定成员和113原资源后，没有发现要求新解析器的结构缺口。

| 方向 | 原gate行（MYD偏移） | 源触发格 | 目的区域（含端点） |
|---|---|---|---|
| 111→113 | 891：111/151→113/151 | attr151，x159..173/y21..25，75格、channel0可走75格 | 113 layer151：x117..129/y224..229 |
| 113→111 | 909：113/151→111/151 | attr151，x117..130/y230..234，70格、channel0可走65格 | 111 layer151：x160..173/y26..30 |

源包围框不是任意可点击的全矩形；按实际flags、动态阻挡和本次服务器位置规划，实际到达点以新66为准。上述数据不是当前角色坐标。地图名来自原map.sct第88行/offset2568：`113 伊斯凯森林 45 228 8 0 0 0`。

原普通出口处理以源格属性匹配启用gate，再交给目标图/layer；该处理函数没有扣金币/减物品调用。依据复用[T085](return-to-ordinary-shop.md)中`ClientMoveZone@080d44d0`、`080d4514..4541`和`080d45b2..45cf`、`GetRandomLayerXY@080cf3f0`有限定位，不重新反汇编。**没有证据要求这条111↔113边先做付费或任务操作**，但尚未做113真实进入，不能把静态普通出口提升为全部当前进入条件已验。T088历史当前服数字证据SHA本轮复核仍为`1e253a9eeb8c865628a45cf8f658470f9a10e08861c44bf3a1503947ff3d53bc`，不把2026-12-06观察冒充本轮实服检查。

113另有attr152→114/layer101（offset918），本批不沿此前进。113的NPC300/type51历史位置(63,41)来自T088；其quest54包含116/254及任务调用，完整条件未审，本批不开放业务。NPC/怪物原外观和战斗覆盖单列欠项，不把地图地面可玩称为全部地图内容完成。

## 已导出地图普通出口的有限检查

只读取固定原s_gate.frm/MYD，共140行；下表完整列出任务指定八图的17条有向普通出口。没有扩展全地图盘点。

| 源图 | attr→目标图/layer（MYD偏移） |
|---|---|
| 003 | 101→017/102(27)，102→006/103(36)，103→057/101(45) |
| 017 | 101→059/102(135)，102→003/101(144)，103→161/102(153) |
| 023 | 101→059/101(180)，102→014/103(189)，103→014/102(198)，104→006/101(207) |
| 057 | 101→003/103(432)，102→160/101(441) |
| 059 | 101→023/101(450)，102→017/101(459) |
| 111 | 152→112/101(882)，151→113/151(891) |
| 112 | 101→111/152(900) |
| 130 | 无，复用T199的NPC进出边界 |

006/014/160/161仅记录为其它前沿，未调查资源或条件。113已满足邻接既有真实路线、双向普通gate和现有解析格式三个选择条件，没有必要继续比较所有候选。

## 113原资源与缺口

XMP为380999B，header0、256×256、tile12/second0，5名字、1562对象；tail offset380897，102B=1计数+10×10B区域+背景0，无suffix。区域标签重复1/2须保留原顺序，不能去重；其余为254、151、152、110。完整ordered_regions及可直接加入manifest的`map113_manifest_spec`见可复现JSON。

| 原对象资源 | 对象数 | AN帧 | 实际初始纹理 |
|---|---:|---:|---:|
| ob043 | 4 | 32 | 2 |
| ob256 | 799 | 48 | 48 |
| ob257 | 1 | 24 | 1 |
| ob258 | 694 | 18 | 9 |
| ob259 | 64 | 44 | 17 |

全部5组INA严格解析通过，enabled为单层0；AN容器无marked格式，1562个原action/step/direction解析后的初始frame均在界内、没有引用空帧，绘制category均在0/1/2。共77初始纹理。ob257/259是八图尚未使用的原对象资源，但沿同一普通解析路径，不需专用代码。12.tile与已支持112共用，帧数272，113全部ground索引在范围内。本任务只做tile头/索引和AN容器检查，**未重做RLE/像素导出验证**，此项随实施一次完成。

缺口只有113尚未注册、导出和正常加载；原XMP、地砖、对象及region源文件均齐全，无缺源或特殊tail/second-layer解释阻塞。保持既有对象初始帧限制，不为这张图单独发明动画时钟或碰撞例外。

## 最小实施文件与交付顺序

1. 独立实现修改`tools/build_world.py:MAPS`新增113/原名，采用既有nearest-center-clear-3x3离线preview政策；`tools/map-registered-regions.json`添加JSON给出的原spec，`tools/map_registered_regions.py`增加113并同步manifest SHA。`build_playable_maps.py`、`build_preview.py`已遍历MAPS，无需复制解析器或增加新构建分支。
2. 使用现有`build_playable_maps.py --map 113 --output-dir <隔离目录>`产出五文件：world.json、world-data.js、world-validation.json、ground-atlas.png、objects-atlas.png。一次核对全网格/原初始对象引用/区域及新图像素；只做相关注册、严格来源和共用消费端回归。必要的manifest精确集合测试更新须保留旧八图spec断言，不以放宽守卫换通过。
3. root统一更新`gateway/map_collision.py:MANIFEST_SHA256`、`web/map-collision.js`地图白名单，以及`web/index.html`正常资源入口和离线选择；现有通用服务器切图继续复用。新manifest全局SHA意味着旧八图region provenance也要同步重建或按既有流程更新，不能只放入113五文件，否则严格消费端会拒绝旧图。root统一维护主缓存和assets-manifest。
4. 实际验证从当次权威位置出发，进入111后走普通出口，记录B0/B1/66与113实际位置；113一次正常移动取得服务器反馈；刷新/断线恢复后仍在实际113且资产无异常；再走南出口返回111。未知/不支持的114与NPC300分支不用于完成本批。存在当前任务冲突或危险实体时由root择安全时机，不用静态空图推断实服安全。

玩家入口是111北侧普通出口；可用结果是113原地面/物件/区域加载、服务器权威移动及可逆返回。验收欠项单列：新图拒绝/特殊进入条件若有、113实体外观与业务、114/116后续、对象完整动画/动态碰撞/Windows像素时序；不阻塞已经具体化的113基础实施。

## 来源指纹与复现

原目录只读：`/Users/jun/Documents/lrmm/client-test/猎人mm客户端/data`；gate仅读`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`内固定静态成员，未挂载/启库/读账号表。

| 来源 | SHA256 |
|---|---|
| s_gate.frm | `46c8b52321614576ab6d4ff109e5018ce15c77040dbe87f5ddeafe21568980dc` |
| s_gate.MYD | `d8598e27e92e3fb3fb3de0b523244a1614e57caaf74c7ff0fa1686bd7509735a` |
| map/113.xmp | `a5667058ede019516293f4f4c1d20aaf5a27691e9f5b54abe0595a4137d316bd` |
| tile/12.tile | `ca00bd2fd8035a8507ce9d24dcb8b82a3fc6cebc450a3e94b4e94ebc4776aab2` |
| script/map.sct | `2b120932f2d623a2e87e5df7ab197e6abb9e707e53dcb85e2540e7e1ed3e2e87` |
| 113 tail | `12759845fc416f90da76c07ecf9008dca3527f8910ef88fc6320b1ce88774977` |
| ob257.ina / .an | `122658e7a00c881e87ebde2aff76b0214f7912ad01c28d9e0c6fc95189da756e` / `5e50dcac054c3d0e268c71d2a854d35502680f0ff8cb1f51e2a12a67000e0411` |
| ob259.ina / .an | `f398c3d9c29a209d40e9e76c825e37b81837bc022458b16054edec2fc6f7a917` / `d577f028cb8e9143517e0993d273cc22cd2ca1648aa5a75ebb806dc6a7eb9180` |

JSON保留全部13个113地图相关源文件SHA、111/113出口与layer原偏移、17条已支持图出口和完整manifest spec。脚本复用`research_return_shop_route`的固定gate读取及map_info、`build_world.parse_map`、`load_map_ina`、`parse_an_container`、`ina.resolve`、`decode_static_sct`；没有导入decode配置/缓存模块。

```sh
mkdir -p var/t791-research
.venv/bin/python -B tools/research_next_map_frontier.py > var/t791-research/frontier.json
```

已执行通过。JSON SHA256：`54263e4c87e5ae7b928587651368e1e76c0435f426ac3f5710134f6ebf6bccda`。没有新实服成果、没有子worktree/分支需要清理；root归档报告/工具时同时保存`var/t791-research/frontier.json`及archive-manifest。当前结论足以立刻拆出113实现，无需更多地图研究审批节点。
