# T036 核心首个真实 67 边界恢复探针交付

状态：仅编写并进行 Python 语法检查；未执行探针，未访问 HTTP 网关、游戏服务、控制台、SSH 或操作任何既有进程。没有提交。实服独占运行、SQL serial 核对及最终验收由主 agent 完成。

交付文件为 `tests/browser/test_core_recovery.py`。遵循 `docs/tasks/T036-core-partial-recovery.md`，并读取了 HP/NPC 恢复探针、普通核心实服探针、StandaloneBridge、CorePickup 与核心协议调查。

## 行为与边界

- 使用 StandaloneBridge 子类和既有隧道，不启动 HTTP listener、不重启现有网关。运行时先读 `127.0.0.1:18800/api/state`，必须 offline 且 disconnected 才登录。
- 入图完成屏障要求 ready + pets_snapshot_complete；记录所有当前七宠、全部库存和实际运动槽。原先已得到的第七只核心也是必须保留的基线，不作为样本。
- 只对 112 当前视野的 419/420 进行普通攻击。主人与实际三个出战 slot 的攻击和停止都通过 api_post；每个目标最多 30 秒，停滞目标 key 不再尝试，整体最多 150 次确认击杀/900 秒，可用参数调低。任一参战者死亡、HP 低于 50%、epoch/地图改变即停止。没有巡逻、传送、管理命令、概率修改、物品使用或宠物管理。
- 候选必须是本轮攻击开始前 drop_generation 之后的新 kind1，种类匹配刚确认死亡的目标，落点在死亡位置三格内。未使用历史 entity/drop ID。保存该新 70 的真实非认证正文及其 generation；旧地面核心不能入选。
- 必要时将四个实际活动运动 slot 都发往核心的可走 cell，使用 send_move 原校验，最多四步、30 秒，等待确认以及服务器 clock/deadline。无权威进展或不可通行即退出 partial，不盲重发、不绕过网关。
- 只发送一次当前 epoch `/api/core/pickup`。收到 121 字节真实 67 后先调用 super 应用；仅新空 storage1 槽、匹配候选 resource、同 epoch/request/drop、operation 仍 pending、自己的 87 尚未应用时，保存 cut.json，然后 abort 自有 zone socket 并 raise ConnectionResetError。即使后面的 87 已在 TCP 缓冲区也不会继续调用其应用逻辑。旧七宠 67 更新不触发；只切一次。
- 等自动恢复至新 epoch + ready + 完整宠物快照，验证恰好新增一槽/共八宠、该槽 resource 正确、旧七宠 storage/slot/resource/name/variant 保持。允许正常 HP/经验改变；库存除正常 duration 倒计时外必须完全一致。
- 发送统计跨所有 epoch 保留，始终要求总 81 数为一。恢复后再调用旧 epoch 请求验证网关提前拒绝且不发送；之后正常 logout/login 再验证新增核心与原资产保存。
- finally 停止普通战斗、正常 logout，并只 cancel/gather 本探针所有权内的任务。最终报告记录 ended_offline、cut、新宠记录、源 SHA、commit、逐步快照、攻击/运动预算与旧 epoch 拒绝证据。

## 主 agent 审查后运行方式

本交付没有运行下面的命令。主 agent 取得独占窗口并确认其他工具离线后，才可自行运行：

```sh
python3 tests/browser/test_core_recovery.py
```

可用 `--max-kills` 和 `--max-seconds` 降低预算；不能超过 150/900。运行才创建 `var/core-recovery`，若该目录已存在则拒绝覆盖，先由主 agent 归档已有证据。输出 `events.ndjson`、真实切点 `cut.json`（仅切点发生时）和最终 `report.json`。不会创建 `var/core-live` 或其它探针的输出。

每个 record 步骤、攻击尝试开始/结束、确认击杀、新候选以及移动步骤都会增量保存 report.json；通过同目录临时文件原子替换，方便长时间运行与上下文接续时读取完整检查点。finally 的清理仅操作本探针 bridge、它自己的 runner/socket 和 bridge.tasks，不调用现有 HTTP 网关的控制接口或处理其它进程。

`passed` 仅意味着本次新自然核心、真实 67 切点、自动恢复以及正常重登都通过；没有新样本或安全/有界移动停止则为 `partial_no_random_sample`，并附具体 partial_reason。若已见候选但无法靠近，报告保留候选，仍不宣称恢复通过；切点未发生/恢复断言未满足则为 failed。

这不是整个核心流程的最终实服验收，也不是 SQL serial 保留证明。主 agent 应结合本次运行前后只读 SQL，确认原七个 serial 保留且只新增一个 serial；不能把原七宠的 HP/经验变化当成新宠物。

## 已做验证

只执行 `python3 -m py_compile tests/browser/test_core_recovery.py`，结果由交付时的工具输出确认。没有 import 执行、网络调用、浏览器调用或真实恢复实验；不把语法检查写成实服通过。
