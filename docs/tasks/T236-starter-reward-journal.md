# T236 — 首次奖励有限业务耐久 journal

2026-12-07；root 分派共同基线 `45b2936`，本任务没有运行 Git。独占交付 `gateway/starter_reward_journal.py`、`tests/unit/test_starter_reward_journal.py` 和本文。已读 README、CURRENT、CONTRACTS、T221、T233、T234、manifest/snapshot/AtomicJSONStore 和实际85/67/42/57 codec。真实 choice2 从未执行；1707120701 仍是已有专用空资产角色；T228 配置不是奖励生成样本。

## 接口及调用者责任

`StarterRewardJournal(fixed_program_path)` 只接受程序配置路径，父目录须事先存在且符合 T234 安全路径约束。构造只读取、严格验证数据文件；数据不存在才为空。sidecar lock 的创建/加固由 AtomicJSONStore 执行。不接受 HTTP path，不创建生产路径；root 将来提供固定路径和启动失败门禁。

- `prepare(request, baseline, manifest) -> (receipt, created)`：完整验证并同步保存 prepared。同ID且完整request/baseline/manifest完全相同只查询，created=false，零落盘；任何内容变化均拒绝。新ID只有在无墓碑、无存储故障、无本实例当前prepared且容量允许时才可预留。
- `mark_may_have_sent(request_id, rx_sequence) -> receipt`：仅本实例新建、仍prepared、epoch等于高水位的意图可执行一次。同步保存写前RX水位、may_have_sent和永久profile墓碑后才返回。重复mark拒绝，不能将幂等返回误解为再次允许write。此方法没有发送能力。
- `mark_not_sent(request_id, reason) -> receipt`：只对本实例prepared且从未mark的意图；reason仅guard_rejected/cancelled/closed/context_changed。原ID永久保留。
- `observe_validated(request_id, event) -> receipt`：只接受adapter已经验证归属、并已成功进入权威reducer的有限业务投影。journal再核结构、source epoch/generation、sequence严格递增以及写前RX水位。不能验证client/world/zone对象身份，不能替adapter声称验证已发生。
- `seal_source(request_id, reason) -> receipt`：封存当前源；reason仅entry_changed/disconnected/logout/send_failed/cancelled/timeout。封存后晚包、重复包、旧代包均拒绝，零追加。
- `record_postcondition(request_id, snapshot, stage) -> {receipt, comparison, recorded}`：stage仅destination_entry/reentry；调用T233完整比较。当前源须先seal，重启loaded源只能视为历史封存。incomplete返回比较但recorded=false，不写盘、不占首次完整stage、不公开新revision；首次完整match/mismatch同步保存，后续不能覆盖。同一操作最多保存完整前态和两个完整后态。
- `advance_epoch(epoch)`：同步单调推进高水位，相同值只查询，旧值拒绝。`epoch_high_water`只读。root未来在启动/login接线时使用这一值，模块不替连接分配epoch或伪造ctx。
- `get(request_id)` / `state()`：独立副本的公开收据，含存储故障、历史恢复态、动作门禁和墓碑。完整前态、67原文和观察细节仅写本地文件，不在收据暴露。

收据的`intent`精确为 `{epoch,request_id,profile,npc_key:'5:<id>',expected_resource:383,revision:<menu_revision>,baseline_digest}`。这是未来HTTP adapter在当前epoch门禁前比较旧ID原请求的有限envelope，不能当新发送授权；本模块没有HTTP比较入口或可写任意lookup。`operation_revision`为该操作最后成功耐久版本，`journal_revision`为最新成功全局版本；存储未成功返回时都不会提前公开。

实例内RLock串行化纯业务操作，独立实例依赖AtomicJSONStore的文件锁/CAS。网络Connection锁、无await的guard→writer.write间隔、HTTP waiter取消隔离、当前菜单/NPC范围/活性验证均不在本模块。

## 精确 schema 与容量

根对象精确为`{schema,profile,revision,epoch_high_water,tombstone,operations}`。schema固定`lrmm-starter-reward-journal-v1`，profile固定T233的`starter383-first-grant-v1`；counter均为严格整数而非bool，最大2^53-1。tombstone为空或唯一may_have_sent操作ID，根schema不接受多个已mark操作。

request精确为：

```text
{request_id:[A-Za-z0-9_-]{1,80}, epoch:positive-counter,
 entry_generation:positive-counter, menu_revision:positive-counter, choice:2,
 npc:{id:0..63, resource:383, map:'130', cell:[u8,u8]}}
```

request的epoch/generation必须等于完整baseline snapshot；NPC cell与menu revision作为原意图绑定保存，实际当前菜单与NPC是否一致仍由root adapter判断。没有账户、凭据、wire serial、任意原始世界或异常文本入口。

每条operation精确保存request、完整canonical baseline、完整manifest、最后revision、delivery、source、postcondition及固定`persistence:{state:'unverified'}`。baseline从完整六段输入重新生成再逐字段规范JSON比较；manifest由T233从全部嵌入配置重新推导，必须supported，不能只信digest。存档内每份postcondition从完整snapshot重新调用T233并逐字段比较；即使篡改者同时重算digest，错误checks或结果仍拒绝。内部一致性验证不等于来源认证，可信固定配置loader为root独立工作。

source精确为`{state,reason,write_sequence,last_sequence,events}`。events每项精确为`{epoch,entry_generation,sequence,kind,payload}`，kind是有限字符串85/67/42/57：

|kind|payload|
|---|---|
|85|`{slot:0..79,item:null 或完整八字段item}`；item含slot/item/count/option/option_level/duration/synergy/synergy_level，保留实际parser的u8/u16/u32域，slot必须相同。null表示clear；不伪造清除为占用物品。|
|67|`{record_hex,raw_hash,storage,slot,resource,variant}`；record_hex精确120B小写hex。PetView重新解析原文并核所有投影/hash，原storage0仅槽0..2，storage1仅0..19。|
|42|`{quest:u16,state:u8}`，保留所有合法任务域。|
|57|`{nickname:u16}`。|

最多256个request ID（包括not_sent），最多256条源观察，整个文件硬上限1MiB。完整manifest随每个意图保存，因此字节容量可能先于256ID到顶；没有承诺一定能容纳256个完整意图。任何容量到顶都不轮转、不删除、不遗忘ID。第257条合法源观察同步保存sealed/observation_overflow，保留原256条和last_sequence；若连封存也不能落盘，则锁存storage_unavailable。没有任意reason字符串可夹带认证或原包。

所有调用方数据先经严格native JSON、深度24、节点350000、容器1865、字符串1024、键长128上限；特定结构另有精确字段/数量/类型域。循环、tuple、非JSON对象、extra字段、bool冒充整数全部拒绝。T233对snapshot继续施加自身更严格上限。文件读写还受T234的严格重复JSON key、链接、权限、大小与非有限数约束。

## 恢复、不确定窗口与分轴

构造不发送、不开菜单、不修复数据文件、不固化恢复视图。loaded prepared的`stored_delivery`仍为prepared，公开有效delivery为not_sent/restart_before_write；旧ID不可再mark。无墓碑时不阻塞新的明确意图，但旧记录不会删除。loaded may_have_sent维持原delivery和墓碑，公开源为sealed/restart，不接受旧源观察；只可显式比较新的完整后态。

正常路径prepared→may_have_sent不可逆；mark后的发送异常、取消或未实际writer.write都不能改成not_sent。任何同步store.write异常（含BaseException、CAS、锁忙、写入、file fsync、replace、directory fsync、大小上限）锁存本实例fault，之后所有变更在调用store.write前拒绝。查询仍返回最后成功耐久证据与storage_fault。

特别是mark失败时，成功缓存/revision仍是旧值，但内存保守记uncertain_mark，公开有效delivery为may_have_sent/storage_unavailable、禁止profile重领。这不声称磁盘已成功提交：目录fsync失败时磁盘可能已出现may_have_sent；较早失败时磁盘可能仍prepared。实例不得自动重新构造当重试；真正崩溃后的处理仍依赖最后能读取的耐久记录，prepared只能只读恢复为not_sent，绝不自动发送。没有delete/reset/retry/repair接口，也不能抵御有目录修改权限的非协作进程回滚全部历史。

四轴保持独立：delivery仅描述写前边界；source仅描述有限观察/封存；postcondition仅T233完整可见目标比较；persistence永远unverified，revive永远unknown。源未知与reentry visible_targets_match可以同时存在，不伪造A6 ACK或补齐源观察。最新已保存完整stage匹配可解除业务动作锁，墓碑永不解除；完整mismatch则保守维持动作锁。incomplete不会覆盖已有完整结果。没有接受saved:true或外部自报verified的入口。

## 实际离线验证

测试仅使用TemporaryDirectory中的数据文件；67及目的奖励快照全部为T233的合成向量。没有读写现有var、配置、凭据、历史证据、旧目录、真实服务或进程。

- 首轮`python3 -B -m unittest discover -s tests/unit -p test_starter_reward_journal.py -v`：21项通过，随后补充public intent、封存/后态持久化失败、锁忙/文件消失3项。
- 最终`python3 -B -m unittest discover -s tests/unit -p 'test_starter_reward*.py' -v`：81项通过（含本任务24项、既有manifest14/snapshot24及共享工作树当时其他任务的configuration3/snapshot_adapter16）。这只是实际执行时的离线相关回归，不表示本任务拥有或集成其他任务文件。
- `python3 -B -m unittest discover -s tests/unit -p test_durable_json_store.py -v`：26项通过。

本任务覆盖同ID同意图零写查询、变更意图拒绝、完整baseline/manifest重算、精确类型/extra/循环、not_sent后新ID、永久墓碑、重复mark、恢复不可自动发送、旧源不可重放、source四种投影、序号/代际/封存、256源观察溢出、256ID独立schema/入口边界、1MiB写容量失败、epoch水位、首次完整后态不可覆盖、incomplete零落盘、match与mismatch分轴、输入输出隔离、公开intent、同步write返回前revision不可见、写/file-fsync/replace/dir-fsync故障、取消类异常、观察/封存/比较持久化失败、锁忙、文件消失、两实例CAS、同实例并发唯一mark、损坏/重复key/null/链接/篡改文件。

256ID测试明确使用独立schema与内存边界注入验证计数拒绝；并未伪称在生产1MiB文件里写入了256个完整意图。低容量故障测试只缩小测试实例底层max_bytes，生产构造没有自选容量参数。基础存储26项另覆盖文件锁及两实例并发写入唯一胜者等。

最终源码SHA256：

```text
2df05aee9f9ff8c759877c06e69d6a12b0bd08de05f6b03866378176032ccffd  gateway/starter_reward_journal.py
dc1a2e0086f205066e8f7b872b1c2a3e97130795182941c6624b7db7103ab611  tests/unit/test_starter_reward_journal.py
```

本交付没有API/UI/Standalone/dispatcher接线，没有网络、SQL、真实领取、正常重登或存档验收，不证明经济功能完整，不改变383 choice2禁用状态。生产路径、ctx归属、源事件适配、request/Connection锁、自然交接前封存、所有资产入口互斥、启动epoch接线、故障后world reducer继续和独立验收均由root后续完成。
