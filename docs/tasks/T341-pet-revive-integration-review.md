# T341 — 单只复活生产接线与界面独审

2026-12-07。只读审核T340 `fa3b630f4d141a5387c0f8634f8e2f6b4db8afff`、T339 `2a4a3d2c170fccd30e2992f517131fc1d5c52628`，以已交付T336纯模型为基线。已读主库CONTRACTS对应复活/经济锁/恢复合同与T337统筹记录；查阅实际Standalone、Connection、生命周期及网页事件接线。唯一新增本报告，未修改实现、现有测试或fixture，未联网、读取凭据、操作console/配置缓存/进程或实服。

结论：发现一个已复现P2恢复缺陷，root已确认需要修复；其余本轮重点未发现阻断。此结论只覆盖指定提交，不能将后续方案当成已经修好的实现，也不代表真实复活消费验收。生产默认价格provider仍返回None，因此当前真实付款准入未开放。

## P2：同epoch恢复无法取回被新操作覆盖的旧请求终态，界面永久锁住

位置：T339 `web/pet-revive-ui.js:34` 的`sync`，尤其44行直接调用普通`applyOperation`；`web/pet-revive-ui.js:131`的`applyOperation`，134行绑定旧paymentRequest、138行保留旧pending的拒绝规则。

正常触发链：

1. 页面A已提交请求A并收到pending，保留paymentRequest/operation。
2. 页面A的SSE暂时断开。服务器收到实际BE/A4完成A；另一个页面在同entry合法提交另一只宠物的B，服务器也完成或仍等待B。
3. 页面A刷新当前连接，同epoch快照只含最新`pet_revive_operation=B`。后端256收据缓存中仍有A confirmed，但未公开其查询/快照结果。
4. `sync`保留本地A的锁，再把B交给`applyOperation`。134行因request_id不同拒绝；即使没有本地paymentRequest，只曾接收A pending，也在138行拒绝。界面仍显示A pending，所有依赖paymentBusy的操作被锁，反复同epoch刷新不能恢复。

这不是错误确认或自动重复消费，而是缺失原本已有的权威终态恢复入口，阻断用户要求的可玩恢复闭环。不应靠放宽所有SSE新ID、猜测B意味着A成功、自动重发A或让用户重登来遮盖。

### 实际离线复现

在T339 worktree的`tests/js`目录，只读加载现有`test_pet_revive_payment_ui.js`，移除文件末尾运行器后在同一个内存eval作用域执行以下补充场景；没有写入测试文件：

```js
const x=setup(); x.choose();
const sent=x.ui.confirm(), r=x.calls[0];
x.event(receipt(r.body)); r.resolve({status:'pending'}); await sent;
const s=state();
s.pet_revive_operation={...receipt(r.body,'confirmed'),
  request_id:'remote-new-operation',pocket_slot:2,source_generation:8};
x.live.generation++; x.ui.sync(s);
```

实测输出：`snapshot_id=remote-new-operation, displayed_id=payment-1, displayed_status=pending, busy=true, request_id=payment-1`。此处收据/DOM/网络都是现有harness的明确合成离线输入。

另用T340现有`PetRevivePaymentTests.asyncSetUp`、真实Standalone/Connection和合成writer，实际执行A请求→BE3976/A4槽0→B请求（完整源槽1、expected_gold3976）→BE2952/A4槽1，确认后端允许该正常次序且仍持有A终态：

```text
writes=2, epoch=1, cached_A=confirmed,
snapshot_latest=remote-new-operation, snapshot_status=confirmed,
snapshot_has_receipt_history=false
```

两次write只是在内存writer记录的离线9F，没有套接字、真实报价或任何资产消费。第二项复现证明B不是凭空假设的后端不可能状态。

## root提出的有限修复方案评估（尚未复验实现）

root拟增加snapshot顶层`pet_revive_operations`，只公开当前entry已有至多256个receipt的`result`，按保存顺序；不公开完整intent/原始源记录。UI snapshot优先按本地paymentRequest或旧pending的ID和完整operationKeys找回A，再处理服务器latest B。SSE仍使用原严格归属，不接受任意新ID覆盖未决A。

该方案可以复用既有缓存闭合本缺陷，不需重发或新事务协议。要求：

- 列表当前epoch、ID唯一且收据类型合法；只接纳完整匹配的A。A缺失、仍pending、元数据不符时维持等待，不能借B解除锁。
- A confirmed后才能接纳同epoch最新B；当前后端conflict/unconfirmed会恢复换epoch，不应因为列表另有B就强解该未确认状态。
- snapshot处理顺序为原请求终态→latest；立即paint，并保留superseded防止后到A覆盖B。原HTTP仍在等待时，其后来的pending/error也不能改变已恢复B。
- 换epoch只处理当前entry列表；既有`prior_session`继续只读显示，不进入当前锁/确认链。

有限回归矩阵：A pending→丢失A终态→snapshot含A confirmed和B pending/confirmed；有/无本地HTTP在途各一例；重复snapshot；后到A HTTP/SSE；A缺失/pending/元数据不符；旧epoch列表。不要为测试数量重跑底层数学或实服。

## 已检查且本轮未发现阻断的路径

- BE在Standalone先严格解析与更新真实gold，再交纯模型真实前后余额；A4沿既有主人生命周期先更新真实宠物，再把真实before/after交T336。每次owner成功应用均观察，6E不伪造复演；顺序/单证/源换代按纯模型处理。
- request_lock内准备；Connection真实写锁guard再次核完整快照、源/服务、type4固定policy与NPC对象/坐标、权威距离、报价/profile、金币及共有锁，重建当前RX floor。guard失败保持零write，收据未确认并恢复。代码未把HTTP expected_fee当报价。
- pending付款由共同shop gate拦其它经济/宠物/移动/战斗/服务操作；正常close不解除付款锁。源/NPC/52服务失效与不完整68触发未确认恢复，无退款/重发。
- 已涵盖的发送OSError/ProtocolError/Timeout/取消路径会终结pending并恢复捕获的连接，发送后异常不回落成普通未提交400；已确认不会被迟drain错误降级。此结论限于这些实际处理的异常类型，不声称任意未处理程序异常都已故障注入。
- 跨epoch/client/world/zone/entry/owner context的旧回调不能写新世界或关闭新连接；非online先封存未决。新66按角色名称决定是否显示旧终态，只作prior_session历史，不倒填新epoch确认。
- UI完整前像/可信quote门禁、零资产乐观写入、同请求终态优先于迟到HTTP、旧epoch拒绝、历史只读和close后仍显示等待；所发现缺陷是遗漏同epoch多请求间断流恢复，非上述已覆盖单请求恢复规则失效。
- 主库当前`live-connection.js`已可见两处pet_revive_operation白名单，world-player通用event/snapshot转交UI。本报告不把主库这些额外接线变更归功于T339提交，也未做浏览器像素/实服验收。

## 实际检查与范围

在T340 worktree运行：`PYTHONPATH=tests/unit python3 -B -m unittest test_pet_revive_payment_session test_pet_revive_intent -q`，54 tests / 0.479s通过。

在T339 worktree运行：`node tests/js/test_pet_revive_payment_ui.js`，17组通过。上述两项独立于agent原报告，为本轮实际复跑。另执行本报告两个有限补充内存复现，均得到所列输出。

未重跑全仓、底层数学/固定原库探针、浏览器或真实网络。不判定收费算法、当前资金许可、真实9F返回、真实中断切点、存档/重登一致性。现有可靠源证据继续复用；T341是接线独审报告，不是新审批节点或整体完成报告。待root修复P2并对修复做有限复验后，继续玩家可操作入口与实际允许范围的闭环。

## P2修复最终只读复核

root随后要求仅检查主库未提交的本P2修复。本段取代上文“该缺陷待修复”的当前状态：**所核修复通过，原P2闭合；没有新增阻断。** 不扩大本轮审查范围，T342的实际Chrome检查另行负责，本段不是浏览器或实服验收。

后端新增`pet_revive_operations_view()`从现有每entry至多256份收据输出深拷贝result，筛选当前epoch，不泄露intent/expected_source。Standalone snapshot新增`pet_revive_operations`；原ID上限、请求防重及新entry清空保持。UI只在snapshot时验证数组<=256、每行当前epoch合法且非prior_session、ID唯一，再按paymentRequest或旧pending的ID调用既有完整metadata匹配。恢复A之后才处理latest B，普通SSE归属路径没有放宽。

已确认A缺失、pending、费用/epoch等metadata不符、重复ID/非法状态/过长数组均不能借B解锁；A confirmed后接B pending/confirmed且保留superseded，迟A事件和HTTP不覆盖B。既有跨epoch历史仍只读，不进入当前操作确认。

实际独立检查（在主库，只读执行）：

- `PYTHONPATH=tests/unit python3 -B -m unittest test_pet_revive_payment_session.PetRevivePaymentTests.test_snapshot_recovers_earlier_receipt_after_another_tab_starts -q`：1 test / 0.018s通过。核两次离线真实dispatcher请求后的A/B结果列表、无私有字段、返回值深拷贝及换epoch/entry清空。
- `node tests/js/test_pet_revive_payment_ui.js`：19组通过，包括新增2组恢复及坏列表拒绝。未重复后端全30项或全仓回归。
- 内存复用同一JS harness另补2例：页面没有本地paymentRequest、只通过SSE看见A pending，随后snapshot含A confirmed及B pending/confirmed；重复同一snapshot，再交迟到A confirmed。两例均保留B，busy仅当B pending为true，零HTTP请求。没有新增测试文件或造实服证据。

所核主库未提交文件SHA256如下；结论绑定这些字节，不以未提交状态冒称已部署提交：

|文件|SHA256|
|---|---|
|gateway/pet_revive_payment_session.py|`07fd081cb1917dc6e486e81ce8e026a4b9400410a432d31b6f990b4c8f3d46ad`|
|gateway/standalone.py|`f7d0fc67a7bac67cc542cfc73c6292af4ef7bc7950b0ad09dc7eb995bd512d14`|
|web/pet-revive-ui.js|`b931c8104362b14b7e1f1f1556aa496225e7956fe6d6fca52107e4eb31f42b84`|
|tests/unit/test_pet_revive_payment_session.py|`f4d9a432d7cce1ec2f9a16f228e90bf9969b5e26eb185a586f238872d9d48dac`|
|tests/js/test_pet_revive_payment_ui.js|`8d81d1654dbb4be7935ab842b0eccb080d330c690972df553381694965c8f9df`|

本次仍只追加审查报告，无实现/fixture/缓存修改、网络、console、凭据或实服操作。费用、资金和真实持久化范围继续按T337约束推进，不把此P2关闭扩大成完整复活验收。
