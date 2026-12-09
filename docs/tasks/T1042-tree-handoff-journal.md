# T1042 · 神树交接耐久 journal

2026-12-10；隔离树 `t1042/lrmm-web`，分支 `codex/t1042-tree-handoff-journal`，基线
`ea0dd9de`。权威范围按树内T1041合同；已读T1035、T1040、AtomicJSONStore及奖励
journal/registry的范围与安全创建模式。逐级检查发现 `/Users/jun/.codex/AGENTS.md`
当前为空文件；树内及子目录无另加AGENTS.md，未发现额外任务约束。

只改本任务记录、新 `gateway/quest_handoff_journal.py` 与对应unit；日志限 `var/t1042`。
不改共享store、奖励、host/UI或主库；不读写实际runtime、不联网、不动服务/角色/旧T1040树。

## 实施约定

固定独立aggregate `directory/journal.json`；64角色、每角色16记录、8MiB总文件，
baseline规范ASCII JSON<=64KiB；每prepared记录预留32KiB增长，历史不淘汰。
身份沿当前slot0..2/name1..24/type0..255；UUID为规范小写连字符形式，不额外限制版本。
baseline仅由宿主提供并认证完整性，本层只核严格native JSON与规范digest，不推断隐藏前态。

record为私有完整identity/envelope/context/baseline/receipt/delivery/reason/revision/raw；
读取另加prior_session/storage_fault/journal_revision深拷贝供host投影，不直接向浏览器公开。
原A7仅raw hex及seq，终态通过T1040重新构造验证；所有hidden字段保持未知。
reason为null或1..160字符；prepared/may-have-sent pending为null，封源后必须有理由。
`unconfirmed`不接raw/sequence；后两种reply终态必须提供合法原A7与严格新水位。
所有整数范围严格非bool；baseline允许JSON null/bool/安全有符号int/str/list/dict，拒float、
类型子类、非JSON值与循环/过深输入。规范SHA使用sort_keys、compact separators、ensure_ascii，
不含文件末尾换行。identity命名空间digest不证明真实身份，完整baseline真实性仍属宿主。

`lookup`与重复`prepare`只核原完整envelope；同义不会重新解释传来的context/baseline/水位，
也不会写盘或取得新发送许可。每角色只允许一条pending；普通prewrite失败封not_sent后可由
用户显式新ID创建下一意图，但旧ID始终只读。may_have_sent tombstone禁止所有新ID。

loaded pending在启动时耐久封未决；已标记的角色/profile永久本批防重；同ID同envelope只读。
mark失败锁存且返回保守may_have_sent/未决，不把旧缓存当磁盘证明。目录缺失/替换/损坏、
CAS或IO失败不修复重建；底层AtomicJSONStore保持原样。

安全目录创建沿现有registry模式：逐组件O_NOFOLLOW，目标owner/non-shared目录，文件必须
单link普通文件，固定文件清单。另记录目录、journal和锁文件的dev/inode；运行中同内容换文件
亦拒绝，只有本实例成功AtomicJSONStore替换后接纳新journal inode。CAS仍逐字节检查。
初始化失败留下已存在但无journal的目录不会再次作为空目录初始化；启动失败直接抛出。

容量预算以每条记录的稳定prepared形状（revision预留最大位宽）加32KiB计算，pending期间
按已用空间扣减剩余预留；同时预留未来tombstone和顶层计数位宽。原A7的hex和全部texts经
ensure_ascii序列化均计入，终态长度还重新核对该记录分配上限。达到预算边界仍可正常mark并
落最大合法回复，prepare容量不足在storage之前拒绝且不误锁存IO故障。历史终态不删不淘汰。

成功写方法在file fsync、replace、dir fsync及布局复核后才更新内存revision。mark任何存储
故障的当前记录返回保守may_have_sent/unconfirmed/storage_fault（使用已知尝试RX水位）；
已标记pending的后续存储故障也投影unconfirmed/storage_fault，不能声称未落盘的reply成功。
故障后所有新变更拒绝，旧深拷贝收据仅诊断；终态不被晚finish覆盖。

## 验证与交付

只运行新增journal与直接依赖的离线测试，不运行默认整套。所有测试数据仅隔离临时目录，
运行日志为本树独占var/t1042；两轮均成功，无失败日志被覆盖。

- 首轮35项新单测通过，`var/t1042/unit-journal-01.log`。
- 增加精确容量边界、初始化中断、零值/MAX值后38项通过，
  `var/t1042/unit-journal-02.log`，命令：
  `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_quest_handoff_journal.py -v`。
- 直接依赖70项通过，`var/t1042/unit-related.log`，命令：
  `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_quest_handoff test_npc test_durable_json_store -v`。
- 覆盖重启prepared/marked/已终态、同/异ID、64角色与16记录、64KiB baseline及32KiB预算、
  1000B A7/所有89种截断/错误编码/错NPC/错误状态、隐藏字段伪造、目录/文件/锁替换、
  symlink/hardlink、CAS、replace前故障与replace后dir-fsync故障、revision耗尽、深拷贝。

仅三个新增文件交付独立commit待root审查；不合并、不清工作树。所有原A7向量均离线构造，
不是实际收发。host/公共操作投影/页面/账号命名空间/真正write归属尚由root接线，
不宣称当前可玩或隐藏写入/保存已确认。

## 独立审查后修正：顶层计数器跨位数预算

原提交 `66f2f60f` 的38项测试及70项直接依赖通过仍为原记录，不替代独立审查发现：
`_budget`使用当前顶层revision/epoch实际字节加固定32，虽然已经预留增长，9→10时仍再次
增加预算1B；精确容量边界下prepared成功后mark被错误拒绝并锁存。原独立报告保留于
`/private/tmp/t1042-root-review.md`，原probe日志为
`/private/tmp/t1042-budget-probe-original.log`，未修改或覆盖。

先添加两项边界测试，各覆盖10/100/1000三个位数阈值；修正前2项共6个子用例均复现
`Tree journal reserved capacity exceeded`，exit1日志完整保留在
`var/t1042/counter-width-01-failure.log`，不改判通过。

修正仅将顶层revision/epoch_high_water预算按固定MAX_COUNTER位宽一次计算，去掉额外
固定32占位；已预留空间随实际计数增长被消耗，不重复计费。record revision的既有
MAX_COUNTER分配和tombstone的34B预留不变。新测试验证精确预算下mark跨位数且可继续
保存1000B合法A7；epoch跨位数后可正常封未发记录。

最终40项journal测试通过，exit0日志 `var/t1042/unit-journal-03-counter-fix.log`；
未改通用store、pure codec或host/UI，直接依赖70项复用原结果，不机械重复整套。
本补丁仍为离线待审，不影响主任务实服或隐藏保存结论。
