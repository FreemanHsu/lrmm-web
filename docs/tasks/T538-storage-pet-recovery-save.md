# T538 恢复后宠物所选存档与 serial 连续性

基线 fd05a0d；只新增本任务文档、tools/check_storage_pet_recovery_save.py、tests/unit/test_storage_pet_recovery_save_driver.py。root 唯一实际执行；子任务只有合成离线测试，未读实际 registry/凭据、未联网、未操作 SQL/游戏/浏览器/服务/共享缓存或原资料。

## 实际来源与有限 adapter

复用 T534 已验 QUERY_PLAN、REMOTE、数字 observation、T532 model 与已有 ReportWriter/CLI/来源框架。旧模块 globals、旧 driver/model 和公共生产均未改。新 adapter 固定 T535 report/cut/events/root proof/terminal 全 SHA，前态是 offline142/retry1、normal close141；report 实际 2,412,239 bytes，仅该输入上限 3MiB。events 上限 32KiB。完整 public 只取 before_normal_close.state.world 的既有 PUBLIC_FIELDS，完整目录取同 epoch/generation/NPC 的 storage_session.state。五口袋0..4、库0 resource278，P9100/S4199999900及完整非目标 public 与单证切点保持一致。

原 T535 passed 仅接受恢复检查；新 UUID 的旧收据仍为 unconfirmed/prior_session、source=false/destination=true。当前目录、SQL 和 serial 不补缺失源 ACK，不自动取回或重发。

T534 前 SQL 样本和 root proof 全 SHA 固定，重新从九段已保存数字行经原 compare 还原其六口袋/空库所选结果，并核正常 console logout、原 source 和全部九段。角色及六宠 serial 从该真实样本读取，不硬编码或用 wire 猜测。当前 SQL 先 model.compare(data, actual_public, actual_storage_state)，再比较角色整行、五只保留口袋的完整所选行、原宠5变为库0的 serial/resource、两容器全体 serial 集合不变且唯一，以及6/0→5/1计数。

## 执行与结果边界

执行前须 root lease/gateway-stopped/baseline-unchanged 声明、source Git=current/hash、完整 terminal SHA/state、只读 registry142/ready 全字节冻结。前三步实际三表 metadata，第四步唯一角色/合法账号/非零 serial/shard1通过后才读 counts/pet。每 dispatch 前消费并 checkpoint，每数字帧先保存后校验。最多一次 fresh console、固定九 SELECT、零重试；失败保存 partial 行、阶段和真实退出证据。只有九步完整、normal console logout 和最终本地门禁通过后可接受所选字段及 serial 连续性；合法不匹配返回非零。未知退出保持 provisional/root_action_required，不接管未知 console。

help/digest/preflight 不读凭据/registry、不联网、不创建报告；实际输出只允许 fresh var/t538-*。source 覆盖全部导入助手/模型、三新文件及固定证据。root 执行前另现场核自有网关、五端口及独占条件；声明与 registry 字节守卫不是外部写者锁。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_pet_recovery_save.py --print-source-digest
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_pet_recovery_save.py --preflight-only \
  --read-only --execute-fixed-query --exclusive-root-lease --gateway-stopped --baseline-unchanged-attested \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state docs/evidence/t535-offline-final-state.json \
  --offline-state-sha256 f57f3421b9fd4a9e59e7c844eb0c13bc500c1017e5b97726bc251dc777634231 \
  --setup-doc ROOT_PRIVATE_SETUP_PATH --output var/t538-pet-save-01.json
```

实际去掉 --preflight-only，仅 root 执行。未声称全部成长/装备/时效、其它资产 SQL、wire 永久 serial 绑定、原子快照、save queue barrier 或崩溃耐久。

## 验证和清理

专项命令：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_pet_recovery_save_driver.py`。聚焦新142/历史来源/serial遗漏替换与跨容器变化、metadata门禁、未知退出、九段adapter及零preflight外部访问；复用原 T534/T532 已验范围，不重跑全套。最终13项通过（1.850s），digest入口及固定实际归档读取通过；未运行默认全套或新增实服验证。没有独有 var 产物。提交后停工，由 root 在本里程碑验收集成、核完整补丁等价、停用及无未保存成果后，先归档必要证据再清本工作树/临时分支；保留 main、主集成、用户分支及活跃/待验成果，不推送或重写历史。
