# T634：正常背包有限交换、刷新与保存恢复驱动

基线91729db，独立分支codex/t634-inventory-swap-live。仅新增本记录、`tests/browser/test_inventory_swap_live.py`、`tests/unit/test_inventory_swap_live_driver.py`。root正在主集成分支扩展现有七字段transfer接口及正常背包UI，驱动依赖其集成后的swap能力。子任务只离线实施；未运行Chrome、HTTP、配置读取、实服、SQL或实际输入preflight，未伪造实服passed输入。root独占实际游戏操作、进程与配置。

## 完整可玩流程

1. root持有fresh网关独占lease，核当前加载源、PID和独立offline246/retry0。T630历史terminal246/retry2及完整login/manager/zone关闭证明单独绑定，不能冒充fresh状态。
2. 正常登录与slot2选择各一次，新66/完整68/43及六宠绑定实际1707120702、type0、017/(136,79)、任务1/2=2、GP1719915、12占用背包槽。完整资产来自根审T630 actual01，不再从已消费357构造中间状态。
3. 打开正常bag-panel，source3=5904、target4=5905，UI自动数量1与交换预览。取消一次，零POST/83；重新正常选择后只确认一次。
4. 当前七字段请求、完整前像、真实pending→两个85 typed SSE→confirmed与83+1/85+2计数齐全才接受第一次交换。全装备、其余口袋、金币、成长、技能、任务与宠物保持；不把full68当ACK。
5. 硬刷新零POST、同会话原收据保持。唯一生产resync通过既有有界认证与关闭证明进入新entry；新完整68实际显示交换后两槽，完整其他资产保持；当前inventory_operation/inventory_previous为空，第一次confirmed证据仅在报告中保留，不倒填旧ACK。
6. 恢复已验、第一次已双85确认后，经正常UI再次明确选择3→4并生成新UUID，以当前完整反向前像发起第二个独立交换；再次双85确认，将两件物品交换回原位置。这不是未知结果补偿。
7. 正常下线并核当前attempt/public/retry全部连接关闭。成功恰好login/select/resync/logout各1、transfer共2。

总时限600秒含预留关闭；零移动/NPC/战斗/拾取/消耗/其他资产操作。未知、拒绝、partial不重发、不补偿、不自动再登录。失败保存原快照/收据/事件后，仅沿现有已归属连接清理；未知ownership留root_action_required。未实测人为部分包中断，不宣称serial SQL、第二次交换的重登保存或全客户端完成。

## 复用与写前保护

复用T615的正常登录、slot2选择、独立SSE、auth_progress及全会话最多一次有完整证据manager0→manager1窄分支、实际66/68/43入口、T373六宠跨entry窄差异、静态资源SHA、Google Chrome执行、错误留证与正常关闭。guard/entry/wait/response用独立FunctionType只读namespace绑定当前小适配器，旧模块globals未修改。

资产直接比较真实全字段；pending窗口仅允许两目标槽各自处于原前像或互换后像，所有非目标资产仍精确。写前expected_post重新对完整当前资产和选择时快照比较，不沿用pending宽限。此race在纯测试用读到的变更前像验证，绝不在实服制造风险。生产更低层socketguard由root/T635单独验证，不在此冒称再次验证其实现。

每个transfer恰含`epoch/request_id/source_slot/target_slot/count/expected_source/expected_target`；固定3/4、count1、5904/5905各1、附加字段全0。正文多字段、bool/错量/错槽、旧ID、缺第一次确认或缺恢复验证均不能越过门禁。source集合含当前gateway/web、所复用driver及新三文件；实际输入与lease的SHA在preflight及每次非logout写前/成功结束重验。所有HTTP、当前receipt、两85 before/after、SSE顺序、计数、恢复快照、静态加载与正常下线写入tool=T634报告。

## root使用

先将本分支成果集成到包含生产swap实现的root分支，冻结最终HEAD。仅root执行：

```sh
python3 -B tests/browser/test_inventory_swap_live.py --print-source-digest
python3 -B tests/browser/test_inventory_swap_live.py \
  --preflight-only --exclusive-root-lease \
  --source-commit ACTUAL_HEAD --loaded-gateway-commit ACTUAL_HEAD \
  --source-digest ACTUAL_DIGEST --gateway-pid ACTUAL_PID --before-epoch 246 \
  --baseline-source-commit d9c14b14214512ba8817c983b51591b2deeaf587 \
  --baseline-report docs/evidence/t630-completed-recovery-actual01/report.json \
  --baseline-report-sha256 7d6e5bd27b01d2aa2ce3faeeace8952f6642606aabd3c92b3bf4ecdaa32af70d \
  --baseline-terminal ACTUAL_T630_TERMINAL --baseline-terminal-sha256 ACTUAL_TERMINAL_SHA \
  --baseline-proof docs/evidence/t630-root-verification-01.json --baseline-proof-sha256 ACTUAL_PROOF_SHA \
  --offline-state ACTUAL_FRESH_OFFLINE --offline-state-sha256 ACTUAL_FRESH_SHA \
  --root-lease ACTUAL_T634_LEASE --root-lease-sha256 ACTUAL_LEASE_SHA
```

lease需要owner=root/status=active/character=1707120702/slot=2/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=246/offline_state_sha256/account_ref=`configured test account (not emitted)`、baseline_source_commit、baseline_report_sha256/baseline_terminal_sha256/baseline_proof_sha256，purpose含T634且expected_end非空。独立fresh状态必须retry0、last_close=null，历史terminal原retry2不改。

实际执行将`--preflight-only`替换为`--execute-inventory-swap-live --output var/t634-swap-actual01`；输出必须是新目录，不能覆盖或自动再跑。历史terminal的实际SHA必须与root proof对应；source/hash/lease均由root实际冻结，不能复制占位符。root另存原非认证83/85/66/68/43、截图与关闭证明后再标实服结果。

## 离线验证和里程碑清理

`python3 -B -m unittest discover -s tests/unit -p test_inventory_swap_live_driver.py -v`：15项通过，0.505秒。覆盖真实根审输入不变/坏绑定拒绝、历史与fresh区别、七字段/完整写前前像、普通单件限制、partial/unchanged/recovery、双85 typed+计数/full68不能补ACK、固定两swap预算/新ID/未知不重发、写前guard零POST拒绝改变前像、刷新与恢复无重发/无旧ACK，以及非目标资产与非法写停止。测试的变更快照与typed事件仅为明确纯单元fixture，不生成实服成功输入。

按用户最新推进要求，以正常入口→服务器权威结果→恢复异常闭环交付；复用现成可靠证据，未扩展无关研究或重跑低风险默认全套。本任务无必要独有var产物。root在里程碑验收并集成后，核子任务停用、补丁等价或实际集成记录、clean与无独有未保存成果，归档必要证据和可复现材料再清理此任务worktree及临时本地分支。保留活跃/待验/未集成果、用户分支、root与main；不推送、不改main推进方式、不重写历史。

## root实际01
原5614094集成57aaeb1，15专项0.529s通过。实际新247→首swap双85→刷新零POST→新248完整入图保存交换后布局→新UUID换回双85→offline249retry1。全程LOGIN/SELECT/TRANSFER/RESYNC/TRANSFER/LOGOUT，仅各既定预算；无经济消耗或其它游戏操作。24原包/root完整源与资产审验通过，evidence/t634-root-verification-01.json；恢复截图已目视，实际奇卡头盔/铠甲槽3/4交换可见。PID96027停止、wrapper90292退出143、lease released。第二次最终存档/serialSQL和单85中断仍未验证，不能扩大为全部交换完成。
