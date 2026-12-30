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

## 野外实走

先核对[开发与验收端口](../server/README.md#本机开发与旧档)。每条浏览器命令会重启当前工作树的 e2e 服务，按顺序运行。中途退出也要在同一工作树执行 `server/s1 stop e2e`。

```sh
server/s1 field
server/s1 field-input
server/s1 s3
server/s1 s5
server/s1 s15
server/s1 s16
server/s1 s16c
server/s1 s16d
server/s1 stop e2e
```

- [六图实走](../tests/e2e/combat/field.py) 从 057 出发，走完五条双向通路。通过 Chrome 事件流被动采样，记录每段连续空走、物种、首见、16 格内活怪和画幅内脚点。过门前的最后一格有可能与下图合并，检查 skipped。脚点统计不扣除界面遮挡，不能用于判断每个目标都可点。
- 湖边实点超距目标，检查移动、攻击回执和经验，记录尸体消失与新实例，击杀第二只，离开再回来。输出在 `var/field/browser`。同名目标的旧实例不可继续使用。帧间隔是浏览器渲染回调，字节数按消息体 UTF-8 统计。
- [`field-input`](../tests/e2e/combat/controls.py) 验数字键切成员、Shift 选择、远处单击和 Z 拾取后刷新读回。
- `s3` 核对双人共享目标、拾取保护、死亡和重登，`s5` 核对实战核心、宠物死亡复活、合成和流水。Go 的 [TestFieldWalk](../server/internal/combat/field_test.go) 与[成长模拟](../server/internal/growth/simulation_test.go)分别验证实走和高等级结算。模拟的固定点等候不能作为实玩时长。

## 城镇服务与交易

在独立工作树按上表完成资源和离线核对后，用同一套本机 Google Chrome 依次运行。每个场景都在 e2e 库创建合成账号。各命令会重启它自己的 e2e 服务，不可并行，也不要指向个人试玩库。最后执行 `server/s1 stop e2e`。

|命令|复核内容|
|---|---|
|`server/s1 s4`|从物品窗定位，在画面点击普通商人、选择买卖、确认数量与整单、取消稀有出售、丢失回执、仓储和四模板重登|
|`server/s1 s5`|宠物服务、复活、仓宠、队伍、双亲预览、合成及重启后的资产|
|`server/s1 s6-smoke`|先定位再点德比，逐步回答，任务缺材料拒交，学习并使用技能并通过旅行站往返|
|`server/s1 s15`|新号读章、来源、天赋与组合普攻、006 三种自然掉核、两次合成与重启核账，见 var/chain/browser|
|`server/s1 s16`|003 双核、原尺寸窗口点位、对比交换与复活、存取和双击、升级、重启核账，见 var/individual/browser|
|`server/s1 s16c`|J 十档、七卷书、分族过滤、1024×768 双窗与来源跳转，见 var/journal/browser|
|`server/s1 s16d`|两名新角色在同一验收服分走博士鹰两条路线，验证双亲实际培养、继承、原请求重放、技艺经验、收费和重启，见 var/branches/browser|
|`server/s1 s7d`|玩家面对面改价、锁定、确认、重放，第三人看不到报价|
|`server/s1 s17`|同种核心、T 窗固定和保护、双击护理、双亲实战升级、奶嘴鹰独战、重启与账本，见 var/selection/browser|
|`server/s1 s17b`|003、006 三宠编组、独立天赋耗魔、停攻、近远程反击，含 1024 和 1360 宽两种技能窗口的点击检查，见 var/field-party/browser|
|`server/s1 s17c`|新角色合成后实际练级、前往 015 手捡护镜、出战计时、收回卸下、重启结算，见 var/glasses/browser|
|`server/s1 s17d`|林海拾遗、006 和 023 四核两向、收费、重放、防逆序、双产物读回，见 var/field-notes/browser|
|`server/s1 s18`|单人领包和实购，主人和宠物分药，快捷栏 320、1024、1360 宽，017 与 006 实打、三果、穿脱、存取、重启，见 var/items/browser|
|`server/s1 s18b`|双人同格争夺、满包、同号分堆、卷轴复活、独立和组队归属、票期、双方交易、变价重锁与重启，见 var/items/party|
|`server/s1 s18c`|两端穿脱、走动和换色，按发色图集分开比对身体与头发，重放和冷重登核同屏，见 var/items/dye|
|`server/s1 s18d`|两端自然打戒指、通行证和野生双亲，核 057 往返 060、113 至 116、两次复活与用书合成，见 var/items/s18d|
|`server/s1 s19`|057 场景双人交易、合成和仓管的流程与反例，见 var/items/s19|
|`server/s1 s19b`|新角色走五地仓储、重生点和向导，见 var/items/s19b|
|`server/s1 s19c`|票据存取、入口确认、拒单与重放，见 var/items/s19c|
|`server/s1 s19d`|实地巡访六座城镇并逐人核对柜台，见 var/items/s19d|
|`server/s1 s20`|两名角色从 057 去 059 领箱再到 063 交付，核三宽界面、满包、两次冷启与回执，见 var/items/s20|
|`server/s1 s20b`|三珠、交叶复问、代交三果、031 交口琴，核同一件材料的寄存和取回，见 var/items/s20b|
|`server/s1 s20c`|独立新角色打皮、取得达Q拉、交样品换飞天龙，再选交给蓝祭祀，核口袋格、随机所得和重启后的实例，见 var/items/s20c|
|`server/s1 s6`|双人完整旅程，要求至少 7,200 秒有效时间，见 var/s6/browser。诊断期间不累计，修复后在独立副本重走受影响路径|

### 在 025 练习后回城

双人旅程会在 025 练习技能。若刚好在休息前阵亡，画面最上面一条消息有可能是“开始休息”，下一条才是复活扣费。只有甲在 025 原地练习后回到 057 (91,110)，才允许按这两条相邻消息继续核对。检查当前角色、会话、入图代次和静止状态，确认数据库回执是连续的两版，后一版只开启休息，没有交易、收支、奖励或物品等变化。其余回城仍按原来的复活路径验。诊断时间全部扣除。

从仓库根目录运行 `.venv/bin/python -B -m unittest discover -s tests/e2e/campaign` 可单独复查回城和行程测试。完整实走还要核对两个席位、事件与摘要、逐版费用、同版战斗收入及重启后的保存状态。缺了回城提示、版本不连贯或后账有变化时，保留本轮失败记录并用新的隔离副本复跑。

`tests/e2e/windows.py` 把格点换算为页面中画布的 CSS 坐标。起点、菜单、量价和回执取自可见界面及响应。对话前、切换角色后和走离时的拒绝路径见 `tests/js/test_npc_dialog.js` 及 `server/internal/session/npc_test.go`。旧安装包的指纹校验独立保留，不能用旧版安装记录代替这里的新回归。
