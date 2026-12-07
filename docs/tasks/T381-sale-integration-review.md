# T381 · 出售生产接线独立只读审查

2026-12-07。审查主库 `15af0058fb5e02f167fbce7b1c28cefdb1b60986` 加 root 当时未提交的出售接线。仅新增本记录；没有修改公共代码、运行测试、联网、访问凭据、操作实服或进程。复用 root 已完成的纯模型及 24 项 session 验证，不把静态审查称实际浏览器或实服验收。

## 结论

未发现会阻断当前目标（057/resource90，槽3普通5904×1，当次倍率50对应275 GP）或破坏既有购买、宠物操作的关键接线缺陷。仍须由 root 完成正常页面实际出售、资产结果及恢复验收；本记录不替代那些证据。

静态核对已覆盖：

- `StandaloneBridge` 以 `ShopSaleSession` 继承原 `ShopPurchaseSession`，旧 init/reset/phase/shared idle/NPC invalidation 均保留 super 链；三个 sell API、三个顶层 snapshot 字段已落在实际生产入口。
- 9C 唯一 pending 检查后 mode1 只进入出售解析；sale pending 不接 mode0，原 buy/revive mode0 路由保留。出售开服务关闭已有 buy/revive 已完成窗口；buy/revive/dialog 新服务会关闭已完成 sale offer，未决操作经共锁拒绝。
- `on_packet` 在 85/68/BE/8A/8B reducer 前保存真实背包/金币，之后限定相同 world/owner 且主人装备事件才观察出售，再检查每包资产连续性。远端装备不充当出售证据；实际源85后BE才由 SaleIntent 确认。提前 return 的相关路径为无状态变化、旧上下文或已触发 phase 失效，没有发现漏掉当前资产变化的成功路径。
- 实际 HTML 商店内挂载出售节点并在 world-player 前加载；商店列表和地图 NPC 选择均可到达出售；hydrate/phase/clear/liveEvent 及 shop_operation 提前 return 分支均通知出售 UI。LiveConnection 两类新事件保留 epoch/stream/event ID 约束。
- sale busy 仅自身状态；其它资产和移动入口直接或经 ShopUI/InventoryTransferUI 纳入共锁。paint 包装调用捕获的原始 salePaint/scrollPaint，未见回调包装后的互递归。终态收据清 request/flight，末次 HTTP finally 触发兄弟按钮重绘。
- `tests/unit/test_shop_sale_session.py` 的模拟 `on_packet` 已移除，SaleBridge 仅覆盖合成 profile，因而 root 本轮 24 项 session 证据实际经过生产 Standalone dispatcher。

## 已由 root 补齐的证据留存缺口

`gateway/standalone.py:99–101` 的 sale mode1 分支调用 `receive_shop_sale_offer(body)` 后直接 return。总 `capture_packets` 原始包白名单不含 9C，而 `observe_npc_service` 只有 revive 分支为成功归属的 9C 补写 `transition-packets.ndjson`。因此即使开启 capture，出售 9C 的原始5字节也不会由这条路径保存。

最小建议：若本次实际验收以该文件作为原9C证据，令 sale 分支保存返回 result，并仅在 result 非 None 且 capture_packets 开启时按既有 revive 模式补写 epoch/received_ms/data；仍忽略无 pending、写入前和不同 NPC 的包。不改变服务归属、发送、经济状态或权限。本缺口不阻止服务报价、85/BE确认或共享锁工作。

发送审查发现后，完成记录前再次读取已看到 root 在 `standalone.py:100–104` 添加上述成功归属后的 capture。该缺口在当时工作区已解决；下表保留初次审查指纹，不覆盖 root 的变更。

另有低优先级文案：gameplay/npc 某些入口把 sale busy 与 reward busy 合并后仍显示“取消奖励预览”，出售 pending 时提示原因不准确；按钮通常已禁用，不阻断正常出售，可按实际锁来源分别提示。

## 所读文件指纹

下列 SHA-256 取自审查时工作区；root 正在编辑，不代表后续文件保持此值。

| 文件 | SHA-256 |
| --- | --- |
| gateway/standalone.py | `0aa3ec0591f54666a644b68e9e40b3d8725fb6346c6dec91cf1c65db8f1a4761` |
| gateway/shop_sale_session.py | `b1a13bf8cb6109c6026423db06d371dc7279a5061945fefcbf772269bc22d15b` |
| web/shop-sale-ui.js | `6f285c2080ca0e78bac407aadaa18acfc0bf5b061d260fef16ca1045febc657b` |
| web/world-player.js | `dd7bef0702ba58b9f22eaaed16c7617b5aa2a49842b18587a9c5ecfc39cba062` |
| web/live-connection.js | `62cd96071a6df0d7c9725e8ca4f46c37b67cf79134d31eef9ad65aa7283cb3bf` |
| web/index.html | `4ff2b0f64c55dcd6c92d8a518505e8affd3ed19924998ff20b32413e86d30258` |

本任务未创建分支/worktree，也无独有 var 产物或待清理进程；仅本记录待 root 纳入里程碑。审查结束后停止写入。
