# T096 · 806购买独立复核
基线dc79bc5+T093/T094/T095工作树，root刚完成公共接线，14整合Python、27pure、32UI已通过。仅只读审查，独占本任务单。先读CONTRACTS、T091/T092证据、T093–T095任务；审gateway/shop_purchase.py/shop_purchase_session.py、shop_session.py/standalone.py接线、web/shop-ui.js/world-player/live-connection及tests。可运行离线测试，不改实现/公共代码/缓存/提交/网络/SQL/实服。
目标具体缺陷：shared mutex、防重复/旧epoch/client/world/zone/flow、缓存typed equality、两证partial/余额回跳/原空槽、快照不是ACK、52/NPC失效/关闭不撤销、超时取消发送/确认先于错误、UI新确认与旧HTTP/SSE、原资产保护。不能因纯codec或模拟称成交。现HTTP93333仍5eb8c1f只读目录版offline，磁盘新purchase未加载，没有9D实服。发现早报，最终给位置/复现/修复建议、SHA/未验边界，仅任务单，不扩大scope。

## 独立有限复核 · 2026-12-07 · 初次结论待主处理

审查基线 `dc79bc597e51bf91dce0e07a966bac900b4b9d91` + T093–T095 工作树。已读 CURRENT/CONTRACTS、T091候选报告、T092现有只读JSON及T093–T095任务记录；仅静态审查与离线测试，不另查SQL、联网、启动浏览器/游戏、提交或改实现。独占仅本任务单。

### P2：关闭目录事件会吞掉本次购买的明确拒绝，令页面永久卡在购买未决

- 位置：初审 `web/shop-ui.js:121` 的购买 `current()` 使用 `unchanged(c)`；`:87` 任意 `shop_session` 事件递增 `stateVersion`；`:133` 因而丢弃迟到的本次购买HTTP拒绝，`:136` 仅清 `buyFlight`，保留 `buyUncertain=true`。
- 可达交错：确认购买（后端可因权威距离等前置条件拒绝、完全不发9D）→用户立即关闭目录→目录 `shop_session closed` SSE先到→购买HTTP `serverRejected=true` 后到。两个独立HTTP请求与SSE的到达顺序无需与后端处理顺序相同。
- 离线复现：复用 `tests/js/test_shop_ui.js` 的 `buyFixture()`，执行 `choose(); p=confirmBuy(); closing=close(); event({catalog:null,pending:null,uncertain:false},{request_id:'buy-catalog',status:'closed'});`，完成close HTTP后令buy HTTP拒绝，等待p。实测 `purchase=null,buyFlight=null,buyUncertain=true,refreshes=0,purchaseLocked()=true`；状态仍是“已发送购买请求，等待服务器背包与金币双证确认；发送后不能撤销。”，无法重新打开商店。
- 影响：无服务器购买未决时仍锁住UI并误示等待确认，直到外部刷新或连接更替；未观察到经济重发或后端互斥失守。关闭后unknown HTTP同样会被目录版本变化抑制，漏掉预定权威refresh。
- 建议：购买HTTP归属只用购买自身的generation/epoch/world/request token/version守卫；目录关闭可取消本地选择但不能丢弃已发购买的拒绝/unknown处理。明确拒绝清不明标记且不恢复已关闭选择；unknown只refresh。补关闭SSE先于明确拒绝、网络不明、pending成功的测试，并继续保持新world/新购买/终态SSE优先。
- 已即时报告root；本复核未改实现。

### 非阻断防御缺口：局部UI在HTTP结束后缺少pending请求ID约束

初审 `web/shop-ui.js:80` 仅在 `buyFlight || buyUncertain` 时拒绝不同ID operation。离线注入顺序：当前购买pending SSE→HTTP pending完成→当前购买再一条pending progress SSE（清buyUncertain）→不同旧ID confirmed；实测购买视图被旧ID覆盖且 `purchaseLocked()=false`。现有旧ID测试只覆盖HTTP尚未结束的窗口。

这不是已证实生产可达缺陷：`LiveConnection.event()` 具有单流generation/revision/epoch与单调event id屏障，服务端旧购买timer也校验当前op，不会正常产生此逆序终态。因此仅建议在当前 `purchase.status==='pending'` 时也保持request_id归属约束，并新增局部回归；不将直接调用fake UI事件当真实SSE越界或经济双发证明。

### 已核边界与验证

- 后端共享 `request_lock` 内建立状态再await；购买pending进入既有 `check_shop_idle()`，覆盖目录/移动/攻击/停止/普通拾取/核心/背包/NPC/技能/resync。close目录只有本地隐藏，不能撤销已发购买。cache比较前严格类型校验，避免bool/float equality命中；同ID不重发、异意图拒绝、256上限。
- `shop_purchase_current()` 独立绑定epoch/client/world/zone/flow；发送异常/取消/超时和旧timer守卫，确认先于发送错误时保留confirmed。`set_phase`与新66使未决unconfirmed，新快照不倒填成功。52和NPC失效只触发恢复，不是ACK。
- pure只接受原空槽普通806×1与相对基线BE-100两证；原占槽删除/稳定字段变化、多新槽、余额回跳均冲突。旧duration自然流逝不作经济证明。同值BE、已有806同值85、单证和完整68都不能成功。实际权威库存/余额单独投影，不本地购买、不回滚；本轮代码不发送使用/出售/装备/宠物操作。
- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py' -v`：106 tests PASS（含27 pure、14购买整合）；`node tests/js/test_shop_ui.js`：32组PASS。两项额外UI交错通过stdin复现，未新增测试文件、未写缓存。
- 未验：真实9D/85/BE成交与partial切断、Windows对照、真实浏览器布局、服务端持久化serial与原8宠30物品SQL对账。T092现有证据只确认配置与执行镜像，不代表本次内存表、成交或存档。本审查未检查/操作HTTP93333运行状态，运行版本信息沿用任务上下文。

初审源文件SHA256（供root核对修复前对象）：

| 文件 | SHA256 |
|---|---|
| gateway/shop_purchase.py | `9fd778db26ef02271ffdc1ea5af44802a36e91c7e5ff913bf607670eb770a256` |
| gateway/shop_purchase_session.py | `8b8c8e94dd27db1603438dc6420a8b25833d948c11e6bdeb0b5341a811771998` |
| gateway/shop_session.py | `4161a183c6f00b6d921035a4c8b9246d8deea33864c68080d61e5ef19d576ef9` |
| gateway/standalone.py | `c9a16fa4bb120150135115b5971dc704a6441b6cbbbeb2feb7cdcad5553edd25` |
| web/shop-ui.js | `d07c6cf1cb010f0746d0176d1547ddf8613a516fc4c8e4d73e5d556ad9511844` |
| web/world-player.js | `ec7f64bdeda78c027bb7ebedcfb5d296d401216992c2e16b67e69255ee4b8717` |
| web/live-connection.js | `265c49e65c8ab723dfc03bf08f7ccc7c7b5acf468172bb9829e0676306544cb6` |
