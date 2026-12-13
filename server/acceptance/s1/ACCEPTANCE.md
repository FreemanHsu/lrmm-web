# S1 首次独立登录验收 · 2026-12-13

**本机 S1-A 至 S1-H 通过，可开始 S2。** [启动说明](../../README.md) · [试玩入口](http://[::1]:18801/?mode=remake) · [浏览器用例](browser.py) · [契约](../../contract/README.md)

本次用同一份 web/index.html 连接本机 Go 和 PostgreSQL，在 Chrome 的两个独立浏览器上下文同时登录。每人建两角，四种模板均实际入图。两人各自保留一名在线角色时，停止 Go 和数据库、重启两者，再用原浏览器刷新。两个旧会话都返回 401，重新登录后逐角核对持久 ID、槽位、姓名、模板、基础外观、属性、位置和内容版本，全部相同。出生格为马吉利塔 057 的 (91,110)，入口层 254。

## 分项结果

|项|本次实证|边界|
|---|---|---|
|A 工程与进程|[Go 入口](../../cmd/lrmm/main.go)和[启动脚本](../../s1)在 MacBook ARM64 完成构建、冷启动、重复迁移、健康检查、SIGTERM 关停、重启。数据库独占锁保护单写者。另编译 Linux ARM64。|仅实跑 macOS。未注册自启或使用已有数据库。|
|B 存储|[迁移 001](../../internal/store/001.sql)在三个独立集群建表。真实 PG 测试覆盖版本、校验和、环境、DDL 故障、读回、u64 经验、u32 金币、退出回滚及建角回滚。|仅初始化新档。S0 合成 SQLite 映射继续独立校验。|
|C 认证与租约|每账号独立 bcrypt，错误密码 401，同号同时登录 409，异号并行。验证 Host、Origin、CSRF 轮换、Cookie 隔离、租约续期与到期、旧代次、重启失效和取消释放。|本地 HTTP，120 秒租约。无注册、找回密码或公网部署。|
|D 建角与选角|真实点击「创建新角色」、模板、提交、目标槽和「进入游戏」。[四模板依据](../../internal/store/README.md)与四个实际形象一致。测试 Unicode 规范化、重名、占槽、满槽、过时列表、越权、同名及最后一槽并发。|四种模板共用三个槽。等级 1、经验与金币 0，无物品和宠物。固定加点、HP 100、MP 50 为试服设定。|
|E 入图|[会话投影](../../internal/session/projection.go)核对 057 区域、层、内容版本、来源摘要、49 格、出生与存档坐标。SSE 先 entering，再 ready。地图反例回选角并带 SPAWN_UNAVAILABLE。Canvas 显示原地形、对象、姓名和角色。|仅新档静止展示，无多人互见。无效地图在 Go 测试中使用隔离副本。|
|F API 与恢复|三个 GET、六个 POST 全部经真实网页调用。覆盖流先开后取快照、重复、缺口、乱序、过期、慢订阅者、客户端缓存溢出、断流重订、丢回执和提交结果未知。测试重放早于版本拒绝，同号异体 409。|每连接只接收本人的投影。S1 的 SSE 发送完整状态，断流重取快照。|
|G 网页兼容|[入口](../../../web/index.html)和[世界视图](../../../web/world-player.js)按独立 origin 分流。复用建角、选角、AvatarRenderer、地图绘制。点击地面与按 I 不发动作。Chrome 确认 127.0.0.1 和 localhost 的旧地址均拿不到新 Cookie。离线 T160、T183 通过。|生成图集留在本机。未登录旧入口，旧版只测合成场景。|
|H 集成与复核|独立复跑 Go、PG、HTTP/SSE、Chrome、JS、Python 与 S0 基线。交叉检查事务与重放、进程生命周期和客户端恢复，并抽查实际画面。|不涉及真实迁移、部署或原服对照。|

## 真实网页与恢复证据

用例每次只向 18802 的 Go 服务发送页面请求，拦截非预期目的地，禁用 service worker。登录、建角、选角、刷新、取消和退出均经可见控件或浏览器刷新。没有直接写库制造角色，没有模拟新服。主流程共 4 次建角、7 次选角、5 次退出、1 次取消。10 次登录含错密和同号拒绝。主动令一个浏览器上下文离线后恢复，确认 SSE 重订、快照恢复、登录计数不增加。退出响应确认保存版本，Cookie 与角色内容消失。

重启后另做只读及拒绝探测。两个账号各重放一次此前浏览器发出的原建角请求，均取回同一角色 ID 和 replayed 标志。改槽复用原编号得到 ID_CONFLICT，选对方角色得到 NOT_OWNED，移动、攻击、交易均被拒绝。探测前后完整选角状态相同。独立 HTTP 用例还在创建后直接关闭响应体，查状态找回回执再重放，未多建角色。

本机证据在仓库根的 `var/s1/` 下，均由 Git 忽略。浏览器报告 `browser/report.json` 记录 Chrome 版本、页面 API 计数、独立重放探测、错误和 11 张截图摘要。抽查 `01-login.png`、`02-templates.png`、`03-selection.png`、`world-0.png`、`restart-0.png`、`world-3.png`。四个角色中心裁片各异，同一角色刷新后裁片相同。合入前复验中，world-0、recovered、restart-0 三张整图 SHA-256 一致，前缀为 1eb6497609b9。world-2 和 restart-2 摘要也一致，前缀为 0728267edbba。复跑会用新角色名覆盖截图和报告。

## 复跑与统计

在仓库根运行，依赖与账号初始化见[快速开始](../../README.md)。各次测试使用新随机身份，互不清库。

```sh
server/s1 build
server/s1 test
server/s1 stop test
server/s1 browser
server/s1 stop e2e
python3 -B server/check.py
sh scripts/test.sh  # 默认 Python 和 JS 回归，含重制版连接层测试
.venv/bin/python -B tests/browser/test_character_selection_browser.py --output "var/t160-s1-$(date +%s)"
.venv/bin/python -B tests/browser/test_character_creation_submit_browser.py --output "var/t183-creation-submit-browser-s1-$(date +%s)"
```

- Go 最终 15 组通过，配置 1、HTTP 3、会话 5、存储 6，使用 `-race -count=1`，无跳过。go vet、go mod verify、gofmt 检查通过。日志 `go-final.log`、`restart-probes.log`、`e2e/service.log` 与 `e2e/postgres.log`。
- 当前 `server/check.py` 通过。18 个更新后的契约样例、6 个流检查、163 个历史状态字段、地图 3 个反例、迁移 3 组、行为对照 6 组和 352 项规则映射。日志 `check.log`。
- JS 按原脚本执行 170 次 Node 测试调用，不执行脚本开头的 Git 引用安装。Node 24.15.0 按原约定使用 --no-sparkplug。原套件一次可选素材跳过，指定 T1024_ORIGINAL_ASSETS 为 web/pet-positive/pet-positive-assets.js 的绝对路径后该组 14/14 通过。新增连接层 8/8。日志 `js2.log`、`t1024.log`、`remake.log`。
- Python 原单元套件报告 Ran 9264，OK (skipped=8)，用时 540.085 秒。为森林与宠物素材指定本地只读资源路径后补跑 4 个模块 33 项，另以 LRMM_REPLAY_REVIVE_MATH=1 复跑 8 项含 QEMU i386 数学回放，全部通过，覆盖上述 8 个跳过条件。日志 `python.log`、`optional.log`、`math.log`。
- 两个旧浏览器样例均通过，真实游戏请求 0。主复跑报告为 `var/t160-s1-main/report.json` 和 `var/t183-creation-submit-browser-s1-repeat/report.json`。T183 一次在第 398 行发现控制台错误数 3，预期 1。该次源摘要稳定、无页面异常、无被拦请求。原脚本复跑和网页作者独立复测均通过。未取得多余两条错误的文本，保留为偶发现象。
- 历史验收在 `git archive b766a82e research server docs tools gateway web tests scripts README.md` 解出的隔离目录中运行 `python3 -B research/s0/verify.py`，通过 46 行覆盖、325 份 Web 输入和 75 份引用。保留 `baseline.log`。S0 固定旧网页摘要及文件类型，未更新或放宽 S0 校验。当前实现以 S1 现行契约、Go 和网页测试独立验收。

可选项的复跑命令如下。先将 LRMM_CLIENT_ROOT 指向自己的客户端资源目录。数学复验需 qemu-system-i386。

```sh
T1024_ORIGINAL_ASSETS="$PWD/web/pet-positive/pet-positive-assets.js" node --no-sparkplug --test tests/js/test_pet_positive_presentation.js
export PYTHONPATH=tests/unit LRMM_FOREST_TEST_TMP="$PWD/var/s1/forest"
export LRMM_T1023_CLIENT_ROOT="$LRMM_CLIENT_ROOT" LRMM_PET_FAMILY_CLIENT="$LRMM_CLIENT_ROOT" LRMM_PET_TARGET_CLIENT="$LRMM_CLIENT_ROOT"
.venv/bin/python -B -m unittest test_forest_attached_effect test_pet_family_assets test_pet_positive_assets test_pet_target_assets -v
LRMM_REPLAY_REVIVE_MATH=1 .venv/bin/python -B -m unittest test_pet_revive_price -v
```

## 复核与版本

初跑 JS 暴露 index.html 里的新资源标记干扰旧脚本顺序检查，已挪到旧脚本之后并复验。首次浏览器断流恢复的合并断言失败，已分开检查登录次数和像素、固定 Canvas 读回方式，并修复旧选角回调留下空框。后续三轮通过。交叉复核补上持久入口层校验、登录轮换 CSRF、关流与退出响应的先后处理、重新构建前关闭旧验收实例、清除子进程凭据。后两轮另核对退出后 DOM、回执归属，末轮增加整服重启后重放与拒绝探测。

以 b766a82e 为 S0 基线。合入前在 e6d67bfa 上复跑了 15 组 Go 竞态测试、完整双账号 Chrome 用例、server/check.py、8 项连接层测试、原选角 26 组、建角 32 组及原连接层。全部通过。复验日志为 `merge-go.log`、`merge-browser.log`、`merge-selection.log`、`merge-creation.log` 与 `merge-live.log`。原套件完整统计沿用首轮结果。全程未启动原网关、SSH 或原服进程，未迁移旧档。

- Go 1.27.4 darwin/arm64、PostgreSQL 17.12、Node 24.15.0、Python 3.14.4、Playwright 1.65.3、Chrome 159.0.8154.58。新增 pgx/v5 5.13.0、x/crypto 0.61.0、x/text 0.45.0，传递依赖见 [go.mod](../../go.mod)。Homebrew 安装 Go、PostgreSQL 17、icu4c 79.1、krb5 1.22.3，readline 从 8.3.3 升至 8.3.6。跳过默认建库后按配方补了本版本 share 与 lib 链接。
- Schema 1，内容版本 1。SHA-256 前 16 位为 001.sql 694ddcde0b91d228、057.json 4de5fefe1e5b7535、world-data.js a5dc1f87978e5f12、avatar-assets.js 8ed9c52dcd895e37，合入前复验的 Go 二进制 192bfe913a163fe0。
- 最终 18801 和独立试玩库保持运行。两份随机试玩身份已在重启后以真实 Chrome 同时登录并取消，全部六个槽仍为空。凭据只在本机被忽略的受限文件。18802 服务与 e2e、test 集群已正常停止。试玩停止用 `server/s1 stop`。

**S2 准入。** 可基于现有租约、角色身份、出生校验与快照继续移动和互见。尚未验证完整碰撞、移动保存、多图、生产负载、Linux 运行、断电恢复、正式资产、全量原客户端资源重建或原服迁移。未执行依赖旧镜像的 S0 --full 或额外专项全资源套件。
