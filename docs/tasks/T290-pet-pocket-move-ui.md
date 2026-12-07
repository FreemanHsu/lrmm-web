# T290 · 正常宠物口袋移动与交换 UI

2026-12-07。root 分派基线 `eeb6eaf`，独立 checkout `/Users/jun/.codex/worktrees/t290-pocket-move-ui/lrmm-web`，分支 `codex/t290-pocket-move-ui`。本任务交付有限离线 UI 实现，不表示真实 83 或存档已验收。

已读 README、ARCHITECTURE、CONTRACTS 末尾 T287/T289、T287/T289/T282/T285、正常 index/PetUI、实际 `_rows`、纯确认器与 session 及相关测试。祖先与工作树未找到适用 AGENTS。仅修改正常宠物 panel、PetUI，新增本任务单、新 JS 测试及相邻合成 JSON、可选离线 Chrome harness；未修改 gateway、公共 docs、默认测试脚本、配置、缓存、world-player 或 index 最后脚本行。root 集成时可将新 JS 加入默认脚本。

## 行为

正常页面新增 `pet-move-panel`，控件 ID 为 `pet-move-source/target/confirm/cancel/status/preview`。源列举实际口袋宠物，目标列举全部 0–19 槽；空槽预览明确“整只移动”，占用槽明确交换双方名称及两侧槽号。仅选择、切换、取消均不提交，确认时 POST `/api/pets/move` 精确六字段：epoch/request_id/source_slot/target_slot/expected_source/expected_target。两份 expected 为选择时完整深拷贝，空目标为 null，无数量字段。

所有入口继续共享既有 selection/flight/sending、pet_operation、busy 和完整入图、角色存活、其他资产操作门禁。没有第二条可并发通道，没有本地宠物移动或交换、重试、补偿或回滚。owner 更新只投影权威值；源消失或单个目标记录不能完成操作，必须收到对应 pet_operation 收据。

源及占用目标须为 storage1、合法槽/generation、variant0/1、开放装备槽整数0..3，provenance=packet、projection_revision=0、stats_current=true、origin/current 地址一致、完整240位十六进制 record_hex 与 origin 一致。HP0 不阻止管理。派生投影、同槽及不可区分交换禁用；比较原字节 `[2:92]+[100:104]+[108:110]+[114:116]`，排除自身时效及全部三组装备 duration，不拿 generation/hash 当永久身份。后端仍最终核完整真实 lifecycle 与双方行；UI 没有推测 hidden retired 或更宽时效支持域。

apply 分 kind 严格检查：move 只有 source/target 口袋槽及 target_generation（空为 null），拒绝 summon/recall 的 pocket_slot/active_slot、非法槽/代、同槽或 rejected 状态；summon/recall 反向拒绝 move 字段。同请求 kind、双方槽/代必须保持，召回首条权威目的修正保持原规则。confirmed 即时释放 flight，即使 HTTP 未结束；conflict/unconfirmed 仍由 world 收据保持共享核对门禁。旧 HTTP resolve/reject/finally 不能清新 flight、覆盖新 kind 操作或触发覆盖新操作的 refresh。

pending/confirmed/conflict/unconfirmed 显示明确文案；结果不明只读 refresh 一次，失败保留“同步当前连接”提示，不重发。网关明确未提交与已发送结果未知分开表示。

## JS 与相邻回归

执行 10 份 JS 脚本：

- `test_pet_pocket_move_ui.js`：15/15 组通过，含 variant0/1 × count0..3 × 19空目标的152选择组合、精确六字段、完整双方预像、20满袋交换、未发取消、同槽/派生/时效不可区分拒绝、所有区分字节段、完整源/目标变化、双提交、共享锁、单证不确认、SSE及snapshot终态提前解锁、双向不同kind晚HTTP隔离、畸形metadata、只读恢复失败、旧epoch/stream、共锁和phase。
- 原 `test_pet_ui.js`、`test_pet_ui_review.js`（15/15）、`test_pet_recall_ui.js`（16/16）、`test_pet_recall_review.js`（7/7）通过。
- 相邻 `test_owner_pet_review_regressions.js`、`test_owner_pet_presentation.js`、`test_pet_actor_slots.js`、`test_pet_revive_ui.js`（10/10）、`test_move_ui_notification.js` 通过。
- `git diff --check` 和新 Python 内存 compile 通过。未重复默认全套，也未因独立树缺生成资源将其记作回归；后端未改，未重复 session Python 测试。

首轮新增 JS 为14/15，唯一失败是合成 shared operation 仅含 status、缺真实 request_id，导致相邻 inventory-transfer 的 fixture 不满足真实收据形状；修正为 `{request_id:'other',status:'pending'}` 后15/15。未修改生产代码来适配该失败。

相邻 `pet_pocket_move_rows.json` 是合成字节经生产 PetLifecycle/_rows 输出：使用 T287 `packet`，slot0/19、marker7/8、variant1/0、count0/3、HP0/100，原 record4:29 名称分别写 Synthetic A/B，再分别 apply 序号1/2，epoch5。不是从账号或实服提取的记录。JSON保留实际公开所有字段与raw hash；UI矩阵的字段变异明确是合成边界测试，不当服务器新记录。

## 实际离线 Chrome

```sh
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_pet_pocket_move_offline.py --output /private/tmp/t290-pet-pocket-move-browser-01 --resource-root /Users/jun/Repos/lrmm-web
```

Chrome **159.0.8154.58**，7 场景、6 截图、4 内存 POST + 1 内存 GET，通过。报告 `/private/tmp/t290-pet-pocket-move-browser-01/report.json` SHA256 `9bbd7d2363687b32e0e24b08a7a97012af84a19aa8bae3d5a730a449f250d571`。已人工查看02交换预览与06未确认截图；两侧名称、槽位及确认/取消和恢复提示均清晰。截图把生产三个 panel 放入明确 OFFLINE/SYNTHETIC 包装区，属于组件交互验收，不是完整页面布局或 Windows UI 验收。

所有 URL 通过 route.fulfill 本地静态文件，无 HTTP listener。53份实际加载静态文件各记路径、来源、sha256/body_sha256；19份来自独立树，34份缺失生成资源只读主树公开 web 缓存。fetch/XHR/WebSocket/EventSource/sendBeacon 原始入口禁止，业务 transport 仅内存。零 blocked、pageerror、forbidden；所有 mock promise 已结算；browser_closed=true。报告 source_start/source_end 涵盖 index/PetUI/当前harness/旧harness/合成fixture，前后一致，全部已加载静态文件也核稳定。

实际加载生产 SHA256：

- `web/pet-ui.js`：`dba655033790b158e50137535be63f6965593847cfbc5efdbf44c7cfeb6abdf5`
- `web/index.html`：`9ff2101221f550c386740041f472076abbe479856d7e6f183e76c4a7860bc49f`
- 新 browser harness：`c405e4af6b176f127dda90bc62853400c673d70d4f64b77bc9b4291423d8fb78`

本次没有浏览器失败重跑或覆盖旧报告。工具初次 summary 参数形状错误后按schema修正，不影响代码或验证。

## 未验边界与交付

没有访问18800、真实网关、游戏服务、SQL、console、进程管理、账号凭据或运行journal；没有真实移动/交换/召唤/收回/复活/消费。页面级请求隔离不等于OS全网络审计。真实83、91→67/67→67、失败枚举/时效变化/断线恢复、保存重登、跨会话永久身份仍未验证。确认文案仅代表服务器通信确认，不表示数据库持久化。

可审本地 commit 交 root 集成，不推送；交付后停止写入。

## Root集成与实际浏览器复核

隔离67f208a已审查并cherry为3e25802。单行index冲突人工保留T286地图脚本及T290面板。root01实际Chrome7场景/54静态响应、6图，源前后及实际响应bodySHA复核，report SHA8d31eaacf84f9ebf0c66388535cb81e1a6783b5dfb1e95811e750a9ad4992a37，evidence/t290-pet-pocket-move-browser-root01；不是最终T293修复后验证。

T293独审发现A HTTP confirmed后B pending被迟到A SSE覆写、提前解锁；root按epoch退役旧request ID并保护快照。root02实际Chrome发现首修过度保留无未决HTTP时的空快照，已恢复原空快照语义；root03新场景进一步发现HTTP confirmed本身释放flight后finally不paint，root04明确gate为空但按钮disabled=true，属于生产刷新缺陷。root在成功HTTP处理后立即paint。失败报告分别保留evidence/t290-pet-pocket-move-browser-root02/03/04/report.json，不改写通过。

最终root05实际Chrome159.0.8154.58 **8场景/7图/54静态响应**通过，包含正常owner移除和新目标投影后HTTP A confirmed→新B pending→迟到A SSE，在B HTTP返回前后都不能解除B共享锁。六内存POST/一GET，零真实业务网络、零pageerror/blocked/forbidden，全部promise已结算、浏览器关闭。root复算5源前后和54实际加载bodySHA，report SHA ac55885ef73e600884e19bf87ddc3184481998c2fab71f32fc75fc32f35fa52a，归档evidence/t290-pet-pocket-move-browser-root05；已目视第7图pending共锁。最终pet-ui SHA24e18380c9eb260378322ab4e35211503f43b5f09a3a4706484f32e0d8d0373d，harness SHA2b10be9ba3f89573f59823fcdfe53d51bf2a7324314fcea548e9e67b4ddd5d91。全程无实服、无83、无保存验收。
