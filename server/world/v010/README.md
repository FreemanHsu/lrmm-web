# 扩展内容

日常构建请使用[完整资源流程](../README.md)。这里的工具供维护地图和内容时使用。

- [export.py](export.py) 将额外地图、怪物图集和小地图写入独立目录。[manifest.json](manifest.json) 固定覆盖文件和移动图集摘要。
- [data](data/) 包含资源摘要、路线、地图层、成长曲线、物种、物品和合成方向。关卡分组和刷新点见[区域配置](data/batches.json)。
- [campaign](campaign/) 管理任务、掉落和配方，[equipment](equipment/) 管理装备和制作，[skills](skills/) 管理技能。

## 野外图集

[图集清单](data/atlases.json) 的 `field_atlases` 指定新增的 68 个野外物种。其中 22 种使用基础构建已经生成的动作索引和 PNG，另 46 种在扩展步骤解码。最终安装含 318 张物种图集。动作索引还有 354、355、1311 三个别名，分别引用 374、373、1318 的图集。能从浏览器读取哪些 PNG，由服务端按当前遭遇和宠物目录再核定。

[野外转换工具](../../../tools/build_field_assets.py) 对 9 个多层物种只导出不依赖背景颜色的主体，核验附层摘要，暂不绘制附层光效。708 的三字节零尾和 285、366 的死亡末帧透明标记仅针对对应原件处理。其他变更仍按原有格式检查。

`gameplay-assets.js` 分开提供物种动作和核心图集索引。`FIELD_ITEM_ASSETS.frames` 保留 `it001` 的 24 帧原始偏移，按动作和种族排列。地面灰核使用第 2 排，帧号为 8 加种族号。索引只用于显示，生成和拾取仍由服务器判定。

在仓库根目录分别运行以下独立检查。

```sh
python3 -B -m unittest discover -s server/world/v010 -p test_assemble.py
python3 -B -m unittest discover -s server/world/v010/campaign
python3 -B -m unittest discover -s server/world/v010/equipment
```
