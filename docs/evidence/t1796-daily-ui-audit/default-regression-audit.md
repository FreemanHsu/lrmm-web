# 默认回归单失败：冻结源码夹具竞态审计

2026-12-11，HEAD前后均为`ae23e38a2f92dd3774b39321f275ae7ab64642e4`。本任务零HTTP/浏览器/服务控制/实服操作，未改生产代码、缓存、历史源码指纹或原归档，未提交。

结论：本次证据支持**测试夹具依赖实时仓库导致的并发漂移**，没有发现产品缺陷。可以证明测试期间提交与源码漂移均能触发相同失败，但原日志没有记录失败瞬间的两个HEAD/摘要，**不能把唯一原因精确归结为某一次root提交**。

原`var/daily-loop/default-regression01.log`保持原字节：9067项、1失败、7skip。失败是`DriverTests.test_preflight_fresh_epoch_and_lease_bind_without_guessing_assets`调用真实`preflight`时的`Frozen loaded source differs`。该断言同时比较fixture提前捕获的commit/digest与随后实时读取的HEAD/源码，不能由异常文本区分二者。

日志文件创建17:07:08、最后写入17:16:34；`99acd7a4`提交时间17:08:10，`ae23e38a`为17:08:22，均在日志写入窗口。`hashes()`还遍历web JS/JSON、gateway/browser/tools，并包含README、CURRENT、CONTRACTS，因此只稳定HEAD而同时改这些文件也可能触发夹具竞态。这里的时间说明重叠机会，不能还原具体测试调用时间。

## 证据与复验

|检查|结果|证据|
|---|---|---|
|原测试不改，记录真实head/hashes读取|1项通过；前后HEAD相同，三次摘要均`13d368dbb05326cfde9cf9156f20b3573ce3c92fe06f02b5811217291312efd3`|`default-regression-original-recheck.json`|
|合成HEAD先a后d，磁盘不变|准确复现原`Frozen loaded source differs`|`default-regression-race-reproduction.json`|
|合成源码摘要先b后c，HEAD不变|准确复现同一失败|同上，保留两次预期失败堆栈|
|修后精确目标单测|1项通过，exit0|`default-regression-isolation-check.json`|
|修后目标单测禁止读取真实d.head/d.hashes|1项通过，两真实读取次数均0|同上|
|修后整个单元模块|26项通过，exit0，类setUp禁止socket.socket|`default-regression-module-recheck.json`|

精确命令：

```sh
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest test_core_revive_return_live_driver.DriverTests.test_preflight_fresh_epoch_and_lease_bind_without_guessing_assets -v
PYTHONPATH=tests/unit .venv/bin/python -B -m unittest test_core_revive_return_live_driver -v
```

仅改`tests/unit/test_core_revive_return_live_driver.py`内该用例：用固定合成40位commit与合成source字典mock `d.head`/`d.hashes`，临时offline/lease仍使用独占TemporaryDirectory，真实历史资产与lease/epoch守卫继续运行。新增两个受控负例，确认commit或摘要不匹配时真实preflight仍拒绝。没有修改生产`tests/browser/test_core_revive_return_live.py`，没有放宽真实冻结检查。

修改后单元测试SHA256：`ba10ee6643a53dc574d80a459e272f3e934f9329d324f940166b7f522603ce62`。

生产driver保持SHA256：`68d0d85d190a8d59542b2ee8234c8839e9089ca7ce4adee70f846217595dc61c`。

`git diff --check`通过。此次没有重跑9067项整套或后续JS段，不能把原整套失败改写为整套通过。新增证据文件与SHA见`default-regression-audit-manifest.json`。
