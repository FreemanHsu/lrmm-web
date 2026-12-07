# T552 · 普通数量购买真实 Chrome 驱动（离线交付，待 root 执行）

本次有限交付只包含 `tests/browser/test_ordinary_purchase_live.py`、`tests/unit/test_ordinary_purchase_live_driver.py` 和本任务单。未登录、浏览器运行、联网、SQL、读取凭据或 registry、启停网关，未修改生产行为。用户推进重点与每里程碑清理规则沿 CURRENT：优先完整可玩入口、真实结果及必要异常闭环，既有研究/证据直接复用；本树等 root 实际验收集成后再归档清理。

只连接 root 已自有启动并核对的 `127.0.0.1:18800`。本次历史 terminal149/close148/retry0 与新 gateway fresh149/last_close=null 分开校验；正常 UI 登录、选择 slot2/name1707120702/type0，唯一 entry150。完整前像直接复用 T550 已验实际 report/rootproof/terminal，不引入旧宠物/九 SELECT 驱动链。只有 movement_guard 被导入；T550 已验 NAV 字面量用 AST 读取，复用 Navigation/Simulation 规划及节流。所有 HTTP 均通过页面生产 LiveConnection；route 只放行/阻断，绝不 mock、fulfill 或改世界。

新66确认当前保存位置，不把旧75起点/目标当到达。当前NPC84/90、真实057碰撞、最大12次有界移动；每次 matching request/new75/position_valid，最后 reported_near 才允许打开服务。保留正常页面移动反馈截图与 wire_update SSE；simulation 只作为规划参考。只在70..110/80..114内规划，无跨图、战斗或宠物出战。

本次固定顺序：仓库正常选/填10000/取消零POST，重新预览只确认一次withdraw10000；P9100→19100、S4199999900→4199989900，真实F7/F8/BE双证。关闭仓库后实际靠近商店，重取目录和可信 ordinary-3704-v1/max999。槽号不固定、重复其它商品行不丢失；当前3704必须唯一且base5000/tax100，否则停止，不自动改变预算。正常购买面板数量4因实际余额19100不足而禁确认（无资产修改/零POST），改2并取消一次，再选择数量2唯一确认。真实9D/85/BE双证、首空12增加普通3704×2、P回9100。完整原12物品、六宠全部raw/版本、装备、成长、技能、任务严格保护，任何不符立即停止，不扩大允许差异。

每个打开/经济意图新独立UUID；商店close按生产接口引用打开的request_id，不当新经济操作。同ID不重发，不做缓存/旧epoch经济POST探针。所有POST必须先arm、精确字段校验、持久化发送预留；取款、买入各终身一次。未知结果仅读状态并清理本次自有连接，绝不继续经济操作、补偿、出售或使用。清理不受截图、报告写盘、源码指纹失败阻挡；logout仅一次，响应未知只观察，未能证明离线标 root_action_required。报告保存完整实际前后state、POST预算与收据、业务包计数、原SSE、截图、当次目录。favicon装饰GET可真实返回404，不作为经济失败。

刷新仅普通页面reload，通过GET/SSE接回同150会话、当前资产和收据，零POST/新游戏动作。随后正常下线要求 close150/offline151。**本任务不验证真实单证/断线恢复、不验证SQL保存、实际服务器拒绝或满包状态**；这些不由刷新代替，后续独立有限安排。已有 T551 空槽规则及离线真实Chrome证据复用，不为满包检查破坏当前资产。

root运行前取得提交和当前digest；lease字段严格为 owner=root、status=active、character=1707120702、slot=2、purpose含T552、source_commit/loaded_gateway_commit/gateway_pid与CLI相同、before_offline_epoch149、非空expected_end、account_ref="configured test account (not emitted)"。lease只读核SHA/字段；实际PID、五端口、独占状态由root核查，脚本不探测或宣称自行确认。

```text
python3 -B tests/browser/test_ordinary_purchase_live.py --print-source-digest
python3 -B tests/browser/test_ordinary_purchase_live.py \
  --preflight-only --exclusive-root-lease \
  --source-commit <完整HEAD> --source-digest <上述digest> \
  --loaded-gateway-commit <root确认实际加载HEAD> --gateway-pid <root实际PID> \
  --offline-state <完整T550离线149JSON> \
  --offline-state-sha256 02dba30b12a788a2d790ed7b710dbe22d4f030d9549dc31deed437cd354dfa20 \
  --root-lease <root活动leaseJSON> --root-lease-sha256 <全字节SHA>
```

预检只读取上述本地源/证据/lease并核Git HEAD，无输出目录、浏览器、凭据、registry或网络。root实际执行将 `--preflight-only` 换成 `--execute-one-withdrawal-and-purchase --output var/t552-新目录`，其它参数保持。脚本不重启网关，不附加shell包装。源码核验只包含直接运行依赖/生产代码/两份最近证据，不加载历史工具链。

离线验证命令：`python3 -B -m unittest discover -s tests/unit -p test_ordinary_purchase_live_driver.py`。测试用实际T550快照与生产 StorageState/StorageSession/StorageGoldTransfer/OrdinaryPurchase 输出，覆盖真实形状、数量与首空、资产/归属、双证/计数、UUID复用、一次预算、未知停止、清理不受证据错误影响。没有真实成交或恢复声明。

本次离线专项10项通过（包含生产状态/收据形状及cleanup/LOGOUT guard写盘失败分支）；语法与git diff --check通过。未重复运行已通过的模型/UI全套，无浏览器或实服执行。
