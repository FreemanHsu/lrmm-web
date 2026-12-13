# S0-G　历史行为与反例核验

[长期基线及比较器说明](../../../server/regression/README.md)列明五个案例的前态、动作、事件、后态和重登范围。[抽取器](extract.py)逐项核验上游报告后仅导出业务字段。[来源指纹](sources.json)记录 6 份 REPO 输入的 SHA-256。默认验证重算结果，只有人工复核过新证据才能用 `--write` 更新这两份派生数据。整个过程不调用旧驱动、数据库、Lua 或网络。

```sh
python3 -B research/s0/g/extract.py
python3 -B server/regression/compare.py server/regression/historical.json
python3 -B -m unittest discover -s server/regression -v
```

实跑输出 `OK historical=5 sources=6`、`match` 和 6 组测试通过。另将三份回归运行文件单独复制到临时目录，6 组仍通过。5 个历史窗口覆盖 3/3 类，各有直接动作证据，分类为 verified 5、partial 0、unknown 0、excluded 0，仅核实已列字段。新服实测 0/5。按独立登录直接相邻或后续同轮退出核对，4 个有独立登录对照，任务 1 的即时复核只到重新入图和选定 SQL，后续独立登录仅用于确认日志仍完成。

## 来源及关联

|窗口|路径与定位|证据限度|
|---|---|---|
|attack-003、pickup-355|[T591 复核](../../../docs/evidence/t591-root-verification.json) 对应 39f993d 的 report 中 fights[0]、pickups[0]，校验攻击输入、双方 combat.events、死亡状态及地面物，再核当前连接中的 drop、本人拾取回执及整包差额。[T590](../../../docs/evidence/t590-root-verification.json) 的 live_report_sha256 指向同一份报告，后接 T592 的 entry_192。|第一次重新入图在拾取前，不能当作拾取保存证明。T590 核对金币和 16 槽，T592 独立登录才核到整包。仅一场掉落，不能估计概率或断言地面所有权。|
|quest-1|T592 版本 0b31d26 的 submission.before、body、receipt、after、entry_194。[提交记录](../../../docs/tasks/T592-quest-submit-live.md)与 [T596](../../../docs/evidence/t596-root-verification.json) 的 live_report_sha256、日志行交叉验证。|对话取数值承诺，真实到账看金币差额。entry_194 属连接恢复。T610 的[后续核验](../../../docs/evidence/t610-root-verification.json)仍有任务 1 已完成，三珠此时已交给任务 2。|
|attack-006、quest-139|[第四阶段摘要](../../../docs/evidence/t1800-world-loop/final-checks.json) 按 window 末项取 03-solo-cast、03-solo-attack、entryverify03、04-139post、entryverify04。[实测时间线](../../../docs/evidence/t1800-world-loop/stage-acceptance.md) 第 133–135、145–148 行说明中间支出和收益。|普攻窗口从上一次施法后开始。139 的首次 HTTP 拒绝在另一会话，未向地图服发送，不能计作双发。保存校验采用退出与独立登录的字段摘要，缺少中间每一笔交易的 SQL。|

## 反例

[合成测试](../../../server/regression/test_compare.py)逐例从历史投影独立复制。22 个单值反例覆盖伤害、物件引用、临时编号合并、经验缺值、消耗、奖励、重登等，另有五个窗口各删一条和各追加一条，共 10 个事件反例。整体换临时编号通过。任务 1 文案变更默认拒绝，仅开启指定策略才返回 expected_difference。命令行另测同时追加第二笔 139 奖励，退出 1，报告 `quest-139/events` 长度 1→2，已知文案差异仍单列。缺失场景、重复键和额外字段均拒绝。

这些验证只覆盖投影内的状态。动作后直接写库但未发事件的重复奖励应由资产差额或重登校验发现，未采集的资产类别无从判断。现代重制版若增加新字段或调整随机规则，须另建带前提和依据的版本化场景，不能放宽全局数量比较。
