# T376 · 普通 NPC 单件出售会话

2026-12-07；独立工作树 `t376-sale-session/lrmm-web`，分支 `codex/t376-sale-session`，基线 `6c3f6b7387dfdca47a355fd6d874d9637a8296d1`。仅新增本文件、`gateway/shop_sale_session.py`、`tests/unit/test_shop_sale_session.py`。未修改 Standalone、bridge、旧 shop 模块、UI、共享测试、config/cache；没有网络、18800、SQL、凭据、实服资产或进程操作。

## 实现与可用边界

`ShopSaleSession(ShopPurchaseSession)`保留既有购买行为，重用真实 `SaleIntent`。首范围仍为057/resource90与普通5904–5910/count1/五项附加全0；基价550或825、type2、当次9C mode1原倍率、收入截断且余额不超过4200000000。确认只认源槽精确85 mode0清除后本次BE精确余额；full68不能补证，F3/52不猜精确拒绝原因。任何未知/冲突保持不重发、不造退款或还物，恢复后旧请求只读。

请求锁先冻结完整背包装备、GP、主人公开角色、完整owner-pet lifecycle快照和服务身份；真实 `Connection` 写锁guard重新核对前像、NPC实例/资源/位置、服务revision、当前profile、全部既有共享锁，随后重建SaleIntent以捕获**实际写入时**RX floor。当前epoch/client/world/zone/entry及owner_context同时守卫。NPC距离沿 `reported_near(...,16,...)`；要求主人已确认静止位置、alive、完整entry/背包/skills/pets与gold_context。每packet检查宠物和其它资产连续性。

服务关闭只本地隐藏。pending close保留pending.closed及共享锁；完整旧9C收到并消费后不重开窗口，可序列化发新request ID正常重新打开同NPC服务。未决/未知服务禁止切换；已完成buy catalog切出售时只本地close并发原shop_session事件。已发送9E的关窗不撤销交易，也不解除共享锁。

原服务端按单次9B生成一条9C、TCP有序流；本地receive floor排除写入前包，epoch/context排除旧连接回调，pending/request/revision隔离本地SSE/HTTP重复。协议本身没有服务事务ID：不能识别假设服务器在新9B之后另发的、同NPC同mode额外业务重复包。本实现没有因此增加原客户端不存在的一entry只开一次限制。

## root 必需接线清单

1. Standalone现 `ShopPurchaseSession` 基类替换为 `ShopSaleSession`，保留其后 `ShopSession` 的MRO。原 `init_shop_purchase()`、`reset_shop_purchase_entry()`、`invalidate_shop_purchase()`、`check_shop_purchase_idle()`、`invalidate_shop_purchase_npc()`无需另建第二套生命周期；覆盖方法均保留super购买行为。reset仍在新66建立world/shop_session后执行，不提前要求owner已初始化。
2. POST `/api/shop/sell/open` → `open_shop_sale(obj)`，严格 `{epoch,request_id,npc_key,expected_resource}`；`/api/shop/sell/close` → `close_shop_sale(obj)`，严格 `{epoch,request_id}`，ID是原服务ID；`/api/shop/sell/one` → `sell_shop_item(obj)`，严格 `{epoch,request_id,npc_key,expected_resource,service_request_id,revision,item_slot,expected_item,expected_gold,expected_quote}`。expected_item为完整公开背包行，expected_quote恰 `{item,quantity:1,base_price,sell_ratio,revenue}`，不接受HTTP自供价格权限。
3. snapshot增加 `shop_sale_session: shop_sale_session_view()`、`shop_sale_operation: shop_sale_operation_view()`、`shop_sale_operations: shop_sale_operations_view()`。服务state恰pending/offer/uncertain；pending及open返回result包含request_id/npc/resource/status/closed，状态pending→received/closed/unconfirmed。offer含request_id/npc/resource/revision（正整数从1）/mode1/sell_type/sell_ratio/quotes。quotes不含slot；无可信profile则为空。operation用SaleIntent.public()加npc_key/npc_resource/service_request_id/service_revision。operation history最多256/currententry，同名角色prior_session只读、不是新entry确认。
4. SSE由mixin发 `shop_sale_session` `{state,result}`、`shop_sale_operation` `{operation}`；现Standalone.emit统一补epoch，**不要在mixin调用处再补一次epoch**。异步旧callback只结束其私有收据，不发布或abort新owner/world；显式phase失效则保留本epoch终态视图与same-character历史。init/reset/phase、NPC52/移除继续走原钩子即可。
5. `observe_npc_service`先检查唯一未决服务，按真实payload mode和当前绑定分别路由。出售mode1仅调用 `receive_shop_sale_offer(body)`；buy和revive的mode0不能送该解析器，出售5B尾字段不是购买tax/count。无当前written pending的9C忽略；不同NPC保持等待；畸形mode1不会更改服务，正常连接错误/期限恢复负责结束未知。不能仅靠len5认定新服务归属。
6. packet-before：在85/68/BE/8A/8B应用前捕获 `(world, owner_pet_context, deepcopy(world.inventory), world.player.gold)`。packet-after：原权威reducer先应用，仍同world/owner且8A/B的`equipment_event(body)['actor'] == player.entity_id`时调用 `observe_shop_sale(body, inventory_before=..., inventory_after=world['inventory'], gold_before=..., gold_after=...)`。必须传**真实前后**，不可把after复制充before。远端8A/B不送SaleIntent，不允许当主人清槽或余额证据。
7. 每个当前packet末尾调用 `check_shop_sale_continuity()`，特别包括owner67/8F/8E/53/BC/BD/6E、角色状态、NPC身份/位置变化等。这里检查真实owner生命周期和其它资产；旧context包先由原dispatch过滤，不能投影到新世界。提前return分支若已改变当前资产也需执行连续性，handoff/66则必须先用原生命周期撤销旧操作。
8. 打开其他NPC服务/buy catalog/dialog前，现有共享门禁通过后调用 `close_shop_sale_for_handoff()`。该钩子只清已完成offer并发SSE；未决9B/9E或unknown会拒绝。如从已完成revive服务切出售，root同样按原服务本地close+publish处理旧窗口；不能跨任何未决服务切换。原购买开始、所有移动/战斗/背包/技能/宠物入口已有共同check_shop_idle，因覆写check_shop_purchase_idle会自动包含出售锁，不要绕开。
9. root内覆盖 `_shop_sale_profile(item)`并注入下述可信provider。UI挂载与两SSE/三个snapshot/三个POST接线归T375/root；本分支不改共享入口或正常网页，离线harness展示精确接法但不声称生产已经接通。

## 可信 profile 合同

内部同步方法 `_shop_sale_profile(item)` 默认None；root实现当前部署配置验证后返回**恰七字段**：

```python
{
    'item': 5904,
    'base_price': 550,
    'max_count': 0,
    'duration': 0,
    'duration_type': 0,
    'restrict_type': 2,
    'price_profile': 'nonempty verified current evidence identifier',
}
```

六数值必须严格int。item/base_price在首范围白名单，max_count/duration/duration_type必须0，restrict_type为u16且bit0不置位，price_profile非空str。所有未知/畸形/时效/限制/无证据profile均无quote且禁止9E。快照报价会剔除已撤销的profile；实际售卖及真实guard再次取provider，冻结profile标识也须一致。不从静态历史表、HTTP金额或9C单独制造当前服务器物价。profile标识只保留私有冻结前像，公开接口不展示实现细节。

root已通知T378当前配置只读核验可供应这七字段，本分支不复制或依赖root尚在集成的provider模块。T378并不替代本次9C实际倍率及最终85/BE权威结果。

## 离线验证与未验证边界

专项使用真实SaleIntent、Standalone资产/宠物reducers、真实Connection锁与合成writer，唯一mock为已有地图/运行目录fixture和内部合成profile。覆盖正常85→BE、部分/同值BE/逆序/68、其他宠物/装备/背包/角色变化、远端8B、静默/F3、52、服务关闭与正常重开、buy目录本地切换及真实mode0购买、严格HTTP/价格/source、256收据、timeout/cancel、写锁等待后全前像/owner/service/profile再验、实际RX floor、旧context drain/timer、新entry及同角色历史。

最终执行：

- `python3 -B -m unittest discover -s tests/unit -p test_shop_sale_session.py -q`：24项通过。
- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py' -q`：172项通过，含上述24项及既有mode0购买/目录/协议/工具回归。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_revive_scroll_session.py' -q`：22项通过。
- `git diff --check`、三文件暂存diff检查通过；tracked/untracked/ignored审计仅本三新增文件，没有var或忽略产物。

首轮18专项中两处测试错误来自装备codec键应为actor而非entity_id；另发现owner_context替换后的旧drain可触发恢复新owner，已修复为owner守卫后才恢复。后续18项、增加生命周期和交互覆盖后的24项均通过。这些是离线发现/修复，未伪装成实服故障。

没有执行真实9B/9E、浏览器正常可玩入口、实际取消零提交、当前NPC可见/16格到达、真实拒绝/断流、正常重登或SQL保存核对。这些由root集成与真实验收，不将本合成测试称真实成交；confirmed仍只通信权威后态，非耐久存档承诺。

完成三文件提交后停止写入，交root顺序集成；本树没有独有var/config/cache或实服产物。里程碑root核patch/验收/干净状态后可按持久规则清理此任务worktree及临时分支，保留活跃/待集成果，不改变main或外推授权。
