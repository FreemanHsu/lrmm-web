# T1050 sender 独立只读审查

范围：web/gameplay-ui.js useStat(beforeDispatch)、web/pet-stat-item-ui.js confirm(beforeDispatch)、tests/js/test_quickbar_item_dispatch.js 与 T1049 合同。无主库修改，无 HTTP/实服/凭据/进程访问；探针仅加载生产 JS 至 vm 并注入合成 transport。

## 已修复：最终回调后未决门禁漏核

useStat 最初仅在 beforeDispatch 之前检查 inventory_operation。回调中状态变为 pending/unknown/conflict/unconfirmed 后返回 true，四种情形均仍发出 1 POST。root 已在回调后重核同一 prior_session/四态规则；同探针四项现均 0 POST。首次证据 probe-first.log 保留；修后 probe-after-pending-fix.log。

## 仍需 root 确认的既有行为与合同边界

1. 主人 useStat 没有本地 flight：经 run 发送后，transport rejection 且 SSE 尚未来时，run 释放 busy，world.inventory_operation 仍 null，再次 run(useStat(check)) 可发出第二 POST。探针得到 2 POST。HTTP pending 先于 SSE 同理：仅设置提示，无本地未决锁。此行为来自既有 sender，不是新增 beforeDispatch 代码引入；但 T1049 的未知不重发和快速连按要求需要适配器或 sender 保守覆盖。建议正式入口验证 HTTP pending/transport unknown 后立即再次 F，而不只验证 SSE 先 HTTP。
2. 同 world/epoch/stream、gameplay.generation 已变化时，旧 HTTP rejection 仍被 run.catch 写入当前 note，因为 run.valid 不含 generation；useStat 的旧上下文检查只在 await 成功后执行。探针复现 synthetic old-generation failure 被写入。此亦为继承行为；可在 useStat 的错误路径按当前 token 丢弃过期错误，避免无关修改全局 run。

## 已验证的发送端性质

- 原 dispatch 专项通过；宠原 24 组回归通过。
- 非函数、非严格 true、throw 的 guard 拒绝均零 POST；pet 不创造 flight/operation。
- owner/pet 在 guard 中合成同步重入都只发 1 POST；owner run 忙锁、pet 当前 flight 拦住外层或内层后续发送。
- pet 最终 check 之后直接设置 flight 并调用 post，首次后续 paint 在 post 之后；取消/拒绝无经济操作。
- owner 旧 world/epoch/stream/generation 的成功 HTTP 不更新 note。
- pet 原测试覆盖 SSE 终态先 HTTP、未知保锁、旧 epoch/stream 事件与 promise 隔离、明确 serverRejected 与 receipt 竞争、刷新不造成功。
- sender 仍以原公共 live.post 发送，没有新增 fetch、乐观资产修改或重试。

## 可复用材料

- /private/tmp/t1050-sender-review/probe.js
- /private/tmp/t1050-sender-review/probe-first.log
- /private/tmp/t1050-sender-review/probe-after-pending-fix.log
- /private/tmp/t1050-sender-review/dispatch-after-pending-fix.log
- /private/tmp/t1050-sender-review/pet-regression.log

当前审查文本 SHA256：
- `web/gameplay-ui.js`: `1eba2e151ca34b5872452a4893f7f3b5c8fb2edc5ec6f4919532926a4a8ecc07`
- `web/pet-stat-item-ui.js`: `7dc4c9b82a215f7135d7648739e114e3f71b706dd9097804c5bcbe9b86c44f2c`
- `tests/js/test_quickbar_item_dispatch.js`: `3275e2f50520c5ed73033233923ad2f7ace3533632f82b55b51c59526e893dc1`

## 局部 statItemFlight 修后复验

root 新增仅 guarded direct owner 路径的 token、statItemBusy、post/共享 gate/库存按钮接锁，以及 useStat HTTP catch 的 valid 隔离。原 probe.js 复验：四种最终未决状态 0 POST；transport unknown 后再调用总计 1 POST；旧 generation HTTP 错误 notes=[]；主/宠同步重入仍各 1 POST；原 dispatch 专项通过。日志 probe-after-flight-fix.log / dispatch-after-flight-fix.log。

新增发现：catch 的明确 serverRejected 释放依赖 !world.inventory_operation。上一笔 confirmed 记录正常留存时，下一笔不同 ID 请求明确被拒绝，仍把新 token 锁为未知。该 ID 未提交，之后也无匹配双证，故锁只能新 epoch 消失。probe-release.js / probe-release-first.log 复现 statItemBusy=true。建议仅让当前请求 ID 的权威记录优先于 HTTP 拒绝；旧不同 ID confirmed 记录不阻止明确拒绝释放。已反馈 root，待复验修正。

## 最终复验结论

上述最终 pending 门禁、owner HTTP 未决空窗、旧 generation HTTP error、新请求明确拒绝受旧 confirmed 阻挡四项均已修复并由原探针再验。当前有限 sender 范围无剩余阻断。

- probe-final.log：四种最终未决状态 0 POST；主/宠同步重入各 1；旧 world/epoch/stream/generation 成功 HTTP 无 note；unknown 后再次调用总计 1 POST；旧 generation HTTP error notes=[]。
- probe-release-final.log：旧不同 ID confirmed 留存，下一请求明确 serverRejected 后 statItemBusy=false；原证据保留。
- probe-prewrite-final.log：questActionUI/equipmentUI/shopSaleUI/storageUI/starterRewardUI 五类本地 post gate 拒绝均 mayHaveSent=false（标记未设置）、0 POST、statItemBusy=false。标记只在全部本地 gate 通过、进入 live.post 前设置。
- dispatch-final.log 与 pet-final.log：最新 sender 专项及原宠 24 组通过。
- statItemBusy 只把匹配 epoch、owner name/type/entity、request_id、源八字段、profile/stat 和 confirmed/source+stat 双证作为释放依据；HTTP 成功本身不释放未知锁；新 epoch 不继承旧锁。共享 allocation gate 和库存按钮、GameplayUI.post 已接入该锁。

最终 sender 文件 SHA256：
- `web/gameplay-ui.js`: `8082af8b798ebf4e505b0d658785ac844392bae7d8a79fd81fa23416f3719e8d`
- `web/pet-stat-item-ui.js`: `7dc4c9b82a215f7135d7648739e114e3f71b706dd9097804c5bcbe9b86c44f2c`
- `tests/js/test_quickbar_item_dispatch.js`: `9c2295e48d483371aaf6166df97887c07a0272e1a41d7211dddeb709b45e6948`
