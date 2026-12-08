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

## T641 实际付款与恢复独立复核

2026-12-08 root 追加有限证据复核。结论：本次正常付款、刷新和恢复样本独核通过，无新增缺陷或阻塞。直接读取完整实际 report、943 条接收原包、62 条移动日志及独立 offline 终态；另用独立内存脚本断言，不调用或复述 root verifier 的通过结果。解析使用纯 `map_entry`/`inventory_entry`/`PetView`/quest/9F codec；这些解析文件及 payment/intent/client/standalone 共9文件已逐一核对冻结 `a1829e4` 内容和报告哈希，与本地一致。全源闭包证明复用 root，不称另跑全仓校验。没有写缓存、执行生产测试/浏览器/SQL或实服操作。

|实际材料|本次独核 SHA256|
|---|---|
|`docs/evidence/t641-paid-revive-actual01/report.json`|`1c239cac5d4f6fcc3db68143392f592877cc38b1996bb7ea34cdc811db07c01f`|
|`docs/evidence/t641-paid-revive-actual01/transition-packets.ndjson`|`858b2411689ab11eb425430b0588969b45d0e59822a258552b39a67abcf816fc`|
|`docs/evidence/t641-paid-revive-actual01/movement-events.ndjson`|`b0e60fad8db15ecf02b009bed2efbf1eae84a07d8271721a1ca1232558f24169`|
|`docs/evidence/t641-offline-final-state-01.json`|`f547261ccbb6bc17e944982e90fa47039ffcb2405bdcda5ba1c609c2ecc8511d`|

### 唯一付款与实际双证

唯一付款 POST 的七字段与 `payment.body` 完全一致，epoch262、UUID `2ccb23fc-1416-42d5-ba99-e95d4b4ca44c`、槽1完整源、resource28/npc6/tax100/service revision1、fee1024、gold_before1719915均绑定。生产 codec 对这些实际参数给出 `9f066401`，付款前 `zone:send:159` 为0，付款后及刷新前后均为1。全报告只有一次 `/api/pets/revive/one`，一次 open/close；没有额外经济入口。

原包第920、921、922行（从1计）连续为 epoch262 的 `9c060064` → `be6b3a1a00` → `a401`，各唯一；接收时钟分别为2135685320.078166、2135685995.074458、2135686009.658416。BE按小端解为1718891，即1719915−1024。实际SSE gold1228→owner A4 1229→confirmed1230有序且逐项存在于完整 events；前两者 received_ms 与原包相等，confirmed 收据一致。A4的完整六宠投影严格等于真实前像仅目标按 `PetView.revived()` 派生后的预期，目标同代 origin/raw 仍保留原67。

9F本身没有原始出站捕获：本结论精确边界是唯一真实POST、生产编码和实际发送计数交叉佐证，不能称“抓到原9F”。原9C/BE/A4则来自归档接收包。此次是正常完成付款，没有单证切断或真实拒绝样本。

### 完整资产及恢复保存

epoch258/259/260/261/262/263每代均恰有一条66、六条67、一条68、一条43，原包解码与各entry公开状态匹配；地图顺序023→059→017→003→057→057。全部66的金币依次为1719915×5、1718891；每代完整角色字段核对报告，跨代仅允许身份/位置与本笔金币变化。背包全部行、空装备、属性/HP、技能/SP、任务1/2均2及完整同步标志在所有有world的步骤和付款后状态严格保持。

逐字节比较36条完整120字节宠物原记录：258至262六只全部相同；263仅口袋1的record30由1变0，其他119字节保持，其他五宠全部120字节保持。本样本连96..99也没有差异，无需使用T373容差。目标恢复新67明确为state0、Lv16、XP23569、HP131/131、MP50/50、equipment_slots0；所有派生字段经原67解析与公开行逐项相等。恢复语义全行与付款后的A4全行一致，仅区分原包来源/投影元数据。口袋0仍原Lv17/HP68，口袋2至5仍死亡态，未发生额外复活。

62条 movement 日志与62个walk及完整SSE逐条相等，目标格与各计划一致、position_valid=true；恢复前发送114及接收117计数均为62。此处复核有序实际移动证据，不重做地图或碰撞研究。

### 刷新、历史收据与正常下线

同entry刷新前后完整宠物和收据严格一致，9F计数仍1。恢复263、恢复后、正常关闭前都只保留 epoch262 的 confirmed 收据并加 `prior_session=True`，本代 `pet_revive_operations=[]`、本代9F计数0；全请求表只有一次resync与一次付款，未重放。旧attempt258关闭证据含 login/manager/zone/zone 四role complete；新attempt263正常关闭为 login/manager/zone 三role complete。

独立终态与report.terminal_state仅排除采样钟 `bridge_ms`，其余字段严格相等：offline264、retry1、ready/connected=false、world=None、zone_connections0、last_close epoch263 complete。全部归档PNG哈希与report清单匹配；本次未另做视觉审查。

SQL选定保存、单证中断、真实拒绝及永久宠物身份不在本次结论内；root正在另行处理SQL，不把新66/67等同数据库全字段或崩溃耐久证明。没有追加生产修改、测试或其它产物，仅补本文；实际续审完成，已停工。
