# T541 取回恢复后的所选存档与 serial 回迁

基线 d2f2f3b；仅新增本任务文档、tools/check_storage_pet_withdraw_save.py、tests/unit/test_storage_pet_withdraw_save_driver.py。root 唯一实际执行，子任务只读取归档证据与合成离线测试且禁 socket；未访问实际 registry、凭据、网络、SQL、游戏、浏览器、服务、共享 cache 或原目录。

复用 T538/T534 固定 QUERY_PLAN、REMOTE、数字 observation、ReportWriter 和 T532 compare；旧模块 globals、旧 driver/model 与生产均不改。有限适配绑定已存在 T539 report/cut/events/root proof/offline145 全 SHA，完整 public/catalog 只取 before_normal_close.state 的 epoch144/retry1。143 唯一 withdraw 单证 receipt 始终 unconfirmed/prior_session、source=false/destination=true；当前快照与 SQL 都不补旧 ACK。当前六口袋0..5、空库；库0来源和重入宠5非地址118B严格，余五完整行和非目标 public 严格保持。旧142不是当前终态。

T538 实际原数字九段重新按 model.compare 配其真实 T535 public/store 核对 report/proof，同时复用 T538.read_baseline 及 serial_continuity 核 T534→T538 既有连续性。新的 SQL 必须先与 T539 六宠/空库比较，再核角色 serial/整行、五只保留口袋完整所选行、原 stored0 的 serial/resource 回到 pocket5、六 serial 唯一且集合不变、计数5/1→6/0。分别报告 selected_fields_match 与 serial_continuity_match；只有完整九步、正常 console logout 和最后本地守卫通过才能验收。

前三步实际三表 metadata 与第四步唯一角色/合法账号/非零 serial/shard1 是 counts/pet 前置门禁，失败 STOP 且不读其它分片。每 dispatch 前消费并 checkpoint，数字行先保存再校验，最多一个 fresh console、九 SELECT、零重试，无任意查询或目标入口。partial 结果和真实退出诊断保留；未知 logout 保持 provisional/root_action_required。账号 ID 和凭据不输出。

实际执行须 root exclusive lease/gateway-stopped/baseline-unchanged 声明，完整历史145/close144/retry1文件及 SHA、source HEAD/Git/hash、只读 registry145ready 全字节冻结。root 现场另核自有网关/五端口及独占条件；声明和 registry 守卫不是外部写者锁。source 覆盖全部导入助手、OWN 与固定原件，不 pin 未完成 T540 未来文件。help/digest/preflight 不读凭据/registry、不联网、不创建输出；actual 只接受 fresh var/t541-*。

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_pet_withdraw_save.py --print-source-digest
PYTHONDONTWRITEBYTECODE=1 python3 tools/check_storage_pet_withdraw_save.py --preflight-only \
  --read-only --execute-fixed-query --exclusive-root-lease --gateway-stopped --baseline-unchanged-attested \
  --source-commit CURRENT_INTEGRATED_HEAD --source-digest PRINTED_DIGEST \
  --offline-state docs/evidence/t539-offline-final-state.json \
  --offline-state-sha256 9c62065602d15be99db84c72f68946f020e2f1315afc446df793a25e2eb4e8b4 \
  --setup-doc ROOT_PRIVATE_SETUP_PATH --output var/t541-pet-withdraw-save-01.json
```

实际去掉 --preflight-only，仅 root 执行。不声称 wire 含永久 serial、全部成长/装备/时效、其它资产 SQL、原子快照、save queue barrier 或崩溃耐久。不重开原版研究、不重复已验全套；优先完整可玩入口/权威结果/恢复闭环，阶段报告不作为审批节点。

验证命令：`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_storage_pet_withdraw_save_driver.py`。专项聚焦145前态/现存原件、取回六宠 serial 缺失/替换/重复编号、原五行、旧收据未确认、已有九步门禁/unknown logout/预检无副作用。8项全部通过（2.303s）；真实归档读取与 T538 原行重算通过，未重跑旧全套，未执行实服。没有独有 var 产物；提交后停工。里程碑由 root 核停用、验收集成及完整补丁等价（含 cherry-pick），归档必要证据与可复现材料后清合格任务树/临时分支；保留 main/主集成/用户/活跃/待验或未集成果，不推送、不重写历史。
