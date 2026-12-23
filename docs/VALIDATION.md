# 测试与验证

从仓库根目录运行。按改动选择验证范围。

| 命令 | 覆盖 | 环境 |
| --- | --- | --- |
| `sh scripts/test.sh` | 首页、素材解析、地图与契约样例、游戏和管理端 JS | Python 3.11+、Node.js 24 |
| `(cd server && unset S1_TEST_DSN && go test ./...)` | Go 包及 HTTP 静态资源边界 | Go 1.26+，数据库测试跳过 |
| `sh scripts/test.sh --acceptance` | 默认检查及全部[验收工具单测](../tests/README.md) | Apple Silicon Mac，先运行 `sh scripts/bootstrap.sh` 和 `server/s1 build` |
| `.venv/bin/python scripts/assets.py --check` | 本机资源完整性 | 已构建资源 |
| `server/contentctl check` | 重建对比发布目录并验证资源白名单 | 已完成 `server/s1 build` 和资源构建 |
| `node server/world/v010/verify.cjs` | 扩展地图加载及寻路 | 已构建资源 |
| `server/s1 test` | 含数据库的 Go 竞态检查 | PostgreSQL 17、独立 test 库 |
| `server/s1 browser` | 本机浏览器流程 | 独立 e2e 库、Chrome、Playwright 和资源 |

`--acceptance` 和原有的客户端子集 `--client-11` 都包含内容编译测试，固定调用 `/opt/homebrew/bin/go`，只读取工作树内的 Go 模块缓存。首次运行 `server/s1 build` 会在 `var/s1/go` 准备依赖，常规 `go test` 使用的全局缓存无法替代它。

未生成地图时，JS 套件的真实地图检查会标记为跳过。资源就绪后重新执行默认套件，检查跳过数。

## 隔离运行

数据库和浏览器测试会创建或修改测试数据。使用新的本机工作树，确认 `var/s1/test`、`var/s1/e2e` 与试玩存档分开。测试后分别执行 `server/s1 stop test`、`server/s1 stop e2e`。

[测试目录](../tests/README.md)和 `server/acceptance/` 内的专项驱动有些绑定特定安装路径、二进制摘要或合成存档。默认测试不执行这些驱动。请勿为通过检查而跳过实例、路径或凭据校验。
