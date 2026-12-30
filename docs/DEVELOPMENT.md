# 开发指南

从仓库根目录运行 `make help` 查看入口。只修改代码时先跑 `make check`。它和 [GitHub Actions](../.github/workflows/checks.yml) 共用测试与静态检查命令，不启动服务，也不读取账号或存档。

## 选择环境

| 目标 | 环境和准备 |
| --- | --- |
| 代码检查 | GNU Make、Python 3.11+、Node.js 24、Go 1.26+。首次运行需要下载 Go 模块 |
| 本机试玩 | Apple Silicon Mac、PostgreSQL 17 和有权使用的客户端素材。在独立工作树执行 `make setup` |
| 扩展验收 | 按[验证说明](VALIDATION.md)准备 Homebrew Go、Chrome 和独立数据库 |

`make setup` 调用 [bootstrap.sh](../scripts/bootstrap.sh) 安装开发依赖到 `.venv/`，再执行 `server/s1 build`。本机服务的二进制和独立 Go 缓存都在 `var/s1/`。服务脚本使用的缓存和默认的 Go 模块缓存相互独立。

## 常用操作

- 修改 UI 或玩法后运行 `make test`。定位失败时可单独运行 `make test-client` 或 `make test-server`。修改 Go 代码后用 `make vet` 做静态检查。
- 更新素材前先停服。运行 `make assets CLIENT_ROOT="/path/to/client"`，路径指向包含 `data/` 的目录。运行 `make check-assets` 检查摘要、发布清单和地图。见[素材管线](../server/world/README.md)。
- 用 `make dev` 启动[本机试玩服](http://[::1]:19404/)。退出并确认下线后运行 `make stop`。已有存档先阅读[升级和恢复说明](../server/README.md)。
- 只需重编服务时执行 `make build`。`make clean` 仅清理工作树中的 Python 字节码和服务专用 Go 测试缓存，保留素材、虚拟环境、数据库、凭据和存档。

## 代码放在哪里

| 改动 | 入口 |
| --- | --- |
| 浏览器页面、绘制、会话状态 | [web/src](../web/src/) 与 [web/styles](../web/styles/)，生成资源单独存放于 `web/assets/` |
| 请求、事件与版本规则 | [服务契约](../server/contract/README.md) |
| 游戏规则、会话协调、事务 | [Go 内部包](../server/internal/) |
| 任务簿、原卡和原位对话 | [任务簿](../web/src/gameplay/journal.js)、[确认窗](../web/src/gameplay/story.js)、[人物与话题](../server/internal/story/sites.go)、[进度和奖励](../server/internal/quests/README.md) |
| 内容数据与发布 | [发布流程](../server/content/PUBLISH.md) |
| 素材解析与生成 | [tools](../tools/) 实现格式与转换，[scripts](../scripts/) 提供命令 |
| 回归用例和验收数据 | [测试导航](../tests/README.md) |

提交前检查 `git diff --check` 和 `git status --short`。验证范围和未覆盖场景写在变更说明里。部署仍使用[独立发布流程](../server/deploy/README.md)。
