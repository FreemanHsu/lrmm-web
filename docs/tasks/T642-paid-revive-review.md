# T642：单只付费复活有限独立审查

2026-12-08，基线 `6879a4d2bddfaf0a031982b87ec384303dd60296`。结论：限定范围未发现需要先修复的生产缺陷；T635 的写前包误认 ACK 问题在此已有明确门禁。继续按 T640/T641 完成正常玩家入口、唯一实际付款和恢复保存验收，不因本审查重启价格、区域或成熟离线验证。

本次仅静态读取 payment session、intent、standalone/client 接线、必要继承门禁和现有关键测试及 T640/T635 合同。未执行测试或网络/API/浏览器/实服/SQL操作，未读取配置凭据、修改进程或缓存；只新增本文，无提交、分支、工作树或独有 var 产物。root 保持唯一实际操作权。

## 唯一 9F、写前全前像与共锁

`gateway/pet_revive_payment_session.py:233` 在共享 `request_lock` 内验证严格七字段、当前 epoch/owner、请求编号及类型；同 UUID 同意图直接返回缓存，换意图拒绝，256 条收据不淘汰。`check_shop_idle` 和 `_pet_revive_other_idle` 在准备时阻止其它未决经济/移动动作，真实写入 guard 再查共锁。

`_pet_revive_candidates` 与 `_pet_revive_payment_selection`（78、220 行）绑定真实 owner 全快照与公开宠物全行、目标完整源、当前服务各字段、服务查询已写状态、可信 fee/profile、当前金币及其连接归属。写锁内还比较冻结的完整宠物快照和 quote；NPC对象身份/格位、当前位置证据、完整入图和存活状态沿继承门禁再次检验。此处“全前像”明确指复活相关完整宠物生命周期、服务、报价及金币，并不宣称冻结所有无关背包字段；全其它资产保持仍由 T640 实际验收比较负责。

`guard`（278 行）在 `GameClient.send_guarded` → `Connection.send` 的真实连接锁内运行：先复核上下文/当前pending、共锁及冻结前像，再 `prepare()` 重建当前 `skill_rx_seq` floor，最后置 `write_started=True`。`gateway/client.py:30` 的 guard 到 `writer.write` 无 await；drain 在实际 write 后才让出执行。因此写后 drain 期间真实 BE→A4 可以确认，迟到 drain 错误不会覆盖已确认终态。

尤其 `observe_pet_revive_payment`（178 行）在 `write_started=False` 时直接终结为 unconfirmed 并恢复，不将当时收到的 BE 或 owner 更新当本笔 ACK。它也使等待锁时源宠/其它宠事件直接撤销预留；后续 guard 因 pending/上下文失效拒绝写，不能出现零 9F 的 confirmed。无需复制 T635 修复。

复用现有 `test_write_lock_rechecks_full_snapshot_service_quote_gold_npc_and_readiness`、`test_pending_blocks_all_shared_actions_including_service_reads`、`test_reverse_busy_and_complete_barriers_reject_before_reservation`、`test_late_drain_error_preserves_confirmation` 及严格 schema/同 UUID 测试。它们使用真实 Connection 写锁；本次读取测试内容，未重新执行，也不把既有分项覆盖表述为新增完整端到端用例。

## BE → A4 权威确认

`standalone.py:344` 每包推进 RX 序号；BE 解析后先更新真实金币，再把旧/新余额交给 payment（435 行）；owner 更新先完成生命周期应用，再提交实际 before/after（193 行）。付款 intent 不改变资产。

`pet_revive_intent.py:130` 忽略旧 epoch/floor，验证 BE 是实际绝对余额且不夹带生命周期变更；owner 事件通过生命周期重放核真实 transition。它维护连续快照、目标源 generation/完整记录及前余额。正费扣款前的等余额 BE 只保持 pending，实际预期余额 BE 才立首证；重复同余额不再扣款。只有其后同目标 A4 才 confirmed；A4先到、错槽、异额、源换代或遗漏生命周期观测均不成功。原版包无本地 UUID，因此这里只保证当前连续观测和写后边界，不增加虚构服务端事务身份。

复用现有 `test_exact_one_write_authoritative_be_then_a4_and_idempotent_receipt`、`test_a4_without_be_conflicts_but_real_pet_still_updates`、`test_unexpected_be_conflicts_without_refund_or_resend`、`test_same_source_bytes_new_generation_conflicts`，以及 intent 的完整源、错槽、漏 revision、floor、零费与原始 transition 校验。服务本地 close 只隐藏窗口，付款保留；NPC消失/更换或服务改变导致保守恢复，相关已有测试可复用。

## 首 BE 后断线、旧收据及恢复

首 BE 只使 intent 记住已观察扣款，receipt 仍 pending。`finish_pet_revive_payment`（141 行）仅终结 pending，并调用 `finish_unconfirmed` 锁定纯状态；清空 pending 后迟到包不会再交给旧操作。

`standalone.set_phase`、`begin_transition`、`logout`、`run_session` 均在破坏旧 ownership/epoch 前封存未决付款。新 66 的 `reset_pet_revive_entry` 清本代请求表，仅同角色复制旧终态并标 `prior_session=True`，不携带 pending/pure；真实新 66/67 反映保存结果也不能升级旧 unconfirmed。旧 timer 检查终态；恢复 abort 仅针对捕获的 client/world/zone，不能关闭替代连接。付款没有重试、退款或恢复补发分支，旧 epoch HTTP 重放也在缓存查找前拒绝。

复用 `test_partial_timeout_seals_unconfirmed_and_keeps_real_balance`、`test_transition_seals_old_epoch_and_old_timer_never_aborts_replacement`、`test_actual_new_entry_preserves_only_same_character_terminal_history`、`test_stale_context_drain_returns_terminal_without_new_world_event_or_abort`，以及发送 timeout/cancellation 测试。现有测试分别覆盖首 BE 单证封存和跨 entry 历史隔离；本次没有真实断线样本，不将组合推理称实服验证。

无需为数量新增测试或生产补丁。剩余交付沿 T640：真实唯一 9F/BE/A4、刷新零业务 POST、正常恢复后当前金币/完整目标宠物保存和其它资产保持；如执行限定口袋2单证中断，必须实际捕获 receipt 仍 pending 的首 BE 切点，否则如实记录未实现，不能由恢复资产倒推旧确认。

本审查已完成并停工。里程碑后由 root 先归档必要材料，再按已验收集成、停止使用、无未保存成果条件清理任务树/临时本地分支；本任务无树/分支可清理，不触碰活跃 T641 或主集成分支。
