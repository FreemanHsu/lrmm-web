# T624：返程提交驱动独立 fresh gateway 交接

基线 `fe98b93a423b6cc10401488e624de43e6ad1d61f`，独立分支 `codex/t624-return-fresh-gateway`。仅修改 T615 driver、对应专项单测与本文。已读 CURRENT/CONTRACTS、T615、T621，以及 T618 修正后的 preflight/fresh_gateway/guard/专项；复用既有路线、资产、经济和恢复证据，没有扩大区域研究或重启全量验证。

## 确定问题与修复

T615 原 preflight 把历史 `leaf_terminal` 直接赋为 `offline_state`。未来真实 T618 正常恢复并关闭后的 terminal 保留 retry 至少1和真实 last_close，无法满足新网关 LOGIN 所需 retry0/last_close=None。不能改写历史 terminal 来通过检查。

- 新增必填 `--offline-state` / `--offline-state-sha256`，指 root 独立归档的实际 fresh 网关状态。fresh epoch 必须等于 `before_epoch` 和历史 terminal epoch；严格 retry0、last_close=None、standalone/offline/无连接/无世界/无 pending/无选角/无 Zone/handoff。
- 历史 `leaf_report` / `leaf_terminal` / `leaf_proof` 继续经过原成功、唯一 confirmed 领取、完整资产、源 commit/SHA、完整关闭 identity 与六口袋门禁。T613/T618 兼容范围不变；本补丁不允许 failed/partial 采集结果进入返程。
- lease 的 `offline_state_sha256` 绑定独立 fresh 文件；historical SHA 仍由 leaf proof 独立绑定。四个输入及 lease 都在 preflight 和运行期 frozen 中核字节 SHA，报告 input_bindings 增加 fresh SHA。
- 正常入口先核 fresh；实际 POST LOGIN 派发前再次核当前观察值与独立归档。仅顶层 `bridge_ms` / `last_event_id` 可变，其余字段全等；允许观察时钟变化不等于允许归档文件字节变化。
- T615 继承的是 T609 `test_quest2_017_live.Run`，并自行覆盖完整 guard。修复直接放在这个实际 guard 的 LOGIN 分支，不复制 T618 的父类转发方式，也不 monkeypatch 公共 helper。

## root 后续输入

原 T615 命令必须新增以下参数，不能使用本文合成 fixture 或改写旧 terminal：

```sh
--offline-state ACTUAL_FRESH_OFFLINE_JSON \
--offline-state-sha256 ACTUAL_FRESH_OFFLINE_SHA256
```

root 在实际取得自然357、召回/恢复/正常关闭且独立根审通过之后，绑定真实 leaf 三输入、fresh 网关、当前加载 commit/源码摘要/PID 与 purpose T615 的 lease；再按原 T615 的 preflight 与唯一执行入口推进。旧 T615 文档保留历史原样，新增参数以本文和当前 `--help` 为准。

本任务没有实服/API/浏览器/服务进程/SQL/配置/共享缓存权限，未使用账号，未执行实际输入 preflight、返程或提交。任务下达时真实 T618 仅已击杀并自然出现357，尚未拾取；本文不把该状态或单测合成成功形状称为成功采集。

## 离线验证

```text
python3 -B -m unittest discover -s tests/unit -p test_quest2_return_submit_live_driver.py -v
Ran 29 tests in 3.997s
OK
```

复用原24项，新增5项覆盖：合成历史 retry1/非空 last_close 与独立 fresh 分离；fresh/history SHA、lease、两个 epoch 的错误拒绝；正常入口→继承 click→T615 实际 LOGIN guard 接受仅时钟/事件ID漂移；normal 与派发间历史状态/关闭记录/packet_counts 变化拒绝；运行期独立 fresh 文件被改写时零派发、零预算、无 ownership 并 poison。测试不 mock `offline`、`fresh_gateway`、`guard`、`click` 或 `frozen`，仅模拟 UI/状态与已冻结源码；成功 fixture 明确标为合成、只存在临时目录并自动清除，绝非真实输入。

`--help` 确认两个新参数；动态 `--print-source-digest` 和 `git diff --check` 通过。未跑默认全量、T618 旧专项或真实游戏。不宣称返程、成功提交、重登或 SQL 保存已验收。

## 验收与清理

本任务无独有 var 产物，必要实现、测试与可复现命令均在三份归属文件中。子任务提交后 clean 停工，等待 root 集成验收。每个里程碑由 root 核任务停用、补丁等价或实际集成记录（cherry-pick 不仅看祖先）、clean 且无独有未保存成果，先归档必要证据和完整历史，再清已验任务树与临时本地任务分支。保留活跃/待验/未集成果、用户分支、当前集成与 main；不推送、不重写历史。本任务未执行删除。
