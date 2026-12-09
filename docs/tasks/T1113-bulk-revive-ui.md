# T1113 · C7正常页面组件

状态：待实现。共同基线为包含本文件的T1110公共合同提交。独立树 `/Users/jun/.codex/worktrees/t1113/lrmm-web`，分支 `codex/t1113-bulk-revive-ui`。执行者 `t1043_handoff_ui`，沿用已指定gpt-6-astra/high。

先查实际适用AGENTS；必读完整[T1110公共合同](T1110-bulk-revive-shared-contract.md)、CURRENT、CONTRACTS有效索引、FEATURES D09/D10、HANDOFF授权相关及evidence/t1108-bulk-pet-revive和t1109-bulk-budget-review全部说明。再读现有相邻代码/测试，不重复原证研究或全域数学。

仅拥有：web/pet-revive-all-ui.js、tests/js/test_pet_revive_all_ui.js、本task交付段与独占var/t1113。不得改公共Standalone/MRO、HTML/world-player、其它已有UI、CURRENT/FEATURES/CONTRACTS、价格provider、公共缓存。接口严格以T1110为准；发现不一致先发root具体证据，不能默改公共接口。其它子模块未到时可用测试内局部替身，不能把替身或临时模块当产品交付；root稍后整链验证。

无任何实服、游戏HTTP、浏览器、SQL、服务/进程操作权；不读或输出凭据，不运行原机器码，不清理其它树，不推送。现有角色前像只为历史，不可作为操作依据。

完成标准：实现合同规定的有限功能及实质异常/代次/部分结果测试，现有相关行为保持；保留原失败、修复原因和复现命令，输出文件SHA与明确离线范围。只做本范围，提交有限commit后停止待root审，不自集成或扩展新机制。root负责公共接线、正常Chrome、独占实服/恢复及总验收。


## 有限离线交付 · 2026-12-10

新增 `PetReviveAllUI(view)`，仅使用六个固定DOM节点和唯一 `/api/pets/revive/all`。完整20位置公开前像、服务七字段、全部报价/最高费/金币、epoch/stream/世界引用/正safe entry_generation冻结；确认最后在UUID与paint后再核。预览/取消零POST；已发送取消只隐藏选择、不释放未决锁。预计费与最高费分开显示，余额不足保留只读全体报价，不计算provider或筛子集。

busy仅本地flight/request/unknown与当前pending/conflict/unconfirmed收据。外部门仅读旧paymentBusy/query/intent/flow/close/externalBusy及卷轴自身busy，测试中旧busy getter直接抛错以证明不递归读取。初始clear/paint不依赖snapshot。公开观察字段为choice/flight/request/unknown/operation/history；root负责HTML、实例、旧UI事件/共享忙碌及重绘接线。

完整收据头和六报价字段绑定本次意图；逐行confirmed要求有序独立BE→A4、实际费等于原价。支持非前缀部分、BE未配对、异额conflict、A4无BE/null、倒序首次A4冲突、余额增加、零价独立证据；终态不回退、不补发。T1111确认的非候选/空槽A4可以global conflict+partial_observed且targets均无A4，UI保留该形状并明示“未归属于本次目标，不计目标成功”。本entry完整history优先恢复自身request；其它latest不能解锁未决，旧epoch仅terminal+prior_session历史，旧stream迟HTTP不改新选择或文案。

验证命令：

- `node tests/js/test_pet_revive_all_ui.js`：最终29组通过，日志 `var/t1113/js-06.log`。涵盖完整前像/所有空位与活宠变更、报价与类型/合计、余额门、完整元数据、同步重入最终守卫、逐行异常、SSE先于HTTP、多标签、自身历史、旧代/旧流、关闭服务保留结果、无自动重发。
- `node tests/js/test_pet_revive_ui.js`：原查询10组通过，`existing-query.log`。
- `node tests/js/test_pet_revive_payment_ui.js`：原单只支付21组通过，`existing-payment.log`。
- `node tests/js/test_pet_revive_scroll_ui.js`：原卷轴19组通过，`existing-scroll.log`。
- `node --check web/pet-revive-all-ui.js`：通过。

原失败：`js-01.log` 在恶意 `targets:[null]` 收据触发投影异常；修为先校验行对象、拒绝收据且保持请求锁，`js-02` 的21组通过。`js-03/04` 28组、`js-05/06` 29组均通过。增量补齐正entry门、trim非空price_profile和模型合法冲突形状；不改或删除首轮日志。全部日志与组件/测试SHA见独占 `var/t1113/sha256.json`。

边界：全部为离线Node真实组件、合成DOM/transport/报价/收据；不称原C7、Chrome、正常页面集成或真实复活已验证。无HTTP/浏览器/SQL/服务/凭据/原机器码/共享缓存访问，未改公共源码。未新增价格域或改原客户端低余额兼容界线；当前最高费门仅本批网页准入。提交后待root审查，不自集成或继续扩展。
