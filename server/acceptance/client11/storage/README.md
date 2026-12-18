# 十一 A3 仓库、套装与合成

工作树根执行。主会话负责核实安装及运行环境。preflight 只使用内存模拟账号和临时编译目录，不接服务或 PG。普通网页阶段通过 Chrome 控件操作，额外使用同一登录的只读 GET /api/state 和安装锁定的 PG 只读事务核账。证据仅留本地私有目录，不计时长。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.storage.test_storage
.venv/bin/python -B -m server.acceptance.client11.storage.preflight
.venv/bin/python -B -m server.acceptance.client11.fixture rc6high high7
.venv/bin/python -B -m server.acceptance.client11.storage.main rc6high high7 capacity
.venv/bin/python -B -m server.acceptance.client11.storage.main rc6high high7 set
.venv/bin/python -B -m server.acceptance.client11.storage.main rc6high high7 mix
.venv/bin/python -B -m server.acceptance.client11.storage.main withdraw2 workshop1 resale --prior "$TRANSFER" --restart "$RESTART_OUTPUT" --withdrawal "$REHEARSAL_OUTPUT"
```

仅 high7、high14、high15、high16 使用额外素材。若未自然触发保底，只在下一组全新样本执行 fixture 和 mix，原组所有失败和成功都保留。每组保留六角色原有等级、三宠、25000 绑定 GP 和装备。每人新增 5980/5981/5982 绑定套装，宠物仓库前 78 格为 39 对满血绑定的 2、85。没有预设失败、技巧、产物、强化结果或改率。高号专组须在无活动租约时创建，和其他高号不可互换。一般操作不允许重复跑已使用的角色。

- A0 实走药水拆堆、合堆、移动整理、绑定 GP 存取、宠物腰带和宠仓换位，购入 1330 腰带逐件存满 80 格。满仓和满包核拒绝、余额及实例不变，含满包卸带失败。重登核对银行总额和绑定均为 600、宠物仍穿同一腰带。售出绑定药水后再取同一实例。
- B0 穿齐石榴石，比较三件与两件的敏捷、准确、幸运及套装展示，再穿回和重登。
- C0、C1、A1、B1 按顺序最多四人，每角色最多 39 对。观察真实失败、保护、重试和两次失败后的必成，验产物实例与继承。触发即结束该专项，全部用完仍未观察到则记录 partial，进程非零退出。异常丢响应另由 workshop 核验。
- 回售仅限写后撤回副本。先验证重启和写后撤回记录，核对目标系统号并校验 withdraw2 → restore2 → rc6 两份备份，参数用真实交易所属组和转手成功的私有 workshop 绝对路径。逐代校验源安装、PG 系统号、包、规则、标记和备份摘要，再比对受让方 B 转手后的原始状态。核对 +10 实例入仓、取回、按 5 GP 确认出售和重登。禁止在保留原件的转手源安装执行。

每轮保留 run.json、work.jsonl、network.jsonl、截图和最终 result.json。专项角色逐一独立重登并对照保存投影。失败先保留证据，检查未完成操作和服务状态，禁止重放或重置资产。
