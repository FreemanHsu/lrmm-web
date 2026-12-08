# T746 · 正常背包选择自有宠用药组件

状态实施中。共同基线076b8cb（后续文档任务commit同生产），独立codex/t746-pet-stat-ui /Users/jun/.codex/worktrees/t746/lrmm-web。必读CURRENT、CONTRACTS经济/宠身份/恢复、T743 research与纯模型、T745完整公共API约定、web/inventory-transfer-ui.js、pet-heal-ui.js、gameplay-ui.js和相关JS测试。
目标：独立PetStatItemUI组件，正常背包选固定十项支持药品→当前自有出战宠→数量1/效果/满值仍消耗预览→取消零POST/一次确认/服务器双证结果。不能将宠物核心或口袋宠当普通目标。UI状态必须来自world.pet_consumable_capabilities、world.inventory、world.pets当前owner lifecycle；不猜ID类别、不从HTTP成功认消费。
API固定见T745：/api/inventory/use-pet-stat，body epoch/request_id/source_slot/expected/target/expected_pet；target{slot,generation,resource}活跃0..2，expected_pet五字段。receipt T743 pure public kind use_pet_stat放共享inventory_operation；旧inventory_previous只读，不倒填当前ACK。root会接gate()避自引用、sync(snapshot,stream)、event(e)、clear/close与共享paint。发送前完整源/目标/owner/epoch/stream/准备快照再次核，迟到HTTP/SSE隔离，未决只读refresh，绝无自动重发/乐观库存或宠属性。
独占：新web/pet-stat-item-ui.js、tests/js/test_pet_stat_item_ui.js、本任务；可新增UI模板纯函数由root插入，但不得改index/world-player/gameplay/其它共享UI/网关/总文档。先报root构造器和DOM id约定。普通HP0/status0按原有限规则允许，不改玩法；未知/死宠/未召唤/换代必须阻断。共享门禁root提供，仅检查他人不递归自身busy。
专项覆盖正常HP/MP、取消、双证权威、HTTP/SSE先后、源/宠全字段/代际/owner/epoch/stream改变、重复ID/迟到/拒绝/不明/重登历史、full值、HP0、锁和安全文本；只synthetic。无网络/API/SQL/Chrome/进程/凭据/配置/共享缓存/旧目录。提交、测试、root接线说明、未验范围、unique var，停止树；只能待验收。
