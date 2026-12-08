# T636：背包单次交换首85中断与权威恢复

基线5f6afe4，独立codex/t636-inventory-swap-recovery。仅新增本记录、tests/browser/test_inventory_swap_recovery.py和tests/unit/test_inventory_swap_recovery_driver.py；未修改生产gateway/UI/旧报告。root唯一实服、API、SQL、Chrome、进程、隧道、配置和共享缓存操作者。agent只实现离线驱动与单测，没有执行preflight、配置读取、网络、浏览器或共享缓存生成。

## 有限交付与现有证据复用

T634 actual01完整最终末态、root proof及历史offline249/retry1分别SHA绑定。首次新完整66/六67/68/43必须先确认T634第二次换回已保存，完整十二槽、六宠、金币1719915、017/(136,79)、任务1/2=2及其他资产一致，才允许唯一一次3→4、count1、5904/5905普通单件swap。

本次入口明确为T118式owned inprocess Probe调用生产api_post('/api/inventory/transfer',七字段)，**不是本次正常UI发起**；正常UI证据沿用T634。真实UUID、完整当前前像、固定身份与独占lease、source SHA和所有输入SHA在每次非logout调用前复核；底层保留生产完整口袋写锁guard。禁止第二次83、手动resync、自动换回或结果补偿。

复用T118 current/abort/transfer once与生产StandaloneBridge.on_packet。仅在生产先应用实际源槽85后，源前像5904、源后像完整5905、目标仍完整5905、pure._observed={3}/_changed={'3'}/pending、私有真实write gate已过、唯一真实83发送成立才保存cut并abort本次owned zone，随后抛ConnectionResetError阻止缓冲target85继续派发。源85之后任何布局不是请求切断证据；full68不作ACK。无包、ready、资产或概率伪造。

生产自动恢复后，复用T615 auth_progress窄manager0→1证据与完整原连接close，最多全程一次额外认证；完整新66/六67/68/43及所有资产必须是交换后的两槽，其余完整保持。原receipt只允许unconfirmed/conflict历史，不倒填confirmed、不重发。最终正常logout。

恢复后用T128 _ReadOnlyHTTP临时127.0.0.1:0，只读Chrome初次同步/refresh/reload核真实当前资产和历史提示；服务端拒绝所有POST，浏览器路由额外拒绝POST、外部请求与WebSocket。独立fresh browser context不会发起connect/attach；生产live.refresh只读/api/state，无凭据/config暴露。截图打开现有背包面板。证据分开保存report.json、cut.json、raw-packets.ndjson、events.ndjson、history-view.json及三张实际Chrome截图。原包仅白名单66/67/68/43/85和经过真实trace确认的生产83 payload；无认证包。

## root运行

先集成三文件并冻结最终HEAD。已有T634终态SHA不可由重序列化替代：report e249014046c1db7d0b38dc01e17ea21c678a5c4f68f91821d7a55e623b435090；terminal eba4927697c92772371a216751d79a9287e0e71744da12c0e92327877f1a0be6；source57aaeb1ad337da8a682ccd6f1f218af8de6145a0。独立fresh249必须retry0/last_close=null；历史249/retry1不能作fresh。实际Probe自然从持久记录载入epoch249并再次核fresh，驱动不赋值epoch或ready。

root启动包装器可先os.getpid()取得将执行的PID，写本次lease与SHA，再os.execv到同一python CLI保持PID；执行时probe_pid必须等于os.getpid()。--preflight-only无需创建Probe或打开网络，root可独立执行输入验证。新输出必须var/t636-*不存在目录。--print-source-digest仅读源。

```sh
python3 -B tests/browser/test_inventory_swap_recovery.py --print-source-digest
python3 -B tests/browser/test_inventory_swap_recovery.py \
  --execute-inventory-swap-recovery --exclusive-root-lease \
  --source-commit ACTUAL_HEAD --loaded-gateway-commit ACTUAL_HEAD --source-digest ACTUAL_DIGEST \
  --before-epoch 249 --probe-pid ACTUAL_EXEC_PID \
  --baseline-source-commit 57aaeb1ad337da8a682ccd6f1f218af8de6145a0 \
  --baseline-report docs/evidence/t634-inventory-swap-actual01/report.json \
  --baseline-report-sha256 e249014046c1db7d0b38dc01e17ea21c678a5c4f68f91821d7a55e623b435090 \
  --baseline-terminal ACTUAL_T634_TERMINAL \
  --baseline-terminal-sha256 eba4927697c92772371a216751d79a9287e0e71744da12c0e92327877f1a0be6 \
  --baseline-proof docs/evidence/t634-root-verification-01.json --baseline-proof-sha256 ACTUAL_PROOF_SHA \
  --offline-state ACTUAL_FRESH249 --offline-state-sha256 ACTUAL_FRESH_SHA \
  --root-lease ACTUAL_LEASE --root-lease-sha256 ACTUAL_LEASE_SHA \
  --output var/t636-swap-recovery-actual01
```

lease精确字段：owner=root、status=active、character=1707120702、slot=2、source_commit/loaded_gateway_commit、probe_pid、before_offline_epoch=249、offline_state_sha256、account_ref="configured test account (not emitted)"、baseline_source_commit、baseline_report_sha256/baseline_terminal_sha256/baseline_proof_sha256、purpose含T636、expected_end非空。不绑定固定HTTP端口；只读观察器随机端口写history-view.json，不复用18800，不提供可写HTTP API。

未知、资产漂移或输入变化停止且不重试，保留失败报告；owned cleanup只关闭本Probe连接。成功仍不宣称SQL/serial或本次最终交换布局再次重登保存。恢复时的未明原receipt永远保持历史未明；当前权威布局另作事实核对。

## 离线专项验证

python3 -B -m unittest discover -s tests/unit -p test_inventory_swap_recovery_driver.py -v：13项通过，0.898秒。覆盖真实生产super.on_packet先应用source85再cut、缓冲target不派发、实际write gate、旧epoch/client/world/zone及完整前像漂移零写、写锁口袋漂移拒绝、write gate之前85不能伪证、错误target85真实投影但不认可cut、旧zone不影响新连接、生产unconfirmed与history restore不升级、fixed七字段/普通单件及输入SHA/lease缺失/重复预算拒绝。明确单元fixture只在临时resolved runtime内创建，socket禁止；没有生成实服成功输入。

## 里程碑与清理

按用户调整复用已有可靠证据，以玩家功能和恢复异常闭环交付，不重复低风险研究。不以此阶段记录作审批节点。当前等待root集成实跑和验收；不把离线专项通过冒称实服成功。没有独有必要var产物。每个里程碑验收后由root统一核对停用、实际集成/补丁等价、clean和独有证据，先归档必要原包、截图、报告和可复现材料后清理任务树/本地临时分支；活跃/未验/main/root/用户分支保留，不推送或改main策略。

# root实际01与验收

原4efb8cd集成e000d79，root13专项0.817s通过。冻结e000d79实际250入图确认T634最终复位保存，唯一83/首source3实际85后pending切断，251自动恢复完整交换后背包与旧unconfirmed历史。只读Chrome initial/refresh/reload零POST；正常offline252/retry1、close251完整。root20原包/231源指纹/全资产/截图核验通过，T635独立复核通过，见evidence/t636-root-verification-01.json。专有探针98776退出，wrapper7393 exit0，隧道关闭、lease released。

槽3=5905、槽4=5904各1，未自动换回；GP1719915/12占用槽/六宠/任务保持。本次生产api_post发起，T634正常UI证据保持独立；没有SQL serial或原子/崩溃耐久声明。原运行报告未修改，归档完整8文件。
