# T1112 · C7会话适配

状态：有限实现已离线交付，待root集成及验收。共同基线为包含本文件的T1110公共合同提交。独立树 `/Users/jun/.codex/worktrees/t1112/lrmm-web`，分支 `codex/t1112-bulk-revive-session`。执行者 `t1087_pet18_other_session`，沿用已指定gpt-6-astra/high。

先查实际适用AGENTS；必读完整[T1110公共合同](T1110-bulk-revive-shared-contract.md)、CURRENT、CONTRACTS有效索引、FEATURES D09/D10、HANDOFF授权相关及evidence/t1108-bulk-pet-revive和t1109-bulk-budget-review全部说明。再读现有相邻代码/测试，不重复原证研究或全域数学。

仅拥有：gateway/pet_revive_all_session.py、tests/unit/test_pet_revive_all_session.py、本task交付段与独占var/t1112。不得改公共Standalone/MRO、HTML/world-player、其它已有UI、CURRENT/FEATURES/CONTRACTS、价格provider、公共缓存。接口严格以T1110为准；发现不一致先发root具体证据，不能默改公共接口。其它子模块未到时可用测试内局部替身，不能把替身或临时模块当产品交付；root稍后整链验证。

无任何实服、游戏HTTP、浏览器、SQL、服务/进程操作权；不读或输出凭据，不运行原机器码，不清理其它树，不推送。现有角色前像只为历史，不可作为操作依据。

完成标准：实现合同规定的有限功能及实质异常/代次/部分结果测试，现有相关行为保持；保留原失败、修复原因和复现命令，输出文件SHA与明确离线范围。只做本范围，提交有限commit后停止待root审，不自集成或扩展新机制。root负责公共接线、正常Chrome、独占实服/恢复及总验收。

## T1112有限交付 · 2026-12-10

新增 `PetReviveAllSession(PetRevivePaymentSession)` 与23项会话unit。全20口袋公开前像和私有Lifecycle逐值检查，variant/stats不全不选子集；按当前可信provider逐level计算256税率上界，当前/跨level价格profile必须统一。报价可在余额不足时只读显示，提交需精确上界及足额金币。实际Connection写锁重验完整前像/服务/价格/金币/NPC身份和位置；只在实际guard通过后归属BE/A4，复制纯模型逐只进度和终态。关闭服务保留锁，取消/超时/未知恢复不重发，旧context不发布或中断新连接。

one/all编号共用总容量256；在旧one锁内调用的 `_pet_revive_payment_selection` 重核，不在super await之前抢查或嵌套锁。已预约第256个one请求的写守卫仍可通过；新ID不可通过。测试包含同request_lock排队先bulk后one抢编号/容量。真实继承测试以测试内 `BulkBridge(StandaloneBridge, PetReviveAllSession)` 插入All，不修改公共MRO/API/state。root仍负责Scroll真实继承、末次守卫、能力/API/SSE接线及整链验收。

root明确授权将T1111原提交 `399ad61eb36ec970e989f5b58b2e74a7388174f8` 作为依赖cherry-pick到本树，生成 `1afed037`；其四文件未修改。最终测试使用真实纯模型、Lifecycle、Standalone收包和Connection锁，没有产品替身。root仅需集成本任务独立adapter提交，不重复集成依赖。

原失败均保留在独占 `var/t1112`：

- `unit-01.log`：19项中1个错误，测试构造的52只有opcode，现有解析器正确拒绝；修为真实shape，并分别断言F3只是通知、匹配52按NPC失效变unconfirmed，不伪造整体拒绝。此次只读借用T1111模块；后续已经集成真实依赖。
- `unit-02.log`：22项通过，包含实际新66路径。
- `unit-03.log`：新增精确owner_reset→Scroll.reset顺序后23项中1失败。Scroll先调用动态invalidate，All.reset再捕获pending太晚，旧未明进度历史丢失。现仅同步invalidate保存其亲自终结的self.pending收据及角色，不向新entry发布；旧异步finish/timer不保存新历史。旧角色投影只同角色prior_session，跨角色不携带。
- `unit-04.log`：23项通过（1.296s），包括上述原失败回归、真实BE/A4逐只/非前缀部分、异额、queued守卫、旧context及晚drain失败。
- `revive-regression-01.log`：359项通过（8.602s）。末尾JSON `failed_stage=launch_chrome` 是既有 `test_pet_revive_browser_harness` 全mock失败清理场景的预期输出，未启动浏览器或服务。

复现命令（在本树，纯离线）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_pet_revive_all_session.py -v
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_pet_revive*.py' -v
git diff --check
```

文件和全部原始日志指纹见 `var/t1112/SHA256.json`。无实服、HTTP、SQL、Chrome、进程/服务操作、公共缓存修改或收益/保存结论。T1110中低余额原版兼容、其它等级及实际C7仍待root后续独占验收。本有限提交后停止待审。
