# 11A13 与宠物药品补证

从 client-11 工作树根运行。默认命令不启用数据库和网页。

```sh
.venv/bin/python -B -m unittest server.acceptance.client11.revivecheck.test_revive
.venv/bin/python -B -m server.acceptance.client11.revivecheck.run
```

默认 run 在当前源码上追加一个 internal/session 的 Go 测试文件，离线编译并运行原有 TestHeroRecovery 和新增 TestC11Memory。余额 440、9、0 对应费用 30、4、0，核位置、层、位置修订号和满血蓝。原有 store.TestRecoveryPostgres 覆盖 19 GP 并发重试，TestConcurrentIncomeRecovery 覆盖同笔收入。两者均未设置非默认 revive_zone。本工具不改变历史测试和运行保护。

## 隔离 PG 合成

```sh
.venv/bin/python -B -m server.acceptance.client11.revivecheck.run --postgres
```

沿用 abnormal.run.isolated 的新建 PG17、仅私有 Unix socket、系统号与进程核验及停止流程。输出目录仍以 abnormal- 开头，保留独立数据、日志、overlay 和结果摘要。不传 DSN，不针对候选运行库。仅在新建空库迁移后创建合成角色，使用当前生产 session、store 和物品方法；无网络客户端。源码测试和网页包版本需分别记账，expected_catalog 是预期值。

* 旧字段只存在于 store/001.sql。模拟角色当前位于 003，另写原保留字段 revive_zone=130，重新读取角色及资产，模拟战斗结束时 HP、MP 归零并调用 recoverHero。强送 130 要求 INVALID_SETTLEMENT 且无回执。并发同号提交正确结算，要求一次成功一次 REPLAY，回读 057(91,110) 层 254、原 130 保留、同版 GP 与复活账只有一条。角色自动结算，无主动复活按钮。此样本只覆盖现行表结构存有旧值，不证明从任何历史发行版迁移。
* 合成死宠分别用 GP、434 复活，另造轻伤缺蓝样本使用 8344、8345。通过 session.Action 检查同号重复、同号异载荷、新号同动作三分支，核 PET_ALIVE、ALREADY_FULL、PET_DEAD 及资产版本、余额和剩余物品。

## 独立普通网页

仅在 rc6 已启动并通过 lab 核验后执行。首行仅用于首次准备新号，已有组跳过。失败保留目录，不复用已创建角色重跑。

```sh
.venv/bin/python -B -m server.acceptance.client11.lab rc6 revextra 1
.venv/bin/python -B -m server.acceptance.client11.revivecheck.main rc6 revextra
```

使用一个新空号、全新 Chrome 上下文、普通网页按钮。日常采样只读游戏状态，重登前后对照网页投影和只读 web_audit。私有目录内 run.json、work.jsonl、network.jsonl、截图和 result.json 用于复核。用时不计入长测。

* B87/B88 在 003 单宠对战后观察受伤，学猛咬并消耗宠物 MP 后回城。分别空闲 12.5 秒，记录实际和有效血蓝、等级、经验、库存、禁用状态和版本，再单次补药。未取得受伤样本只报部分完成。有限窗口不推断任意时长的自然恢复规则。另核入仓出仓和重登；本路线不强制升级，升级证据需另核。
* B89/B93/B95 在 003 获取未复活核心，核离服务点不能付费，返城 057 核单宠 GP 与绑定。006 实战阵亡后单宠消耗 434，核另一实例不变、满值按钮禁用。每次恢复仅拦截一次正常网页请求，服务端成功后丢响应，以页面自行查询到的同号回执核对，检查资产版本只增长一版。网页没有重发相同 POST 的步骤。同号并发或串行重放属于隔离合成证据。当前支持单宠死亡和两种恢复；批量、自选复活点及独立的石化表现无本路线证明。
