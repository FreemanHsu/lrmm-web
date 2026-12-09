# T1081 · 既有 positive18 驱动的自身目标有限模式

共同基线 `d07bdd020299807068cc5804dcbc78cd0aabdff3`，独占 `codex/t1081-pet18-self-live-mode`。仅修改既有 `tests/browser/test_pet_target_live.py`，新增自身模式单测、本说明及独占 `var/t1081-pet18-self/`。已读 T1021 全文、T1077 合同、T1079 接线和 T1064 最新 slot2 前像。没有适用的非空 AGENTS。此轮只做离线实现和测试，没有 HTTP、Chrome、实服登录、SQL、服务或其它工作树改写。

## 显式入口与新根审前件

在原 `--positive18` 上新增 `--self-pet`；不添加其它认证、导航或驱动框架。未指定时仍为原 owner/023 模式。自身模式 CLI 和运行入口均拒绝 `--revive-first`，不会调用复活流程；POST 白名单也禁止复活、移动、攻击和其它技能。

历史 742、地图 057 的 (88,113)、Lv20/XP65639、六口袋及 278 在口袋5，只解释任务背景，不能充当本次新基线。root 必须另行生成正常关闭、完整资产核验、唯一快照及 SHA 固定的 baseline/proof；沿用 T1021 `verified_slot2_pet18_baseline` schema，报告和 proof 的 source_commit 一致，两文件与唯一 state 的 SHA 分别核对。fresh 与 baseline 的 bridge_ms 间隔必须在一小时以内，任一不符在召唤前失败。角色固定 slot2/1707120702/Lv20/057、六宠口袋0..5、278/Lv35/variant0/存活在5；经验、全部其它资产由新基线冻结，不硬编码旧经验值。

仅 root 在确认唯一所有权、进程和鉴权边界后执行：

```sh
python3 -B tests/browser/test_pet_target_live.py --positive18 --self-pet --execute \
  --gateway-pid <root-current-pid> \
  --baseline-report <new-reviewed-report.json.gz> --baseline-sha256 <SHA256> \
  --baseline-proof <new-root-proof.json> --baseline-proof-sha256 <SHA256> \
  --output var/t1081-pet18-self-actual01
```

输出目录必须全新。继续使用原 OwnedSession、480 秒业务期限和120秒正常退出余量。上限 revive0/summon1/cast18 1/recall1/resync2/move0/combat0；自身模式在原写前 guard 另按路径核 login1/select1/logout1 和上述业务上限，拒绝未知 POST。不会为未知结果补发。

## 正常 UI 与证据

正常口袋5→active0召唤，原 PetLifecycle/PetSummon 核真实 RX、完整 rows/revision 和 8F/BC；90 仍保存拒绝、零 cast 并关闭。目标控件显式选择 `self_pet`，caster0，正常预览取消核零 POST/零写计数，然后唯一确认。双方真实静止、存活、位置有效仍必需；自身距离是 caster→自己0，不套 owner 距离8。self_casters 的固定 profile/caster/cooldown 与当前槽、generation 对齐，owner 分支只读 casters，不能借 self_casters 获得资格。

请求目标 `{kind:0,id:owner_id,entry_generation:current_entry,generation:caster_generation}`。使用真实 PetPositiveSelfCast 重放当前 entry RX；写前 BC/BD 按 bridge clock 重建实际 write MP，与 receipt.expected.mp 对齐，之后才进入两证重放。自身成功只能为 `result_observed`：准确 MP 消费及 matching99；不借本人45，不声称 effect_observed。两种顺序、0、14、拒绝、缺证和不明结果保持原状态机语义。实际 receipt 身份、target、caster、effect_observed=false、全部重放字段、98计数与写时/CD 独立核。

原 hard refresh 必须零 POST/同 epoch/计数和 receipt 完整恢复。解决的结果正常一次召回至首空5，PetRecall 完整核 BC/53/8E/新67与全宠 rows，再一次正常 resync 核只64/69及完整资产。未知结果沿原路径只 resync 观察并关闭，不以新 entry 补证，也不再召回或施放。异常只进入既有正常退出，发送过但不明的 logout 不重发。

## 资产与恢复限制

复用现有全资产、decoded、14 stats、原120B/SHA和窄 timer 核验；selected 与 owner HP/MP 的实际差异完整保留。新增 self 专属 `pet_wire_changes` 记录真实 before/after 120B、SHA、对应槽和逐字节 offsets，包含正常生命周期中发生的原包变化，不声称全120B始终一致。正常召唤/召回的选宠 raw 变化仍需原生命周期证据；预览到实写前、施放到 hard refresh 的同 entry 选宠原包必须完整相同。非源原包保持原全等门。

新 baseline 到 fresh 的选宠 raw/HPMP、召回到恢复 entry 的选宠 raw/HPMP 均严格核同；owner 的此类前后 HP/MP 仍只允许不下降且不超原 max。没有因历史 T373/T530 而主动忽略96..99；本模式若实际出现该跨 entry 差异，会保留完整证据并停止，需 root 审核后再决定有限适配。地图057和 owner cell/budget 不变。没有 owner45 的 effect5 例外，没有吞掉活动 HP/MP 债务；始终 `save_claim=false`。

## 离线结果

最终命令：`PYTHONPATH=tests/unit:tests/browser:gateway python3 -B -m unittest test_pet_positive_self_live_driver test_pet_positive_live_driver -v`，23项全部通过（新7、原16，0.346秒），`git diff --check` 通过。日志 `var/t1081-pet18-self/unit-final.log`；首轮分别7/16通过的日志仍保留。源文件及材料 SHA 见同目录 `checks.json`。

新增测试覆盖默认owner仍可用且不能借 self_casters、自身目标kind/generation与真实位置前件、复活零调用、两证两序/缺证/错误目标/本人45/失败/14、写前自然MP重建与缺包不明、正常UI取消/唯一施放/hard refresh/召回/完整恢复、错误基线SHA/地图/经验/位置/时效/raw/HPMP、未知路径/重复动作/第三次resync及业务超时拒绝。全流程夹具显式 synthetic，不能证明实服自身效果或保存成功。原16项包括旧模式正常流程与所有更早入口函数/类 AST 保持检查。

提交后停止，等待 root 顺序独审及新 fresh 基线；不自行执行实际、不复活、不成长、不再 owner 施法。

## 根审修订：selecting 异常的正常 cleanup

根审指出 self 白名单误拒绝原 OwnedSession/root 鉴权边界使用的 `/api/characters/cancel`。最小修订仅允许 self 一次正常 cancel，并与 logout 互斥：任一关闭请求经原 intent/body 审核并记录为派发尝试后，所有后续 POST（业务、cancel、logout）均拒绝，不等待关闭成功再限制。具体 selecting 所有权和 body 仍由 root 与 OwnedSession 原 guard 核验，未增加新的会话关闭方式。

self cancel 与原 logout 一样可越过业务期限/业务计数门，随后仍使用原最多40秒关闭观察窗口；默认 owner 的超时与取消策略保持原样。未修改 raw、业务流程、baseline 或资产规则。

本次只跑相关窄测试：新增 cleanup 测试、既有 self 预算/default owner 兼容两项，以及原 owner16项，共19项通过（0.259秒）。覆盖超时下已 armed selecting cancel/online logout 一次派发、各自之后 cancel/logout/业务拒绝、cancel body 错误仍拒绝、关闭观察窗口及 owner 原超时门保持。前一版23项日志继续保留，不宣称重跑其它 self 场景。日志 `var/t1081-pet18-self/cleanup-final.log`，本次指纹 `cleanup-checks.json`。仍纯离线，第二提交后停止待 root 顺序审查。

## actual763 后的冻结快照前缀修正

真实自身施放收到99结果0，MP52未消费；正常hard refresh零POST，随后在 before_recall 的准备重放处失败，未发召回/resync，正常offline764。原报告 status/actual_outcome 的 failed 保留，不重演施放。

精确原因：before_recall.bridge_ms=2279721350.952125、pet_roster_revision9、active0 projection_revision3/MP52。随后4.385833ms到达 `BD00 0B 3700`，received_ms=2279721355.337958；旧 preparation_lifecycle 虽声明只重放到冻结快照，却纳入快照后 read_rows 读到的原包，得到revision10/projection_revision4/MP55。其余宠物/字段均一致。按快照时界截断后，全部六宠和revision精确等于 before_recall；完整后缀重放又精确等于 failed_current。没有产品投影失配或缺包证据。

最小修订：共用 snapshot_rx_prefix 核当前epoch所有实际RX与snapshot时钟为有限非负数、拒bool/缺失/逆序，再取 received_ms≤snapshot.bridge_ms，保持输入接收顺序、不排序、不从snapshot种状态、不删除原capture。preparation_lifecycle 仍要求唯一真实66、完整原包/全部rows/revision对齐；缺66、缺包、等时错序不能通过。

positive_lifecycle 的 after snapshot→read_rows 也存在同类窗口，因此复用严格 `(before.bridge_ms, after.bridge_ms]` 原包区间。positive召唤/召回各自的offset提前到before snapshot之前：保留snapshot与dispatch之间的真实更新，并由区间下界排除已纳入快照的包，避免截断后丢掉gap原包。原PetSummon/PetRecall、完整rows/revision及控制序列保持。没有改施法、随机结果、资产/raw例外或产品代码。

相关旧synthetic夹具补显式时钟，旧AST保护只豁免此次授权的 preparation_lifecycle；T928归档前像的合成续作只取该归档snapshot内原包，不把其后真实事件插到更早的synthetic事件之后。首轮38项中9项揭示这些旧夹具时钟不一致，保留 prefix-first.log。修正夹具并增加区间gap保护后，最终39项全部通过（新时界4、自身8、owner16、原pet19准备11，0.957秒），日志 prefix-second.log；未重跑不相关集合。实际763只读探针与原件SHA在 actual-prefix-probe.json/actual-prefix-probe.py，原件操作前后SHA相同。指纹 prefix-checks.json。修补不把实际failed改成功；下一步由root独占正常召回续作，不重复施放。
