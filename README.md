# 猎人 MM Web Client

同一套网页支持原 1707 测试服和自研重制版。两个入口的账号、角色和存档相互独立。

**本地主线已合入客户端第十一阶段，沿用自研服务端 v0.10 规则。** [rc7 联合包](docs/evidence/client-phase-11/README.md)已通过约定范围验收，建议受控试玩并进入发布评审。现有服务保持原状。

[试玩前请读](docs/evidence/client-phase-11/PLAY.md) · [安装与恢复](docs/evidence/client-phase-11/release.md) · [玩家指南](docs/WORLD-LOOP.md) · [开发交接](docs/HANDOFF.md) · [原服历史与待验项](docs/evidence/client-7-10-checkpoint.md)

**自研重制版 v0.10** 覆盖 81 张地图、五段 PvE、宠物合成与装备，支持六人组队、交易和公会。独立候选已完成验收，主线合入未切换运行中的服务。详见[试玩与建号](server/README.md)、[主线版本与资源](docs/repository/README.md)和[v0.10 原候选的 22 项验收结论](server/acceptance/v010/DECISIONS.md)。

原服入口以原客户端、配套资源和实际协议为依据，将地图探索、角色战斗、宠物管理与物品操作带到浏览器中。网页通过本地 Python 网关连接游戏服务，使用 Canvas 绘制场景；进入游戏时无需运行原 Windows 客户端。

**第五、六阶段已合入本地 main。** 桌面版支持全屏场景、三宠编组、双页快捷栏和左右窗口。相对第四阶段，实服新增 13 张可玩地图、18 种战斗目标和 8 个已完成任务阶段。详见[操作体验验收](docs/evidence/t1801-experience/stage-acceptance.md)、[世界扩展验收](docs/evidence/t1802-world/stage-acceptance.md)与[主线交付记录](docs/repository/README.md)。

首次体验请看[玩家指南](docs/WORLD-LOOP.md)。按 N 查看小地图，按 Q 读任务，在「NPC 与旅行」里选择下一站。需要了解更多玩法时可查阅[日常补给](docs/DAILY-LOOP.md)、[主宠战斗与技能](docs/COMBAT-LOOP.md)和[装备与宠物培养](docs/GROWTH-LOOP.md)。

[功能与进度](docs/FEATURES.md) · [快速开始](#快速开始) · [技术架构](#技术架构) · [开发与测试](#开发与测试) · [项目文档](#项目文档)

## 项目特点

- **连接真实游戏服务**：移动、战斗、掉落、背包和金币等状态由服务器消息驱动。
- **沿用原版资源与机制**：解析原地图、角色、NPC、宠物和特效资源，按已确认的客户端与服务端行为实现交互。
- **适配浏览器操作**：提供角色、背包、宠物、技能、商店、仓库等面板，以及快捷栏、地图与部分拖放操作。
- **重视连接恢复**：支持同标签页刷新后接回已有连接，并隔离旧会话、旧地图与迟到结果；结果未明的操作不会自动重发。
- **保留可追溯验证**：协议、资源、离线界面、实服流程和保存检查分别记录，功能范围可按证据查阅。

## 已有能力

以下为 1707 入口的实测范围。已有实服记录覆盖「选角入图 → 移动切图 → 普通战斗 → 掉落拾取 → 背包更新」，以及部分宠物成长、NPC 任务和经济服务流程。下表概括当前入口，各系统仍有范围限制。

| 模块 | 已接入的功能 |
| --- | --- |
| 登录与角色 | 登录、角色选择、入图、正常退出及有限角色创建流程 |
| 地图与探索 | 37 张地图资源，其中 36 张有步行路线，共 80 个有向步行出口。另有 NPC 旅行、M 大地图、N 原版小地图与地点提示 |
| 战斗与成长 | 普通攻击、角色与宠物参战选择、经验与等级同步、部分技能的预览与施放 |
| 宠物 | 口袋详情、召唤与收回、跟随、移动与交换，以及部分复活、合成和仓库存取 |
| 物品与经济 | 背包整理、部分物品使用与装备穿脱、商店买卖、物品及金币仓库存取 |
| NPC 与任务 | NPC 对话与服务、任务追踪和分段指路，已实测勇士工会五阶段、波伊英雄任务两阶段、合成工会两阶段、水果外卖及女神的祝福前三阶段，另有传说的序章、繁殖之树等早期流程 |
| 资源与表现 | 已导出地图、角色和宠物动画、NPC 外观、部分技能特效、音效、选服、选角、地图配乐和原版技能图标 |

原服入口的覆盖仍有限，以下缺口按原服历史证据保留。

- 地图、出口、物品、装备、技能与 NPC 服务的完整覆盖。
- 真实多人交互与双会话验证；私聊界面和协议已接入，实服多人验收尚未完成。
- 长距离追击中偶发的卡顿、停步后仍需核位，以及宠物入图或升级后的生命与魔法同步。
- 技能伤害、状态结束、随机失败与抵挡、多目标及部分经济异常和保存路径。
- 原版视听对照、多浏览器兼容与长时间运行。

各功能的正常、拒绝、取消、恢复与保存覆盖，以[完整功能矩阵](docs/FEATURES.md)为准。

## 技术架构

```mermaid
flowchart LR
    browser["浏览器<br/>Canvas / JavaScript"] <-->|HTTP / SSE| gateway["本地网关<br/>Python / asyncio"]
    gateway <-->|游戏协议 / SSH 转发| server["1707 游戏服务"]
    browser <-->|独立入口 HTTP / SSE| remake["重制版 v0.10 · Go"]
    remake <-->|Unix 套接字| pg[("独立 PostgreSQL")]
```

浏览器负责显示世界和提交操作意图，本地网关负责协议编解码、会话管理、条件校验与状态同步。伤害、掉落、物品数量和操作结果均以服务器为准。

资源构建工具在本地读取原客户端文件，导出网页需要的地图、图集、动作与音频缓存。原服凭据由网关读取。重制版直接连接 Go 服务，使用独立账号和新档，连接失败不会切换到原服。开发环境默认只监听回环地址。候选服可为指定设备开启私网 HTTPS，管理页仍只在部署主机本地开放。

| 目录 | 内容 |
| --- | --- |
| `web/` | 页面、渲染、交互与浏览器会话管理；生成缓存也输出到此目录 |
| `gateway/` | 游戏协议、登录选角、世界状态及 HTTP/SSE 网关 |
| [`server/`](server/README.md) | 重制版 Go 服务、PostgreSQL 迁移、地图数据、网页契约与验收用例 |
| [`research/`](research/README.md) | 服务端重构期间的研究笔记、分析脚本和对照实验，重构完成后可独立移除 |
| `tools/` | 原资源解析、缓存构建与验证工具 |
| `scripts/` | 环境准备、本地配置、启动和默认测试入口 |
| `tests/` | Python、JavaScript、资源与浏览器测试 |
| `docs/` | 架构、功能矩阵、协议约定与验证记录 |

更详细的模块划分见[架构说明](docs/ARCHITECTURE.md)。

## 快速开始

客户端十一联合包先读[试玩提示](docs/evidence/client-phase-11/PLAY.md)和[安装、升级与恢复](docs/evidence/client-phase-11/release.md)。在附近输入旧式斜线私聊会公开发送，请先选定私聊频道和收件人。历史重制版按[试玩说明](server/README.md)准备独立环境。v0.10 需要配套的 81 图资源，请勿覆盖原服缓存。下面的环境、账号和网关步骤只适用于原服入口。

### 环境准备

运行需要兼容的 1707 游戏服务、已有测试账号、相应的 SSH 访问配置，以及用于构建缓存的原客户端资源。原始客户端、生成资源和账号配置需自行准备。

- Python **3.11+**；当前主要验证环境为 Python 3.14。
- Node.js，用于 JavaScript 回归测试。
- Chrome；浏览器测试使用 Playwright。
- SSH 客户端，以及已配置好的非交互式登录和主机密钥验证。

当前主要在 **macOS + Chrome** 环境验证。网关使用 POSIX 文件锁，尚不支持在 Windows 上直接运行；其他环境的兼容性仍待验证。

### 1. 获取代码并安装依赖

```sh
git clone https://github.com/FreemanHsu/lrmm-web.git
cd lrmm-web
sh scripts/bootstrap.sh
```

安装脚本创建 `.venv`，并安装资源构建和开发测试所需的 Python 依赖。

### 2. 配置账号与资源路径

首次配置时复制模板：

```sh
cp -n config.example.json config.local.json
chmod 600 config.local.json
```

编辑 `config.local.json`，填写 `account`、`password`、默认角色 `character` 和原客户端目录 `client_root`；`version` 应与目标测试环境一致。原客户端目录需包含 `data/` 和 `MixMaster.exe`。

`config.local.json` 已被 Git 忽略。已有本地配置可继续使用；也可通过 [setup_local.py](scripts/setup_local.py) 导入既有启动器配置或经清单校验的资源缓存。

### 3. 构建网页资源

```sh
.venv/bin/python tools/build_preview.py
```

该入口按当前已接入的资源范围生成网页缓存。原文件保持只读，生成资源不提交到 Git。若已有完整的同版网页缓存，可用下面的命令导入。工具会先核对[资源清单](assets-manifest.json)中全部文件的摘要。旧缓存缺少角色预览图时，请从原客户端重新构建。

```sh
.venv/bin/python scripts/setup_local.py --preview-output /path/to/existing/web
```

### 4. 启动本地网关

将 `game-server` 替换为自己的 SSH Host 配置名：

```sh
LRMM_SSH_HOST=game-server LRMM_PYTHON=.venv/bin/python sh scripts/start.sh
```

启动脚本建立 SSH 隧道并运行本地网关，转发端口在 [scripts/start.sh](scripts/start.sh) 中定义，需与目标测试环境匹配。

打开 [http://127.0.0.1:18800](http://127.0.0.1:18800)，选择「选择角色并登录」，再选择已有角色进入游戏。结束时先在页面点击「退出并下线」，再在终端按 `Ctrl+C`。

### 常用配置

| 环境变量 | 用途 |
| --- | --- |
| `LRMM_CONFIG` | 指定本地配置文件，默认 `config.local.json` |
| `LRMM_CLIENT_ROOT` | 覆盖原客户端资源目录 |
| `LRMM_SSH_HOST` | 指定 SSH Host，启动脚本默认值为 `mini` |
| `LRMM_HTTP_PORT` | 指定本地 HTTP 端口，默认 `18800` |
| `LRMM_PYTHON` | 指定 Python 解释器 |
| `LRMM_RUNTIME` | 指定运行记录目录，默认 `var/` |

## 基本操作

桌面端单击地面移动，单击怪物接近攻击，单击掉落靠近拾取。Shift 点击只选择。右下菜单打开功能窗口，Esc 可关闭前窗或打开系统；常用快捷键为 **Y**（角色）、**U**（背包）、**T**（宠物）、**I**（技能）和 **M**（大地图）。

涉及技能、物品或交易的操作按界面提示预览并确认，提交后等待服务器结果。若结果未明，使用「同步当前连接」核对当前状态；同一账号及其角色应保持单一操作会话。

## 开发与测试

第十一阶段使用独立的自研版缓存、完整 Git 历史和开发依赖。运行[离线专项](server/acceptance/client11/README.md)可核对矩阵、契约、验收工具及前端。命令不启动服务，也不会重放账号操作。

```sh
sh scripts/test.sh --client-11
```

原服环境可运行七至十阶段离线专项。它覆盖多人、交易、技能、任务和公会等代表性用例，无需登录。

```sh
sh scripts/test.sh --client-7-10
```

原服缓存就绪后，运行默认全量离线检查。

```sh
sh scripts/test.sh
```

默认入口运行 Python 单元测试与 JavaScript、地图、缓存渲染检查，不发起实服游戏操作。依赖原始资源的专项测试需要显式提供资源路径，跳过结果与通过结果分别记录。

资源与离线浏览器检查可按需单独运行：

```sh
LRMM_CLIENT_ROOT=/path/to/original-client \
  .venv/bin/python -m unittest discover -s tests/assets -v

.venv/bin/python tests/browser/test_world_browser.py
```

`tests/browser/` 同时包含离线检查与真实联网驱动，运行其他脚本前应阅读其说明及所需前置条件。浏览器测试可通过 `LRMM_CHROME` 指定 Chrome 路径。

部分历史源码测试使用旧提交号，默认入口会安装本地历史查询映射。单独运行相关测试前，可执行：

```sh
.venv/bin/python tools/restore_history_aliases.py --install
```

最近一次精简仓库验证的原失败、修复复验及跳过范围见[交付验证记录](docs/repository/delivery-validation.json)。

## 项目文档

- [功能矩阵](docs/FEATURES.md)：已接能力、覆盖范围与后续工作。
- [架构说明](docs/ARCHITECTURE.md)：模块职责与数据流。
- [接口约定](docs/CONTRACTS.md)：当前有效的协议与公共接口索引。
- [验证说明](docs/VALIDATION.md)：协议、资源与运行行为的验证方式。
- [当前进展](docs/CURRENT.md)：最新阶段状态和已知问题。
- [1707 原客户端研究](docs/original-client/README.md)收录玩家操作、实机证据索引和[网页差异与验收建议](docs/original-client/PARITY.md)。
- [仓库交付索引](docs/repository/README.md)记录各阶段主线交付、历史映射和归档恢复方式。

Git 保存源码、构建与测试工具、必要回归数据及验证报告。大型历史截图和非必要执行归档已从发布历史中移出，原始材料另行保全；资源、凭据与本机运行记录由本地环境管理。
