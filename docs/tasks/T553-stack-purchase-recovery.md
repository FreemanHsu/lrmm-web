# T553 · 普通3704合堆购买单证恢复

有限离线驱动，尚未真实执行。目标为当前offline153→154，slot2/name1707120702/type0，实际新66位置、六67/68/skills/quests前像与T552-02完整before_normal_close比对。仅当前visible merchant90身份与新9C、base5000/tax100允许fresh UUID买3704×1。预计GP9100→4100，原槽12普通3704×2→3，槽13不得新增；原12槽、六宠raw与投影、装备、成长、技能和任务保护。

生产`on_packet`处理真实85后检查OrdinaryPurchase inventory_observed=true、gold_observed=false、gold_received=false，立即abort自有zone并抛出ConnectionResetError停止旧buffer继续dispatch。只允许这次切点自动恢复一次155，完整新66/68/六67及技能任务核最终资产，旧cache receipt/原model/last_shop_operation/world prior_session均保持unconfirmed，观察3.2秒零9D重发，正常close155→offline156。若BE/full68先到、85不符或其它未知结果，记录真实已观察结果并停止，不重新购买或补偿。

直接生产API/session验证恢复机制，不增加Chrome正常购买UI证据，不作SQL或Windows视觉声明。无需打开仓库或取款；存款4199989900来自T552真实F8，仅后续SQL另核。运行不启动HTTP/SSH/浏览器，不读取或输出secret；仅白名单非认证原包留存。root在主集成checkout用现有配置、registry和地图缓存启动独占Probe；不要在没有当前runtime的子worktree实跑。root核查独占账户及自有TCP forwards，现有HTTP gateway保持关闭。脚本只关闭自己的连接。

import/help/digest/preflight纯离线，不构造Bridge、不触碰registry/config/cache或输出目录。预检要求当前HEAD/source digest、当前offline153文件SHA及root活动leaseSHA一致；lease字段：owner=root，status=active，character=1707120702，slot=2，source_commit、source_digest、before_offline_epoch=153、offline_state_sha256、account_ref="configured test account (not emitted)"、execution_mode="direct-standalone"、purpose含T553、非空expected_end。lease仅只读核验，不充当跨进程锁。

```text
python3 -B tests/browser/test_stack_purchase_recovery_live.py --print-source-digest
python3 -B tests/browser/test_stack_purchase_recovery_live.py --preflight-only \
  --exclusive-root-lease --source-commit <HEAD> --source-digest <digest> \
  --offline-state docs/evidence/t552-offline-final-state-02.json \
  --offline-state-sha256 <SHA> --root-lease <root活动lease.json> --root-lease-sha256 <SHA>
```

实际执行只由root将`--preflight-only`换为`--execute-one-stack-purchase-recovery --output var/t553-新目录`。无自动重跑。当前脚本至多一个目录请求，无恢复后目录重开；必要重开如出现需root另评估，不自行扩大操作。

报告沿T552形状保留steps[].step/state，成功包含before_normal_close.state完整生产快照、terminal_state、normal_close_verified、source_commit/source_hashes_stable、actual_game_server=true/synthetic_events=false。var同时保存白名单packets.ndjson、events.ndjson、cut.json及旧receipt。正常close和失败cleanup优先于报告/指纹失败。任何未完整确认下线置root_action_required。

离线验证：`python3 -B -m unittest discover -s tests/unit -p test_stack_purchase_recovery_live_driver.py`。不跑默认全套、不联网、不运行start、不读凭据/真实registry。仅验证生产状态合堆切点、旧归属隔离、一次发送、资产保护与cleanup。每里程碑由root验收集成并归档必要var/可复现材料后清理本任务树/临时分支；活跃期间保留。

离线交付验证：11项专项通过（0.888s），help/digest与语法读取通过。初始测试临时目录经macOS符号链接导致临时registry拒绝，改为resolve()并用临时selected-character绑定后验证；不是生产回归，也未读取实际runtime。full68的生产恢复与probe止损可各abort一次，测试校验至少一次关闭，不伪称仅一次。原4A有未初始化尾部，不在原包白名单；技能完整性由生产解析state与ready屏障核对。T552 report终态与额外离线GET的bridge_ms不同，两文件各自SHA绑定并独立验证同153/close152稳定字段，不更改历史证据。

本轮只创建driver/unit/task三文件；可复现SSH自清包装由root另建，agent未执行SSH、Chrome、网络、游戏或SQL。真实包序、154/155恢复、最终4100/槽12×3及156正常下线仍须root实测，离线通过不作该结论。

root接线：新增scripts/check_stack_purchase_recovery_live.sh，help/digest/preflight直接纯离线分派；执行先将唯一execution参数改为preflight在独立进程核验，再创建自己的SSH control socket/四个127.0.0.1转发，运行Probe，EXIT关闭自己control master。根先核端口空闲，wrapper不停止其他进程；本地HTTP18800不启动。实际命令用LRMM_PYTHON=.venv/bin/python sh scripts/check_stack_purchase_recovery_live.sh及上列execution参数。wrapper纳入driver来源指纹。
