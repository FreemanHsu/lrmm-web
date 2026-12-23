# 地图与素材

在项目根目录执行。需要 Python 3.11+ 和 [Pillow](../../requirements.txt)。输入目录需包含匹配的地图、角色、界面和音乐等客户端文件，构建期间保持只读。

```sh
sh scripts/bootstrap.sh
.venv/bin/python scripts/assets.py --client-root "/path/to/client"
.venv/bin/python scripts/assets.py --check
node server/world/v010/verify.cjs
```

构建前停止本工作树的游戏进程。脚本在 `var/` 内创建临时目录，生成 37 张基础地图、10 张扩展地图和最后 34 张地图，同时导出四种角色模板、怪物和宠物图集、小地图与配乐。建角和外观只使用模板里的固定头像和起步武器。

[合并程序](v010/assemble.py) 从 [47 图基线](v010/base.json) 计算移动图集，逐字节比对 [Go 内嵌版本](../internal/maps/atlas.json)。所有生成文件通过[摘要清单](../../assets-manifest.json)后才逐项安装到 `web/`。若文件已有不同内容，旧文件先复制到 `var/previous-assets-*/`。安装中断时请重新构建并执行校验。

[057 出生区](057.json) 固定为 254 层 (91,110)。前端渲染使用图像与物件数据，移动判定以服务端图集为准。变更地图需同时验证路径、出生点、出口和返回路径，并遵循[发布流程](../content/PUBLISH.md)。
