# T181：本地单条创建意图耐久记录

范围：仅新增 `gateway/character_creation_journal.py`、对应 unit 测试及本任务单。未接 HTTP/Manager/socket，未访问配置、原资源、账号、SQL 或实服；公共接线交 root 完成。

## 接口与接线合同

- `CreationJournal(path)`：标准库实现，父目录必须已存在，path 必须由 root 固定 RUNTIME 路径提供，不能来自请求。不存在的记录允许；损坏、超长、未知字段/状态、类型错误、重复 JSON 键、非普通文件、硬链接及路径各级符号链接均抛错，不能当作空记录。
- `record(command.public())`：同步，返回 `None`。接受完整且仅限 `epoch/selection_id/request_id/slot/type/head/name/status/listed/phase/sent/active` 十二字段；额外字段直接拒绝，不会将 payload、账号、票据写入文件。新请求必须先记录 queue 回调的 prepared，之后在 `mark_sending` 回调同步成功持久化 pending，root 才能调用 writer.write。异常必须由命令终止发送，不得忽略。
- `.public()`：返回最新内存独立快照或 `None`；startup 原 pending 只在返回状态归一成 unconfirmed/failed/active=False，不改磁盘，不自动重发、清除或确认。
- `.blocked`：缓存状态。sent 的 pending/unconfirmed、created_unverified 且未 listed 均阻止新创建；prepared/cancelled 未发送、明确拒绝 name_taken/slot_occupied、created_unverified+listed 不阻止。任何存储操作失败永久锁存该实例 blocked；调用方字段/前进规则校验失败不会修改当前记录。
- 新 request_id 只可在非阻断状态进入 prepared，且 `(epoch, selection_id)` 必须严格大于旧记录。root 已确认会在首次登录前把 epoch/选角序号推进至历史水位之后。相同 request_id 的会话、名字、slot/type/head 不可改变，终态/未明状态不得倒退或重新激活。

## 文件安全与失败语义

记录上限 4096 bytes；标识符、名称、数值范围、bool 精确类型及状态组合均严格有限。写入同目录随机排他临时文件，0600，write→flush→文件 fsync→os.replace→父目录 fsync。锁文件同目录 0600；`flock` 覆盖读取比较及原子写入全过程。目录逐级 O_NOFOLLOW 打开并固定 dirfd，记录与锁同样不跟随链接。

每次 record 在锁内重新读盘，与实例最后见过的原始记录比较。另一实例写入后，旧实例抛错并 blocked，不能覆盖当前未知结果。多实例不会自动协同接管；root 仍应只有一个网关命令 owner。`.public()`/`.blocked` 不自动刷新外部改动，发送前的 record 必须执行，不能把属性查询当作发送许可。

replace 前失败通常保留旧记录；父目录 fsync 失败可能已经留下新 pending，仍抛错且禁止实际发送。异常记录的内存 public 可能仍为上次成功快照，blocked 具有优先级。构造失败应由 root 仅禁创建，保留既有角色登录，不得吞错并建立空 journal。无 reset/delete/retry 接口。

这是单机本地未知保护。单条最新记录不能证明无限历史 request_id 均未使用；root 当前进程 ID 集合和当前 02 空槽校验仍需保留。listed 仅代表后续 Manager 02 内存旁证；此任务不证明 SQL 保存、崩溃后完整业务恢复或真实 05 兼容。

## 验证

`python3 -m unittest discover -s tests/unit -p test_character_creation_journal.py -v`：18 项通过。

`python3 -m unittest discover -s tests/unit -p 'test_manager_creation_command*.py' -v`：现有协调器及独审 32 项通过；本任务未修改协调器。

覆盖真实临时文件的独立快照/0600/schema；pending 重启不改盘；未知及未 listed 阻断；明确拒绝/取消/listed 终态；旧身份与字段变更拒绝；重复键/坏编码/超长/未知 schema；目标、目录、祖先与锁链接；FIFO 与硬链接；磁盘删除；双实例并发及过期实例覆盖；replace/文件 fsync/目录 fsync 注入故障；真实 ManagerCreationCommand 回调成功持久化先于假 writer，以及写入失败后命令终止且零 writer 调用。

首次运行四个失败均来自测试构造器预先索引非法 status、未抵达待测校验；改成构造有效快照后替换字段，18 项通过。未以此失败修改生产校验规则。

Root接线复核补充：flock改为LOCK_NB，其他进程持锁时立即拒绝并锁存实例，不让同步callback无限挂住整个网关。新增真实持锁测试，通过后再集成。
