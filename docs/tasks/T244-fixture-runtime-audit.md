# T244 — 离线 recovery fixture 运行目录隔离审计

2026-12-07；root 分派基线 acd3fb2，共享工作树含 root 的未提交 T243/Standalone 接线。状态：补丁与定向验证已交付，待 root 独立验收；未执行 Git 或提交，未运行完整默认套件。

## 范围与发现

已读 `docs/CURRENT.md`、`docs/tasks/T241-starter-reward-session.md`；仓库及父目录没有适用 AGENTS，tests/docs 下未找到 AGENTS。静态扫描 `tests/unit` 的 StandaloneBridge 与 Probe 构造，四个 recovery 模块均调用实际浏览器 Probe 的构造函数，随后进入 StandaloneBridge/Bridge。

`selfheal`、`shop_purchase`、`inventory_transfer` 三个 fixture 原来仅 patch `bridge.RUNTIME`；`standalone.RUNTIME` 是单独导入的模块变量，构造创建 journal、首次奖励 journal 以及 Standalone 日志仍会采用真实运行路径。三个 fixture 现均先将 `Path(TemporaryDirectory.name).resolve()` 同时 patch 到两个模块，再构造 Probe；patch 生命周期覆盖 setup、测试、teardown，cleanup 后删除临时目录。

`core` 通过 `CoreSession → GameplaySession → test_standalone.SessionTests` 继承 root 已修复的双 RUNTIME 隔离，无需重改共享 fixture。原 `probe.OUT` 在 Probe 构造后才 patch；现提前到构造前，显式 resolve，并注册 cleanup。原 dispatcher/client/world 状态移交保留。shop 的独立 baseline 文件 fixture 也显式 resolve 临时目录。

未改生产代码、浏览器 probe 工具、共享 fixture 或公共文档。静态发现 `test_quest_dispatch.py` 的 capture 局部覆盖仍直接用 `Path(self.tmp.name)`，但已是临时目录且不构造 journal；已报告 root，按 root 指示不扩改。

## 逐一构造路径证明

令 `T = Path(TemporaryDirectory.name).resolve()`。本次定向运行以包装器在每次 Standalone 构造调用原实现之前验证 `bridge.RUNTIME == standalone.RUNTIME == R`、`R == R.resolve()`，且 R 位于系统临时目录内；原实现返回后再核实际对象持有的两个 journal 路径及日志路径。

|构造入口|实际次数|RUNTIME 与输出路径|
|---|---:|---|
|core 共享 setup 的 `standalone.StandaloneBridge()`|4|R = T / runtime；创建 journal、奖励 journal、初始 Standalone 日志均位于 R|
|`test_core_recovery_probe` 的 `core_recovery_probe.Probe()`|4|R = T / runtime；两个 journal 位于 R；Probe 的 OUT 在构造前已为 T，随后恢复共享 setup 的临时日志与状态|
|`test_selfheal_recovery_probe` 的 `selfheal_recovery_probe.Probe(self.output)`|15|R = self.output = T；两个 journal、日志、cut/report 输出均在 T|
|`test_shop_purchase_recovery_probe.make_probe` 的 `shop_purchase_recovery_probe.Probe(self.output)`|28|R = self.output = T；覆盖 setup 及测试内重复构造；两个 journal、日志、cut/report 输出均在 T|
|`test_inventory_transfer_recovery_probe.make_probe` 的 `transfer_recovery.Probe(self.output)`|23|R = self.output = T；覆盖 setup 及测试内重复构造；两个 journal、日志、cut/report 输出均在 T|

合计 74 次构造。实际路径断言为 `_creation_journal._path == R / 'character-creation-journal.json'`、`starter_reward_journal._store._path == R / 'starter-reward-journal.json'`，以及 Standalone 初始化返回时 `log == R / 'standalone-events.ndjson'`；不是仅检查 fixture 变量。

## 定向验证

`.venv/bin/python -B` 运行四个模块的 unittest suite：**45 项通过，0.256 秒**。模块为 `test_core_recovery_probe`、`test_selfheal_recovery_probe`、`test_shop_purchase_recovery_probe`、`test_inventory_transfer_recovery_probe`。普通复现命令：

```sh
.venv/bin/python -B -m unittest discover -s tests/unit -p 'test_*recovery_probe.py'
```

此次实际执行还加了临时进程内保护：审计 hook 拒绝网络 connect/bind/DNS、子进程及真实 var/config 路径文件操作；`os.open` 包装器跟踪 dir_fd 解析相对路径；settings account/local_config 被设为禁止调用。最终所有保护计数为零。`-B` 禁止生成 Python 字节码缓存；没有启动 probe main、HTTP listener、登录、SQL、网关或其他外部进程，没有读取真实运行 journal 或凭据。

审计脚本首轮误将 `os.open('var', dir_fd=<private directory>)` 当作工作目录下的 var，造成 43 项 setup 保护性失败、2 项通过；它实际是在遍历 `/private/var/...` 临时目录。该轮没有穿过保护访问真实 var。随后修正审计器，使相对路径按跟踪的 dir_fd 解析，重新运行上述 45 项全部通过；未因此放宽或改动产品代码和测试业务期望。

## 未验证边界

本任务证明这四个 recovery 模块在当前共享工作树上的临时运行路径隔离与既有行为回归。其他单测构造入口仅静态核查；完整默认回归、T243 生产接线验收及最终 Git 差异/提交由 root 负责。没有实服、真实奖励领取、实际持久存档、SQL 或部署结论。
