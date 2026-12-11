# 商店历史回执显示：离线交付

基线 `23e136670956a31f1677b694cd918c2940a77730`。生产变更仅 `web/shop-ui.js` 和 `web/shop-sale-ui.js`；相关测试为 `tests/js/test_shop_ui.js` 与 `tests/js/test_shop_sale_ui.js`。未访问 HTTP、浏览器或实服，未刷新 root 页面，未修改 gateway、传输、world-player、index、缓存或原始证据，未提交。

## 原问题及复现

购买 sync 将 world.shop_operation 直接恢复到 purchase，paintPurchase 只有 prior_session 的跨会话标签；同 epoch 新页面的 confirmed 回执没有“本页发起”的依据却显示新成功。出售同样：sync/applyOperation 恢复 operation，operationText 只在 previousOperation 分支有历史标签。

`shop-receipt05-baseline.json` 保留修复前实际输出：冻结 hp-buy03 与 mp-buy03 状态在一个零 POST 的新购买页面中仍显示“服务器已确认购买”；合成的新出售页面同样显示“服务器已确认出售”。出售复现是合成，未声称已执行实服出售。购买使用冻结状态中的数量2、单价5000、总价10000及 confirmed 双证；审计夹具的物品目录不全，所以其 MP 名称显示“未知物品3705”，不属于产品名称变更。

审计脚本支持固定基线重放：

```text
node docs/evidence/t1796-daily-ui-audit/shop-receipt05-audit.js --baseline --expect-history
```

该命令从 git show 读取基线两个生产文件，不替换工作区源码，按预期 exit 1（Restored receipt provenance missing）。完整原输出在 `shop-receipt05-original-failure.log`。同脚本不带 --baseline 的当前源码验证 exit 0，原输出在 `shop-receipt05-candidate-verification.log`；两份新页购买和一份新页出售均零 POST，同 request 后续 SSE 保留恢复标识。

## 最小修改与边界

购买新增 localPurchaseRequest，出售新增 localSaleRequest；仅用于显示来源。通过正常确认路径设置 `{request_id, epoch, world}`，sync/clear 清除。只有请求ID、当前epoch和当前world均匹配，才使用本页新操作文案。新页或同步恢复的 operation 加“恢复的购买／出售记录”前缀和“此记录不代表本页新的购买／出售成功；不会自动重发”。出售仅有原 request 而尚无 operation 时也标注“恢复的出售请求”。prior_session 的既有“上次…记录”标识保留。

即使同一 JS 页面曾发起该请求，只要经过 sync 重建，其恢复回执也按历史呈现，后续同请求 SSE 不能重新取得本页新操作标签；再次由玩家明确确认的新请求建立独立显示来源。本页未经同步的实际请求双证 confirmed 继续显示原新成功文案。

不修改 buyRequest/request、unknown、buyUncertain、flight、purchaseLocked/busy、operation 校验、superseded、receipt owner、历史操作恢复顺序或重试逻辑。不修改任何服务器 operation 字段，不持久化新 token，不为显示重发业务操作；world 引用只在内存中作当前投影身份比较。

## 检查

- 原购买54组与出售24组先全部通过，原输出 `shop-receipt05-existing-buy.log`、`shop-receipt05-existing-sale.log`。
- 新增各5组后：购买 **59组**、出售 **29组**全部通过，原输出 `shop-receipt05-buy.log`、`shop-receipt05-sale.log`。覆盖新页confirmed/重复SSE、恢复pending及各终态锁、本页新请求/同步后历史/再次新请求、unknown同步与精确receipt owner保持、新epoch同ID与晚HTTP不覆盖。
- 两生产文件 node --check 和 `node tests/js/test_daily_drop_sale.js` 全部 exit 0，原 stdout/stderr 和退出码在 `shop-receipt05-integration.json`。
- 本次四个源文件 `git diff --check` 通过。全部输入／输出 SHA 在 `shop-receipt05-manifest.json`。

以上为离线代码与合成UI/传输验证，等待 root 顺序审查部署及正常页面验收。
