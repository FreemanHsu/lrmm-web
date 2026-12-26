# 客户端验收工具

从仓库根目录执行 `sh scripts/test.sh --client-11`。这会运行前端回归和此目录下的 Python 单元测试。需要先执行 `sh scripts/bootstrap.sh` 和 `server/s1 build`。

[入口检查](entry/README.md) 覆盖来源、脚本顺序和角色快照。[测试数据](../../fixtures/client/) 只用于离线断言。其他专项脚本用于隔离验收，可能要求特定的版本、路径、浏览器或合成数据。日常开发请使用[测试说明](../../../docs/VALIDATION.md)中的入口。

## 当前源码与历史安装的边界

`lab.CONTENT`、安装包与扩展版的登记指纹仍用于第十一阶段的固定候选。当前源码的静态路由检查使用 `contracts(head=True)`，任务和扩展编译分别使用 `source_book()`、`source_catalogs()`。这些入口只做离线核验，不授予历史安装的访问权限。

```sh
.venv/bin/python -B tests/offline.py --client-only
.venv/bin/python -B -m unittest -v tests.e2e.client.upgrade.test_source_015
```

[015 兼容性测试](upgrade/test_source_015.py)在临时目录中仅还原 057 商人、仓管和三个任务原先的配置，核对历史整文件摘要，并用当前编译器验证差异只涉及 market 和 quests。测试还比较两版存档校验索引、数值配置及跨版本拒读。扩展测试分别复核两组各三个指纹。两版数据库结构均为 015，内容指纹不同。历史进度若需升级，仍须按[发布说明](../../../server/content/PUBLISH.md)在独立停服副本上核验存档并显式激活新内容。离线测试不连接数据库，也不替代该步骤。
