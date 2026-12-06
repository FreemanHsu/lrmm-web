# T176 · 有限纯 Manager 创建命令协调器

2026-12-07；root 分派基线 `5266a31`，共享 checkout `/Users/jun/Repos/lrmm-web`。只新增 `gateway/manager_creation_command.py`、`tests/unit/test_manager_creation_command.py` 与本任务单。没有修改 client/session/公共接口文档、Git、配置或生成缓存；没有 HTTP、网络、SQL、原源访问、实服连接、进程控制或真实 05 发送。

已读 CURRENT、CONTRACTS T171、原 intent/template coordinator、T171/T172、T143 创建研究及 T164 边界研究。原 27B 正文直接取自已有 `CharacterCreationIntent.payload`，未改编码。这里只为未来 root 唯一 Manager reader 提供纯内存协调；没有接入现有运行路径或授权创建。

## 接口与身份

`ManagerCreationCommand(epoch, selection_id, *, on_change=None)` 要求严格内建 int，epoch≥0、selection_id≥1。以下意图参数必须是 queue 接受的**同一对象**，不以相同 request_id 或相同 public 字典代替；所有身份参数再次严格校验。旧 epoch/id、bool/float/int 子类或另一意图均在任何状态改变之前抛 ValueError，不能毒化当前 future，包括 reader 的迟到调用。

|接口|语义|
|---|---|
|`queue(intent, epoch, selection_id)`|只接受严格 `CharacterCreationIntent` 且 prepared、上下文一致。首次接受后永久占用，不因成功、拒绝、取消、失败或超时恢复可用。创建私有 future，置 wake。|
|`payload`|只读原 27B bytes；尚未 queue 时为 None。该属性本身不构成发送许可。|
|`wake`|只读属性返回 asyncio.Event；供唯一 owner 等待。queue/close/失败唤醒，mark_sending 清除。|
|`mark_sending(intent, epoch, selection_id)`|同步、仅 queued 一次；调用原 intent.begin，然后进入 awaiting_result。owner 必须在实际 write 紧前完成全部真实上下文守卫并调用此方法。|
|`accept_result(body, intent, epoch, selection_id)`|仅 awaiting_result；委托原严格 05 parser/intent.observe。0 进入 awaiting_list、发布 created_unverified 但不完成 future；1/2 作为明确 name_taken/slot_occupied 完成。|
|`accept_list(rows, intent, epoch, selection_id)`|仅 awaiting_list；root 唯一 reader 将随后真实 02 经 entry.characters 解析的完整 rows 传入，模块调用 intent.observe_list 完整验证并核 slot/name/type。只有完整合法且匹配才能完成；空表、错身份或任何坏行均失败。|
|`await wait(intent, epoch, selection_id)`|通过 shield 等私有 future，每次返回独立深拷贝。HTTP waiter 取消或 wait_for 截止不取消 future、不重新 queue、不恢复发送资格。|
|`close()`|owner 断线、关闭或取消 finally 中调用。未 mark 为 cancelled，原 intent 仍 prepared；已 mark 调 finish_unconfirmed。future 正常完成为终止快照；重复 close 无动作。|
|`timeout()`|owner 的协议阶段截止，与 HTTP waiter 自己的超时不同。锁存终止并以 TimeoutError 完成私有 future；不安排时钟或重试。|
|`public()` / `active` / `pending` / `sent` / `needs_list`|独立快照或只读属性；future 和 intent 不公开。public 增加 phase/sent/active，不能通过修改返回字典改变内部模型。|

正常顺序：idle → queued → awaiting_result → awaiting_list → completed；明确拒绝从 awaiting_result 直接 completed。`active` 表示本 owner 尚未关闭/失败，不表示允许再发；已 completed 时仍永久不能 queue。等待结果是完成时快照，不能作为 await 后的活 Manager/session 校验。

## 错误、发布和取消

- 身份当前时，提前/重复发送、提前/重复结果、未知/畸形 05、提前/坏/不匹配 02 均 fail closed：inactive，唤醒 owner，结清私有 future 并同步向调用者抛异常。原 intent 处于 pending 则 finish_unconfirmed；迟到响应不能改回成功。已经正常完成的结果保留，重复响应仍向 owner 抛错并关闭本协调器。
- 05=0 已是原 intent 的 created_unverified 终态。其后取消、超时或错误列表调用 finish_unconfirmed 也不会倒写原终态；保留 created_unverified 与已观察 listed 值，并用 phase=closed/failed 区分未正常完成。正常完成亦永远不输出 saved；匹配列表只证明 Manager 内存旁证，不证明 SQL 耐久性、全部属性、外观或初始资产。
- `on_change(snapshot)` 是 root 可提供的同步发布回调，接收独立快照。queue、mark、已知 05、有效 02、close 和协议失败发布状态。异步函数或返回 awaitable 被拒绝，不重入协调器。回调抛 Exception/CancelledError 时立即终止并结清 future，同步传播给 owner，不递归调用出错回调；owner 可在捕获后读取 public 的失败状态。若原协议错误已经结清 future，随后失败状态回调也抛错，则 waiter 保留原协议异常、owner 收到发布异常，两者均不悬挂。
- 不自动捕获外部 owner task 的取消；root 必须 `finally: command.close()`。这里只保护 HTTP waiter，不能替代 Manager reader 生命周期清理。future 的 done callback 消费无人等待的异常，实际 await 仍收到同一异常。
- 外部若调用原 intent 的状态方法导致状态偏离本协调器快照，会在下一次发送/接收入口被拒绝；root 应把原意图的状态写入职责交给本对象。

## root 接线边界

每个实际 Manager 生命周期只创建并使用一个本协调器。05 没有 request_id 回显，模块无法识别同连接中的旧协议结果；同一对象拒绝二次意图是必要约束，不能换一个协调器复用旧 Manager 绕过。即使明确 1/2 拒绝，重试也由 root 安排新的 Manager/新的 lobby，并遵守全局意图与恢复规则。

root 仍须共享请求锁、单在途管理、当前 client/phase/desired/epoch/selection_id/draft/03/02 空槽核验、临发送关联资产检查与授权；在真实 write 前以及 HTTP await 后重验 owner。mark_sending 本身不写 socket；即使随后 write/drain 失败，也保守视为可能提交并 close，不重发。

只有 root 的唯一 reader 读取 socket。05=0 后 root 负责受守卫的真实 02 请求及对应新响应，按 entry.characters 完整解析后调用 accept_list；此模块不生成 02、不读取网络、不合成列表，也无法证明调用者提供的是刚收到而非缓存的 rows。root 必须绑定同连接和正确序列，并在失败/未知时结束该 owner。这里不代替恢复账本、只读新存档核验或真实创建验收。

## 有限离线验证

测试只使用合成模板、角色行、05 正文及明确名称 validator seam，不加载或伪造生产 policy 资产。覆盖严格身份、27B payload、wake/phase 顺序、05=0 等待、两个明确拒绝、253 个未知码与畸形包、整表坏尾行、slot/name/type 错配、旧 context/同字段异对象隔离、双发送/重复响应、永久单次、HTTP shield/超时、多 waiter、owner 取消 finally、close/owner 截止、深拷贝、同步回调异常/取消/异步误用与重入。

```sh
python3 -B -m unittest discover -s tests/unit -p test_manager_creation_command.py -v
PYTHONPATH=tests/unit python3 -B -m unittest test_manager_creation_command test_character_creation_intent test_character_creation_intent_review test_character_creation_draft test_character_creation test_character_name_policy test_client_creation_templates
```

最终本任务 24/24 PASS；相关纯回归 106/106 PASS。未跑全仓、资源、浏览器或任何实服验收。交付后停止写入，等待 root 最终接线与验收。
