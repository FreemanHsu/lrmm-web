# T108 · 普通3704拆分/合并公共整合
root独占gateway/inventory_transfer_session.py、standalone.py公共导入/路由/观察器、web/index.html/world-player.js公共接线、默认test入口与整合测试。共同基线9502dc4。T105纯InventoryTransfer与unit、T106独立InventoryTransferUI与JS、T107宠物纯codec并行且无实服权。协议与条件见CONTRACTS最新T105/T106以及T102研究。

先严格校验API字段/整数/普通3704两槽前置，再同ID缓存；仅拆空槽q<S和兼容堆q<=S且总<=999。共享inventory_requests/request_lock/submit_economic，禁止不同属性/满目标/交换；全量入图、存活、无移动/战斗/技能/商店/资产/NPC未决。发送不更新数量，两85双证；full68不是ACK，unconfirmed只同步不重发。root会复核pure与UI后再接线；本任务暂无实服步骤或授权，不使用购买审批替代拆分授权。

root追加：已接线API及UI/DOM/defaultJS，pure20、UI28、整合9通过。T109复核发现phase锁存与queued83两问题，root/T110已修并待独立最终复验；默认561Python及全部JS通过，无地图跳过。T111实际离线Chrome进行，未发真实83；所有实服/保存仍待验。运行网关仍976ccc5，磁盘新代码未加载。

最终离线批次：566Python+全部JS通过，无地图跳过；T109四发现全部修复、原25场景通过；T111最终attempt04实际Chrome11组通过，root目视预览/partial/拒绝。归档docs/evidence/t108-offline-integration.json和t111-inventory-transfer-browser。加入zone后T067旧恢复probe三元上下文导致9error，已同步四元上下文并扩展zone替换测试，不改变原断线切点预期。旧失败日志保留。后续T112可能修改公共发送，另留版本指纹；本证据不是未来版本自动通过。
