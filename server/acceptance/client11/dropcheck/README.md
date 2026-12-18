# K08 双人普通掉落与地图可见性补验

在独立 worktree 根目录运行。候选需已通过 lab 校验，独占本地安装、无其他租约。只用两个未建角的合成普通账号，已建组时跳过第一行。重跑更换为 `dropcheck-2` 等新组。每次运行会正常建角、领取、消耗补给、出战、移动和持久化资产。不要与其他验收并行。

```sh
.venv/bin/python -B -m server.acceptance.client11.lab rc6 dropcheck 2
.venv/bin/python -B -m server.acceptance.client11.dropcheck.main rc6 dropcheck
```

复用 party 的两个独立 Chrome 上下文、desktop 控件及 feedback 的普通攻击，A、B 不组队。每段最多 20 次 003 琥珀球，A 和一只初宠战斗，B 旁观。只挑本次新出现的 15 秒保护、120 秒有效的普通物，不依赖固定掉率。预期数分钟，单独等待一次实际过期。输出目录由脚本首行给出。失败保留已有记录，核实租约后换新组，禁止重发旧请求。

* A 和 B 站在同一掉落格。B 列表手捡受保护物，核 409 PROTECTED。打开 B 自动拾取，公开后再等两秒，物仍在、开关间没有额外版本或拾取。B 在 6 格手捡得到 TOO_FAR，16 格可见、17 格不可见、返回 16 格恢复。B 过图至 057 后消失，A 仍可见，B 回 003 后重新定位同一物。
* 双端先后点同一公开物，Playwright 暂留两份页面原请求，然后连续放行，记录放行耗时。胜者只增一，另一端 DROP_GONE。服务端 gameMu 串行处理，不能据此宣称数据库同时执行。列表按钮明确提交拾取，画布远点可能触发靠近。
* B 手捡另一公开物，Playwright 对真实 POST 只转交一次并丢弃成功响应。核网页自行查询原操作号、版本、结果，检查无第二次拾取 POST。
* 第三件存续至自然过期。临期由 A 列表发出拾取，短暂留在网络层，双端列表及事件投影清除才放行，核 DROP_GONE 和库存不变。过期后已无正常选项可点。只核无拾取与到账，磁盘地面行允许保留到后续清理。
* 最后 A 同格打开自动拾取，核 tick 回执与物品净增，再关闭。若顺带捡到核心或个人物，单列类型与到账版本。核心、个人任务物及保底物全程保护，不进入公开争拾。未出现的核心、满包、数量上限、仓库和保底概率不据此签收。
* 两端回 057，刷新、正常退出、独立重登核资产、代次和自动开关。结尾只读核对拾取、回执、地面行、资产总账和未释放租约。身份和资产来自已授权页面事件与 lab 只读查询，不直接构造游戏指令。

`events.jsonl` 记录控件请求、可见文本、时限及分段账本。`public-*.png` 留存争拾前截图。`cases.json` 逐段保存，`returned-*.json` 为重登，`result.json` 只在全部核验完成后写入。原始资料仅保留在私有目录。源码依据见 server/internal/session/settlement.go 的 applyShare、session/game.go 的 observe、pickup 和自动回合、world/motion.go 的 Visible、store/game.go 的 pickup，以及 web/remake-game.js 的 dropText 和列表动作。只补地图可见和切图清理，不覆盖 W 的其他行。

离线合成断言与公开地形检查不启动浏览器或访问安装。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.dropcheck.test_dropcheck
```
