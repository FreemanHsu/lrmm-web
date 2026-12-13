# 自研游戏服务端

[S0–S9 开发计划](ROADMAP.md) · [S0 验收](../research/s0/ACCEPTANCE.md) · [首版设计与 S1 顺序](design/README.md)

服务端与 Web 客户端共用 `lrmm-web` 仓库。这里将维护服务端源码、游戏规则、数据库迁移和回归测试。目前尚无可运行的新服，现有网页仍通过 [Python 网关](../gateway/) 连接 1707 测试服。

**产品方向为现代重制版，新服只支持 Web 客户端。** 全面研究 1707 的数据、玩法和存档，逐项决定哪些规则保留、修复或重做。新服使用独立的测试存档。首版优先沿用浏览器已有的 HTTP/SSE 接口，网页和服务端可一起调整接口。旧版 TCP 协议留在现有网关，供原服对照使用。

服务端的构建、运行和回归测试应能在没有临时研究目录和原服镜像的环境中完成。已确认的规则和必要的测试样例随实现一起维护。

## 已交付的 S0 基线

[玩法决策](design/rules.tsv) · [网页接口](contract/README.md) · [存档映射](migration/README.md) · [057 出生点](world/README.md) · [历史行为对照](regression/README.md)

在仓库根执行 `python3 -B server/check.py`，或将整个 server 目录复制到空目录，在其中执行 `python3 -B check.py`。只需 Python 3.11+ 标准库。S0 已通过离线研究验收，可进入 S1。运行新服、接入页面和迁移真实存档仍属于后续阶段。
