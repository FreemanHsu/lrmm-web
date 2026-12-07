# T517 金币单证断线恢复探针

2026-12-08；基线 `4651d5b`，分支 `codex/t517-storage-gold-recovery`，独立树 `/Users/jun/.codex/worktrees/t517/lrmm-web`。仅新增本文件、`tests/browser/test_storage_gold_recovery.py`、`tests/unit/test_storage_gold_recovery_driver.py`、`scripts/check_storage_gold_recovery.sh`。本轮是离线交付，没有实服、HTTP、SQL、账号、进程管理、缓存或原资料操作；只读 root 明确提供的完整离线 JSON。所有测试生产实例的运行目录均替换为临时合成夹具，socket 禁用。root 保持唯一实服操作权。

## 一次完整恢复闭环

复用已验 T477/T508 Probe 的正常登录、唯一 slot2 选择、生命周期、归属 abort、失败封口和完整正常 close。复用 T514 的当前金币能力/NPC 门禁及已核资产投影；不重跑正常四笔、浏览器、移动或低风险研究。实际前像是 T514 `c0a05294484ceb5f7929c6134de3062b4f0595fd` 的 slot2/1707120702、057/[75,91]、P9000、S4200000000、60/60 空仓、12 背包、bag2 普通8115×10、六口袋宠。冻结报告与最终 rootproof 的完整 SHA，并明确排除已完成四个 UUID。

root 下一次运行仅允许：初始新08、一个全新 `withdraw amount=100`（`F7 npc 0A 02 64 00 00 00`）、唯一自动同角色重入、新08；两个入图69。零 detail、物品、购买、移动或额外经济，不自动 deposit100。真实 NPC 索引来自当前 NPC84，不能硬编码历史索引。

`Probe.on_packet` 先调用原 `StandaloneBridge.on_packet`，生产 BE 真正写入 P9100、金币模型记录 `gold_observed=true`，且 S 仍4200000000、`stored_gold_observed=false/status=pending` 时才保存 cut。核当前原 operation/context/角色、一次实际发送、生产 `skill_rx_seq == sequence_before+1 == operation.last_rx > operation.barrier`，保存 BE 原 bytes、真实序号/屏障、完整 public/仓库/收据。随后只 abort 原持有 zone 并抛 `ConnectionResetError`，阻止同 buffer 下一 F8/0B 继续 dispatch。不是伪包、前置 hook 或宣称未收到网络 bytes。

唯一自动重入必须有新66、六67、新68，原 login/manager/zone 完整关闭、新 epoch=旧+1/retry=旧+1、新 entry generation、同一受保护角色选择；新08确认 P9100/S4199999900、总4200009000、60空仓与所有非金币资产。实际66/67/68 bytes 和接收序号均保存。跨 entry 沿已验持久投影比较自然本人 MP，原六宠 `record_hex/raw_hash` 额外要求完全一致；同 entry 全部实际 public/raw 严格冻结，仅按阶段要求真实 P9000→9100，不删金币字段或替换实际报告值。

旧金币最后收据必须与 cut 完整相等，仅变为 `status=unconfirmed/reason=incomplete_evidence/prior_session=true`；原 epoch/session/generation/request/两证标志均不补写。按 T513 实际接口，新 entry 的 `storage_gold_operations` 必须为空，而 `storage_gold_operation` 保留旧最后收据；不套用旧物品历史数组格式。再等3.2秒核旧 timer 无重发，最后正常 close/offline。100GP留携带，供 root 后续所选保存核验；此工具不声称旧 ACK 成功、SQL保存或崩溃原子性。

缺切点、先 F8、拒绝、未知、前像/非目标资产变化、身份丢失、失败 checkpoint、额外重连均停止；不重复经济操作。失败仍落报告与实际正常关闭结果。当前 guard 在写锁内继承生产两余额/全资产重验，并另限生命周期发送预算。

## root 实际入口

所有 import/help/source digest/preflight-only 完全离线；不会构造真实 Probe、读 registry、建立转发或访问账号。先把本提交验收集成，再在主库当前 HEAD 执行，不能使用子树 commit 代替集成 HEAD。source digest覆盖全部实际本地导入助手、gateway Python、四交付文件和两个固定证据；preflight逐文件核 `git show HEAD:path`，动作及末尾再冻结源/HEAD/离线输入。

最新完整 HTTP 输入为 `/Users/jun/Repos/lrmm-web/var/t517-offline-before.json`，SHA `9c458ceb4878a8ceb44a6102e79d2f2f8d21677f3a60904d0836607b1b89d6da`。它与 T514 报告 terminal 各自固定并核完整 offline131/close130/retry0/zone0，允许实际 metrics/时间不同，绝不声称全对象相等。live 分支在构造 Probe 前才要求本地 registry131/ready；root须现场保持唯一操作权和网关 PID84394 已停止的真实状态。

```sh
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_gold_recovery.sh --print-source-digest
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_gold_recovery.sh \
  --preflight-only --exclusive-root-lease --allow-one-real-withdraw \
  --gateway-stopped --stopped-gateway-pid 84394 \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state /Users/jun/Repos/lrmm-web/var/t517-offline-before.json \
  --offline-state-sha256 9c458ceb4878a8ceb44a6102e79d2f2f8d21677f3a60904d0836607b1b89d6da \
  --expected-offline-epoch 131 --expected-close-epoch 130 \
  --output var/t517-gold-recovery-01
```

实际执行使用同组已核参数去掉 `--preflight-only`。输出必须尚不存在、非 symlink、直接位于主库 `var/t517-*`；任何未知结果停止，不重用这组历史前态重新尝试。wrapper只建立自有四 loopback forwards（34005/33286/33167/33168）、`ExitOnForwardFailure=yes` 遇冲突退出，只以本次新 ControlPath 关闭自己 SSH master，不杀别人的服务，不开 HTTP listener。独占 lease/84394 stopped 是 root 明确事实声明，工具不替代进程归属检查。

## 有限离线验证与交付

`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold_recovery_driver test_storage_gold_session test_storage_gold_integration`

62项通过，其中32项新增探针测试。使用真实生产 dispatcher、Gold/Purchase/Item/Storage 会话与真实 Connection 写锁，只有传输 writer/map/runtime 为离线合成夹具。覆盖生产BE归约及后续同buffer F8阻断、源序号/旧序号、先F8/错额/同额/共享拒绝、单次尝试在await前消费、写锁内前像变化、取消drain、禁其它请求与预算、checkpoint失败/原zone归属、全资产/raw漂移、重入新68+08/旧timer/精确旧收据、一次重入、恢复余额/总额/资产反例、正常与不完整close、固定源/HEAD/离线SHA、纯preflight与wrapper不启动SSH。首轮测试夹具误用`write_lock`（实际为`lock`）及错误断言异常类型已修正；没有生产修改，没有真实失败交易。`sh -n`通过；提交前`git diff --check`通过。不运行默认大套件，不把合成测试当作实际恢复验收。

提交后停止写入，等待 root 有限审查与唯一实服运行。没有必要成果仅留此子树 var；四跟踪文件即离线交付。未来实际产物为主库新输出目录的 report/cut/events，以及原完整 offline-before 输入，应由 root 在里程碑验收时一并归档。每个里程碑核子任务已停止、实际集成或 cherry-pick 补丁等价、无未保存/独有成果后，再清本任务树和临时本地分支；保留活跃/待验/未集成果、用户分支、主集成及main，不重写历史、不推送。
