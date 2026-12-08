# T834 · 普通堆叠族数量交互

2026-12-09；共同基线 `1ab90a5eb984a51c38fcbd9f54c03c8d8e7039c5`；独立树 `/Users/jun/.codex/worktrees/t834/lrmm-web`，分支 `codex/t834-stack-family-ui`。有限 UI 实施完成，交 root 集成与正常页/实服验收；不宣称十三项逐项实服完成。

## 实施与接口

只修改 `web/inventory-transfer-ui.js`、`tests/js/test_inventory_transfer_ui.js` 与本文。

- `sync(snapshot)` 只读取顶层 `inventory_transfer_capability`；精确三个自有字段、profile `ordinary-stack-transfer-v1`、max999、固定排序13项均正确才开放新族。缺失、畸形、嵌在world中的能力均仅保留旧3704数量动作。当前能力保存为验证后的布尔值，不持有调用方可变数组引用。
- 数量族固定 `[311,319,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391]`。完整八字段全部严格整数；记录不是数组；五附加字段0、slot0..79、count1..999。未知/缺字段/额外字段/时效/附加/协同拒绝。
- 新公开 `quantitySource(record, slot)` 与 `quantityTarget(source, sourceSlot, target, targetSlot)` 供root拖放复用；空目标明确传 `null`。后者只核数量动作：不同槽、普通同item未满目标，或空槽且源量>1；不包括swap。与既有调用方式一致，连接就绪/锁仍由正常选择、预览、确认路径核查。
- targetAllowed、setQuantity复用quantityTarget显式同item门槛；历史/当前收据的merge另显式核同item。所选q仍需不超源量/容量，拆分不能取完整堆。不同ID双single保留旧swap，任一多件不能误合并。
- 历史收据按已证十三族解释，不依赖当前能力，也不因此开放动作。任一新快照继续使未发选择/预览失效；能力丢失不丢已发请求所有权，未知结果不重发。既有SSE权威优先、迟到HTTP隔离、恢复历史不补ACK保留。
- 默认提示按当前能力显示“已支持的普通堆叠物品”或“普通3704”；使用既有目录名字和纯文本渲染。

## 有限验证

`node tests/js/test_inventory_transfer_ui.js` 最终 exit0，**49组通过**，含原42组及新增7组参数化检查：13族统一拆/合预览和合并提交、能力缺/畸形/排序/嵌套/调用方变更、完整记录字段/不同ID/容量反例、未发能力变化、历史独立解析、能力消失后的pending与迟到结果、不同ID单件旧swap。既有全包合并、锁、旧epoch、full快照/历史和迟到HTTP测试复用。

新增测试调试曾有两处夹具错误：把合法null空目标纳入非法记录目标断言；把990+10误作999容量等号。均只修正测试，最终独立node运行exit0；没有产品规则改动来迎合错误夹具。

`git diff --check` 作为提交前格式核查。未运行Chrome、网络/API/SQL、游戏、凭据、配置或共享缓存操作；没有本地var产物，复现材料全部在提交的三文件内。

## root后续边界

root拥有能力快照发布、drag/index公共接线与正常页验收。本子任务不改pure/session、公共代码，不承担真实服务器双85、恢复/存档的新样本验收；复用历史证据不标为本次新实测。提交交付后停止，root验收集成并按里程碑规则安全清理工作树/分支。
