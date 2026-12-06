# T094 · 单件806购买确认UI
基线b3aa530（现只读目录已T090实服），仅独占web/shop-ui.js、tests/js/test_shop_ui.js、本任务单。必读CURRENT/CONTRACTS、T091、现ShopUI/LiveConnection、T087竞态。无网络/浏览器实服/SQL/角色/公共文件/提交权限。root另负责backend/DOM/root hooks；pureintent另agent独占。
将现目录扩展为有证据能力控制的单件选择/确认/取消。state.shop_capabilities[66]可含buy_one:{item:806,quantity:1,base_price:100,tax_ratio:100,total:100}，root仅当前SQL核实后启用；没有该能力时仍只读，不硬猜。仅catalog当前resource/map、kind2/resource806/base100/tax100匹配能力行显示“选择1件”按钮，保留两个独立slot；其他商品继续只读，不硬写slot0。选择只在本地，显示原名/数量1/费用100GP/买入不使用；取消无HTTP。root提供你约定DOM（确认区在目录或独立section可，状态需在catalog外以便关闭也显示未决）。总价来自cap已审核字段，不实现任意tax算法。
POST /api/shop/buy-one 严格body {epoch,request_id,npc_key,expected_resource,revision,slot,expected:{kind:2,resource:806,base_price:100,tax_ratio:100,quantity:1,total:100}}。UUID仅确认新意图生成，不自动重发。绑定generation/epoch/world/目录request_id+revision/slot与行内容，选择后目录刷新/关闭/NPC复用/phase/sync使选择失效。不可通过迟到HTTP从旧选择恢复按钮/改新状态。
root事件shop_operation {operation}（严格当前epoch/stream由root过滤），state.world.shop_operation同结构。operation={kind:'shop_buy_one',request_id,item806,quantity1,total_price100,gold_before,expected_gold_after,inventory_observed,gold_observed,gold_received,slot,status,epoch,prior_session?}。只读投影pending/confirmed/conflict/unconfirmed，不本地改背包/金钱；snapshot不请求，prior_session旧未确认不当新成功。同请求SSE终态先于HTTP成功/异常时终态优先。未知HTTP结果调用live.refresh只取SSE/state，不买一次补偿；明确serverRejected可保留仍有效选择，显示原因。pending禁新购买/open，关闭目录不撤销已发购买（仅调用close目录，可隐藏目录但保留purchase状态）。买入未决时不能显示取消交易按钮；取消只适用于确认前本地选择。新目录与旧operation不能互相覆盖。
如传输尚未落盘可按此固定协议做Node fakeview测试；不要改公共index/world-player/live-connection。给root最小DOM ID与hooks清单。至少覆盖确认前cancel0请求、两重复slot选择正确、sameepoch替换/oldHTTP、SSE终态优先、断线快照无重放、unknown刷新无重买、余额不足UI门禁、只读能力降级、目录关闭pending不撤销。不得修改既有17+1行为期望以绕回归。交付测试结果/未验边界，待主审。

## 有限实现交付 · 2026-12-07 · 待主审

实际共同基线 `dc79bc5`；参考 root 已核 T092 当前806配置及Zone镜像PASS、T090真实目录 tax100/base100。仅修改本任务单、`web/shop-ui.js`、`tests/js/test_shop_ui.js`，未修改公共DOM/backend/事件接线。

- 仅 server snapshot 明确给予66/111固定 `buy_one` 能力、当前目录行 kind2/resource806/base100/tax100 才提供“选择1件”。保留重复slot0/13各自的选择绑定，其他商品及缺失/不匹配能力保持只读；总价只取审核能力的100，不推导税率算法。
- 本地确认显示原名、数量1、费用100 GP、买入不使用；确认前取消零请求。仅确认时新建UUID，严格POST `/api/shop/buy-one` 固定body；余额不足/未同步禁用。generation/epoch/world/NPC对象/目录request_id与revision/slot及行值绑定，刷新/关闭/phase/重用使选择失效。
- 购买状态独立于目录；只投影服务器pending/confirmed/conflict/unconfirmed，不改背包或金币。pending关闭仅调用目录close，不撤销购买、不出现取消交易按钮；旧operation不能解锁新购买。终态优先于迟到HTTP与缓冲事件；prior_session未确认不会被迟到事件升级成功。未知HTTP只refresh，无补偿购买/自动重发，明确拒绝可保留仍有效选择。
- 最小DOM：目录外 `shop-purchase-status`；确认区 `shop-confirmation`，内含 `shop-confirmation-detail`、`shop-buy-confirm`、`shop-buy-cancel`。动态行选择按钮由ShopUI创建。公共hooks保留 `sync(state)`/`clear()`/`event(e)`/`paint()`；root严格epoch/stream过滤并投影 `shop_operation {operation}`，快照提供 `world.shop_operation`，资产事件更新world后调用event/paint。
- 按root明确指示，修订旧只读阶段“源码禁止buy路径”静态断言，因为新功能明确引入buy-one；实现直接使用清楚的endpoint，不以字符串拼接绕断言。保留原18组全部行为断言和XSS DOM限制，增加缺失购买能力时零购买请求/零购买按钮断言；禁sell/inventory路径仍保留。

验证：`node tests/js/test_shop_ui.js` **32组PASS**（原18+新增14）；覆盖两重复slot、取消、余额/能力降级、各选择失效、旧按钮、SSE各终态优先、pending后未知HTTP只刷新、明确拒绝新UUID、同epoch快照替换、断线旧未确认、关闭pending保留结果、新目录/旧operation隔离、refresh失败/XSS字面内容。`git diff --check`通过。测试仅Node fake document/live，不访问网络、SQL、游戏或生成缓存。

未验：公共DOM/backend/SSE整合、真实浏览器布局、真实9D成交及异常切点、Windows原版并排；由root主审及独占实服验收决定，不将离线行为通过称实服购买成功。

## T096反馈限定修复 · 2026-12-07 · 待独立复核

依据 root followup，仅编辑本任务独占三文件，未覆盖T095公共集成。先读取T096初审记录，新增“购买→关闭→closed SSE→明确HTTP拒绝”回归，在修复前确认 `buyUncertain` 仍true导致断言失败。

- 已发购买的HTTP结果使用独立 generation/epoch/world/request_id/flight token/buyVersion 守卫，不再依赖目录 `stateVersion`。因此close/目录更新只使选择失效，不吞掉购买明确拒绝或unknown；关闭后拒绝清 `buyUncertain` 且不恢复已关闭选择，unknown仍只调用refresh一次。
- 当前非prior_session pending operation继续限制request_id，即使HTTP已完成且后续pending progress已清本地不明标记，不同旧ID终态也不能覆盖或解锁。相同请求终态仍优先于迟到HTTP；新快照/新购买继续隔离旧HTTP。
- 新增4组：关闭SSE先于明确拒绝；关闭SSE先于unknown/unconfirmed/pending（各覆盖有无pending SSE）；HTTP完成后pending progress再收到不同ID终态；新快照后新购买隔离旧HTTP。保留已有32组行为期望。

验证：`node tests/js/test_shop_ui.js` **36组PASS**；限定文件 `git diff --check` PASS。纯Node假视图/假传输，无server/API、网络、SQL、游戏、缓存构建或提交。输入输出契约不变，真实浏览器/服务端成交仍未由本任务验证。交付后停止编辑，等待T096独立复核。
