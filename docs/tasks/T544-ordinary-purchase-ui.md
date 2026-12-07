# T544 · 普通商品数量购买入口

2026-12-08；分派基线 `10f049d`；分支 `codex/t544-ordinary-purchase-ui`。仅离线 UI 实现，待 root 集成验收。复用 T542 合同及既有目录/购买恢复机制，没有重新研究或重跑已有实服验收。

## 玩家入口与接口

`web/shop-ui.js`、`web/index.html` 的商店 DOM 提供选择商品、整数数量、当次单价/合计、取消与最终确认。单件 profile 数量只读为1，堆叠 profile 可编辑；重复目录商品仍保留各自 slot 与报价。商品名称读取 `GAME_CATALOG`，缺失用实际物品编号；所有文案均以 textContent 输出。未开放 profile、生成类型、商品种类、税率或价格均有明确说明。

优先使用 `shop_capabilities[resource].purchase_profiles[item]` 的 `profile_id/item/max_count/generation`；仅 `ordinary-zero-v1`、正整数 u16 上限、当前支持服务的 kind2/正 u32 价格/tax100 行可选。generic provider 即便为空/畸形也不会回落到旧 capability。只有 generic provider 不存在的旧快照才保留 `buy_one` 的既有806/1/100兼容路径。

新请求 `POST /api/shop/buy` 保持七个顶层字段；expected 为 `{kind,resource,base_price,tax_ratio,quantity,total,profile_id}`。数量只能取1..profile上限且不超过65535，先宽整数乘法再校验 u32 总价和当前金币；本地上限取 profile、金币整除与金额整除的最小值。上限文案明确按余额与商品上限计算，背包容量/完整普通字段/首堆首空分配留给 root 的服务器权威校验，没有客户端目标槽或资产预测写入。

选择同时绑定目录对象、request_id/revision/slot/行内容、profile值、税率、epoch/generation/world、地图及 NPC 对象/服务资源/key。编辑、取消均零 POST；确认前重验，flight 在 await 前建立，双击仅一次。目录关闭或替换不能抹掉已发送购买的归属；终态 SSE 优先迟到 HTTP；未知结果仅调用现有只读 refresh，不重试购买。

通用 `shop_purchase` 收据展示实际 item/quantity/unit_price/total_price，兼容旧 `shop_buy_one` 806/1/100。历史收据不要求当前 profile 仍开放；prior_session 未确认记录不被后续状态倒填成功。仅服务器收据报告结果，HTTP、自身金币或背包投影不制造购买成功。

## 离线验证

- `node tests/js/test_shop_ui.js`：47行为组通过（36既有组 + 11新增组）。新组覆盖数量大于1、重复row价格、精确请求、取消零POST/双击一次、非法输入/数量与u16边界、余额变化与整除上限、u32溢出、generic优先/拒绝降级、profile/目录/row/epoch/world/NPC失效、终态/旧HTTP/断线/同epoch替换/关闭/refresh不重发、明确拒绝后新UUID、新旧receipt及实际页面控件。
- `node tests/js/test_shop_sale_ui.js`：24组通过，含生产兄弟UI互锁。
- `node tests/js/test_equipment_ui.js`：24意图组及被动投影通过，含实际页面 paint 分组和兄弟UI互锁。
- `node tests/js/test_play_shell.js`：面板入口、焦点保护与 pending 状态保留通过。
- `git diff --check`：通过。

堆叠 fixture 的3704/profile `TEST-ONLY-stack-v1` 只是合成测试配置，**不是对3704生产购买资格或真实成交的声明**。当前可信生产 profile 仍由 root 提供，已核806可直接沿用。未联网、登录游戏、读写 SQL、访问凭据/原客户端目录/公共缓存，也未运行浏览器或实服；无本地生成到账或服务端规则修改。无 var 独有产物，所有必要复现材料均为上述跟踪文件和测试。工作树交付后停工，由 root 在里程碑验收集成并核对补丁后统一清理。
