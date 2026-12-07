# T531 正常宠物存取后续工具

基线 1d019fe；仅修改现有工具、专项测试及本文。T527 原报告仍为 failed，旧 deposit/withdraw UUID 永不重发。root 独占实服、Chrome、SQL、registry、进程及缓存；本任务仅离线验证，不运行实际循环。

当前前像取 `docs/evidence/t527-root-recovery-observation-02.json` 的 `before_normal_close`，SHA256 `5509502f702ebd2150b24dc6991789ead4a5d30820e2c19829971a97a6ef6bcd`。部分证明 `t527-root-partial-verification.json` SHA256 `519a9650bfa40a7782dfce435ec970ac58350de929de7107b44cd14d59a9b2f2`，原 failed 报告 SHA256 `74ee62586f4001f284a82229076b29e64365af192da759ee56972349b0d03d5c`。三者均重新计算并固定；历史 terminal offline137/retry1/close136 独立保存。新 gateway 必须 offline137/retry0/close null/zero zone，不能继续使用旧134。

沿用正常 DOM：一次 login/select slot2，open3/detail1/pet2/local close1/logout1，宠5→库0→宠5；存取各全新 UUID，取消零 POST、真实 storage2 详情、双域确认、同连接硬 reload、正常关闭。固定 P9100/S4199999900；不移动、不操作其他经济、不补 ACK、不重发、不补偿。未知或预算异常停止后续经济动作，仅允许自有正常清理。输出必须全新 `var/t531-*`；报告 tool 为 T531；source OWN 新增本文。

按 CONTRACTS T530 与已核 T373 原函数，独立工具比较函数仅排除目的 record96..99 封包局部时间，保留 original/actual 完整120B、全部差异 offset、地址差异及 full120_equal。92..95 和其他所有字节严格；deposit 目的仍原1:5，withdraw 目的严格1:5，详情严格2:0。receipt destination_record_hex 和当前 owner 必须逐字节等于真实目的包。详情与来源118B、最终目标都应用同一四字节边界；不会宣称变化后的全120B一致，也不推断数据库时间。

请求 body、expected_source、当前源原文及详情缓存 hash 仍精确比较。目标宠自然 packet 变化所带来的 raw_hash/origin/version 变化经过原文一致性核实后只排除这些本地字段，所有宠物业务字段继续比较。当前同entry的非目标五宠及其他资产仍严格；跨entry仅排除既有本地 generation/provenance、主人 entity_id，逐宠核全部业务字段和除96..99外的原文，保存差异。主人 MP 仍沿用已有自然变化界限。

复用已有实服/原程序证据，不重复启动区域研究或已完成验证。root 集成验收后执行新的正常往返，必要单证恢复及实际所选保存验证独立保留，不能用硬 reload 代替。每个里程碑由 root 核查已停用、已验收集成、无独有未保存成果，先归档必要证据及 var 复现材料，再清理合格任务树/临时分支；保留活跃、待验收、用户分支、main 及主集成分支，不推送或重写历史。

离线验证：`python3 -B -m unittest discover -s tests/unit -p test_storage_pet_live.py`，17 项通过。覆盖存取/详情120B逐字节边界、目标业务字段、历史与当前非目标资产、源原文/cache精确门禁、旧UUID禁用、双证及正常预算、137新进程与136历史关闭分离。原失败包离线回放只证明目的四字节差异，缺源ACK仍拒绝；没有改判旧报告。本树无新实服产物。
