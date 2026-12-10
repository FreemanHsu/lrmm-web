# T1196 · 877既有流程与资产守卫扩展

依据T1186、T1191当前配置、T1185当前已有非堆叠购买能力及evidence/t1194-evasion-flow-review。只在原test_equipment_enchant_live.py/RefinedFlow与refined_attack_assets.py扩显式固定877模式，不新增认证、driver文件、API或恢复堆栈。root另管独占租约/原包/部署/实际封装。旧876默认调用及原报告均保留；不得再执行已完成876/回城/采购来补证。

## 冻结调用接口

- driver `run_refined_acquisition(session, raw_path, entry_offset, *, profile_id='refined-attack-stone-876-v1')`、`run_refined_prepared(...)`与`refined_selection(state, *, profile_id=...)`、`refined_enchant_proof(before, after, body, rows, *, profile_id=...)`。
- `RefinedFlow(..., prepared=<严格bool>, profile_id=上述默认)`，仅接受旧876标识或`refined-evasion-stone-877-v1`；不得接收任意profile/item/option，不设random绕门。
- helper `asset_observation(initial, previous, state, receipts, *, mode=None, profile_id='refined-attack-stone-876-v1')`。旧876默认继续旧推断；传mode时必须与其匹配。877必须显式mode='acquisition'或'prepared'，不按任意201存在推断。
- 原record仍恰kind/before/after/receipt；报告refined_attack_receipts键继续使用，新877报告显式refined_profile_id/材料与phase。原refined_attack_boundary回调不变。old876可接受旧四项或新的精确五项能力前缀；877必须五项，legacy875完全保持。不接受错序/重复/未知profile。

## 首次877取得

fresh仅slot0/arlen1707/057/八口袋/noactive/full entry，已有附加201保留且无任何普通201和877；至少2空格、余额满足预算。原876/8593与旧所有附加201完整八字段冻结。仅201先、877后各普通购买1，分别NPC33≤2500和NPC57≤5000000，tax100，当前动态npc/quote/slot/revision。每笔两次完整目录一致、正常取消零POST、唯一85/BE与真实OrdinaryPurchase收据全等，首空按fresh计算。不要将旧slot20假定为当前首空。两个purchase只有receipt.item区分，最多各一且有序、UUID不重复。

600秒/全部移动≤24且每商人≤12、open4/close4/buy2/GP≤5002500、return0/gate0/enchant0/resync0，正常自有退出。取得已有完整或部分来源时不静默重买/跳步骤，root按真实证据另选续接。复用原Flow.buy正常页面，可加极小hook判断既有同ID准入/固定quote；old默认逻辑逐值不变。不得复制整套buy、改通用产品购买或将random设true。新模式原return/gate不可达。

## prepared877

独立fresh057，只接受上一已根审采购+正常关闭+源SHA链，真实68唯一普通877和唯一普通201；允许其它附加201存在并全保护。root同时核新的普通201/877与真实采购receipt的slot/完整八字段映射，不选第一个item201。正常预览取消、唯一C3材料85/C4/目标85，option4/level1，材料−1/清槽、GP不变；其它旧物不变。硬刷新0POST/收据保持、一次完成态resync、原66/八67/68/43/44/4A/46、仅100/105认证、正常退出。600秒、move/buy/return0、enchant/resync各1。

## 守卫和原证

helper只逆转已严格证明的两笔purchase或一笔enchant；新旧全record类型/原前后映射/完整模型收据/请求ID严格，先root原包边界再归一。877采购不能要求已拥有业务材料；877 prepared选唯一ordinary201，不要求item201全库唯一。其它201/876/8593不进入变化表。每个中间快照、rootarm/dispatch完整前像、T1174合法前写时窗、时钟初始采样累计+5与九timer、八宠decoded/120B/hash、同entry全raw/跨entry仅既有96..99、全部protected字段继续核。无需改通用tree_handoff资产守卫。

45/BC效果结束保持独立原包审计，绝不宽泛删除effects或忽略预算；任何未知变化仍停止后续业务并正常关闭。T1176的精确尾段例外不自动推广到877。新fresh的缓存计时原点取实际entry采样，不用后续UI快照代替；长时间离线的前像核对由root另核，不在子helper放宽时限。

## 两个有限交付

T1197只拥有tests/browser/refined_attack_assets.py、新tests/unit/test_refined_evasion_assets.py、docs/tasks/T1197-refined-evasion-assets.md；var/t1197独占。不修改driver/root/产品；新真实生产模型内存两笔purchase及enchant、旧物保护、错首空/GP/时钟/宠物/重复/部分拒绝，旧876相关组保持。

T1198只拥有tests/browser/test_equipment_enchant_live.py、新tests/unit/test_refined_evasion_live.py、docs/tasks/T1198-refined-evasion-live.md；var/t1198独占。可以上述最小Flow.buy hooks/固定quote，其它legacy默认保留。通过假session模拟两笔正常取得及prepared整个流程，并在helper集成后接真实helper再核；不得mock吞掉资产断言当作集成成功。

两交付共同新基线由root派工指定，严格按文件归属、独立worktree；不访问网络/凭据/SQL/实服、不启停服务/覆盖缓存。有限检查记录原失败，提交clean即停止待root顺序审查。root实际前置、公共接口、正常页面及保存另验，不把内存流程当实服。
