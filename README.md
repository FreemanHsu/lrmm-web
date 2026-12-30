# 猎人 MM Web

[![离线检查](https://github.com/FreemanHsu/lrmm-web/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/FreemanHsu/lrmm-web/actions/workflows/checks.yml)
[![许可证 MITNC-1.0](https://img.shields.io/badge/license-MITNC--1.0-blue)](LICENSE)

《猎人 MM》是我小时候玩的第一款网络游戏。它已经停服很多年了。

哪怕还留着客户端，也没法再约朋友一起出城打怪了。我想把这段体验找回来，于是开始在浏览器里复刻《猎人 MM》。

现在，你可以在自己的电脑上启动服务器，用浏览器回到马吉利塔。配置好[跨设备联机](server/deploy/README.md#快速安装与联机)后，朋友也能进城和你会合。

**下次上线，马吉利塔见。**

![小满带着黑球球，夏树带着蹦蹦兔，沿马吉利塔的石板路向北出发](docs/screenshots/leaving-town.jpg)

[本机试玩](#本机试玩) · [项目架构](#项目架构) · [参与开发](#参与开发) · [文档目录](docs/README.md)

## 第一站，马吉利塔

选好角色，起个名字，进城后打开「宠物」面板。陪你第一次出城的，会是**黑球球**，还是**蹦蹦兔**？

| 创建角色 | 马吉利塔北部 |
| --- | --- |
| ![从迪特、简、芬莉和波伊中选择角色并起名](docs/screenshots/character-creation.png) | ![两名玩家在湖边相遇，小满和出战宠物正在攻击野外的黑球球](docs/screenshots/battle.jpg) |

出北门到 003，沿湖走到 (57,211) 附近找黑球球和泡泡龙。要找蹦蹦兔，继续往北走到 (74,43) 一带。单击怪物会自动走近攻击，按住 Shift 再点只选目标。

两只都喜欢的话，带上刚领的那只去城北打怪，捡到另一只的核心后回城复活。把两只宠物的装备卸下，收入口袋，回到出生点，点击修灯人阿澜选择宠物服务，就能试试第一次合成。

> **黑球球 Lv.1（主）＋ 蹦蹦兔 Lv.3（副）→ 奶嘴鹰 Lv.5 起**
>
> 主副顺序不能反。按默认规则，奶嘴鹰首试 100 GP，第一档零经验时成功率为 40%。失败保留双亲，同方向重试每次 25 GP，连续失败两次后下次必成。[查看合成规则](server/internal/pets/README.md#早期路线)

按 **T** 可以[对比同种宠物](docs/PLAY.md#第一次选宠)。捡到的核心即使满血，也要先解除石化才能出战。按 **J** 查看[十档合成技艺](docs/PLAY.md#合成等级与双亲培养)，再按一次看已知配方。合成前可以比较现在合成和双亲再练一级的结果。

找合成助手读免费手记，就能试试连续合成。去 006 收集憨豆龙和皮皮，[从飞天龙练到年兽](docs/PLAY.md#从飞天龙到年兽)。也可以到 023 找大头鹰和绿叶宝宝，看看[博士鹰的两条路线](docs/PLAY.md#博士鹰的两条路线)。

游戏里共有 **81 张地图**，其中 74 张有怪物。沿湖往北走，怪物的种类会随地形变化。你可以沿着任务线一路练级，也可以和朋友组队打怪、交易宠物、创建公会。

回城补给时，点右下角「商店」走到喷泉，再点粉裙商人选择买卖。仓储、工坊、旅行和任务也从场景人物开启。按 **Q** 可翻阅 94 项委托，其中 21 项有原版卡片对照。第一次接任务可跟着[序章和神树的路线](docs/PLAY.md#从序章到天宫之音)走，也可以先替农场主送一箱水果。

这是一个非官方的多人 RPG 复刻项目。目前以本机试玩为主。怪物分区和刷新时间有本地调整，部分装备外观、战斗动作和技能音效仍在完善，跨平台验证尚未完成。

## 本机试玩

仓库不附带原客户端、运行所需的美术和音乐资源或游戏存档。试玩需要自行准备有权使用的客户端素材。**没有素材也可以[运行代码检查](#参与开发)。**

以下步骤适用于全新工作目录。已有存档请先读[开发服与存档说明](server/README.md)。

- **环境**　当前在 Apple Silicon Mac 和 PostgreSQL 17 上验证。另需 GNU Make、Python 3.11+、Node.js 24 和 Go 1.26+。
- **素材**　将下方的 `/path/to/client` 换成你的客户端目录，确认其中有 `data/` 子目录。

```sh
git clone https://github.com/FreemanHsu/lrmm-web.git
cd lrmm-web
make setup
make assets CLIENT_ROOT="/path/to/client"
make check-assets
make dev
```

1. `make dev` 启动的试玩服仅限本机访问。在浏览器地址栏输入 `http://[::1]:19404/`。首次启动会生成两个测试账号，账号和密码保存在本机的 `var/s1/v03/accounts.txt`。
2. 创建角色，进入马吉利塔（057）领取新手物资。想试双人玩法，可以用普通窗口和无痕窗口分别登录两个账号，在城里会合。
3. 结束时，在每个已登录的窗口点「退出并下线」。确认已回到登录页后，在终端执行 `make stop`。

从旧版更新时，先查看[端口与旧档说明](server/README.md#本机开发与旧档)。拉取代码后需重新构建素材，合并源码不会更新本地数据库。

[从出生到首次合成](server/README.md#从出生到首次合成) · [素材构建](server/world/README.md) · [部署与备份](server/deploy/README.md)

## 项目架构

一个 Go 进程同时提供网页、游戏资源和多人游戏服务。浏览器用 JavaScript 和 Canvas 绘制世界，服务端负责判定游戏规则，PostgreSQL 保存角色和资产。

```mermaid
flowchart TB
  Web["浏览器 · JS 与 Canvas"] -->|HTTP 操作请求| Go["Go 游戏服务"]
  Go -->|页面与资源| Web
  Go -->|SSE 状态更新| Web
  Assets["本地素材"] -->|构建与校验| Files["web/assets/"]
  Files --> Go
  Go --> Session["会话管理"]
  Session --> Rules["战斗 · 宠物 · 任务 · 社交"]
  Session -->|存档与操作回执| DB[("PostgreSQL")]
```

以合成奶嘴鹰为例，浏览器先显示费用和成功率。玩家确认后，Go 服务重新核对两只宠物的状态与配方，判定结果，再通过同一笔数据库事务保存金币余额、宠物状态和操作回执。如果刚点完确认就断线，重连时可以用原请求号查回结果，避免重复扣费。

| 想了解什么 | 从这里读起 |
| --- | --- |
| 地图怎样绘制，其他玩家怎样出现在画面里 | [世界渲染](web/src/world/) · [连接与同步](web/src/core/connection.js) |
| 服务端怎样处理一次操作 | [接口契约](server/contract/README.md) · [会话层](server/internal/session/) · [玩法规则](server/internal/) |
| 角色和物品怎样保存 | [存储与事务](server/internal/store/README.md) · [架构与数据流](docs/ARCHITECTURE.md) |

## 参与开发

只做代码开发，准备好 GNU Make、Python 3.11+、Node.js 24 和 Go 1.26+ 即可。在仓库根目录运行与 [GitHub Actions](.github/workflows/checks.yml) 一致的测试和 Go 静态检查。

```sh
make check
```

首次运行需要下载 Go 模块。检查无需启动数据库，缺少本地素材时会跳过真实地图渲染测试。

如果你也玩过《猎人 MM》，欢迎在 [Issues](https://github.com/FreemanHsu/lrmm-web/issues) 里讲讲你记得的玩法。比如一条合成配方，或某张地图上曾经出现的怪物。能写出当时的地点、操作和结果，就很有帮助。

[开发指南](docs/DEVELOPMENT.md) · [测试用例](tests/README.md) · [验证说明](docs/VALIDATION.md) · [贡献指南](CONTRIBUTING.md) · [安全问题反馈](SECURITY.md)

## 许可与素材

本项目的原创代码和文档采用 [MITNC-1.0（MIT + NO CLAUDE）](LICENSE)。除第 2 条所列的 Anthropic 及相关主体外，使用者可按协议修改、分发和商用。分发时请保留版权声明、许可声明和第 2 条的限制。

本许可不涵盖《猎人 MM》的名称、商标、原客户端、美术、音乐及截图中的第三方素材。第三方依赖沿用各自的许可证。请勿提交或随仓库分发客户端、生成资源、账号和存档。
