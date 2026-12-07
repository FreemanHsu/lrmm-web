# T521 金币单证恢复独立离线验收

2026-12-08；审查主库 HEAD `bd62370249734705683ff0e530c7b34e2f70b696`，实际运行源 `bd05fd5edf7aed3ab0e48108e1144098423a3c94`。接受 T517 **一次新 withdraw100、BE 单证切断后自动同角色重入、当前资产恢复及旧收据不补确认**的有限范围。未发现阻断项。仅新增本文及 `docs/evidence/t521-gold-recovery-actual-review.json`，无代码修改、旧报告改写、commit、worktree或服务操作。

## 独立来源与原件核验

已读 CURRENT、CONTRACTS 金币段、T517、T513、四份 T517 归档、root verification 及 `tools/review_storage_gold_recovery.py`。未运行 root verifier 后转述其结论：另写内联 Python 断言，直接读取归档并逐项检查。130 个 start/end source hash 相同，每个分别与 `git show bd05fd5edf7aed3ab0e48108e1144098423a3c94:path` 和当前文件 SHA256 比较；排序紧凑 JSON 的集合摘要为 `f64a17258d00d8271e6dd581072cd2917859b55e7b351969e0f045240b419644`，全通过。

`report.json/cut.json/events.ndjson` 分别与 `var/t517-gold-recovery-01/` 同名原件逐字相等；`offline-before.json` 与明确指定的 `var/t517-offline-before.json` 逐字相等。四摘要保存在独立 JSON，另与 rootproof 摘要交叉核对。未读取 registry、凭据、进程、API或SQL。offline-before 确为 offline131/retry0、完整 close130、world null、zone_connections0；不强求与历史 T514 terminal 的时间/metrics 字节相等。

## 实际数据检查

- 唯一经济 UUID `4790068c-ef5f-4eda-8a56-5186f0368686` 不在四个已执行 T514 UUID 中；意图/切点收据 epoch、session、generation、revision 完全一致，withdraw100。
- 切点132原 BE `be8c230000` 独立 little-endian 解出9100，生产 seq19、前序与写屏障18；pending、gold_observed=true、stored_gold_observed=false、raw_result/reason=null，库金仍4200000000。独立 cut 与 report.cut 完全相等。
- 原始132和133各一66、六67、一68，长度120、121×6、159。分别直接用有历史 SHA 校验的纯 `map_entry/pet_entry/inventory_entry` 解码；66所有 player 字段与对应 public 相符，完整68与 inventory逐字段相等，67每个解码字段与对应 public 宠物相等。132序号1/3..9、generation4；133序号20/22..28、generation8，均真实新序列。恢复新66携带9100，六宠120B record_hex及其hash跨两轮完全相等。
- 完整 public（map/player/inventory/pets/skills/skill_points/quests及三complete标志）直接全对象比较，唯一变化为 player.gold 9000→9100。切点及恢复68、显式目录、late_timers、close前检查点均符合；12背包、bag2普通8115×10、bag0 duration10800、空装备、六口袋宠及其全部其余字段未变。
- events共30行；金币事件严格只有零证pending、BE单证pending、unconfirmed/incomplete_evidence、同角色prior_session四个，无confirmed或补库金证据。133旧收据除 status/reason/prior_session外与切点精确相同，保留原132/session/generation，当前 operations=[]。
- 两次明确open收到目录，epoch132/133分别P9000/S4200000000与P9100/S4199999900，session_id不同。恢复目录60/60、items/pets空，总额4200009000。此次100保留携带，未补偿存回。
- 写锁预算与实际send trace计数均F7 open2/withdraw1，zone69×2/F7×3，read_attempts open2、send_epochs=[132]；无旧请求重发或第二经济动作。两次角色选择同slot2/1707120702，第二次automatic，受保护原角色行不变。
- 代码明确 await sleep(3.2) 后复核旧收据、资产及发送预算；实际late_timers检查点通过，收到恢复目录至offline事件间隔3323.091625ms。此时间是事件间隔，并非独立采样的sleep精确时长。旧132完整close后重入133，最终完整close133（login/manager/zone）、offline134/retry1/zone_connections0、world null/connected false/ready false。

## 生产路径与极窄复核

静态检查已哈希固定的 `tests/browser/test_storage_gold_recovery.py`：Probe调用原 `StandaloneBridge.on_packet` 完成后才检查原pending对象、上下文/角色、余额、非目标资产、原BE和真实序号；保存cut后仅abort原持有zone并抛ConnectionResetError。`gateway/client.py` 的接收循环逐包 await on_packet；异常阻断下一次分发。`gateway/standalone.py` 先将BE归约world.gold，再调用Gold observer，接收序号来自生产dispatcher；非当前client的旧回调被owner过滤。故切点是**生产已应用BE、下一buffered帧尚未分发**，并不证明网络尚未收到F8字节。

Gold在Purchase/Item之前协作，F8先strict decode及目录归约再经济observer；完整68不补成功，pending转恢复；phase/reset把旧收据封为unconfirmed，current operations按epoch隔离，旧timer必须匹配原对象/上下文。wrapper预检先于独有ControlPath转发，退出只关闭自有master，未借此推断本次现场端口状况。

只运行以下两个已有隔离测试，2项通过/exit0（0.036s），未重跑默认套件或正常浏览器。已审查其runtime/map使用临时合成目录、传输writer为假，生产dispatcher/Connection锁为真；没有读取真实运行registry或登录：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -B -m unittest -v \
  test_storage_gold_recovery_driver.BoundaryTests.test_actual_BE_reducer_then_raise_blocks_buffered_F80B \
  test_storage_gold_recovery_driver.BoundaryTests.test_fresh68_catalog_and_old_timers_never_backfill_prior_receipt
```

## 范围和后续归属

无阻断问题。该验收依赖归档的真实运行记录与源代码约束，不是网络抓包独立认证：归档有BE及66/67/68原bytes；新08的结果由生产目录事件/快照证明，F7发送预算由生产guard/trace证明，不宣称归档包含每条F7/F8原始帧。rootproof中的wrapper退出0、registry134ready、五端口空闲、未启动网关、自有forward已释放仅引用root现场观察，本agent未自行复核现场。

非浏览器验收、非SQL保存证明、非崩溃原子性证明；不能将新余额核对写成旧ACK确认或完整客户端完成。无需重跑已闭合正常金币/移动验证；下一步由root继续所选保存与完整可玩入口。遵循用户已授权的持续推进及每里程碑安全清理，本任务无树/分支可清，成果完成即停写交root审查；T517/T518是否清理由root在集成、停用及必要产物归档核实后决定，不以此报告作用户审批节点。
