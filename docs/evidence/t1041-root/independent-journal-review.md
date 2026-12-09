# T1042 journal 独立只读审查

审查提交：`66f2f60f36e36214b1f4409632461ae9a6c5dca1`，隔离树 `/Users/jun/.codex/worktrees/t1042/lrmm-web`。依据树内 T1041 合同、T1042 说明、完整 journal 实现、关键单测及 AtomicJSONStore 实现。仅离线临时目录；未读实际 runtime，未联网或修改源码，未审尚未提交的 host 接线。审查结束工作树 `git status --short` 为空。

## 发现：P2，计数位宽增长未消耗已预留空间

`gateway/quest_handoff_journal.py:172` 的 `_budget` 用完整当前 JSON 长度再固定加 32 字节作为全局计数增长预留；之后每次校验仍原样加 32。顶层 revision 跨 9→10 等十进制位数边界时，重新计算的预算会额外增长，而不能消费此前已预留的计数空间。`_allocation` 已将记录自己的 revision 固定为 MAX_COUNTER，顶层 revision/epoch 尚未如此处理。

后果：接近容量上限时，合法 prepare 已成功预留终态增长，下一次 mark 仍可能因预算校验失败而锁存 storage_fault；旧缓存被保守投影为 may_have_sent/unconfirmed。不会多发或误报成功，但违反本合同 prepare 成功后为 mark/终态留足空间的承诺，并将纯预算问题升级为不可继续的存储故障。prepare 自身恰跨位数也可能在前置 `_budget` 通过后、`_commit` 增加 revision 后才校验失败。

原 38 项测试全部通过；新增独立纯探针以原测试同样的 `patch.object(module, 'MAX_BYTES', budget)` 方法命中：新 journal 依次 advance_epoch(7..14)，prepare 得 revision=9、budget=33925；将 MAX_BYTES 固定为该精确预算，mark(sequence=12) 报 `Tree journal reserved capacity exceeded`，faulted=True、delivery=may_have_sent。所有数据仅 tempfile；首次探针因 macOS `/var` 符号路径被安全目录检查正常拒绝，改用 Path.resolve() 后复现上述预算问题。

最小建议：全局预算采用固定最大位宽的 revision 与 epoch_high_water（或把两者当前已用字节从预留中扣除），保留换行等真实开销；补充 prepare/mark 跨 9→10 位宽以及 epoch 跨位宽的精确容量测试。无需改共享 store、宿主或协议。

可复现探针（在该树执行，零网络）：

```python
import tempfile
from pathlib import Path
from unittest.mock import patch
import quest_handoff_journal as m
from test_quest_handoff_journal import IDENTITY, CONTEXT, BASELINE, envelope
with tempfile.TemporaryDirectory() as root:
    j = m.QuestHandoffJournal(Path(root).resolve() / 'j')
    for epoch in range(7, 15):
        j.advance_epoch(epoch)
    e = envelope(epoch=14)
    j.prepare(IDENTITY, e, context=CONTEXT, baseline=BASELINE, sequence=10)
    budget = m._budget(j._data)
    assert j.revision == 9
    with patch.object(m, 'MAX_BYTES', budget):
        j.mark_may_have_sent(IDENTITY, e['request_id'], sequence=12)
```

运行环境：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=gateway:tests/unit python3`。这里缩小容量只使相同容量边界可廉价精确触达，并未修改实际源码常量。

## 其余要求的核验结果

- mark 的成功返回在 file fsync、replace、directory fsync 和布局复核之后；提交失败锁存，尝试标记的记录通过 uncertain_mark 投影保守可能发送。replace 前失败和 replace 后目录 fsync 失败均有独立测试通过。终态落盘失败不把未持久的 reply 伪装成成功。
- loaded prepared/pending 启动即耐久封为 not_sent/unconfirmed；loaded marked/pending 保留 may_have_sent、封 unconfirmed；恢复失败不返回可用对象。loaded 集合和终态条件均阻止续发；第二实例导致原实例 CAS/布局失配，不会双方获得标记许可。
- 同角色同 ID 同完整 envelope 只读返回，异义拒绝；任何 may_have_sent tombstone 阻止其它新 ID。未发送终态允许用户显式不同 ID，不复活旧 ID。已有终态 finish 不改观察或撤销 may_have_sent。
- 已有目录缺文件、初始创建中断、损坏、同内容文件替换、目录替换、锁链接、symlink/hardlink、第二写者和字节 CAS 均保守拒绝；没有自动重建/清空。epoch 严格单调，新 prepare/mark 要求当前 durable epoch。
- 64 角色、16 记录、64KiB baseline、32KiB 每记录增长和 8MiB 聚合有界。除上述顶层计数位宽问题外，pending 记录预留、tombstone 34 字节增长、原 A7 hex 与 ensure_ascii 文本扩张均计入；1000B A7 和精确容量测试覆盖了常规位宽路径。
- reply 必须已标记且为严格新 RX 水位的原 A7；T1040 重建核验 exact reply、其它合法回复、错 NPC、截断与隐藏字段。hidden_count=null / hidden_write_verified=false / persistence_verified=false 保持；终态状态不能外部自报或晚包覆盖。
- 读取深拷贝及故障缓存只作诊断，不重新验磁盘，也不授予发送许可。这与本层合同相符；可信角色、完整 baseline 真实性、实际写锁、独占 A7、当前源生命周期仍是宿主责任，未由本次 journal 审查证明。

## 离线验证

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_quest_handoff_journal.py -v`：38 项通过，1.576 秒。另有上面的精确容量跨位数探针，确认一个有限缺口。未重复整套默认回归。

结论：建议修正上述容量预留边界后接收 journal；未发现其它实质缺口。此结论不代表已接正常页面，不代表隐藏写入或保存已验证。

## 修复复核：da759cb81abef9a6b14bf244b13196c0f81fd4a4

2026-12-10，按 root 要求只复核本次差异、原探针及新增有限测试；原失败段落和 `/private/tmp/t1042-budget-probe-original.log` 原样保留。

修复将 `_budget` 顶层 revision、epoch_high_water 替换为 MAX_COUNTER 后统一计算规范字节数，再加文件换行；不再反复叠加当前位宽与固定 padding。记录 allocation 已固定最大 revision 位宽，pending 增长和 tombstone 的原预留均保持。因此任一安全计数增长均消耗既有最大位宽预算，不再让预算跨位增加；新 prepare 的前置预算与随后 `_commit` 增加顶层/记录 revision 后的预算也一致。

原 `/private/tmp/t1042-budget-probe.py` 未改，重跑结果：prepared_revision=9、reserved_budget=33922；mark_ok=True、revision=10、faulted=False、delivery=may_have_sent。新日志 `/private/tmp/t1042-budget-probe-fixed.log`。

完整 journal 定向测试现 40 项全部通过。新增两项分别覆盖 10/100/1000 阈值：精确容量 mark 之后正常写入 1000B A7 终态；epoch 增长之后正常将旧 prepared 封 not_sent。测试明确检查预算不变、无 fault。独立复跑日志 `/private/tmp/t1042-journal-fixed-tests.log`。

最终准入结论：原容量位宽问题已修复，本次有限 journal 审查无剩余实质问题，可集成该 journal 修复提交。此准入仅覆盖 journal，不扩展为尚未审查的 host 接线、正常页面、实服结果或隐藏保存结论。未修改源码、主库或服务，未访问实际 runtime。
