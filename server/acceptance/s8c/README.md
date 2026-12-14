# S8-C 预置等级边界与首领联合验收

这是一条隔离 e2e 的预置路线，不进入 S8-E 计时，不代表新角色自然练级所需时间。执行前须已有本工作树的 18872 e2e 服务、完整地图/狩猎/职业/经济/任务版本以及目标库迁移。只在独立候选工作树运行。下列命令需要已配置的本地项目 Go 模块缓存和 PostgreSQL 命令行路径。

```sh
cd /Users/jun/.codex/worktrees/server-s7-s8e/lrmm-web
export GOPATH="$PWD/var/s1/go" GOCACHE="$PWD/var/s1/buildcache" GOENV=off
export PATH="/opt/homebrew/opt/postgresql@17/bin:$PATH"
mkdir -p var/s8
proof=$(mktemp -d "$PWD/var/s8/s8c.XXXXXX")
(cd server && go run ./acceptance/s8b -out "$proof/accounts.json") &&
.venv/bin/python -B server/acceptance/s8c/browser.py "$proof/accounts.json"
```

默认串行两组，也可指定环境变量 S8_ROUND=lower 或 upper 分轮。每轮使用新目录，一次性生成三个随机 high_ 账号，每账号两个新角色。Go 检查路径与 Unix socket、数据库用户和实例目录、监听地址、数据库名、迁移版本和会话代次。只经 AddAccount、Acquire、Create、CommitGame、Release 准备数据，不查用既有账号。输出独占创建 0600 的 accounts.json；不要粘贴、提交或对外传输。失败后保留隔离库及本地证据，用新目录和新账号重跑。预置用既有经验阈值与三属性均分、三只同级绑定出战宠、绑定武器和甲、绑定 GP 25000、大 HP 和 MP 药各 20 和 10。出战宠经 Pickup 和 Gain 成长，复活与出战状态由预置器设置。技能、任务、装备穿戴、购买、移动和战斗由浏览器操作。任务、击杀和掉落不预写。

|账号与槽|等级与职业|首站与操作|
|---|---|---|
|A0|30 迪特|082 拳击兔，083 博士鹰，回穿 082、081，060 补给|
|B0|70 简|087 巨灵恶魔，086 后原路返回|
|C0|125 芬莉|074 蓝猪，075 雪地狮王，073、072 补给，057 与 111 往返|
|A1 / B1|180 波伊 / 迪特|094 同接 306，组队击杀两次，核实重新生成的新实例、稀有手套和双端个人材料，原号重放及新号重复交付被拒。经 093、092、091 后旅行至 057、244，再去 245|
|C1|200 简|245 先接 307，旁观两人击杀，核实任务、收益与受保护稀有品隔离。自然刷新后独立击杀，交付 307，244 回 057|

094 任务锚点为 (59,53)，245 为 (116,112)，与首领巡逻点不同。以标准倍率、5 秒基础刷新、首领六倍、商店未调价的已发布内容为前提。默认两次刷新需观测到新实例，考虑轮询开销以 27 至 45 秒为范围。稀有手套只要求唯一合格所有者和实际拾取者一致，不要求两次随机结果不同。主动操作使用中文页面可见按钮。HTTP 仅复核状态、拒绝非法目标、受保护拾取、回执重放和重复领奖。对账检查三端 UI 与击杀、主宠份额、GP、掉落、拾取和资产流水。必须使用支持新旅行站的 acceptance.audit.check。

输出 browser/ 下的 report.json、ledger-0/1.json、deaths-0/1.json 以及截图。离线可执行 go test ./acceptance/s8b 和 python -B server/acceptance/s8c/test_evidence.py。离线测试不能证明浏览器战斗、刷新和到账结果。
