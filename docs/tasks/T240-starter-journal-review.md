# T240 — 首次奖励 journal 与当前入图接线独立复核

2026-12-07；root 指定共同基线 `d5b87fa`，本任务未执行 Git。只新增 `tests/unit/test_starter_reward_journal_review.py` 和本文，未改生产。已读 README、CURRENT、CONTRACTS、T221/T236/T238/T239，定向读取 journal、snapshot adapter/model、AtomicJSONStore、Standalone hooks、GameClient 收包归属、QuestSession 及对应测试。运行网关仍是 root 告知的 `c4aaff5`，本任务未访问或改变它；真实奖励从未执行。

## 生产模块检查结论

本次静态与合成检查未发现 journal / snapshot adapter / 当前 T239 接线的确定生产缺陷。结论仅限本报告列出的源码和入口组合，不能推广为未来奖励 Session、API、发送锁、全部业务互斥或真实发奖已通过。

- `prepare` 同 ID 完整同意图只读返回，不改变 revision；`mark_may_have_sent` 只允许本实例当前 prepared 一次，重复 mark 抛错。mark 成功后不可能改回 not_sent，profile 墓碑不能被新 ID 或完整后态解除。
- 构造载入的 prepared 只以 not_sent/restart_before_write 展示，没有 mark 权；原创建者与载入者再预留新 ID 的组合依赖磁盘 bytes CAS。独立测试中载入者新意图 mark 成功，旧创建者尝试原意图 mark 因 CAS 失败并锁存 fault，磁盘唯一墓碑仍是新意图。
- delivery、source、postcondition、persistence 分轴保持。首次完整 destination mismatch 不可被后来同 stage 的 match 覆盖；显式更晚 reentry 可以独立匹配并解除动作锁，但旧 mismatch、源断开原因、may_have_sent、永久墓碑、revive unknown 和 persistence unverified 全部保留。先有 reentry 时也不能倒插 destination。
- 当前真实 dispatcher 先应用对应 reducer，再记录 snapshot 证据，完整屏障在入图 69 的 await 之前建立。真实五坐标逐一改变均使取快照失败。GameClient 收包循环检查当前 zone，run_session packet 闭包绑定当前 client；snapshot 自身不能认证调用者，不能暴露给 HTTP。
- 合成源入图经实际 66/68/4A/46/43 生成 baseline，再经真实目的 66、六个合成 67、完整物品 68、4A/46 和普通 ready。缺 43 时 journal 返回 incomplete、零落盘、不占首次完整 stage；当前 43 到达后保存 visible_targets_match。未把 ready、source 观察数量或单一切图当奖励 ACK。
- snapshot 观察器 ValueError 后只失效本 entry 证据并发一次有限诊断；后续 BE/57/42/67/85 的实际权威投影继续。下一 66 恢复由既有 T239 测试覆盖。

## 已确认的既有测试隔离遗漏及 root 修复

复核发现 `test_starter_snapshot_dispatch` 复用的 `test_standalone.SessionTests.asyncSetUp` 原先只替换 `standalone.WEB`。构造 `StandaloneBridge()` 时仍会把真实 `RUNTIME/character-creation-journal.json` 交给 CreationJournal，Bridge 构造也会调用真实 RUNTIME.mkdir；CreationJournal 的 sidecar lock 创建/加固意味着它不只是读取临时测试数据。这是确定的测试隔离遗漏，不是奖励 journal 生产防重缺陷。

发现后立即报告 root，本任务没有运行未隔离的旧 fixture。root 在公共 fixture 的 constructor 前把 `standalone.RUNTIME`、`bridge.RUNTIME` 都替换到 resolve 后的独立临时 runtime，并在 teardown 恢复；该修改归 root，不属于本任务写入。

修复后额外复跑既有 5 项 dispatcher 测试：不加外层 RUNTIME 补丁，拦截 CreationJournal 构造并真实委托原类，逐次断言实际 path 属于系统临时目录且 `path.parent == standalone.RUNTIME == bridge.RUNTIME`。5 项通过，实际 5 次构造路径全部通过，未访问运行 journal。修复后 fixture SHA256 见下表。

## 独立新增检查

新增 7 项，直接复用合成向量并调用实际生产模块；所有 runtime、creation sidecar、reward journal、日志和小型合成地图均置于 TemporaryDirectory，未读取生成缓存。

1. 载入 prepared、新 ID mark 与原 owner 迟到 mark 的 CAS 组合。
2. 首完整目的 mismatch → 重启 → reentry match 的四轴及永久墓碑。
3. reentry 先写后拒绝倒插目的态，原 ID 查询仍零落盘且无 mark 权。
4. 实际 dispatcher 完整目的奖励但缺 43，journal incomplete；43 后首完整 match。
5. 实际 dispatcher 生成证据后逐一替换 epoch/client/world/zone/generation，均拒绝快照。
6. snapshot 观察器故障后，后续任务/称号/宠物/物品 reducer 继续，只有一次诊断。
7. 外部调用 journal.observe_validated 发生同步存储故障，journal 锁存且不发布新观察；接着调用实际 dispatcher，仍投影后续包。

第 7 项明确只是两个现有接口组合：当前 Standalone 尚未把 reward journal 接入 on_packet，本任务在测试边界捕获 journal 异常；不能用它声称未来 Session 的异常捕获、封存或动作锁已实现。

## 实际测试结果

- `python3 -B -m unittest discover -s tests/unit -p test_starter_reward_journal_review.py -v`：7 项通过。
- 临时 RUNTIME 外层隔离下，按模块显式加载 `test_starter_reward_journal`、`test_starter_reward_snapshot`、`test_starter_reward_snapshot_adapter`、`test_starter_snapshot_dispatch`、`test_durable_json_store`、`test_starter_reward_journal_review`：105 项通过，构成 24 + 24 + 19 + 5 + 26 + 7。实际耗时 4.397 秒。没有全仓扫描或默认全量回归。
- root 修复后的公共 fixture 单独路径审计：5 项通过；5/5 次 CreationJournal 构造确在临时路径，实际耗时 0.030 秒。

105 项覆盖了既有写/file-fsync/replace/dir-fsync、锁忙、文件消失、两实例 CAS、容量、同实例并发唯一 mark 等合成注入。没有实际断电、真实崩溃或物理存储耐久实验。独立新测试不伪造随机奖励为真实样本，内存 transport 只记录入图 69，未构造或发送 A6。

## 本次源码指纹

以下为实际测试工作树 SHA256；不是运行网关加载声明。公共 fixture 已包含 root 的隔离修复，不能只用任务输入基线替代这些指纹。

|文件|SHA256|
|---|---|
|gateway/starter_reward_journal.py|`2df05aee9f9ff8c759877c06e69d6a12b0bd08de05f6b03866378176032ccffd`|
|gateway/starter_reward_snapshot_adapter.py|`c326108bc24ce7c25a3098b2a0094c066b78f69585170c3c3d19c3eae9e9aafd`|
|gateway/starter_reward_snapshot.py|`1e2c5bd601fc7909a022261a0f3652020da4bbec9d83246db0cb9da61fd9bf1d`|
|gateway/durable_json_store.py|`db9678bd5f076eb911924a323f26f5d73a183e060997c73e7b718e852f80447d`|
|gateway/standalone.py|`ec8aa3803f3886e2e9c0bffdf508bfb154b07fa740faf536f2bb816248530011`|
|gateway/client.py|`ec1b5de726998a6a5c6e818b07b3f526f1354f851e99eeab3f585069c919e3d6`|
|tests/unit/test_starter_reward_journal_review.py|`ff7f901b383d259358b1c302ea5679437b313e1287039c759ffc94068454943a`|
|tests/unit/test_standalone.py（root 修复后）|`4291b8de45c93d940e35ef580b719c9d2319b8fb06f58a3d1df2cc2839d60112`|
|tests/unit/test_starter_snapshot_dispatch.py|`a2ae94e8be6596dc28e1ed55fa74a17deff130e03b05b62f5ebdcab163cf6992`|

## 未验边界与下一接线义务

未读取或审查另一 agent 的实施中 Session；未验证真实奖励、实际随机六宠、浏览器/API、HTTP 取消隔离、发送 guard 内 fsync 后唯一 writer.write、所有资产/移动/战斗/服务反向门禁、源业务观察自动归属、自然 B0/B1/66 前自动封存、reconcile、重启实际 epoch 分配或运行配置。相关模块现有接口不能替未来 owner 完成这些义务。

尤其不得把 `(receipt, created=False)`、同 ID 历史查询或完整后态匹配当新的发送授权；只有 mark 方法成功返回才完成一次写前耐久前提。journal 接线后必须分别捕获其存储故障并保留普通权威收包、自然交接和退出；现有 snapshot wrapper 只处理本 feature 的 ValueError，不能直接假定它已涵盖 journal 的 OSError/BaseException。

没有网络、SQL、console、凭据、运行 journal、运行缓存、Git、进程或旧项目操作；未改历史证据。真实 reward/复活点/保存与运行版本验证均仍由 root 后续单独安排。本任务交付后停止写入。
