# T796 · 装备附加属性会话独立测试与审查

文件归属：本任务仅拥有 `tests/unit/test_equipment_enchant_session.py` 与本记录。复用主库未提交 root adapter/Standalone/history 接线；未建 worktree、未提交、未改公共代码，没有实服、SQL、Chrome、配置、缓存或外部操作。

当前结论：root 已修复下述 owner 换代缺陷，修复后的附魔20项与既有染色19项均通过；初始失败及对应指纹保留，详见后续复核。此结论仅限离线生产入口回归。

## 生产入口测试

使用真实 `StandaloneBridge.api_post('/api/inventory/enchant', ...)`、`on_packet`、共享经济发送 guard、超时和历史恢复。仅传输/输入是 synthetic，复用 T788 染色 fixture 的初始化/清理和85编码；测试类直接继承 `IsolatedAsyncioTestCase`，没有复制或拼接生产 MRO。读取了 CONTRACTS 顶部 T792–T795、T790原研究、纯附魔模块、root adapter 与19染色生产fixture。

运行：`python3 -B -m unittest discover -s tests/unit -p test_equipment_enchant_session.py -v`。

- 首轮19测试，18项通过，全量68测试两个子情形因本测试把pocket/equipment段顺序写反而报错。按真实 `inventory_entry` 的 pocket→equipment 顺序修正构造；未修改解析器或放宽断言，非产品缺陷。
- 第二轮20测试，19项通过、1项（两个子情形）失败，3.507秒。唯一失败为下节发送完成后 owner 换代隔离。此次没有 manifest mismatch。
- 已通过：唯一 `c3 00 13 12` 四字节；201/5910各六种三证次序；前两证保持pending、第三证confirmed；最后一份材料清槽/多份减一；无乐观改资产；重复ID和返回clone；严格请求/双源前像；共享inventory锁/跨机制ID；请求锁等待后的epoch重核。
- 已通过：写前双源、死亡和owner/entity/name/entry/epoch/client/zone/world换代零写；写前85正常投影但不积累证据；RX floor阻止三证；C4拒绝无变化rejected、有任一变化conflict；错误目标冲突；七种畸形/未知C4恢复当前pending；既有四种终态不受迟到C4/85改写。
- 已通过：owner八坐标变化后迟到85/C4不归因且未知C4不abort；全量68即使资产匹配也不补成功；跨新66恢复只读历史、旧ID禁止重放；源替换保留服务器资产并冲突；缺C4超时不重发；旧epoch发送完成/异常不触碰新会话；模糊发送失败不回滚不重发。

## 具体产品风险与修复依据

`test_old_send_completion_cannot_recover_replacement_owner` 两个子情形均稳定失败：真实提交路径的 `send_guarded` 已通过 guard，记录唯一C3后，将 `owner_pet_context` 更换而不改变 epoch/client/world/entry/zone。成功返回会安排旧 `expire()`；发送抛 `OSError` 会立刻 `reconcile_inventory()` 并 abort 当前连接。

原因：`StandaloneBridge.submit_economic.current()` 仅核粗会话坐标，没有调用 `EquipmentEnchantSession.enchant_current(operation)` 校验 owner context、entity 与 name；写前guard和85/C4已做细校验，await后/catch/expire却仍可错误认为旧意图属于当前owner。建议 root 对 EquipmentEnchant 在共享 `current()` 加同样所有权核验，使旧发送完成、旧发送异常及已安排超时均不能恢复替换owner。本任务仅报告并保留回归，没有改公共文件或降低断言。此发现已即时发给 root。

基线 HEAD `263cc462ad2719bb8fdde4c7edd8dd4b4e95d8c6`，第二轮读取工作区指纹：

|文件|SHA-256|
|---|---|
|gateway/equipment_enchant.py|2b6738c8c0b3fa1eb01cf0adbfa9a76771f977168c764024c877157ef298b00a|
|gateway/equipment_enchant_session.py|1b2e656233b1164c535b20fac87a858ef6137cf0f0315ece1ef78db17fc95de2|
|gateway/standalone.py|21131badcd9d6598079323b06a193aa9192da1d8e8759b004a8c9a8f83f188d4|
|gateway/inventory_history.py|dda051ca7fd212dc5aa9ce9482da88341399a1936a431d6398f99ab1c39868de|
|tests/unit/test_equipment_enchant_session.py|dc3b1d3220107cd9b67a3485eb97c5c557d15e24b742f9ec9f3a4e7b1f088b08|

## 未验证边界

这是离线生产API/dispatcher测试，不证明真实875/目标取得、真实C3成功/拒绝/保存或断线切点，不证明网页UI/Windows表现/113地图。未运行默认全套或真实socket写锁；实际Connection传输沿既有实现，测试仅在同一guard调用处模拟等待。875原bit6固定必成不代表311/319随机机制已验；其他材料/制造不在范围。现有经济、资产保护和原版规则要求不降低。

## 修复后附魔复核

root 在共享 `submit_economic.current()` 对 `EquipmentEnchant` 增加 `enchant_current(operation)`，覆盖发送完成、发送异常和超时回调的同一 current 判定。本任务仅将写前 owner/entity/name 替换预期从 `unconfirmed` 改为与其他所有权换代一致的 `ValueError`，保留所有零写断言；没有调整旧发送完成不得abort/不得安排恢复的失败断言。

命令：`python3 -B -m unittest discover -s tests/unit -p test_equipment_enchant_session.py -v`。**20项通过，3.543秒，零skip**。先前成功drain仍安排恢复、异常drain中断替换owner两个子情形现均通过；三证、拒绝/冲突、恢复历史和写前零写覆盖仍通过。未出现manifest mismatch。

## 修复后染色生产回归

命令：`python3 -B -m unittest discover -s tests/unit -p test_dye_item_session.py -v`。**19项通过，3.411秒，零skip**。未修改染色测试或实现。两组在独立Python进程运行，各自复用临时runtime fixture，无网络或共享缓存写入。

修复后基线 HEAD `2e43fc75660aed00136161b541ded41994dcc297`；root生产接线尚未提交，故以本次工作区SHA-256界定结果：

|文件|SHA-256|
|---|---|
|gateway/equipment_enchant.py|2b6738c8c0b3fa1eb01cf0adbfa9a76771f977168c764024c877157ef298b00a|
|gateway/equipment_enchant_session.py|1b2e656233b1164c535b20fac87a858ef6137cf0f0315ece1ef78db17fc95de2|
|gateway/standalone.py|6a12775037bd734fb53579fb677257b07f44cba60bfd44c70e9956e4e57746f4|
|gateway/inventory_history.py|dda051ca7fd212dc5aa9ce9482da88341399a1936a431d6398f99ab1c39868de|
|tests/unit/test_equipment_enchant_session.py|ae324a9168e151041ebb90749e209451526c5f5e54aa17a4961cac056a879258|
|tests/unit/test_dye_item_session.py|9bff53cb359c66cd0eb41df518d411e2c7545154dfcaf73f92cb5bc48e2d200b|

有限结论：已报告缺陷的两个直接回归通过，现有染色生产回归未受影响；未额外扩大到真实socket、实服、全套默认检查或更多机制。本任务两文件未提交，无公共文件改动，复核完成并停止。
