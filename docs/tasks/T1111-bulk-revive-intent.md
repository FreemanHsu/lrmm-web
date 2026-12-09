# T1111 · C7纯模型和C7编码

状态：待实现。共同基线为包含本文件的T1110公共合同提交。独立树 `/Users/jun/.codex/worktrees/t1111/lrmm-web`，分支 `codex/t1111-bulk-revive-intent`。执行者 `t1067_slot0_recall_preparation`，沿用已指定gpt-6-astra/high。

先查实际适用AGENTS；必读完整[T1110公共合同](T1110-bulk-revive-shared-contract.md)、CURRENT、CONTRACTS有效索引、FEATURES D09/D10、HANDOFF授权相关及evidence/t1108-bulk-pet-revive和t1109-bulk-budget-review全部说明。再读现有相邻代码/测试，不重复原证研究或全域数学。

仅拥有：gateway/pet_revive.py（仅新增codec及澄清C7不校验tax的注释）、gateway/pet_revive_all_intent.py、tests/unit/test_pet_revive_all_intent.py、本task交付段与独占var/t1111。不得改公共Standalone/MRO、HTML/world-player、其它已有UI、CURRENT/FEATURES/CONTRACTS、价格provider、公共缓存。接口严格以T1110为准；发现不一致先发root具体证据，不能默改公共接口。其它子模块未到时可用测试内局部替身，不能把替身或临时模块当产品交付；root稍后整链验证。

无任何实服、游戏HTTP、浏览器、SQL、服务/进程操作权；不读或输出凭据，不运行原机器码，不清理其它树，不推送。现有角色前像只为历史，不可作为操作依据。

完成标准：实现合同规定的有限功能及实质异常/代次/部分结果测试，现有相关行为保持；保留原失败、修复原因和复现命令，输出文件SHA与明确离线范围。只做本范围，提交有限commit后停止待root审，不自集成或扩展新机制。root负责公共接线、正常Chrome、独占实服/恢复及总验收。
