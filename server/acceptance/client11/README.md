# 客户端十一 · 离线复核

在仓库根目录执行。使用完整 Git 历史、安装了 [requirements-dev.txt](../../../requirements-dev.txt) 的 Python 环境与 Node.js。脚本优先使用 LRMM_PYTHON 指定的解释器，其次为 .venv/bin/python 和 python3。完整资源用例需要按[缓存说明](../v010/MAIN.md)在单独工作树准备自研版 81 图资源。

S9-A 编译测试使用 Apple Silicon Mac 上的 `/opt/homebrew/bin/go` 和本树的 `var/s1/go` 离线模块缓存，依赖按[服务端说明](../../README.md)准备。测试在临时目录生成内容版本与测试二进制，结束后清理。实际发布工具仍仅允许在指定的隔离工作树运行。

```sh
sh scripts/test.sh --client-11
```

|检查|范围|
|---|---|
|[验收矩阵](../../../docs/evidence/client-phase-11/matrix/README.md)与[影响索引](../../../docs/evidence/client-phase-11/impact/README.md)|复核[源码检查点](../../../docs/evidence/client-phase-11/review/DRIVERS.md)、边界、矩阵及影响索引，运行单元测试和严格检查。依赖历史提交，保留已签收的表格和原始记录。|
|[服务端静态检查](../../check.py)|世界、契约、迁移投影及决策映射。|
|验收工具单测|递归选取本目录的 `test_*.py`，覆盖没有独立包入口的子目录。|
|网页与管理界面|重制版、地图音乐、小地图、野外声音、画面观察脚本及管理页 Node 用例。缺少 81 图资源时地图用例可能跳过，跳过不计通过。|

此入口不启动服务或数据库，不登录游戏，不写验收表。原服缓存使用 `sh scripts/test.sh --client-7-10` 和 `sh scripts/test.sh`，不要以其中一套资源覆盖另一套。

## 涉及运行行为的变更

按[主线交接](../../../docs/HANDOFF.md)核对实际影响。PG 与 Go race 另按[服务端说明](../../README.md)在隔离环境执行。浏览器、实机、长测、备份与撤回的历史结果见[联调记录](../CLIENT-11.md)。离线通过不更新这些结果。

[复跑规程](REPLAY.md)保留当时的专树和合成账号约束。联调工具会校验安装路径、清单与集群身份，禁止在主目录直接复用封存实例或历史账号。重新联调应先准备独立副本。
