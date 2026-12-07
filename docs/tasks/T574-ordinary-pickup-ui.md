# T574 普通拾取正常 UI

基线 a5e6602，独立工作树 `/Users/jun/.codex/worktrees/t574/lrmm-web`，分支 `codex/t574-ordinary-pickup-ui`。只修改 GameplayUI、新普通拾取专用测试、本报告，以及 root 明确分配的 core 专用测试末尾旧普通请求断言。没有更改测试清单、公共接线、网关或资源。

正常入口沿用地面列表/画面选择、拾取及取消按钮。普通选择保存 `{id,kind:0,item,count,cell,generation}`，核心保留 resource/variant 形状；选择还绑定 world/epoch/stream。每步自动接近与发送前检查完整预选和代次，同槽同物品同数量复用也取消。普通请求只发送 `/api/pickup` 的 epoch、UUID request_id、expected，彻底移除 drop_id-only。无 UI item 白名单，不缩窄旧普通物品范围；服务端不支持时原样显示明确拒绝。

普通拾取要求活着、停止战斗、现有资产/NPC锁空闲，沿用核心权威当前位置/target 证明与有限自动接近。模拟位置近不能发送拾取。战斗位置污染时只发送现有 resync，恢复后必须重选。客户端不推导原版战斗/掉落结果。

复用唯一 inventory_operation，kind 为 pickup_item；没有平行经济锁。85 仅投影背包、87 仅移除地面，两种顺序均不合成成功，只有网关普通拾取收据的 confirmed 显示取得物品。收到拒绝/冲突/确认不全时分别显示原结果。HTTP 必须匹配 request_id/kind/expected/当前 epoch，迟到 HTTP 不能覆盖终态或旧 world/stream。发送后取消仅清选择，不能撤销；未知 HTTP 只 refresh 一次，不自动 POST 重试。当前快照的真实 receipt 可恢复提示；inventory_previous 的 pickup_item 仅显示旧记录核对，绝不由新背包快照补 ACK。

有限验证：`node tests/js/test_ordinary_pickup_ui.js`、`test_core_ui.js`、`test_inventory_ui.js` 通过；新测试覆盖完整请求、85/87顺序、拒绝/冲突/未知、接近中/发送前代次替换、权威位置、combat/resync、取消、旧 epoch/world/stream、迟到 HTTP、一次 refresh、旧结果显示。继续运行直接加载 GameplayUI 的 15 个既有 JS 测试全部通过：equipment、pet_revive_scroll、pet_ui_review、shop_sale、player_growth、gold、owner_pet_review_regressions、pet_actor_slots、entity_resource_namespace、skill、selfheal、pet_revive_payment、quest_state、owner_pet_presentation、skill_effect_transport。测试都是 Node 合成 DOM/transport，不冒充 Chrome、原协议双证或实服验收。

未验证：root 接线后的真实普通 85 完整增量 + 本人87、真实拒绝/断线恢复、随机三珠自然掉落、移动画面与现有地图实际表现。由 root 持唯一实服权限继续；不重复已完成的资源调查。无网络、Chrome、API、SQL、服务/配置、凭据或共享缓存操作。无 var 产物，里程碑归档仅需本提交与本报告；子任务停工后由 root 按集成/干净/独有提交核查清理工作树。
