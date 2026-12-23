# 自研游戏服务端 · v0.10

本地主线已合入客户端十一。当前受控试玩请先读 [rc7 提示](../docs/evidence/client-phase-11/PLAY.md)，按[联合包手册](../docs/evidence/client-phase-11/release.md)安装、升级和恢复。开发复核见[离线专项](acceptance/client11/README.md)。

[12 月 17 日合入记录](acceptance/v010/MAIN.md)列出当时主线和 v0.10 独立候选的资源、包摘要与复验边界。下列试玩步骤适用于已按操作手册初始化并启动的独立候选。

[22 项终验结论](acceptance/v010/DECISIONS.md) · [安装与恢复](acceptance/v010/RUNBOOK.md) · [综合验收](acceptance/V0.10.md) · [v0.9 分阶段实测](acceptance/S7-S8E.md) · [v0.9 长测、恢复与切换建议](acceptance/s8e/ACCEPTANCE.md) · [部署与登录](deploy/README.md) · [首发地区和职业](acceptance/s8b/ACCEPTANCE.md) · [备份恢复](internal/archives/README.md) · [本轮约定](prompts/V0.10.md)

候选服保留 1707 及原有试玩档，使用独立的空白世界。测试账号及进度只用于本次候选验证。版本为 schema 015、内容 v010，正式启用需另行决定。

1. 在候选主机终端进入安装根目录，执行 `./control status`。本机浏览器访问 [管理页](http://127.0.0.1:18975/ops/)，运营员用独立凭据在账号区填写新的用户名和密码，预览、确认后退出。新服没有公开注册。只读账号用于查状态和流水，维护账号另可发布或回退规则、备份与隔离恢复。
2. 在同一台主机打开 [重制版](http://[::1]:18974/?mode=remake)。本轮仅开放本机回环地址。用新建玩家账号登录，选择职业、起名、创建角色，再选中并进入 057。两个玩家使用两份浏览器配置或相互隔离的上下文。
3. 在经济面板领取新手 GP、装备和补给。先在 057 接任务，前往 003 收集宝珠。社交面板可申请好友或在同图发出组队邀请。队友须确认入队并在同图参与战斗，才能分到收益。新手物资绑定，试交易可用打怪获得的流通 GP。双方在同图三步内停下，修改报价后须重新锁定及确认。交易历史可核对结果。
4. 每次结束使用「退出并下线」。系统运维按部署文档检查 `./control monitor` 和备份时间点。管理权限不能直接改玩家资产，禁止在接受新写入后直接覆盖旧存档。

## 本机开发与旧档

**已有试玩档时，请先备份并在独立副本验证升级。** 当前 `server/s1 demo` 默认沿用 v03 数据目录，新库启动时迁移到 schema 015，已有内容修订须先走[兼容检查与激活](content/PUBLISH.md)。009 保留来源不明的历史资产并标记绑定。需要原样保留旧档时，请用全新工作树准备本机环境。候选服由安装目录的 `./control` 管理，独立于下列开发命令。

[打开本机开发服](http://[::1]:18904/?mode=remake) · [S2–S6 验收总表](acceptance/S2-S6.md) · [双人长测与对账](acceptance/s6/ACCEPTANCE.md) · [逐图实走记录](acceptance/s6/WALKS.md)

S2–S6 已完成本机验收。v0.3 当时开放 37 张地图、三宠协战、两组合成、八种主动技能和七个任务阶段。玩法范围和已知差异见验收总表，后续工作见[开发路线图](ROADMAP.md)。

默认使用 `v03` 目录和端口 18904。原 S1 试玩档位于 `var/s1/play`，使用端口 18901，请保持独立。

## 在资源已就绪的新工作树试玩

从仓库根运行。第一次 `demo` 会建库、迁移并生成两个随机账号，以后复用。账号和密码每行一组，只保存在本机 `var/s1/v03/accounts.txt`，权限 0600。不要共享这个文件。

```sh
server/s1 demo
server/s1 health
```

打开 [本机试玩服](http://[::1]:18904/?mode=remake)，输入一个账号和密码，点「创建新角色」，选空槽、模板并命名，创建后选择角色、点「进入游戏」。第二个账号使用独立浏览器配置或无痕窗口。可刷新页面，退出时等到「已保存并下线」。在选角页点「取消选角」也会下线。关掉所有标签而未退出时，租约在最后一次续期后两分钟失效。

```sh
server/s1 account     # 可选，交互创建自己的新账号，密码不回显
server/s1 stop        # 先关闭 Go，再正常停本项目的试玩库
server/s1 start       # 使用同一个数据目录，需要重新登录
server/s1 restart     # 更新代码后重建并重启
```

账号限 3–32 位 ASCII 字母、数字、下划线或连字符，密码 8–72 字节。账号不可覆盖。仅供本机开发，不要在公网暴露或使用其他服务的密码。不要清理 `var/s1/play/`，其中包含试玩存档。若只想初始化数据库，运行 `server/s1 migrate`。仅构建可用 `server/s1 build`，或在 server 目录执行 `go build ./...`。

## 从出生到首次合成

同一套网页有两个入口，新服由 Go 和独立 PostgreSQL 提供服务，旧入口沿用原网关。新服支持每账号三个槽、四模板、同图互见、81 张地图和跨区旅行。点击地面行走、再点改道，拖动查看远处。选择目的地后点「自动寻路」，按 Esc 或点「停止移动」取消。右键角色查看位置。

进入后可领一次 1000 绑定 GP。从 057 选择 003，靠近黑球球、蹦蹦兔或三珠怪物，选中后点「普通攻击」。低血量先脱战休息，升级后可分配属性点。地面物品可手动拾取，自动拾取默认关闭。006 的怪物较强，可直接走到 023 挑战大头鹰。死亡在 057 复活，保留已取得的资产。

打开背包与装备面板，分别领装备和药水。点物品后选择穿戴、用药、整理或转移。057 出生格可以直接访问商人和仓库。出城后用 431 回城，商人按货位收款，卖出银铃手套须再次确认。详见[经济规则](internal/economy/README.md)。

点「宠物」选择一只初宠，选中口袋中的它再点出战。普通攻击会带领全队，单宠攻击只让选中的宠物参战。003 可取得黑球球与蹦蹦兔核心，拾取后用复活卷或回 057 花 30 GP 复活。两只都放入口袋且卸下腰带，主选黑球球、副选蹦蹦兔，在出生点核对费用和成功率，再确认合成。详见[宠物规则](internal/pets/README.md)。

## 新手七阶段与后续路线

|顺序|地点与目标|交付时核对|
|---|---|---|
|1|057 德比接取，在 003 打天使蜜蜂、刺球、尖甲虫|354、355、356 各看一颗，三颗保留，0 GP|
|2|017 神树接取。去 023 找大头鹰，回 017 交付|接取扣三珠各一。交付扣 357 一件，0 GP|
|138、139|057 贝乐，分别达到 Lv10、Lv15。到 025 (162,222) 找拳击兔|先得 4417 和 600 XP。再交 4418 十张，得 101 核心和 8000 XP，口袋留一格|
|104、105、106|Lv6 起依次到 017 奶嘴鹰、014 绿蔬、002 红眼蓝鲸附近找 NPC|各自核对 178、179、180，信物保留|

「任务」提供对话、材料进度、奖励以及寻路。先前往 NPC 所在图，到站后再点靠近。背包里才可交付，寄存的信物应先取出。057、059、063 有商人。前往 072、091、111、130、244 可从 057 出生点走到旅行站，出发 40 GP，返回免费。跨图导航只走同一连通区域，输入本图坐标也按正常速度步行。

「技能」每级累计两点。未满级时，详情列出学习或升级所需的角色等级。满级后仍可施法。学习后可按 1–9 施法（八项通用技能和一项职业专长），文字输入或下拉框聚焦时先点回场景。宠物猛咬需选择一只出战宠物及怪物。移动、停止可打断施法，消耗和冷却保留。按[技能规则](internal/combat/SKILLS.md)核查施法、落空与抵挡。任务配置与来源见[七阶段任务](internal/quests/README.md)。

Lv21 起可在 052 接取 201，继续九个主线阶段。另有七项首领悬赏，详见[五段路线、补给和职业装备](acceptance/s8b/ACCEPTANCE.md)及[已实测内容](acceptance/s8e/COVERAGE.md)。

## 从空环境准备

1. macOS ARM64，Python 3.11+、Go 1.26+、PostgreSQL 17，前端回归另需 Node 与 Chrome。可用 Homebrew 安装 Go 与 PostgreSQL 17。无需启动 brew services。若安装时跳过了 Homebrew 的 post-install，请检查 `pg_config --sharedir` 和 `pg_config --pkglibdir` 是否指向本版本的资源与库目录。首次构建按 [go.mod](go.mod) 与 go.sum 下载模块。
2. 干净检出需要先准备自有客户端资源。原版缓存之外，先生成 47 图基线，再按[扩展资源说明](world/v010/README.md)合入额外 34 图及对应精灵。仓库不分发原始客户端和生成图集。以下命令使用现有离线资源工具，指定资源目录并避开旧账号配置。仅在缺少缓存的独立检出执行构建，它会更新 web 下的生成文件。

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
CLIENT_ROOT="/path/to/client"
LRMM_CONFIG=/dev/null LRMM_CLIENT_ROOT="$CLIENT_ROOT" .venv/bin/python tools/build_preview.py
.venv/bin/python -B server/world/export_frontier.py "$CLIENT_ROOT" web
# 接着按 server/world/v010/README.md 在独立副本合入已核对的扩展资源，再做 server/contentctl check。
```

运行依赖 web 的源码、world-data.js、avatar-assets.js、81 图的地图图集、数据脚本、小地图及背景音乐、native-entry 背景、建角预览、四模板及穿戴外观和战斗宠物图集。缺文件时启动会报出路径，详见[静态资源白名单](internal/httpapi/assets.go)。运行不读取旧档、镜像或研究目录。无需网关、SSH 或 Windows。本机开发入口只接受 IPv6 回环主机，不能用 localhost 或旧入口地址替换。

## 代码导航

[四个模板与存档](internal/store/README.md) · [Web 契约](contract/README.md) · [地图发布](world/PUBLISH.md) · [057 出生区](world/README.md)

|入口|职责|
|---|---|
|[server/s1](s1) 与 [cmd/lrmm](cmd/lrmm/main.go)|管理本地实例、初始化账号、独占运行与正常关停|
|[config](internal/config/config.go) 与 [httpapi](internal/httpapi/api.go)|限定监听地址、套接字与库名，处理同源请求、Cookie、JSON 和 SSE|
|[session](internal/session/service.go)|管理租约，校验[选角与写入](internal/session/actions.go)，发布[地图快照](internal/session/projection.go)|
|[store](internal/store/README.md)|执行数据库迁移，原子保存新角色、位置、进度和操作回执|
|[战斗](internal/combat/README.md)、[经济](internal/economy/README.md)、[宠物](internal/pets/README.md)|管理成长、掉落、物品交易、宠物和合成规则|
|[技能](internal/combat/SKILLS.md)、[任务](internal/quests/README.md)、[网页面板](../web/remake-adventure.js)|处理学习、施法、任务和旅行，面板读取服务端条件与奖励|
|[连接层](../web/remake-connection.js) 与 [画面](../web/remake.js)|订阅事件、恢复快照，复用现有建角控件、地图和角色渲染|
|[社交、组队、交易和公会](contract/README.md)与[共享面板](../web/remake-community.js)|按当前身份、成员期和报价版本操作，服务端复核权限|
|[发布清单](content/v010.json)、[管理](internal/admin/admin.go)与[归档](internal/archives/README.md)|检查规则版本、预览和确认变更、查询审计、备份及隔离恢复|

## 隔离与复验

[S1 提示词](prompts/S1.md) · [S1 历史基线](acceptance/s1/ACCEPTANCE.md) · [S2–S6 执行约定](prompts/S2-S6.md) · [S2–S6 历史报告](acceptance/S2-S6.md) · [S7–S8-E 命令与报告](acceptance/S7-S8E.md)

|用途|HTTP|本地目录与数据库|
|---|---|---|
|试玩|[18904](http://[::1]:18904/?mode=remake)|var/s1/v03 · lrmm_s1_v03|
|浏览器验收|[18972](http://[::1]:18972/?mode=remake)|var/s1/e2e · lrmm_s1_e2e|
|Go 集成|临时 HTTP 监听|var/s1/test · lrmm_s1_test|
|独立候选|游戏 18974、管理 18975（本轮只用回环）|独立安装根的 var/s1/candidate · lrmm_s1_candidate|

每个集群只开放自己的 Unix 套接字。首次使用自动 initdb，后续核对库名、编码、迁移版本和摘要。脚本不接收外部连接地址。日志在各目录的 service.log、postgres.log，Go 模块缓存、构建与截图也留在被忽略的 var/s1 下。浏览器验收会重启 e2e 两个进程，使用新随机账号，保留已写入的数据。不要将验收和试玩放在同一浏览器配置中，端口不隔离 Cookie。

```sh
python3 -B server/check.py
server/s1 test
server/s1 stop test
node --no-sparkplug --test tests/js/test_remake_*.js server/internal/admin/ui/admin_test.js
.venv/bin/python -B -m unittest discover -s server/acceptance/s8e -p 'test_*.py'
server/s1 s7a   # 三人社交与重启，独占本树 e2e
server/s1 stop e2e
```

[管理和发布](acceptance/s8a/ACCEPTANCE.md)、[预置样本](acceptance/s8c/README.md)及[三人长测](acceptance/s8e/README.md)有专用目录和实例校验。请在对应隔离树复测。下面是 S2–S6 历史专项命令，原双人流程不计入 v0.9 长测。

```sh
server/s1 s2
server/s1 s3
server/s1 s4
server/s1 s5
server/s1 s6-smoke
server/s1 s6    # 独占 e2e，超过两小时，复跑前先保留 var/s6/browser 中的旧证据
python3 -B server/acceptance/s6/verify.py
server/s1 stop e2e
```

[浏览器验收](acceptance/s2/browser.py)使用仓库 .venv 中的 Playwright 和应用程序目录的 Chrome。Go 包测试若直接运行且没有 S1_TEST_DSN，会跳过 PG 测试，完整验收应使用上面的脚本。历史基线另见 [S0 验收](../research/s0/ACCEPTANCE.md)、[设计](design/README.md)、[存档映射](migration/README.md)和[行为对照](regression/README.md)。S0 的 SQLite 练习不参与运行。
