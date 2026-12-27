# 地图与素材

在项目根目录执行。需要 Python 3.11+ 和 [Pillow](../../requirements.txt)。输入目录需包含匹配的地图、角色、界面和音乐等客户端文件，构建期间保持只读。

```sh
make setup
make assets CLIENT_ROOT="/path/to/client"
make check-assets
```

构建前停止本工作树的游戏进程。脚本在 `var/` 内创建临时目录，生成 37 张基础地图、10 张扩展地图和最后 34 张地图，同时导出四种角色模板、怪物和宠物图集、小地图与配乐。建角和外观只使用模板里的固定头像和起步武器。

城镇人物由 [NPC 转换工具](../../tools/build_npc_assets.py) 配合[位置表](../../tools/npc-placements.json)生成。人物外观和位置只用于展示，交谈与服务由服务端判定。窗口和物品分别由[界面工具](../../tools/build_interface_assets.py)与[图标工具](../../tools/build_item_icons.py)导出。新增野怪和核心的图层限制见[野外素材说明](v010/README.md)。

[合并程序](v010/assemble.py) 从 [47 图基线](v010/base.json) 计算移动图集，逐字节比对 [Go 内嵌版本](../internal/maps/atlas.json)。所有生成文件通过[摘要清单](../../assets-manifest.json)后才逐项安装到 `web/assets/`。若文件已有不同内容，旧文件先复制到 `var/previous-assets-*/`。安装中断时请重新构建并执行校验。

生成资源在磁盘上以 `web/assets/` 为根。清单键和浏览器请求路径不加 `assets/` 前缀。例如 `maps/003/world-data.js` 映射到 `web/assets/maps/003/world-data.js`。升级已有工作树时先停服，再重新构建。旧版根目录缓存不会用于新版本的发布或校验。

[057 出生区](057.json) 固定为 254 层 (91,110)。前端渲染使用图像与物件数据，移动判定以服务端图集为准。变更地图需同时验证路径、出生点、出口和返回路径，并遵循[发布流程](../content/PUBLISH.md)。
