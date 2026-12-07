# T503 普通8115数量存入单证恢复

有限离线交付，**尚未执行实服**。仅本任务四文件；不改production、共享helper或历史证据。root唯一实服/API/SQL/凭据/进程操作者。复用T477/T482已验切点、生命周期、正常退出和脱敏输出，不重做区域研究或庞大默认回归。

## 唯一可玩功能闭环

固定专用slot2/1707120702，无移动/quote/purchase/取回/其他消费。输入只接受完整offline123/close122，root独占lease、正常网关已停及其PID声明；进程/端口实查由root完成，wrapper只持有自身四条loopback SSH forward，ExitOnForwardFailure拒绝冲突。任何未知、切不准、拒绝、source-first或第二恢复均停止，不再尝试经济动作。

T499真实报告固定SHA `f1bfd1d172dab95e4dfe5c19da180a501eceea68afa0ea8fd00a62600afec884`，rootproof固定SHA `fa9f876767e0dc27a6f8893eecadd45fce06f6e2b3903792e02524cd79a24ec4`；另固定T494实际8115八字段profile。T499四个已confirmed UUID全部禁用，绝不复用、重放或补偿。

fresh66/六67/68读取完整当前资产；历史原public.cell仍保留75,92，真实末次75 target75,91单独核实，要求本次fresh66和恢复66均为057/[75,91]。历史pet元数据按已验持久投影比较，不改原record/hash；每次entry后冻结当次完整public/raw67，后续同entry严格。仅本人自然MP允许原已证0..max范围。无装备/无active宠/六口袋宠，12背包，bag2普通8115×10、bag3原5904×1、GP9000、技能/任务/其他槽完整不变；type1口袋8326 duration10800跨entry严格，不套用主角T493时效豁免。

实际NPC84必须满足新cap（5904/8115及stack_limits8115:999）、完整near16位置证明。第一次明确08要求60/60、空物品库/空宠库、stored_gold4200000000。新UUID只存入bag2的2件。真实production F805完整目标store0普通8115×2已应用、85源剩余尚未应用时，确认原bag2仍×10及全部其他资产，然后记录cut，abort自有zone并立即raise阻止缓冲后续dispatch；不注入假包。

production仅一次完整同角色自动重入，读取新66/六67/68、第二次明确08、唯一slot0 detail（F70403带目录count2）。当前资产必须bag2×8/store0×2，总量10；完整两域record和其他资产严格不变。旧receipt保持原单证unconfirmed/prior_session及原epoch/session/generation/target/flags，新快照和详情绝不是旧ACK。3.2秒晚timer再核一次，F7仅open2/detail1/deposit1，69仅2次，随后正常close/offline。最终两件留仓，不自动取回；后续独立SQL保存/取回由root另行组织。

## 执行与证据

import/help/digest/preflight不初始化Bridge、不读取账号/registry、不联网。所有执行源码、递归导入helper、四交付文件与固定证据必须与提交字节一致；操作前/读取前及最终复核源码和offline SHA。只有实际入口读取持久epoch。新输出为不存在的var/t503-*，保留report.json、cut.json、events.ndjson及阶段checkpoint；失败也正常清理自有连接，保留失败stage和异常类别，不输出认证材料。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_stack_deposit_recovery_driver.py
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_stack_deposit_recovery.sh --help
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_stack_deposit_recovery.sh --print-source-digest
```

root集成提交后重新取得实际HEAD/source digest，不能使用子树HEAD。root已准备的offline文件仍须当场核SHA及独占状态。先加`--preflight-only`可纯离线完整核验；唯一实际执行移除此旗标：

```sh
LRMM_PYTHON=.venv/bin/python sh scripts/check_storage_stack_deposit_recovery.sh \
  --exclusive-root-lease --allow-one-real-deposit --gateway-stopped \
  --stopped-gateway-pid 68705 --source-commit FULL_COMMIT --source-digest SOURCE_DIGEST \
  --offline-state var/t503-offline-before.json \
  --offline-state-sha256 c60ac18897ce2c0d768dbe317ce1a5d9519916fd2e6a7b908d03e00698117edd \
  --expected-offline-epoch 123 --expected-close-epoch 122 \
  --output var/t503-stack-deposit-01 --timeout 45
```

只证明真实单证后恢复及当前完整资产，不声称旧请求confirmed、SQL耐久、服务端原子性、崩溃恢复、真实浏览器或Windows对照。

## 离线交付验证与里程碑清理

36项专项通过：真实Connection/production归约与缓冲raise切断；数量2源剩8/目标2和严格其他资产；错误partial、源先到、拒绝、迟/旧包、旧UUID、取消drain、首await前attempt及无重复；fresh68和新08/detail不补ACK、晚timer不重发、一次重入、完整close；source/HEAD/offline冻结；help/digest/完整preflight禁止网络、Bridge和registry；shell无授权不启动SSH。

首轮synthetic默认数量误替换成20、随后synthetic68布局和macOS临时路径symlink已修正；数量详情guard从旧单件count1修为本次count2。上述均离线，未进行任何实服动作。原默认回归与T499真实正常四次结果复用，不重复执行。

全部独有可复现成果在四个跟踪文件，无仅留var的必要产物。提交后停写留树，由root本里程碑验收集成、核完整补丁等价/实际集成记录和独有产物后统一清理树/临时分支/附件；保留活跃/待验收/用户/main/主集成。不以阶段报告为审批节点，不由子agent删除。
