# T374 · 普通单件 NPC 出售纯模型

2026-12-07；基线01869d8ebe9f47afba71562229a0392473880a9b。隔离工作树`/Users/jun/.codex/worktrees/t374-sale-intent/lrmm-web`，分支`codex/t374-sale-intent`。只修改本报告、`gateway/shop_sale.py`、`tests/unit/test_shop_sale.py`。引用主库已完成的[T372原始证据](T372-npc-sale-semantics.md)，并直接向T372作者核对单行格式、85清槽模式、先85后BE及GP上限。本任务无网络、实服、SQL、18800、凭据、进程、cache或真实角色操作，不改变主库加载源。

## 范围与结果

已实现纯协议和权威确认窗口，无网关/UI接线。普通候选仅5904–5907内部基价550、5908–5910内部基价825，全部maxCnt0，**源count必须等于1**；源option/option_level/duration/synergy/synergy_level全部0。最初任务允许count1..999，随后root按T372非堆叠证据收紧为1，测试已同步。8115/8593价0、8326时效、其它类型/物品/堆叠/多行出售不开放。

offer必须普通sell_type2、mode1，ratio为严格u8，收益`base_price * sell_ratio // 100`且>0；例如825×50%=412。base_price仅接受与本有界profile相符的550/825，仍必须由root可信当前配置provider传入，不能直接信任HTTP价格回显。发送前金币和预计结果均≤原服4200000000上限，比u32更严格。源码静态表和本测试不证明当前部署报价；当前9C与配置核验属于root后续接线/实服任务。

## 精确 API

```python
sale_offer_request(npc) -> bytes                  # 9B npc 01, npc 0..63
sale_offer(payload) -> dict                       # exact 5B 9C npc 01 type ratio
sell_one_request(npc, item_slot) -> bytes          # 9E npc 01 slot 01 00, slot 0..79

SaleIntent(request_id, epoch, item_slot, *,
           expected_item, inventory, expected_gold, offer, base_price, sequence)

intent.payload                                   # immutable bytes; no send
intent.public()                                  # deep copy, including status
intent.observe(body, epoch, sequence, *,
               inventory_before, inventory_after, gold_before, gold_after)
intent.finish(status='unconfirmed')
intent.finish_unconfirmed()
```

- `sale_offer`解析保留未知sell_type为数据；只有`SaleIntent`允许type2，不把解码成功当服务许可。offer严格四字段`{npc,mode,sell_type,sell_ratio}`，不接收多余字段。npc资源身份/revision/当前service归属由session核对，不伪造进线字段。
- inventory完整`{pocket,equipment}`，每个容器严格规范字符串槽key，每条完整记录与现`gameplay`解析一致。`expected_item`必须与源完整记录严格类型和值相同；bool不能当整数。输入和public深拷贝，复用既有`pet_revive_scroll._inventory/_put`和`pet_revive_intent._integer/_equal/_request_id`，不新造公共状态框架。
- epoch和sequence为0..2^53−1严格整数。构造sequence为发送前RX floor；每个新观察推进内部sequence，重复或倒退序号和其它epoch在解析前忽略。
- `observe`返回`None`表示仍pending；终态返回`confirmed/conflict/unconfirmed`。`public()`字段：kind=`shop_sell_one`、request_id、epoch、item_slot、item、quantity=1、item_count_before=1、offer、base_price、revenue、gold_before、expected_gold_after、status、inventory_observed、gold_received。`gold_received`只证明收过BE，不能当成交。
- 每个实际owner资产事件由原解析器重放本包后，精确比对调用者传入的before/after。85只允许该实际包改变其槽，BE只允许实际绝对余额匹配，8A/B只允许该实际己方装备变化。畸形、缺字段、伪前后投影抛ValueError，所有内部状态保持原值；接线捕获后必须恢复，不能重发。
- 确认唯一顺序：屏障后实际源`85 slot 00`使全口袋/装备精确等于源删除的预期状态，随后实际BE恰为原GP+收益，且连续前像与内部最近状态相符。85 mode2不作为正常出售清槽。只有85、只有BE、同值BE都不成功；到账BE先于源85为conflict。相同源记录/no-op85及重复清槽不能代替BE。
- 合法但其它背包/装备/金币变化为conflict；丢失资产连续前像同样conflict。其它物品duration也严格连续，当前没有另加宽自然流逝许可。完整68只能结束为unconfirmed（如前像已不连续则conflict），绝不能当收据或补全旧操作。所有终态锁存，即使后续包畸形也不重开。
- `finish`只允许unconfirmed/conflict，不能制造confirmed/rejected；超时、断线、服务失效或未知结果由session调用，实际服务器资产继续独立投影，无退款/本地回滚。

## 接线责任与限制

必须由session先确认当前可信offer/base_price、NPC资源及服务revision、距离/alive/可交互、完整背包装备宠物、共享资产锁、单pending和发送前完整前像；请求ID防重及write guard沿现有会话层，纯模型不发送、不缓存HTTP、不自动重试。

传入的包必须属于同一owner/client/world/zone/entry。85/BE/68及**己方**8A/B按实际包调用；远端8A/B不能当己方事件传入。本模型不解析宠物生命周期，完整宠物连续和其他经济资产冲突由session保持；无关packet可携带不变inventory/gold调用以检查连续性，F3/52本身不是交易ACK。原协议无request_id，确认表示串行证据窗口中的权威后置条件，不是服务器事务编号或SQL保存证明。

首可玩交付仍需root接真实服务报价、正常UI入口和独立操作收据；正常售卖/取消/重登及部分结果恢复由root执行。本报告不声称这些已经完成，不把阶段文档当审批节点。

## 验证记录

- `python3 -B -m unittest discover -s tests/unit -p test_shop_sale.py -v`：22项通过。涵盖64个NPC编码边界、严格5B/6B、所有7个已知profile、截断收入与255比例、42亿边界、count2/999拒绝、源清空、错误数量/属性/mode2、85→BE和逆序、同值/部分、重复序号/旧epoch、其它背包/装备交错变化、前像断裂、68恢复、深拷贝、终态锁存及失败原子性。
- `python3 -B -m unittest discover -s tests/unit -p 'test_shop*.py'`：148项通过（含本22项及既有购买/服务/恢复工具测试）。
- `python3 -B -m unittest discover -s tests/unit -p 'test_pet_revive_scroll.py'`：13项通过，覆盖所复用inventory/helper路径。
- `git diff --check`通过。没有全量生产/UI或实服运行需求；本任务仅新增纯模块。
- 首轮22项存在两个测试fixture错误：8B缺appearance两字节、测试helper把None转默认inventory；已修正，非生产实现回退。后续专项及回归均通过。

交付后停止写入，由root验收、顺序集成、在里程碑核对三文件提交与无独有产物后清理任务分支/工作树。未创建var或其它仅存子树的证据文件；无额外资产需归档。
