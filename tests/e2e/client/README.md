# 客户端验收工具

从仓库根目录执行 `sh scripts/test.sh --client-11`。这会运行前端回归和此目录下的 Python 单元测试。需要先执行 `sh scripts/bootstrap.sh` 和 `server/s1 build`。

[入口检查](entry/README.md) 覆盖来源、脚本顺序和角色快照。[测试数据](../../fixtures/client/) 只用于离线断言。其他专项脚本用于隔离验收，可能要求特定的版本、路径、浏览器或合成数据。日常开发请使用[测试说明](../../../docs/VALIDATION.md)中的入口。
