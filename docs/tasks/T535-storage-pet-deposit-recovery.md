# T535 宠物仓库存入单证恢复

基线756729e；只交付本文件、tests/browser/test_storage_pet_deposit_recovery.py、tests/unit/test_storage_pet_deposit_recovery_driver.py、scripts/check_storage_pet_deposit_recovery.sh。root唯一实服执行者；本子任务只离线实现。测试构造生产实例前替换临时runtime，禁socket，不读registry/凭据、不联网、不启动服务或浏览器、不操作原资料。

复用T517生命周期、保护角色全行、唯一重入、归属abort和正常close。只允许新login/slot2、新66/六67/68、明确08、全新UUID口袋5存首空库0。生产Standalone.on_packet真正归约F80701后，检查destination=true/source=false/pending、接收序号大于写屏障、完整原口袋和全部资产未改、仓库真实失效状态；保存完整packet/state/public/receipt及前像，abort自有zone并抛ConnectionResetError，阻止同buffer下一91派发。非网络bytes未收声明；不伪包、不提前截断、不补ACK。

唯一自动同角重入须完整新66/五67/68、新08、唯一storage2/0详情。只允许目标原文96..99封包局部时间和显式目的地址差异；其余业务/非地址raw严格，非目标五宠fullraw严格，同entry全部public严格。保持旧收据unconfirmed/prior_session及缺源标志，等待3.2s无重发。宠5留库0，不补偿取回；正常close/offline。F7预算open2/deposit1/pet_detail1，入图69两次；零其它经济/移动/复活。不声称SQLserial、崩溃原子性或浏览器验收。

固定T531原failed报告、root经济验收、最新offline-final完整SHA与T527原failed报告；前像取T531最后open.state，保护原两角色全行；四个旧UUID永久排除。原failed不改判。offline输入明确是已归档快照，不冒充实时HTTP。仅实际分支在构造前读取registry139ready；固定offline139/close138、retry0、stopped gateway99080，root须现场持有lease。可等T534只读SQL完成后运行，不pin尚不存在SQL材料。

source hash递归覆盖全部实际本地导入、gateway、四交付文件及证据；preflight逐文件核Git=current，前后冻结HEAD、源、离线输入。import/help/digest/preflight不构造Probe、不读registry、不联网、不创建输出。实际必须新var/t535-*，四自有loopback SSH forwards和独立ControlPath，不建HTTP gateway。任何缺切点、先91、拒绝、前像漂移、额外重连、未知结果停止并保存失败与真实cleanup，不重复经济动作。

root集成后入口（CURRENT_INTEGRATED_HEAD和PRINTED_DIGEST取现场值）：

```sh
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_pet_deposit_recovery.sh --print-source-digest
PYTHONDONTWRITEBYTECODE=1 sh scripts/check_storage_pet_deposit_recovery.sh \
  --preflight-only --exclusive-root-lease --allow-one-real-deposit \
  --gateway-stopped --stopped-gateway-pid 99080 \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state docs/evidence/t531-offline-final-state.json \
  --offline-state-sha256 d3d159ae142c288c8ff3291516ffe431ffee8cbba8b4e81b59ed18622f043bab \
  --expected-offline-epoch 139 --expected-close-epoch 138 --output var/t535-pet-deposit-recovery-01
```

实际去掉--preflight-only，只有root执行。离线专项最终命令 `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_pet_deposit_recovery_driver`，32项全部通过（3.987s）。覆盖真实生产F80701归约、同buffer91阻断、切点JSON完整保存、真实序号/写屏障、先91/错raw/拒绝/全68/超时停止、唯一尝试在await前消费、写锁内来源与资产重验、取消drain、归属abort/磁盘失败、F7预算、合成同角色66/五67/68+08+storage2详情及旧timer隔离、终态异常、120字节比较边界/非目标raw严格/同entry严格、全源Git门禁、无副作用preflight、wrapper不启动SSH。另已执行相邻生产宠物会话25项与integration6项，均通过；该轮探针两项测试夹具问题随后修正并以上述最终32项重新验证。首轮重入夹具使用旧角色66/未清world而触发正确身份隔离和transition，已明确改为合成同角66+重入world=None；stale序号应被忽略后超时而非立刻异常；临时目录resolve及异常类型断言均已修正。没有生产修改或实际失败交易。不重跑默认全套。无必要产物仅留子树var。提交后停工；里程碑由root核验实际集成/补丁等价、任务停用、无独有未保存成果，先归档必要证据与复现材料，再清理合格本任务树/临时分支；保留main、主集成、用户分支、活跃及待验成果，不改main推进方式、不推送、不重写历史。
