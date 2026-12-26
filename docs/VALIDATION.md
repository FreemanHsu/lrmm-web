# 测试与验证

在根目录运行。第一次使用先看[开发环境](DEVELOPMENT.md)。测试代码分布见[测试导航](../tests/README.md)。

| 命令 | 检查范围 | 前置条件 |
| --- | --- | --- |
| `make check` | `make test` 和 Go 静态检查，和 CI 一致 | 无需素材、浏览器或数据库 |
| `make test-client` | 首页、协议样例、素材解析、内容对账、游戏与管理端 JS | Python 3.11+、Node.js 24 |
| `make test-server` | Go 单测及 HTTP 边界，清除外部测试 DSN | Go 1.26+ |
| `make test-acceptance` | `scripts/test.sh --acceptance`，含客户端、验收工具及地图发布单测 | Apple Silicon Mac，先运行 `make setup` |
| `make check-assets` | 资源摘要、重建发布目录、静态白名单、扩展地图与寻路 | 已执行 `make setup` 和 `make assets` |
| `make test-integration` | `server/s1 test`，含 PostgreSQL 写入与 Go 竞态检查 | PostgreSQL 17、专用 test 库 |
| `make test-e2e` | `server/s1 browser`，双人建角、独立窗口、跨图、重启与下线 | 独立 e2e 库、Google Chrome、Playwright 和完整素材 |

`make test` 合并客户端和服务端单测。未生成素材时，真实地图渲染用例会跳过。构建后重新执行，检查跳过数为零。原来的 `sh scripts/test.sh --client-11` 仍可单独运行客户端验收工具单测。内容编译用例固定调用 `/opt/homebrew/bin/go` 并使用 `server/s1 build` 准备的工作树模块缓存。

## 隔离运行

数据库和浏览器测试会创建或修改测试数据。使用新的本机工作树，确认 `var/s1/test`、`var/s1/e2e` 与试玩存档分开。Make 入口在命令退出时停止对应测试实例。直接调用底层命令后需分别执行 `server/s1 stop test`、`server/s1 stop e2e`。

专项驱动有些绑定特定安装路径、二进制摘要或合成存档。默认测试不执行这些驱动。请勿为通过检查而跳过实例、路径或凭据校验。


## 第十三阶段的场景服务

在独立工作树按上表完成资源和离线核对后，用同一套本机 Google Chrome 依次运行。每个场景都在 e2e 库创建合成账号。各命令会重启它自己的 e2e 服务，不可并行，也不要指向个人试玩库。最后执行 `server/s1 stop e2e`。

|命令|复核内容|
|---|---|
|`server/s1 s4`|从物品窗定位，在画面点击普通商人、选择买卖、确认数量与整单、取消稀有出售、丢失回执、仓储和四模板重登|
|`server/s1 s5`|宠物服务、复活、仓宠、队伍、双亲预览、合成及重启后的资产|
|`server/s1 s6-smoke`|先定位再点德比，逐步回答，任务缺材料拒交，学习并使用技能并通过旅行站往返|
|`server/s1 s7d`|玩家面对面改价、锁定、确认、重放，第三人看不到报价|

`tests/e2e/windows.py` 把格点换算为页面中画布的 CSS 坐标。起点、菜单、量价和回执取自可见界面及响应。对话前、切换角色后和走离时的拒绝路径见 `tests/js/test_npc_dialog.js` 及 `server/internal/session/npc_test.go`。旧安装包的指纹校验独立保留，不能用旧版安装记录代替这里的新回归。
