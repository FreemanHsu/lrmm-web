# T105 · 固定普通3704拆分/合并纯意图

状态：纯实现及离线测试完成，待root审查与公共接入；不是完整1707实现或真实拆/合验收。2026-12-07，基线 `9502dc4662355aa40ff95012b2d9c75991727fc9`。

仅写 `gateway/inventory_transfer.py`、`tests/unit/test_inventory_transfer.py` 和本任务单。无公共网关/API/UI变更，无网络、游戏、SQL、账号文件、缓存写入或git提交。读取 CURRENT、CONTRACTS、T102及拆合研究、既有 inventory_ops/consumables/shop_purchase 和 gameplay 库存schema。

## 精确接口

```python
from inventory_transfer import InventoryTransfer

intent = InventoryTransfer(request_id, source, target, count, pocket)
intent.request_id  # 只读ASCII请求ID
intent.source      # 只读int源槽
intent.target      # 只读int目标槽
intent.public()    # 每次独立deepcopy，观察期间不变
intent.observe(pocket, slot=None, full=False)
# None | 'confirmed' | 'rejected' | 'conflict' | 'unconfirmed'
intent.finish('unconfirmed')  # 或 'conflict'；不能外部指定confirmed/rejected
```

`public()` 仅以下字段，无附加证据字段：

```python
{
    'kind': 'transfer', 'request_id': request_id,
    'source_slot': source, 'target_slot': target, 'count': count,
    'item': original_source_record,
    'target_item': original_target_record_or_None,
    'mode': 'split' or 'merge',
}
```

请求ID严格 `[A-Za-z0-9_-]{1,80}`；槽位严格int 0..79且不同；count严格int且正值，bool/float/string均拒绝。pocket必须完整稀疏字典，canonical十进制字符串key与记录slot相同，不接受`05`等别名。每条记录字段严格为 `slot,item,count,option,option_level,duration,synergy,synergy_level`，每值严格int；按gameplay线上u8/u16/u32及slot上限验证。无额外/缺失字段、None占位或列表。

源/非空目标必须item3704、count1..999，duration/option/option_level/synergy/synergy_level全零。空目标只接受 `1<=q<S`；占用目标只接受 `1<=q<=S` 且 `T+q<=999`。不支持整堆移至空槽、不同物品/属性、时效、满目标交换或其他物品。满背包仍允许两个现有兼容堆合并。

## 观察及恢复边界

调用者先应用已解析服务器消息，再传当前**完整pocket**：单85传`slot`；同会话68传`full=True,slot=None`。默认无slot且full=False不提供事件，返回None。full必须严格bool；full=True与非None slot同时传入会抛ValueError，防止快照伪装槽ACK。构造/待定观察的schema或metadata非法均抛ValueError且不积累证据，调用者应封闭未决状态并恢复，不能自动重发。

| 观察 | 结果 |
|---|---|
| 单个相关85、重复同槽或无资产变化的无关85 | 尚无两槽证据，None |
| 两个相关85后两槽恰好达到指定q后置条件 | confirmed |
| 两个相关85后两槽都未变 | rejected |
| 两槽已观察但只一槽改变、错量/变属性/其他资产变更 | conflict |
| 68完整未变前置状态，之前无已见变化 | rejected；不解释拒绝原因 |
| 68恰好后置状态但未有完整双85证据 | unconfirmed，终态；后续85不能补成成功 |
| 68仅部分后置/其他偏差 | conflict |

源耗尽必须缺席，不接受count0占位；拆分源必保留。选定两槽逐字段精确比较，零duration不能漂移。无关槽成员集及所有稳定字段（包括count/options/synergy）必须不变，仅合法线上范围内duration自然更新可容忍。部分窗口已见某槽后置状态后，该槽回退前置亦conflict，包括后续68回退；不能用“未变拒绝”掩盖已见变化。

终态在处理任何后续参数前锁存，包括非法迟到输入。`finish`仅允许unconfirmed/conflict，已经终结则返回原状态。实例持有前置快照独立副本，public及输入均不共享可变记录；不修改world、不发送、不重试。

调用者仍负责client/world/epoch/flow、发送前RX边界、锁、同ID去重、超时、关闭/重新认证，以及只传本次发送后的消息。此类没有连接身份参数，不能独立排除旧连接85。新epoch快照绝不能倒填旧意图成功。双85只表示本隔离窗口的可见数量后置条件，不是协议事务ID、SQL serial或真实因果ACK。线上编码沿用`inventory_ops.move_request(source,target,count)`，本任务仅测试字节，不引入新传输。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_inventory*.py' -v
git diff --check -- gateway/inventory_transfer.py tests/unit/test_inventory_transfer.py docs/tasks/T105-inventory-transfer-intent.md
```

35测试通过：新增20个测试方法（含参数化子例），既有移动/会话15测试通过。覆盖拆1/拆S-1，部分/全量合并、999容量、槽0/79与u16字节、满袋合并、85正反序/重复/无关、双未变、错量/每种属性/其他资产变更、68边界、回退、严格类型/schema、别名隔离、无world写入、所有终态与迟到非法输入。初次新增测试运行有1项测试辅助器错误（None被当默认pocket）；已用独立sentinel修复，复跑35项全通过。所有包均为合成gameplay解析输入，非实服证据。

实现/测试SHA-256：

| 文件 | SHA-256 |
|---|---|
| gateway/inventory_transfer.py | `36456fecb8ce2cdb317799e436ff7007da781a23f9a55d47683f1f279609687e` |
| tests/unit/test_inventory_transfer.py | `00562b85ff08c52eab0b3436514bd103979a8b0b057b06dfed18487cfe2b4d46` |

未做全默认回归、公共接入、浏览器/原Windows视觉、当前部署3704表复核、真实双85、断线恢复或数据库落盘/serial验证。后续由root统一集成与调度；本任务交付后停止编辑。
