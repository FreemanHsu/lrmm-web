# T350 — 普通8115单只宠物复活正常入口

基线主库 `b93f9b879cbfc692a2706d7724e4bc612d806efb`；2026-12-07。只写新 `web/pet-revive-scroll-ui.js`、`web/index.html` 内 pets-panel 的新增 section 与自身 script 引用、新专属 JS 测试及本文件，提交由 root 统一完成。新 JS 被现有 `.gitignore` 的 `web/*` 忽略，root 提交需显式 `git add -f web/pet-revive-scroll-ui.js`。

## 可操作入口与约束

宠物面板中增加“使用宠物复活卷轴”。选择背包中普通8115任一合法槽（0–79），展示名称/数量，再选可复活口袋宠物（0–19）。预览目标、消耗1张、剩余数量、无需金币和满HP仍消耗；取消只清预览，零请求。原有面板收起仅隐藏，不改变已发请求。无NPC要求、无指定槽2假设、无本地资产修改。仅variant1、stats_current=true、合法generation/equipment_slots0..3、完整宠物和技能屏障、当前存活角色及已同步gold可提交。所有动态文本用textContent。

选择冻结完整公开物品与宠物记录、gold、epoch/stream/world/本地serial；相关变化需重选。普通物品严格8字段、8115、count1..999、五附加字段0。POST `/api/pets/revive/scroll` 仅 `{epoch,request_id,item_slot,pocket_slot,expected_item,expected_source,expected_gold}`，完整前像不删字段。每次确认唯一ID、立即建立自身锁；取消或收起不撤发。

HTTP仅运输；收到HTTP confirmed也不伪造游戏结果。只有当前snapshot/SSE的 `pet_revive_scroll_operation` 同请求完整身份回执决定pending/confirmed/conflict/unconfirmed。合成A4产生的宠物投影和85数量变化只显示当前资产，不归因确认。终态不被迟HTTP/矛盾后续事件覆盖；不明HTTP只读refresh一次、不重发；明确提交前拒绝仅在未见权威回执时解除自己的请求。旧epoch或未绑定stream事件不能改新上下文。

同epoch刷新保留未决请求，先在最多256条、唯一ID且全合法的 `pet_revive_scroll_operations` 中精确找回自己漏掉的A回执，再接最新B；缺失/坏列表/身份变化不能用B放开A。`prior_session:true` 只允许旧epoch终态snapshot作为只读历史，不能ACK当前请求或作为当前锁。

## 集成接口（root负责公共文件）

- 全局类 `PetReviveScrollUI(view)`；实例 `window.petReviveScrollUI`；方法 `sync(state)` / `event(e)` / `clear()` / `paint()`，只读 `busy`。
- `busy` 仅自身 flight/request/unknown/未决receipt，不调用externalBusy，允许 root 将它并入 `petReviveUI.busy` 与既有共享锁。externalBusy读取现有复活、pet、gameplay、shop、NPC、inventory、reward、skill、移动/拾取/战斗门禁，不产生getter循环。
- root接入world-player构造、snapshot sync、事件、清理、相关状态后的paint，以及live-connection的同名SSE白名单。模块自身不替共享world应用A4/85，只读已投影world。
- root在既有UI paint传播中调用本模块paint，使其它操作完成后的卷轴入口及时启用；本模块paint不回调兄弟paint，避免互相递归。
- root将 `node tests/js/test_pet_revive_scroll_ui.js` 加入常规测试入口。自身脚本已在world-player之前引用；HTML全部控件在pets-panel内。

## 离线验证

环境：本机Node，生产模块+合成DOM/transport/authority，没有浏览器、联网、实服、凭据、进程或资产消费。执行结果：

- 新18组卷轴UI测试全部通过：实际onchange/onclick可操作、任意物品槽23/0GP/满HP、单张→0预览、equipment_slots0..3、取消零请求、一次提交、完整前像、相关变化/非法状态拒绝、A4/85不推确认、HTTP不推确认、三终态、unknown与刷新失败、明确提交前拒绝、同epoch刷新/phase clear、旧epoch/stream、多标签A/B恢复、坏列表、历史和已有共享锁。共享锁组加载实际兄弟模块并合成将卷轴busy并入既有复活busy，确认不递归且shop/inventory串行。
- 既有复活支付21组、查询10组通过。
- 既有play shell检查通过（六面板/未决保留/原handler），`git diff --check`通过。

尚未验：root后端公共接线、实际Chrome正常页面、真实C3/A4/85/卷轴消耗、断线重登持久化。当前仅完整UI子交付，不宣称D09或整体复现验收；不重跑已通过的旧区域/奖励/购买/交换核验。
