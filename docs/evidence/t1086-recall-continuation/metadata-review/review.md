# T1086 恢复 metadata 有限字节上限

建议给既有 `m.metadata` 增加仅关键字参数 `max_bytes=2*1024*1024`，默认行为不变；参数只接受真正 int、0<值≤16MiB。未来经过独立根审的执行封装显式传16MiB，runtime/lease记录并执行前严格核固定上限。超过仍失败，不自动扩大。保持现有offset、event id区间、类型白名单、bridge_ms时界、字段投影和原auth_progress全部不变。本轮只给临时建议代码 `proposed_metadata.py`，没有修改主库。

## 已核事实

- actual02原报告仍failed、actual_outcome=recall_confirmed；765唯一正常召回后唯一resync进入766，原metadata `size-offset>2MiB` 门失败；原ended_offline=false及cleanup_error均保留。
- cleanup02归档固定读取 `[740559485,748263676)`，7,704,191 bytes<16,777,216；只筛出25条phase/protocol/login_status，原auth_progress精确证明766/manager1/765完整close，之后唯一logout正常offline767。
- 该7,704,191是cleanup从authentication_journal_offset开始的较大固定窗口，不能冒称原resync失败瞬间的精确读窗；原report没有持久化当时recovery.offset/end。该窗口中recall_result event330之后共3,833,211 bytes，整个窗口的map_collision为6,827,910 bytes、snapshot为730,081 bytes。上限计数的是原日志所有字节，绝大多数并不是最终恢复metadata。
- cleanup01未attach的新browser导致mode null/零logout，与此字节门是两个不同失败；本建议不改其状态或归因。cleanup02已正常结束，当前无需恢复或重发任何操作。

## 小型离线探针

`probe.py`只读取以上已冻结7.7MB范围，复制到临时文件后测试原helper函数的单一参数化变体：默认2MiB拒绝；显式16MiB得到与归档25条metadata逐字段完全相等的输出；非法/bool/负数/无穷/超过16MiB上限拒绝；尾部不完整行仍沿原规则延后处理。临时完整日志副本已删除，只留字段数量/字节统计/SHA及结果。另直接抽取原auth_progress纯函数执行，结果与cleanup02归档proof完全相等。主库原件SHA前后不变，见 `probe.json`。

## 调用与边界

除helper签名外，只需未来根封装把明确固定的metadata_max_bytes传到两个既有调用点：make_session恢复state调用、T1084参数化自动cleanup watcher调用。不能只修改其中一个，否则同一字节上限仍可再次挡住另一条正常cleanup路径。默认调用仍2MiB；显式16MiB应由冻结源码/lease授权，执行前核等16MiB，报告记录实际start/end/bytes/limit。历史执行源码和旧失败报告保持原状。

本次建议直接使用现有bounded read。16MiB是固定小上限，未见必须引入流式缓存的证据。若后续确需流式，也必须先冻结end、验证总扫描bytes≤明确cap，并按原顺序只遍历这段；不能只给保留metadata大小设上限而无界扫描，也不能靠滚动丢弃旧auth/close行消除超界。本次不建议增加这层复杂度，更不修改共享网关日志或另建恢复栈。

无HTTP/SQL/实服/服务操作；任务树没有改动。交付后停止，可由root按现有流程归档工作树。
