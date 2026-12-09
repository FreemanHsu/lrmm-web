# T1041 host 独立只读审查 · 2026-12-10

结论：初审识别三处有限边界问题，root 已修复；修后三处及真实 MRO/A7 路由复验通过。
当前所审快照未发现新的阻塞项。本结论只涵盖下列静态审查与离线探针，不替代 root 的
正常页面、运行入口及实服验收。

审查对象：主库未提交 `gateway/quest_handoff_session.py`、`gateway/standalone.py` diff、
`tests/unit/test_quest_handoff_session.py`，依据 T1041 权威合同。journal 使用 T1042 工作树
`da759cb81abef9a6b14bf244b13196c0f81fd4a4`，没有修改或复制为第二份产品实现。
本 agent 没有修改主库、实服、数据库、共享缓存或服务；探针和报告仅写入独占 tmp。

## 初审问题与修后结果

### 1. 写前共享门禁与入口不一致（已修复）

原 `_handoff_snapshot()` 仅通过祖先 `check_shop_purchase_idle`、storage 和 learning
链复核，跳过了 `StandaloneBridge.check_shop_idle()` 追加的跨业务门禁。除
pet_synthesis 外，静态类链还缺少 hero_revival 和 return_scroll。

初始实际 StandaloneBridge + 真 Connection 写锁探针在 handoff 预约后、实际 guard 前
将 `pet_synthesis_flow.uncertain=True`，旧代码仍产生一帧 A6 并返回 may_have_sent。
这是明确的写前复核缺口；探针只注入竞争状态，不声称重演了实服上的并发资产操作。
原入口自身会调用完整 `check_shop_idle()`，因此仅测入口或替换祖先门禁的精简 Host
无法发现该差异。旧 candidate view 也可能在此类其它业务状态下提供候选。

修复位置：`gateway/quest_handoff_session.py:170`，在精确 own-permit 作用域内直接
调用 `self.check_shop_idle()`。permit 在 finally 中恢复，busy 不会豁免其它操作。
修后在预约后逐项注入下列九个 gate 拒绝，全部在实际 Connection guard 处得到
not_sent、零帧：pet_synthesis、hero_revival、return_scroll、pet_target、pet_positive、
pet_summon、pet_revive、starter_reward、storage。正常本意图仍能实际走过全链并发送一次。

### 2. 候选 revision 耗尽后再次开放（已修复）

旧代码在 `_handoff_revision=SAFE_INTEGER` 且 fingerprint 改变时，仅当次清空 bindings，
随后记下新 fingerprint；第二次读取相同状态不再经过耗尽分支，于是重新公开候选，
仍使用相同最大 revision。初始探针结果为 available=[false,true]，两次 revision 都为
9007199254740991。属于低概率计数边界，但违反候选代次不复用的约定。

修复位置：`gateway/quest_handoff_session.py:256`，新增 `_handoff_revision_exhausted`
锁存并在所有 view 中撤销候选。修后三次连续读取均 unavailable。该锁存不因普通
entry reset 被清除；只能通过新实例重新建立独立候选上下文。

### 3. 对话预约失败后的 journal.finish 异常没有 host 封存（已修复）

在 journal.prepare 已成功、flow.request 失败后，旧 catch 直接调用 journal.finish。
若 finish 再抛 OSError，会跳过后续处理。初始方法级异常探针得到悬空
pending/prepared 记录、blocks_actions=false；由于该首轮 mock 没有模拟 journal
自身 faulted，亦得到 storage_fault=false/available=true。此首轮结果是方法级
fault 隔离盲点，不能说已在旧代码下复现真实磁盘失效全部投影。

修复位置：`gateway/quest_handoff_session.py:376`，单独捕获终态持久失败，锁存
host storage fault，并把已知尚无发送任务/guard的该记录内存封为
not_sent/unconfirmed/storage_fault=true；仅清本 ID 的预约。

修后新增真实 store 层探针：第一次 `_store.write` 正常耐久 prepare，第二次
reservation_failed 终态写抛 OSError，真实 journal._commit 锁存 faulted。验证
journal.faulted=true、公开 storage_fault=true、available=false、零帧、无遗留
DialogSession.pending；记录为 not_sent/unconfirmed/may_have_sent=false。
这里零发送是发送任务尚未创建的事实，不能沿用实际 mark 故障的 may_have_sent 语义。

## 实际类链与生命周期审查

- 实际 MRO 中 QuestHandoffSession 位于 QuestActionSession 之前；初始化、entry reset、
  invalidate、shop-purchase gate 均沿旧 cooperative super 链；check_skill_idle 在
  StandaloneBridge 后进入新模块，再进入原技能族。没有发现第二套业务实现绕过原链。
- `/api/quests/tree-handoff` 入口直接调用独立 action；规范六字段和同 ID 完整 envelope
  查重位于当前可信角色绑定之后、当前候选门之前。普通 NPC251 完成态 open 保护仍在。
- A7 在 `StandaloneBridge.on_packet` 中先交专属 route，再有条件进入 generic.receive；
  初始实际 dispatcher 探针确认一帧请求→精确 reply_observed，通用 dialog 始终为 null。
  原同NPC choice1 pending 被本地 close 保留，写前/错NPC不能消费。
- root 增加 non-online、logout、session retry、transition、NPC replacement/remove 的
  旧源封存；旧 callback 的 current/owned 检查只允许恢复捕获的连接，不接管新 world。
- 实际 mark 在 Connection 写锁内同步完成：复核、耐久 mark、纯模型 marker、返回 guard；
  期间没有 await/emit，随后唯一 transport write。当前主库真实路径探针验证了这一入口。
- 公共状态分开 blocks_actions 和 prevents_repeat。新 entry 恢复一般业务但保留同角色
  may_have_sent 历史；不同角色由 host 内部 client.character/原66一致性筛选。
- marker/finish 存储故障的同版本保守覆盖仍保留；已观察 reply/unexpected 不被晚 drain
  错误降级；隐藏 count/write/persistence 三字段没有被推断为已验证。

## 验证材料及复现

所有执行均 `PYTHONDONTWRITEBYTECODE=1`；没有启动 HTTP/SSE、网络连接、浏览器或服务。
复用现有历史 entry fixture 和合成 writer，runtime/地图仅在独立 TemporaryDirectory。
实际017资源/实服身份不是本探针的证据：探针在已完成离线 entry 的同一 world 上
设置017和251对象，以检查 host 代码、门禁与 A7 分派。

- `/private/tmp/t1041-host-review/probe.py`：初始观察探针，旧缺陷结果完整保留于
  `probe-first.log`、`probe-results.json`。不要覆盖这些原结果。
- `/private/tmp/t1041-host-review/probe-followup.py`：修后可复用断言探针，12项全部通过。
  日志 `probe-followup-first.log`，结构结果 `probe-followup-results.json`。
- 当前20项 `test_quest_handoff_session` 单测通过；日志 `unit-host-after-fix.log`。
  此单测仍是精简 Host，不能单独代表实际 StandaloneBridge MRO；上述探针补上该层。
- `git diff --check -- gateway/standalone.py` 通过。未运行默认全套或重跑无关资源检查。

复验命令（输出到新文件保留原结果）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1041-host-review/probe-followup.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway:/Users/jun/.codex/worktrees/t1042/lrmm-web/gateway python3 -m unittest test_quest_handoff_session -v
```

12项探针起止三文件 SHA256 均稳定：

|文件|SHA256|
|---|---|
|gateway/quest_handoff_session.py|ed17b0b5cd194e97ebbf6160684264e1c0e1b5e84e7918dcb25e6503eec7c977|
|gateway/standalone.py|bd759d46fab32498ceb9c246ecf12628b86eed86c9e9d8953d858c4baa60d77d|
|tests/unit/test_quest_handoff_session.py|4b742c6115de0a721e1556a26814f705af90714f6a51605e5aa75867331cb475|

root 随后继续公共接线，新增/修改其它文件属于 root 工作；此报告不是对那些新变更的审查。
建议将三项回归和真实全链探针纳入 root 的有限集成测试，而不是只复用现有精简 Host。
