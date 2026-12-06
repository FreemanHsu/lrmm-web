# T039 · 核心拾取移动门禁有限审查

2026-12-06；只读基线 `76104b78582f564af75cf1686827da1961d463b7`。仅写本报告；未联网、登录、操作角色/控制台、管理服务进程或修改实现。读过 CURRENT、CONTRACTS、core-pickup research、网关/移动代码、T036 探针及指定非认证证据。结论：**T036 此次 failed；未执行到 partial67 断线点。发现生产门禁的确定性语义错误，不能将其归为探针通过。**

## 失败证据检查

- report：`status=failed`、`pickup_sends=1`、`cut=null`、`TimeoutError`、`ended_offline=true`；一杀自然 kind1/id53/resource419，位置 `[55,194]`。恢复前后都是 7 宠，恢复后同核心仍地面。本审查未做 SQL，不把线包记录当 serial。
- 请求前 latest hero：cell `[55,190]`，target `[55,193]`，budget5，尾 tick `159245298`，接收 `1995373191.173708`。注意 events **id73 是 wire_update 事件编号，不是协议 0x73**；自有移动更新由协议 0x75/0x76 解码。
- 入图 clock：tick159244272 / recv1995372201.186041；pending 事件时间1995373324.60075。离线代入现公式得到 server_now159245395，比所谓 deadline 多97；最新移动包仅过去133.427ms。cell 到核心 Chebyshev 距离4，target 到核心距离1。
- 现 `motion_settled()` 放行；`approach_core()` 用 target 认为已近，所以 report.movement 是空数组；生产 pickup_core 也用同一错误时间比较和 target 距离放行。3,001.626ms 后 unconfirmed→reconnecting，未见取得双证；没有把超时变成 rejected 或 confirmed 的理由。

## 原服务端静态交叉检查

来源 `/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm`，SHA256 `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，与既有研究一致。只搜索/摘读关键函数，未执行服务端。

| 检查 | 静态地址与结果 |
|---|---|
| 拾取实际距离 | `HZC_Request_Pickup_Item@080e0560` 的 `080e05b9–05d8` 从 hero **+0x1e/+0x1f 当前坐标**和 drop+2/+3调用 xGetTileDistance；`080e05dd–05e1` 大于1直接返回。研究已确认是 max(abs(dx),abs(dy))。不检查请求目标，也不等待下一步坐标推进。距离失败在归属86之前静默返回。 |
| 移动 tick 写入 | `XHERO::Move@080a1f60`，`080a1fe0` 读取全局当前tick `[091005f4]`，`080a1ff4` 写 hero+1aee8，`080a2001` 写即将发送的结构尾，`080a201d–2061` 生成/排队75；当前坐标+1e/+1f未在这里变为目标。该路径足以否定“尾u32是全路线到达期限”。它是此移动开始时的tick；同一内部字段也会在格点推进和Stop时更新，不能把所有来源强行叫 start/end deadline。 |
| 服务端步进 | `ComPathFinder@080a27d0` 选择下一格；`080a2a47–2ab5` 给方向2/6设阈值64，其余32。`ComPathMover@080a2450` 的 `080a2477–2496` 累加budget与carry，到阈值才在 `080a24e7–24f8` 更新当前+1e/+1f；余量留到下一步。一条75/ACK并不执行这段路线。 |
| 游戏循环调度 | `GameProc@0808a730` 先GetTickCount写当前tick，再 **Handle_Client_Packet@0808a742**；随后 `0808a747–077c` 按25ms及积累余差门槛决定是否进行一次对象更新。`0808a7c9` 调XHERO::Com，`080b8563/856b` 执行finder/mover。因此处理81可以先于本轮位置推进；时钟经过不等于所有所需更新已完成。25ms是调度目标，不是客户端可证明的网络/负载上限。 |
| 正常到达无必发静止75 | `ComPathMover@080a276f–2783` 当前等于目标时调Stop。`Stop@080a2137–2142` 比较 stored target(+1aeda，两个坐标word)与current(+1e)，相等跳至2258，**跳过75构造发送**，只清移动/排队等标记。不能靠等待cell==target保证收敛。 |
| 重复72的实际效果 | `Move@080a1f7c/1fb7–1fba` 先比较请求坐标与当前，完全相等直接返回0，不调用Stop、不发75；即使本来正在走也是此顺序。若请求≠当前且在动，`080a1f8e–1fa0` 只保存下一目标/queued标记；下一格边界 `080a2549/278d–27a6` 才启动下一次Move并发75。因此重复现target可以在未到达时获得下一格坐标，但已到达时无回复。 |

当前 `web/navigation.js:148` 会在原始tick上逐段加 `(32或64)*25/budget` 再预测移动，这也表明协议原值不是完整到达时间。网页模拟位置、route清空和catch-up均是预测，不能替代上述服务端距离检查。`applyUpdate` 的近距离平滑也不总是把模拟cell立即改为包内cell。

## 生产风险检查

**P1：gateway/standalone.py:395–397。** 即便服务端从未前进，start tick 已过也会把 target 当当前位置；拾取可提前发送，静默失败后3秒重登，用户丢失拾取窗口。核心不被本地伪造、单81和双证仍有效，但业务可用性确有缺陷。NPC open 的432–435使用相同条件，同样不应声称“实际到达”；应单独回归。普通pickup本来没有相同到位门禁，亦不能由本次修复声称已覆盖。

**P1（验收可信度）：tests/browser/test_core_recovery.py:133–138、168。** 探针自算到位复刻生产错误，不能用它证明门禁；本次没有触发新67应用后断连，所以partial67、旧epoch后禁止重发、恢复持久化目标均仍待验。所见静默结果**符合**距离拒绝，不足以单靠客户端记录证明服务器处理81瞬间的精确格点或排除所有其它静默条件。

## 最小修复与可执行验证建议

1. 立即把原始字段按 `motion_tick` 语义使用（兼容旧字段名也可以），去掉以 `server_now >= raw_tick` 证明到位的分支。至少 **authoritative cell 距离>1时禁止81**，不能只用 target；本样本必被挡在发送之前。这个是可证实的门禁改善，但仅近距离历史cell仍不等于“此刻静止”，不得宣传为完整到位证明。
2. 若要最小且严格的经济门禁：要求当前epoch的可靠静止快照 `cell==target`、实际cell距drop≤1，以及现有pending/战斗/epoch/掉落版本/完整宠物屏障。它可以安全拒绝不确定状态；必须显式处理正常到达没有最终75的情况，不能无限等包。现 `/api/stop` 只把全部最新target再发72并清本地战斗意图，**不提供静止确认**。用已确认cell发72也不是通用停止/确认协议。
3. 保守、可执行的探针后备流程：接近阶段允许完整路径预测用于等待；预算耗尽或只有start ACK时停止验收并记partial，保持零81。若主agent需要继续取得严格位置证据，可在**尚未发送81**时使用既有受控重新入图取得新的静止快照，再在新epoch重选仍可见核心/新generation并重验全部门禁，最后才发一次81；这是额外同步步骤，不把旧expected跨epoch复用。若要求“同一自然掉落身份”比资源/格点更强，重入后槽复用不可排除时继续partial。不能将这条后备当作本报告已实测。
4. 后续可研究有界的重复同target72获取下一格75，或接收时间锚定的整段路径估计；这些能改善到位估计，但无回复不等于到位、不同target的ACK也不等于到位。未证明动态阻挡/排队/速度变更/调度延迟边界之前，不作为严格拾取放行唯一证据。增加固定sleep也只能缓解，不能称根治。
5. 离线最小用例：本报告的真实数值应拒绝且81计数0；start tick已过/ACK已收但当前位置距4、目标距1仍拒绝；当前近但目标远或排队新移动不得宣称静止；正常终点无最终75应有限超时/partial；same-target72已到达无ACK不应无限等；移动中72到当前格直接无效、队列目标在下一格才发75；新epoch入图静止且近只允许一次81；只有67/只有87均不成功，真实67断连点未出现仍失败。另测速度0/变速、tick wrap、服务端25ms轮次延迟、动态NPC阻挡与迟到包，不用固定时间强行PASS。

## 本轮离线验证与指纹

运行了纯内存 Python 算式复验（禁写pycache），打印 `old_settled=True, distance_cell=4, distance_target=1, delta=97, age_ms=133.427042`；没有运行实服探针、没有改代码/测试、没有声称修复通过。报告与事件摘要均来自指定文件，只提取白名单移动/资产/phase信息。

| 文件 | SHA256 |
|---|---|
| gateway/standalone.py | db48e1e1796243433bdd55807d662c36e646ff7e3d04106af226bb6078f90de3 |
| gateway/protocol.py | d020533e47da6110ae1c55d3c4aa90332973c480972efad1176c4682ae591135 |
| web/navigation.js | c9449344ffca4a3ec03312a57787143d8fc44cc0cc12597f8753f9c05468706a |
| tests/browser/test_core_recovery.py | d99c0c30240720aaff8d47f7480652f56a31d44e1027bd7f0cf732c2ebfa518c |
| var/core-recovery/report.json | cac77ccb0defefea5634201c31d8bd4085a9280e2ffdd2426901fe777dc687e4 |
| var/core-recovery/events.ndjson | 9f0d20f3698d685a20496179b66010aa20ebf6b922ed1eaff22c024ad9281be7 |

## 补充检查：主agent提出的圈内单步门禁

**此方案可从静态路径选择证明，比“等待静止ACK”更实用；它证明剩余运动始终在拾取范围内，不声称角色已经静止。** 上节严格静止/重新入图方案仅作为保守后备，不是本审查要求的唯一实现。

对新权威75的 cell=C、target=T、核心格D，要求 `distance(C,D)<=1 && distance(T,D)<=1 && distance(C,T)<=1`，并且没有在该75之后或其对应请求之后排队的其它移动/攻击意图。C==T自然成立；C与T相邻时：

- `ComPathFinder@080a2837–2845`：当前到目标的Chebyshev距离为1时 baseScore=1，不加Manhattan。
- `080a28f4–2914`：候选到目标距离≤1时score就是距离；更远时另加Manhattan。
- `080a29a0–29b0`：候选必须GetBlock允许，且 **candidateScore严格小于baseScore** 才能成为下一格。
- 所以唯一能走的下一格是T（score0）。T若动态阻挡，其余候选score≥1全被拒；`080a2a88` 调Stop，停C并发当前=目标的75。不会为避障绕出一格圈。到T后正常Stop不发75也无妨：C、T都满足服务器拾取距离。
- 原服务端这段不额外检查对角两侧格；用 `nativeStep(C,T)==T` 或 `findNative` 路径长度2对应现实现。用 `nav.edge` 要求两侧格也free是额外保守限制，允许，但不能说原服务端禁止所有切角。坐标整数、地图边界、hero通道mask1、NPC叠加仍需验证；原地分支无需非零edge。

可执行流程：合法72接近core；整段预测仅用于决定何时尝试刷新，不作为81门禁。若最新cell仍远，可选core相邻的free格作**不同目标**发一次72，等对应新75；必要时有限次数交替core/相邻格。只有75里的C/T满足上面条件才进入单81；新75仍远则继续有界接近，没回复则partial/恢复，不以超时放行。初始两端都近但距离2仍不能套此证明；必须≤1。用实际收到的C/T重验，不能拿请求参数替代。

**队列是这条证明的必要前提。** `Move`支持下一格再启动的queued目标；一个安全75后仍可能有晚到/排队的远目标72，令未来位置离圈。现 `authoritative_update()` 只以target相等匹配pending，`/api/stop` 又绕过send_move/pending直接发72；仅“pending为空”不足以审计全部已发意图。最小修复应把所有72入口（含stop、自动接近）纳入同一个运动串行/版本记录：一个待确认命令，接近刷新不能在上一个未确认时发下一条；fresh75须在对应send之后、目标匹配、无更晚send；等待超时不腾出窗口盲发下一条。避免A→B→A并发产生旧A回复被当新A。首次已有未记录stop/queued命令时先排清对应回复或保守恢复，不能继承为已证。

持现request_lock作最终检查：epoch/client、核心generation、最新motion revision、最近issued/acknowledged movement序列、无pending/战斗，且从权威75到发送81之间无新的72或attack；发布CorePickup pending后现有移动/攻击阻止逻辑继续生效。异步接近回调也须检查同一个generation，不能在发81之后追加移动。宠物无需都靠近核心，但宠物反馈不能替代hero75，也不能错误清除hero命令未决状态。

新增离线回归：C/T都near但距离2拒绝；相邻T在服务器blocked时只能Stop(C)而不是选其它格；每个方向和对角角落；旧queued远目标、stop未确认、重复target旧75、A/B/A迟到、仅宠物76、motion revision在锁前变化；safe75后任何新运动使旧证失效；无终点75但圈内单步仍允许唯一81。上述是实施建议，没有把尚未实现的补丁标为通过。

### 后续未提交实现有限复核

主agent随后已将pickup/NPC改为 `reported_near`；此时standalone已非上表基线哈希，本报告不把原哈希冒充新实现。进一步读取send_move/stop后，建议同时维护 `motion_proof_valid` 和最后受控hero目标，而不仅比较latest.target==last_sent_target：任何attack在await send之前置proof=false；stop只能清战斗意图，不凭发送本身恢复proof；只有新的匹配hero75可以建立受限运动证明，宠物76不能；发送失败保持false，新66初始快照重新建立。

具体歧义反例：旧安全75(target=A)延迟，attack使服务器开始/排队远B，stop用历史A；若此时服务器current正好A，Move直接return，旧queued B不一定被清。随后迟到旧75(A)与last_sent_target=A相符，仍不能证明未来只向A移动。攻击后的同target72/stop不得单独重新授信；应要求显式刷新到区别于攻击前/尚未消费目标的目标，并等待hero75。若因目标复用无法排除旧回复，则保留tainted并有限partial/重入。没有线事务ID，纯本地revision无法证明任意同target迟到包的因果；报告这一限制并不能替代针对已知歧义的拒绝门禁。

## 第二轮：未提交门禁实现复验

主agent明确请求有限复验；仍只写本报告。先读到的send_move异常处理存在确定性错误：远目标72写出后抛OSError，代码仅清pending，原近距离proof仍true；纯内存重放得到 `proof=True, ready=True, pending=None`，随后pickup_core走到81提交。主agent收到发现后新增send_motion_action，本轮随后复验如下。

### 发送异常与旧epoch检查

`send_motion_action`先保存epoch/client/world，wait_for发送3秒；同会话OSError/ProtocolError/Timeout/Cancelled均invalidate、清refresh、position_valid=false、phase=reconnecting并abort；旧会话成功/异常均阻止后续写新world。send_move超时回调也增加三者身份检查。**此已修复最初的发送异常阻断。** 只用内存mock、禁pycache复验：

```text
same_epoch_failure: proof=False ready=False aborted=True
old_send success: proof=True ready=True aborted=False combat=new-world
old_send failure: proof=True ready=True aborted=False combat=new-world
```

未执行会写临时fixture/报告的完整unit suite；已读8项test_movement_guard用例，主agent报告其通过不冒充本子agent重跑。入图66重置proof/seen/refresh；真实收包回调校验client身份，延迟deliver校验epoch+ready；现有链路未发现这次新状态绕过旧epoch保护。仅初始化proof=True不独自开放操作，仍受ready/world屏障。

### queued72与攻击后恢复检查

`reported_near`实现与圈内单步证明一致：两个端点必须整数、地图内、hero mask1可走、都在交互半径内，且互距≤1。它不依赖clock，也没有把ACK叫静止。stop新增pending拒绝，攻击发送前invalidate，宠物76不恢复hero proof，这些改善正确。

**仍有实质的同epoch归因限制：** motion_seen_targets仅包含此前**已收到**的目标；攻击自动移动可能已经生成尚未收到的75(T)。受控send_move恰好选择T后，旧包的received_ms仍大于refresh.sent_ms，于是恢复proof并清pending。纯内存输入这种“deadline较早、target首次收到”的75，观察到 `proof=True,pending=None`，实现无法辨别其来源。这不声称本次实服发生此乱因果；它说明“首次收到目标”不是充分的发送屏障。把已发送目标也加入seen能堵住部分复用，仍不能穷尽未观察的攻击自动目标。

为排除猜测，完整重读 `HZC_RequestMoveAll@080e10d0–1327`：hero分支仅 `080e1121` 清client+1d7ef（hero+1d783攻击预留）、检查IsEffect(4)，然后 `080e1322` 调Move；**整个函数无XHERO::Stop调用，也不清hero+1aed5或queued坐标+1aedc/dd**。后续仅逐宠清其攻击预留/调宠物Move。因此72处理函数本身没有可作为因果证明的flush/必发确认屏障，且同current请求仍可能提前return。

若要求严格避免该歧义，最小保守可执行边界是攻击后的首次经济交互先受控重新入图一次，取消旧选择，新epoch重新选择当前核心与generation；新66清空旧移动消息/队列的连接作用域。必须明确这是本客户端的保守同步策略，不冒充原版交互。若不接受这种体验成本，应继续研究能证明顺序的协议屏障；目前查到的72/75不足以宣称已解决。**在当前只凭unseen target恢复proof的版本上，不给“无阻断、直接实服验收”的结论。** 修复此边界后可进入有限实服验证，仍非实服已验收。

### 前端与Probe检查

- corePositionReady使用权威motion的cell/target及position_valid；最终网关再验。因此本地模拟结束、固定250/400ms等待不直接放行81。Probe改用cell、有限40次/30秒、无进展中止及fresh drop版本检查，保留failed/partial是正确方向。
- 前端motionTargetsSeen在SSE快照重建时只取latest，网关seen保留整个epoch历史；两者可能分歧，让前端选到后端不授信目标，耗尽6次后中止。这是可用性缺口，不能视为安全成功；建议快照公开必要的候选排除信息，或由网关明确反馈无法恢复而非客户端反复猜。
- 延迟update保存发送时position_valid；attack_requested将前端标false后，旧延迟update可能再次写true。网关proof仍false会拒绝，故未见它能独自发81；建议前端按运动失效revision拒绝这类旧update授信，或让送达时携带当前proof。不能据UI显示false/true替代网关检查。
- `position_valid!==false`兼容缺字段，当前gateway新66/75都会给字段；建议新核心流程严格要求true，避免兼容旧快照被解释为已证明。以上前端问题不替代上面的服务器归因阻断。

第二轮读取指纹（仍可能继续被主agent修改）：

| 文件 | SHA256 |
|---|---|
| gateway/movement_guard.py | 7d4ab07c24c9d07194011837cdb4e0df91e810a8b18cfc961d8f6abdabb89067 |
| gateway/standalone.py | c26d2f553ed25475260fffac0f8638a3995a8e548c2b0f9c0df3a5030922841a |
| web/live-connection.js | 984eb8d62b6d90fe31c41933ab147fad2b1a7be3ca7c534a7955723e4e9a28f5 |
| web/gameplay-ui.js | 3047de9d1ca629d2f0a9cbc0c90a8a9fbc379179796f6dea6db5b33c794913a7 |
| tests/browser/test_core_recovery.py | 27d523c79d89c1d5b5e2f8a3807fb9d99a21c55cf04bb90426cb39d1dee33f67 |
| tests/unit/test_movement_guard.py | e3707560dc0dbd367f05261a1f0887181c3c6248037175e7c99a0034cfeb35bc |

## 最终有限复核：攻击污染保留至新66

主agent采用严格保守方案后，本轮只读确认：hero attack发送前同时设置 `motion_proof=False`、`motion_attack_tainted=True`；authoritative_update即使收到fresh匹配75也受 `not motion_attack_tainted` 阻止恢复proof；stop不清tainted。只有构造初值与新66清tainted，重同步请求本身也不提前清。故前文“攻击产生但尚在途的首次目标75”不再能错误恢复拾取放行，**该blocking已解决**。

`/api/resync`在request_lock内核验epoch、ready/client，拒绝经济intent/普通pickup/NPC pending，然后先置reconnecting（ready=false），再只关闭当前自有zone transport；沿既有受控会话恢复建立新epoch。UI核心首次点击看到position_requires_resync只请求同步、说明恢复后重选并return，没有进入81路径。Probe先记原自然候选，等待新epoch、ready及完整宠物屏障，再等待该id当前70，检查id/kind/resource/variant/cell后显式复制**新记录及新generation**；main随后用当前epoch及新expected构造唯一拾取请求。不是跨epoch重放旧意图；相同可见字段不被提升为永久drop身份的证明。

纯内存再次复验（无文件/网络副作用）：fresh75后 `proof=False, tainted=True, requires_resync=True`；resync后 `ready=False, aborted=True, tainted=True`。新66清除逻辑及Probe新选择采用静态核对；没有冒称本子agent执行真实重新入图或完整实服探针。此前发送异常和旧会话保护保持不变。

**当前结论：T039列出的实质阻断已在本轮限定范围内解除，可进入主agent独占的有限实服验证；不是实服验收已通过。** 原failed证据不变，仍须新自然样本检验单81、实际67已应用/87未应用的断连点、完整恢复和SQL serial保存。战斗后一次额外重同步并重选核心是明确的临时产品差异，会增加等待并可能错过地面核心；它不是原版行为等价实现，后续仍待有证据的正常协议同步方案消除，不能把本次防误放行修复标成原版完全复现。

最终读取SHA256：standalone `def7ccfbabf692d989d0fd65fdce424046ace0205630e333a4a40fc67013103d`；gameplay-ui `9f5e21fb44c29749bef5ac1cb7490b238a52448cc96b2eed190e09b3f0b5f55f`；live-connection `a59061dcf4857d06dd81c3b022bd508d76877679c5aae715d1ce50422710c9cd`；Probe `cb58eb695900266e9f9c1777b5970a1955acbe7b14f33a02b929c32b1fc706a4`；test_movement_guard `a7f9db6382588207f2e458bf645072a2daa18c1263768af689ef2c642b0b2980`。movement_guard沿用第二轮已记录指纹。本报告只交有限审查结论。

## 追加有限复核：NPC较长移动段的保守范围界

本次只复核主agent指定的 `reported_near` 长段分支及NPC攻击污染后的同步提示；无新实服操作。**新增界在既有运动证明/无不同queued目标前提下成立，未发现动态阻挡导致越界放行的缺口。**

令最新权威起点C、目标T、NPC位置N，D为Chebyshev距离。原服务端 `ComPathFinder@080a2837–2864` 对D(C,T)>1取 `S0=D+abs(dx)+abs(dy)`，否则取D；候选同样计分。`080a29a0–29b0` 先过滤GetBlock，再只允许 **candidateScore<currentScore** 的步，全部不满足时Stop。因此只要T不变，未来每个权威格点P的score不增加；若D(P,T)>1，`score(P)>=2*D(P,T)`，故 `D(P,T)<=floor(S0/2)`；若D(P,T)<=1，初始长段S0至少4，此界仍包含它。Chebyshev三角不等式得到 `D(P,N)<=D(T,N)+floor(S0/2)`。新分支仅当右侧≤radius时放行，且原两个端点的地图内/可走/范围检查仍保留。

动态阻挡只会删去候选或使角色停下，不会放宽strict-score条件；同分跳选规则也最终经过这项严格比较。即使选路与客户端预想不同，所有可选格仍受上界包含。既已开始的格点步由同一目标的finder选择，亦满足上述界；本论证不把像素插值或tick当权威位置。radius1下长段S0≥4使bound≥2，新增分支必拒绝，核心仍仅原地/相邻段逻辑。

queued目标仍是必要前提，数学界不保护改为另一个T的移动：目前不同目标send_move设pending，交互拒绝pending；same-target72不改变T；stop在pending时拒绝；攻击污染直到新66、不被75解除。新增界没有绕开这些既有网关前置条件。不能把 `reported_near` 单独当作已经排清任何queued指令的API。NPC open检测position_requires_resync后只请求resync、提示重新选择并return，保留攻击后的保守策略。

纯内存枚举dx/dy各0..255的65,532个非相邻偏移，验证 `D<=floor((D+dx+dy)/2)` 及bound≥1；同时确认内部长段NPC样本放行、靠边长段拒绝、radius1长段拒绝。此为公式/函数检查，不是动态服务端执行或NPC实服验收。movement_guard模块顶部“Longer/unconfirmed paths fail closed”注释已不精确，可随主实现改为“仅证明整个剩余范围受限的长段允许”；不影响本次逻辑结论。

本追加没有新增阻断；维持“可进入有限实服验证，尚未实服验收”的结论。战斗后同步重选的临时原版差异仍待消除。读取SHA256：movement_guard `f1c5b414bd6e8fd2f93e238cc9cac4eeae0ab653c6313f60c619366679bca79e`；npc-ui `421e7373560016d5327b7df8889b5e24e39631c0a58bfe5140ae7b0e4bd8100c`。
