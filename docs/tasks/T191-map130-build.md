# T191 — map130 离线资源注册与构建支持

2026-12-07；接收的冻结基线 `665360d`。本任务只修改 `tools/build_world.py`、`tools/build_preview.py`、`tests/assets/test_world.py`、新建 `tests/unit/test_map_registry.py` 与本报告。已读 CURRENT、CONTRACTS、T189 及现有多地图 JS 测试。未操作 Git、网络、游戏、SQL、服务进程或共享生成缓存。

## 改动与边界

- `MAPS` 新增 `130`、标签“地图130”。CLI choices 直接使用该表；完整 `build_preview.py` 也遍历同表，不另维护地图构建列表。
- 130 使用通用 XMP、INA、AN、地砖与图集导出逻辑，没有专用碰撞或寻路规则。`decode` 和 Pillow 在 `build()` 内导入，使注册表和预览选择的纯单元测试不读取本机配置或资源。
- `preview_positions()` 从 XMP 原 flags 中选择距网格中心最近、3×3 九格均满足 `flag & 7 == 0` 的中心格；距离相同时按 x/y 升序。宠物演示点为西侧相邻格。没有这样的区域便拒绝生成预览，不借用其它地图坐标。
- 当前 T189 精确来源得到角色演示点 `[127,128]`、宠物演示点 `[126,128]`。它们仅为离线演示点，不是服务器出生点或 SQL layer 的解释。输出 world 数据与 validation 报告均带 `preview.purpose = "offline preview only, not server spawn"`、选择算法及 mask7 元数据。
- 057/111/112 的注册标签、spawn/pet_spawn 与输出字段保持原样；新 preview 元数据只添加至130。实际入图仍必须由服务器权威地图/cell覆盖离线预览，相关前端接线和回归由 root 负责。

已获知 T186 创建 slot1/name1707120701 成功，但该流程未发送06或进入 Zone；地图130仍只是已核 SQL 配置的期望值，本改动不宣称真实首入地图或坐标已被观察。

## 验证

1. `python3 -B -m unittest discover -s tests/unit -p test_map_registry.py -v`：8项通过。覆盖既有三图注册值不变、资源/配置/Pillow无依赖导入、未知地图提前拒绝、确定性与相邻点、mask1/2/4及对角阻挡、非正方形x-major索引、空间/网格不足拒绝、完整构建只有一处按MAPS调用。
2. `LRMM_CONFIG=/dev/null/t191-no-config LRMM_CLIENT_ROOT='/Users/jun/Documents/lrmm/client-test/猎人mm客户端' PYTHONPATH=tests/assets:tools .venv/bin/python -B -m unittest test_world.Map130SourceTest -v`：4项通过。显式跳过本地配置读取，只读取T189列明的130源集合；验证原始布局、flags计数、尾部保留、地砖覆盖写入次序、66文件规范化指纹、离线演示点的mask7及邻域、272地砖帧和466对象的全部静态帧引用（120唯一纹理）。

66文件指纹仍为 `44c7f7093e7741b21827ac127337cbae9d1f63afc6e4d864af9c5624ac6c15b9`。所有解码只在内存中进行；未调用实际构建、写PNG/JSON/JS缓存或运行会更新历史报告的JS测试。既有地图的源资源测试没有在此子任务重跑，交由 root 统一回归。

## root 后续集成

- root 独占执行定向 `tools/build_world.py --map 130`，检查 `web/maps/130/{ground-atlas.png,objects-atlas.png,world.json,world-data.js,world-validation.json}`，并更新生成资源清单指纹。
- root 接正常 index 脚本/下拉选项，扩展多地图JS及浏览器验证，检查实际cell覆盖、零宠/技能屏障、缺资源拒绝及旧generation隔离。本任务未修改 index/world-player 或任何 JS。
- 此次尚未验证图集最终排布/像素、浏览器成品、真实首入130、Zone端点、动态NPC阻挡或出生逻辑；静态对象初始action/step和未解析XMP尾部的既有限制仍在。

交付后停止写入；不持有实服、SQL或共享缓存操作权。

## root 集成与实际构建
root接index130选项和world-data载入、离线点提示及四图JS回归；独占执行定向build成功。新增test_map130_export比对全部272地砖/120对象纹理像素及锚点、通行/metadata/对象字段和66源hash。8registry+14assets通过，四图multimap通过；130独立BFS可达8035格、48路径2265边、4跟随及不连通分支。五生成文件纳入assets-manifest，归档docs/evidence/t191-map130-offline.json。尚未浏览器/实服/Windows视觉验收。
