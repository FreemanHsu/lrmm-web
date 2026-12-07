# T510 普通8115取出恢复独立复核

## 静态复核结论

2026-12-08，在主集成 `787efef8aa357b809c714265fca9db6b1cfdb558` 复核已集成 T508。当前未发现阻断其限定单次执行的缺陷；**尚未收到本次实际报告，不能据此验收实服恢复**。root 独占实服/API/SQL/进程/缓存操作，T507 保存观察结束后才可安排取出，不并发。

仅阅读 CURRENT、T508 task、driver、35 项专项源码、wrapper 及所需 production/helper；复用 root 已报告的 35 项通过结果，未重跑默认套件或任何实服动作。本任务仅新增本记录，后续可新增 `docs/evidence/t510-stack-withdraw-actual-review.json`，不修改生产或工具代码、不提交共享库。

## 已核关键约束

- `arm` 精确限定 store0 普通8115×2、bag2×8、专用 slot2/1707120702、当前 session/generation/revision；排除所有历史 UUID 和伪造继承 receipt。`transfer_storage_item` 首 await 前消耗唯一 attempt。实际写入 guard 限定 F7 open2/detail1/withdraw1 和固定 source0/quantity2；一次 write 后取消/错误均不重试。
- 切点先调用生产 `StandaloneBridge.on_packet`，只接受生产 85 更新既有 bag2 到完整普通8115×10；完整其他 pocket、库目录和明细原像保持，source_observed=false/destination_observed=true。持久化 cut 后 abort 自己 arm_context 的 zone 并抛出，production 顺序接收循环不继续归约后续 F8。源先到、错误数量/属性/目标、拒绝、确认过早、上下文丢失均封闭失败。
- 只允许 cut 所在 epoch 一次受控重连；恢复必须旧连接 login/manager/zone 完整关闭、新 epoch=old+1/retry+1、两次同角色选择且第二次 automatic、新66/六67/68，第二次新08为空库且明细空，bag2×10、库金42亿、60/60容量及非目标资产不变。
- 跨 entry 复用已验持久字段投影；同 entry 冻结完整 public，包括实际宠物 raw67/来源字段。唯一目标数量变化和已验本人自然 MP 范围之外不放宽；slot0 type1 时效10800严格保持，所有宠物均口袋，无装备/出战宠。
- `verify_history` 完整比较旧 receipt，仅允许 pending→unconfirmed/prior_session；原 epoch/session/generation/target/sourcefalse/desttrue 保留，新快照不补 ACK。3.2 秒晚 timer 后再次核资产和预算，logout 后再次核最终预算。
- preflight 对 source/HEAD/完整 offline126-close125-retry1/SHA、证据 pins、新输出路径及 timeout 做冻结校验；import/help/digest/preflight 不构造 Bridge、不联网。root lease/端口排他性是 root 的现场核查与 attestation，不是此 driver 自动取得的锁。
- wrapper 只创建四条自己的 loopback SSH forward，冲突退出，仅清理其 ControlPath。最终 cleanup 限定自己保存的 client/connections/tasks，要求正常 close 和 offline 完整状态；无进程扫描、kill、SQL 或补偿经济操作。

## 实际验收待项与声明边界

收到 root 的实际 report/cut/events 及来源核验后，再核单一新 UUID、85 cut 的双端原像、恢复完整 entry、空库与 bag2×10、全部 public/raw 字段、旧 receipt、完整发送预算、late timer 和正常关闭。静态源码与模拟专项不替代此证据。

即使实际通过，也仅证明这次普通8115取出合堆的目的端单证后恢复及当前资产；不证明旧请求 confirmed、SQL耐久、服务端崩溃原子性、浏览器操作或 Windows 视觉对照，不推广至其他物品/NPC。

## 里程碑协作

继续以玩家可操作入口、服务器权威结果及异常恢复闭环作为交付单位，复用可靠证据，不扩大低风险研究。T510 无子工作树、无本地任务分支、无仅存 var 的产物；root 在本里程碑验收、集成、停止使用及成果归档后，按已定规则清理符合条件的任务树/临时分支，保留活跃或待验成果、用户分支、主集成及 main。
