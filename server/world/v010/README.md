# 扩展内容

日常构建请使用[完整资源流程](../README.md)。这里的工具供维护地图和内容时使用。

- [export.py](export.py) 将额外地图、怪物图集和小地图写入独立目录。[manifest.json](manifest.json) 固定覆盖文件和移动图集摘要。
- [data](data/) 包含资源摘要、路线、地图层、成长曲线、物种、物品和合成方向。关卡分组和刷新点见[区域配置](data/batches.json)。
- [campaign](campaign/) 管理任务、掉落和配方，[equipment](equipment/) 管理装备和制作，[skills](skills/) 管理技能。

在仓库根目录分别运行以下独立检查。

```sh
python3 -B -m unittest discover -s server/world/v010 -p test_assemble.py
python3 -B -m unittest discover -s server/world/v010/campaign
python3 -B -m unittest discover -s server/world/v010/equipment
```
