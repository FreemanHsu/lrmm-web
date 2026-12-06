# T118 普通3704 source85-only 断线探针（仅准备）

本任务只准备脚本与离线纯测试，**未执行实服，不代表实服通过**。未访问18800、网络、SQL或凭据，未运行探针main。公共网关文件不改动，不提交commit。正常拆合的前置依据为已归档T113报告和其正常logout后的SQL final：原31项/8宠、4172224835GP，普通3704在18槽986，79空，普通806在17槽1。

## 执行前置与独占

`tests/browser/test_inventory_transfer_recovery.py`仅main能连接。执行要求同时明确传入`--allow-one-real-split`与`--exclusive-root-lease`；root必须已在进程外取得整个登录、切断、恢复、重登、最终退出周期的独占账号租约。两个CLI声明及18800 offline检查都不是跨进程账号锁。root独立复审后另行调度，不因纯测试通过自动执行。

必须提供`--baseline-report`和`--baseline-save`。前者须为passed T113正常split+merge、恰两次83、最终offline、源码hash稳定；后者须为passed只读T098 after且SQL检查开始时间晚于T113结束，三个offline检查有效、console已退出，输入起止hash一致。其中`var/t113-inventory-transfer-live/report.json`的SHA256必须精确等于所传T113报告字节；允许同字节归档副本，不接受只按文件名或资产近似匹配。完整31项稳定字段、8宠位置种类、gold及18/79/17精确前置交叉核对。SQL报告自身hash也纳入本次起止指纹。

`--output`只能是repo `var/`下全新目录，timeout为1..60秒。main只读一次18800 `/api/state`确认offline/disconnected/not ready，不开新HTTP监听。独立in-process `StandaloneBridge`拥有自己的`GameClient`，登录配置仅由现有客户端正常连接路径处理，探针不读取或记录认证字段。所有gateway Python源码、探针本身、两份前置报告在开始、发83前、结束计算hash，另记commit与UTC。

## 唯一经济操作与切点

唯一允许的submit是`83 00 12 4f 01 00`，即type0、18→79、count1；只允许一次arm和一次调用，生命周期累计send83必须恰1。无移动、物品使用、买卖、合回、补偿或经济重发。入图69和连接自身心跳/64不计作经济行为。

切点必须是同epoch/client/world/zone、同一个`InventoryTransfer`对象和request ID，原缓存仍pending。在真实`super().on_packet`解析并投影source18的85后，确认完整普通3704从986精确减至985、目标79仍未出现、操作已有只读`_observed == {18}`及`_changed == {'18'}`证据、尚无终态且真实83累计恰1，才记录source_observed=true、target_observed=false。不额外调用observe，不篡改协议或world，不凭新快照伪造ACK。

记录cut后abort自己捕获的zone并抛出`ConnectionResetError`，让GameClient退出当前已缓冲帧循环，后续target85不进入投影。目标先到、错误/无变化85、full68（原态/部分/完整）、已确认/取消/换代/另一上下文均不能声称切点；边界失败设置desired=false并停止，不重试或补偿。abort自身也要求完整epoch/client/world/zone仍current；任一上下文换代都不abort，即使新epoch/world复用了原client/zone。

## 恢复、归档与保存

自动恢复和再次正常logout/login后，均必须见新完整权威快照：18×985、79×1，3704总986、占用32条，每种item总量守恒；原31项除选中数量外的稳定字段相同，17槽806全字段保全、8宠稳定字段与gold保全。其他旧物品duration、宠物HP/MP可自然变化，安全解码原值仍完整记录。明确核验player.name为arlen1707，位置固定[176,116]、map111且存活，无移动/战斗/pickup pending。

旧意图在公共phase失效时必须在原`inventory_requests`及原operation对象真实锁存unconfirmed，source证据保留，target不倒填。探针的`prior_intent_evidence`标记`prior_session:true`仅为独立证据归档；**现有公共网关重登会清空inventory receipt，UI并不保存此旧提示**。恢复后的world.inventory_operation必须为空，不伪造公共prior_session或补写confirmed。此UI恢复信息缺口留给root另行调度。

最后正常logout保存实际split状态，绝不自动merge。root需另行只读SQL检查与显式布局恢复。堆叠serial可0/重复，不能套用806购买新增唯一serial断言。任何失败均先尽力记录当前真实资产再正常logout，不执行经济补偿。

报告只输出白名单安全事件、cut、旧证据归档、唯一83计数及epoch、起止源码hash、UTC。steps包含完整安全inventory/pets、gold以及兼容T113的`assets.items`四元组和`assets.pets`三元组；成功情况下最后资产快照来自正常重登入图后的实际split状态，最终offline step不携带旧资产。外部保存检查应只接收status passed、actual_game_server true、synthetic_events false、ended_offline true且源码稳定的最终报告。

## 离线验证

执行：`python3 -m unittest discover -s tests/unit -p test_inventory_transfer_recovery_probe.py -v`。

8个测试使用真实Probe.on_packet及StandaloneBridge投影、synthetic world、fake client，并禁止socket网络：覆盖source应用后的正确切断/丢弃缓冲target、目标先到及错误85、三类full68、已确认不能改称partial、epoch/client/world/zone/operation/request隔离、取消保持CancelledError且不重发、真实phase锁存旧unconfirmed后新快照不倒填、资产偏差停止，以及T113/SQL精确hashlink拒错。离线通过不推断服务端包顺序或断线保存行为。

Root复审修正：abort_owned改为完整current()守卫；epoch/world更换也断言原writer零abort。资产检查增加明确角色名核验，已有恢复测试覆盖同资产但角色名错误必须失败。离线8测试重新通过，未运行main。

复审后准备态SHA256（不是实服结果）：

- `tests/browser/test_inventory_transfer_recovery.py`: `54a7db8009d0473fb4cc74a7f7d21197773249cde6b0ff8971c77a49b827af49`
- `tests/unit/test_inventory_transfer_recovery_probe.py`: `c1e62c56b8eee7d4f367fb93ed454db74bab3397da52c8b62fbb2435fb084eee`

root读完整探针并自行复跑8unit PASS。主审发现abort_owned最初仅client/zone，旧epoch/world变化时可能abort替换上下文；agent改为完整current并补原writer零abort，root复跑通过。verify_assets补明确角色名。当前仍仅准备；必须T120 split存档工具及独立T121单次合回脚本均完成审查，才由root调度partial。没有自动合回或新实服结果。

## 本次实际结果及后续边界
9fc3812实际一次83/source85-only后恢复通过，旧unconfirmed不倒填；正常重登在characters阶段重试一次后成功。全部证据已归档t118-transfer-partial-live，T123独立审查通过。T124实现后脚本新增可选只读真实Chrome历史提示检查，新的运行尚未执行，不能把旧报告当新UI已验。
