# 猎人 MM Web

一款本地运行的多人角色扮演游戏。用浏览器探索 81 张地图，完成任务、收集和合成宠物，也可以和其他玩家组队、交易、创建公会。当前版本 v0.10，适合受控试玩。

[试玩指南](docs/PLAY.md) · [架构](docs/ARCHITECTURE.md) · [测试](docs/VALIDATION.md) · [贡献](CONTRIBUTING.md) · [安全](SECURITY.md)

## 先跑测试

在仓库根目录执行。需要 Python 3.11+、Node.js 24 和 Go 1.26+。首次运行 Go 测试需要下载模块。

```sh
sh scripts/test.sh
(cd server && unset S1_TEST_DSN && go test ./...)
```

这两条命令不启动数据库。没有本地素材时，真实地图渲染测试会跳过。

## 本机试玩

当前开发环境为 Apple Silicon Mac 和 PostgreSQL 17。请使用新工作树，并准备有权使用、包含 `data/` 的客户端素材目录。仓库不附带图像、音乐或游戏存档。

```sh
sh scripts/bootstrap.sh
.venv/bin/python scripts/assets.py --client-root "/path/to/client"
server/s1 build
server/contentctl check
server/s1 demo
```

打开 [本机游戏](http://[::1]:18904/)。首次运行会生成两个测试账号，凭据只保存在本机 `var/s1/v03/accounts.txt`。选角或建角后，在出生地领取新手物资。离开时点「退出并下线」，确认保存后执行 `server/s1 stop`。

已有存档请先阅读[开发服与存档](server/README.md)。管理、备份和跨设备访问见[部署说明](server/deploy/README.md)。

## 仓库导航

| 路径 | 内容 |
| --- | --- |
| [web](web/) | 页面、连接、交互与 Canvas 渲染 |
| [server](server/) | Go 游戏服务、PostgreSQL 存储、管理与发布 |
| [tools](tools/) · [scripts](scripts/) | 素材构建、校验和测试入口 |
| [tests](tests/README.md) | 离线单测、集成、浏览器、性能和恢复验证 |
| [docs](docs/README.md) | 试玩、架构和验证说明 |

## 使用与分发

仓库尚未指定开源许可证。代码、游戏名称与第三方素材的授权需分别确认。请勿提交或随仓库分发客户端、生成资源、账号和存档。
