# T850 · 延迟药公共接线有限独立复核

状态：**有限离线复核通过，未发现需阻塞本批交付的新产品缺陷；待 root 最终验收及实际流程**。基线 HEAD `cca5e432fca0b837b0b652aea324a4ab7013770c` 加 root 未提交公共接线；本任务没有改生产、公共任务记录或既有测试，没有创建树、分支或提交。已停止写入。

已读 CURRENT、CONTRACTS 延迟药契约、T846/T847/T848/T849，复用原来源和当前配置证据；没有重新研究56种药或重跑全经济矩阵。只写本记录与 `var/t850-review/`。没有网络、API、SQL、Chrome、游戏会话、凭据、进程控制或共享缓存操作。

## 会话、时间门禁与发送复核

|核查项|代码与实际离线检查结果|
|---|---|
|同 owner 跨 epoch/refresh|门禁保留在桥接实例 `_stat_delay_owners`，身份沿已存在的角色 name/slot 核对；状态查询只计算剩余。探针在旧 gate 316ms 剩余时刷新为266ms，ready=false/epoch改变再恢复为256ms，仍为原对象，未重新冷启动或发包。|
|切 owner|发送上下文保存原 gate；换主人和新 epoch 后 finally 只给原 gate 延长。探针原 gate 恢复316ms，新主人无逐项记录且独立冷启动967ms，未污染新背包/收据、未中止新会话。身份不明或未ready时不创建新门禁。|
|冷启动严格边界|新主人首次完整ready后开始等待；elapsed=966仍零写拒绝，967可提交。未ready阶段已流逝时间不抵扣首次启动等待。|
|重复请求|既有适配测试核相同epoch/request/source/完整item的确认结果先返回旧收据，即使同ID仍等待也不重发；旧epoch不接受旧请求。不同请求仍受经济锁和延迟门禁。|
|真正 write guard|`Connection.send` 锁内guard通过后到writer.write之间没有await。新增探针实际执行该方法、只替换writer：write时已登记316ms，drain推进100ms后216ms，send返回后保守重记316ms。仅预览/初次接受意图不登记；运输排队期间门禁变化会二次阻断、零写。|
|可能已写出的异常|既有OSError测试与新增任务取消测试均保留gate；取消在实际guard通过后发生，最终unconfirmed并沿既有恢复机制关闭ready。到期清掉时间表后inventory_intent和unconfirmed仍保留，不出现重发或补成功。|
|源/代际变化|既有源变化guard测试零写且未登记；新旧client/world/zone/epoch/entry_generation仍沿公共current检查。时间模块没有代替完整源记录或RX floor。|

时间到期只表示本地使用间隔结束，不能证明84被接收、BD/85齐全或经济结果完成。finally的延长落点包括drain异常/取消，是已约定的保守策略，并非原Windows socket返回时刻的等价证明。

## 正常 UI 快照与事件核查

独立VM直接加载实际 `web/live-connection.js` 和 `web/gameplay-ui.js`，执行 `LiveConnection.sync → onState → GameplayUI.sync → ready`；断言hydrate时live.ready为false仍正确建立当前epoch/stream/world的锚点，ready前不可用，ready后正常等待及到期。此项包含root已修的ready前接收限制；不把该已知问题再报为新缺陷。

同一VM继续核精确epoch事件：当前SSE可更新31ms等待，未来/旧/缺失外层epoch均不能解除当前等待；unconfirmed在到期后仍禁用。close/phase清理后，新epoch/stream快照可重新锚定，旧epoch事件不能污染新状态。所有步骤零POST、没有HTTP或EventSource实例。既有正常UI测试复跑通过，包含单timer、跨槽同ID、取消、未知锁、迟HTTP、坏状态、共享装备锁及旧十项兼容。

## 固定 provider 与购买字段核查

复跑固定provider检查：56候选完整集合、独立返回副本、未知ID拒绝、全部full22字段逐项对照T849、每ID完整效果集合对照固定效果，全部通过。当前证据SHA仍为 `dacee8afe73d1a5125163ac0bf6838170f77a4cabf4bbcc5226a990f05923902`，且报告complete与console_logged_out为true。

购买provider仅追加明确56项，22字段包括原price/restrict及17个零生成核查字段；source/evidence/current配置出处均保留。价格只是来源字段，现有fresh9C仍拥有实际目录和报价。使用候选不泛化至其它delay项，购买许可不推断可售、可交易或保存结果；`live_use_verified`仍false。本复核没有新读数据库或运行内存。

## 执行记录与可复现材料

以下执行均位于主库，仅写本任务var；最终均exit0：

- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t850-review/test_boundary_probes.py`：5 tests，最终0.042s，OK；新增write/drain、排队变门禁、取消、发送返回换owner、首次ready及刷新/epoch边界。
- `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B -m unittest discover -s tests/unit -p test_delayed_stat_item_session.py -v`：7 tests，0.054s，OK；包含全部56项full22/效果、去重、跨槽、原delay边界和异常保留。
- `node var/t850-review/test_live_hydration.js`：实际LiveConnection与GameplayUI有限联动，PASS。
- `node tests/js/test_delayed_consumable_ui.js`：已有延迟UI回归，PASS。

`var/t850-review/`包含两个新增探针、完整输出和 `reviewed-files.json`（被复核生产/支持文件及当前配置证据SHA）。初次Python探针的精简旧fixture缺map，调用整个state()报KeyError；已只为探针补该快照元数据，失败留存 `python-probes.log`，最终通过为 `python-probes-fixed.log`。这是测试假设错误，没有要求产品放宽检查，也不重复已知legacy计数/fixture改名/ready=false检查器问题。

## 未验边界与收尾

本次不能替代正常Chrome、真实取得/消费、服务器BD/85及恢复/重登资产核对；这些由root安排。没有证明原Windows多项压缩/满20项临界行为、帧时序、跨场景实际门禁或服务器独立冷却拒绝。全56配置一致不等于56个实际使用样本或运行内存全等。仍按“部分支持/有限验收”保留缺证，不将本复核写成完整实服验收。

无本任务树或分支待清；root里程碑归档时需收录整个 `var/t850-review/` 后再清理临时材料。共享生产可能继续变化，最终以reviewed-files.json锚定本次范围；后续若改相关逻辑，只补与改点有关的核查。
