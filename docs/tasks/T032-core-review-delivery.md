# T032 纯核心 / 网关独立有限复核

日期：2026-12-06。基线 `e7c7f67d8bf875ca6fe1308504665ebad620f8a3` 加共享工作树未提交核心集成。审查期间主 agent 持续修改集成；本文区分初读疑点与修复后的复验结果。本任务仅创建本交付单，未修改公共代码、测试或其它文件。

## 核心与网关结论

当前已复核的范围没有仍未解决的阻断发现。此结论仅适用于下面列出的静态阅读和离线合成用例，不是实服随机核心成功、归属拒绝或持久化验收。

已读 T031、T028 任务及交付、`core-pickup.md`、`core-entry-barrier.md`，并逐段检查 `core_pickup.py`、`gameplay.py`、`entry.py`、`pet_snapshot.py`、`standalone.py` 的相关请求、包处理、重连、超时路径及两组新核心测试。为核实生命周期，同时只读查看 `client.py` 的串行收包/关闭路径与既有离线测试夹具。

- 裸 ID 编码为 `81 + u16LE`，不发送 kind 打包 ID；kind1 地面对象使用 resource/variant，不冒充普通物品 item/count，variant0 不被丢弃。
- 纯意图必须收到原空口袋槽的匹配 resource 完整67与自己的目标87，先后次序不限；自己87、完整67各自单独均不确认。storage0、已有槽的可变字段更新不产生新候选；他人87、不同种类的新槽、第二新增槽按冲突处理。完整120字节保留并重新解析校验。
- 完整口袋、存活、停止移动/战斗、距离、expected 地面 generation、全局资产在途、请求ID共表均在发送前处理。跨类型请求ID不会通过重试返回错误类型操作或重发81。普通拾取在途阻止核心；核心在途阻止普通拾取和其它资产操作。
- 无ID86只关联唯一在途拾取；核心已有单侧成功证据再遇86为冲突。普通拾取遭他人87、71或可见性移除后进入重同步，避免旧86归到随后新核心。目标地面ID再次出现70会冲突并重同步。
- 新会话/切图清除旧意图及请求表。旧send异常与正常返回均核对 epoch/client，不能改新world。包解析失败由正常 run_session 的异常路径进入重连；离线直接调用 on_packet 的检查仅确认解析抛错、没有部分写入，不冒充整个真实传输测试。

## 同 epoch 迟到结果复核

初读发现候选风险：外层因地面ID复用、91或超时已经写入 conflict/unconfirmed，但纯 CorePickup 实例仍可能接收同epoch缓冲包；外层结果需要锁存。主 agent 同期加入 `finish_core_observation` 的 pending 检查，以及共用send异常/超时仅对 pending 更新的限制。

修复后独立执行两条复验，均通过：

1. 发起核心请求 → 同ID新70 → 当前结果conflict/ready=false/abort=true → 迟到67与自己的87；结果仍为conflict，81总数为1。
2. 发起核心请求 → 同ID新70 → 等待原3秒超时任务结束；conflict不被改为unconfirmed。

此初读疑点已解决，不列为当前未修发现。纯模块终态本身也由已有测试验证锁存；上述复验针对外层提前结束操作的路径。

## 离线验证

所有Python命令设置 `PYTHONDONTWRITEBYTECODE=1`，只运行本地stub/fixture，无网络、游戏连接、控制台、服务进程管理、缓存、数据库或提交操作。

| 检查 | 结果 |
| --- | --- |
| `python3 -m unittest discover -s tests/unit -p 'test_core*.py' -v` | 初轮40/40通过；收到最终UI通知后重跑41/41通过，包含纯26与集成15。 |
| `python3 -m unittest discover -s tests/unit -p 'test_pet_snapshot.py' -v` | 12/12通过。 |
| 上述同epoch迟到67/87和原超时任务 | 2/2通过。 |
| 复用 CoreSession setup/teardown 的额外只读 heredoc | 6/6通过，详见下文。 |

额外六项检查：

1. 把world.pets填满storage1的20槽后调用真实 `/api/core/pickup` 入口；抛ValueError，发送列表为空，pickup_pending为空且inventory_intent仍为None。
2. 核心在途下分别喂入截短67、121字节后再加字节、storage1/slot20；均抛ValueError，原pets和pending操作未被部分改写。
3. 普通 `/api/pickup` 发出后调用核心入口；本地拒绝，发送总数保持1。
4. stub旧send在返回前切换epoch/client/world、清空请求表；旧请求抛ValueError，没有abort新连接，没有写入新world.operation或新请求表。
5. 核心在途收到B0，再收到旧67/87；world保持None，新epoch为2，旧意图和请求表为空。
6. 核心在途先收到完整候选67，再收到他人87；结果conflict并abort，随后自己的87不改结果。

同epoch检查的简短复验程序（在仓库根目录运行；只使用现有测试stub）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 - <<'PY'
import sys, asyncio, struct
sys.path.insert(0, 'tests/unit')
from test_core_session import CoreSession
async def run():
    t = CoreSession()
    await t.asyncSetUp()
    try:
        await t.pickup()
        await t.b.on_packet(struct.pack('<BHIHBB', 0x70, (1<<13)|4, 419, 0, 11, 10), 1)
        assert t.b.world['inventory_operation']['status'] == 'conflict'
        await t.b.on_packet(t.wire, 2)
        await t.b.on_packet(t.ack, 3)
        assert t.b.world['inventory_operation']['status'] == 'conflict'
        await asyncio.gather(*list(t.b.tasks))
        assert t.b.world['inventory_operation']['status'] == 'conflict'
        assert len(t.sent) == 1
    finally:
        await t.asyncTearDown()
asyncio.run(run())
PY
```

## UI有限复核

收到主agent的T030完成通知后，重新查看 `gameplay-ui.js`、`live-connection.js` 最终变化与对应JS测试；有限范围内没有新的阻断发现。

- 请求保存地面选择时的generation及全部expected字段；接近期间持续比较，取消/epoch变化/地面复用会在发81前停止。发送后取消选择不撤销已发送请求，也不丢弃当前请求的最终结果。
- UI只投影权威pet和inventory_operation事件，67/87本身不生成取得成功；不把核心计入物品80槽，不把storage1加入出战栏。完整位、20槽、死亡和经济在途影响入口。名称通过textContent等纯文本写入。
- HTTP明确拒绝移除本地pending并恢复此前operation/null，保留错误原因；当前request/world/epoch保护阻止迟到HTTP覆盖已确认结果或新世界。网络未知只刷新权威状态，不重发拾取。
- 实际 `LiveConnection.refresh()` 关闭旧SSE、增加页面generation、重开SSE并GET `/api/state`，不调用login或其它POST；未将JS测试中的refresh stub当作实际实现验证。

独立运行以下三个脚本全部通过：`node tests/js/test_core_ui.js`、`node tests/js/test_inventory_ui.js`、`node tests/js/test_live_connection.js`。另用Node heredoc直接加载真实 `live-connection.js`，stub fetch/EventSource，验证了非2xx带serverRejected标记、网络异常无该标记、refresh仅发一个GET `/api/state`、旧SSE消息失效、已有token保留以及新状态hydration后恢复ready，全部通过。此检查不访问网络或浏览器。

## 边界与审查指纹

未作全服务端审计、原二进制执行、浏览器实际布局检查、HTTP/SSE真实网络端到端、真实随机掉落/核心拾取、六只既有宠物操作、重登持久化验证。原始67完整记录和archive静态契约不能替代上述样本。旧send和切图用例使用确定性stub，不能据此宣称穷尽所有传输时序。

核心阶段读取指纹如下；共享文件后续变化需结合主agent最终验证记录判断：

| 文件 | SHA-256 |
| --- | --- |
| gateway/core_pickup.py | `aa8832545a2fc2b7e4366702f689673cece09d3f7b6a55c590a023268b55acac` |
| gateway/standalone.py | `db48e1e1796243433bdd55807d662c36e646ff7e3d04106af226bb6078f90de3` |
| gateway/gameplay.py | `35bb4291ac4787cbcac597645d9c6774b8f0654426875a04b05236395acc15fe` |
| gateway/entry.py | `a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49` |
| tests/unit/test_core_pickup.py | `5f7af51ec5b752334766225d86ac347c244d259f53a6cec8c055c0c1ed4f968f` |
| tests/unit/test_core_session.py | `7ca1f00a1fb8cfd34e714ab1b46da8a524400520a17e81ce70a61ab9be82b503` |
| web/gameplay-ui.js | `a1bd83d085f66461a475de9e23bc9c31a9d9b8d9beab5e6c6a5b8ca67dc6b4c5` |
| web/live-connection.js | `8ec0594d320622ca9a51514ab90f76cfe10819818a48e3331f800ce52e10282e` |
| tests/js/test_core_ui.js | `d071c255b0064318a04514cddd85f12c7850aac0f7b9dabe53bfbf210ba3d4f9` |
