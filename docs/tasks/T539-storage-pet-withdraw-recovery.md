# T539 宠物仓库取回单证恢复

基线fd05a0d；仅新增本文件、tests/browser/test_storage_pet_withdraw_recovery.py、tests/unit/test_storage_pet_withdraw_recovery_driver.py、scripts/check_storage_pet_withdraw_recovery.sh。root唯一实际执行者，必须等T538后态SQL验收后执行；不pin未来SQL、不改历史前态。子任务仅离线，生产实例构造前temporary runtime并禁socket，不读真实registry/凭据、不联网、不操作实服/浏览器/SQL/进程/cache/原目录。

复用T535/T517正常登录、全角色保护、唯一自动重入、归属abort/正常close、源递归指纹。显式重写withdraw方向，未字符串改写旧源码或全局猴子补丁。固定T535 source5dbab57实际passed/report/rootproof/offline142及T531/T527历史原failed，永久禁止五个旧UUID。当前完整前像只来自T535 before_normal_close.state，目标为真实storage2/0详情；旧原件不改。

初entry143/retry0必须完整66/五67/68；明确08和唯一新03取得当前库0详情。只允许一个新withdraw source_slot0，expected_source原raw/hash与当前session/revision严格，没有客户端目的槽。生产Standalone.on_packet真正归约67(1:5)后核destination=true/source=false/pending，实际owner新增目标；序号/屏障/完整非目标资产/库源详情及owner严格。只允许目标地址及96..99四B差异，其余114个非地址字节和全部业务字段严格；所有实际原文完整保存。更新67单独标operation，不误计初入五67。只abort自有zone并抛ConnectionResetError阻止同buffer F80700派发，不伪包、不补ACK。

唯一自动同角144新66/六67/68，新08空库；原五宠fullraw严格，目标记录比较source及有据历史完整owner业务投影，原文/hash不归一化。旧receipt完整保留unconfirmed/prior_session/原flags，3.2秒无重发。最终宠5留口袋，正常close144/offline145/retry1。F7仅2open+1detail+1withdraw，69×2，零其它动作。仅66/67/68/F8/91保存原文，其他包只保存opcode/size/sequence/阶段，避免认证或未知raw入报告。缺切点、先F80700、拒绝、身份/资产漂移、额外重连停止并实际cleanup，不自动重试经济操作。UI与SQLserial/崩溃原子性不在本probe范围。

import/help/digest/preflight均纯离线不构造Probe、不读registry、不创建输出。逐源Git=current，冻结HEAD/源/离线SHA；actual构造前才只读registry142ready，要求root lease及历史owned gateway99080已停。offline固定142/close141/retry1是归档前态，不冒充现场HTTP；实际新entry retry0。新var/t539-*保存report/cut/events/白名单原包阶段，四自有loopback forwards和唯一ControlPath，不开HTTP。源不稳定或cleanup异常失败封口。

root集成后（CURRENT_INTEGRATED_HEAD和PRINTED_DIGEST取现场值）：

```sh
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_pet_withdraw_recovery.sh --print-source-digest
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_pet_withdraw_recovery.sh \
  --preflight-only --exclusive-root-lease --allow-one-real-withdraw \
  --gateway-stopped --stopped-gateway-pid 99080 \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state docs/evidence/t535-offline-final-state.json \
  --offline-state-sha256 f57f3421b9fd4a9e59e7c844eb0c13bc500c1017e5b97726bc251dc777634231 \
  --expected-offline-epoch 142 --expected-close-epoch 141 --output var/t539-pet-withdraw-recovery-01
```

实际去掉--preflight-only，仅root在T538验收后执行。不把阶段报告作为审批节点，不重新启动已完成验证，复用可靠证据、以完整可玩功能闭环推进。专项结果于提交前补记。无必要成果仅留子树var。提交后停工；里程碑root核停用、实际集成/cherry-pick补丁等价、无独有未保存成果，先归档必要证据/可复现材料，再清合格任务树和临时本地分支；保留main/主集成/用户/活跃/待验分支，不改main推进方式、不推送或重写历史。

## 有限离线验证

最终命令 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_pet_withdraw_recovery_driver`：25项全部通过（3.955s）。覆盖实际生产67归约/同buffer F80700阻断、真实seq/barrier、首空目的/写锁源hash与全资产重验、await前消费尝试、取消drain、先F80700/拒绝/非时间差异/68/过期seq/身份漂移停止、归属abort/磁盘失败、所有120B比较边界/完整目标业务字段/余五raw、entry5+operation67→reentry6、空08/旧receipt与timer隔离、两次69和F7预算、正常及不完整cleanup、142/141/retry1历史前态、逐源Git/preflight零副作用、wrapper离线模式不启SSH、非白名单packet原文不落报告。只执行此新方向专项，未重跑全默认或旧生产测试。`sh -n`与提交前`git diff --cached --check`通过。

root审查提出原包白名单要求已落实；当前恢复目标原文比较使用本次新03的intent source，完整业务投影另核T535有据cut.source_public原owner行，两个依据均保留而不改实际raw/hash。子任务无实服动作、无必要产物仅留var。四文件提交后停工。
