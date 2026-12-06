# T177 · 纯创建命令协调器独立有限审查

2026-12-07。root 指定基线 `5266a31` 加当前未提交 T176；审查工作目录 `/Users/jun/Repos/lrmm-web`。已读 `docs/CURRENT.md`、`docs/CONTRACTS.md` 的 T146/T148/T156–T174 创建相关契约、T176 任务单、`gateway/manager_creation_command.py`、`gateway/character_creation_intent.py`、相关单测与完整列表校验实现。

仅新增本任务单与 `tests/unit/test_manager_creation_command_review.py`。没有修改生产代码、其他测试、公共文档或 Git；没有网络/HTTP/实服、配置、原资源、进程或 SQL 操作。合成名称采用明确 validator seam，合成 02 是测试输入，不是生产策略、真实来源或新鲜列表证明。

## 审查结论

本次有限静态与离线测试未发现需修改生产实现的确定缺陷。结论仅覆盖纯协调器的身份、取消、结果与完整列表、callback 异常生命周期，不表示生产创建已接线、原 27B 已获实服兼容验证、角色持久化完成或整体功能通过。

- 严格 epoch/selection_id 及原 intent 对象身份在状态改变前检查。另一个 owner 的同字段意图，在 queued、awaiting_result、awaiting_list、completed 和关闭后都不能改写当前结果或终止当前等待。
- waiter 的取消不撤销发送资格、不取消共享私有 future；已完成但 waiter 尚未恢复的取消竞态也保留其他 waiter 可取得的结果。单协调器始终只接一个意图。
- 05=0 之后完整合法 02 才能置 listed；无序三槽列表可匹配目标，但目标之后的坏尾行仍拒绝整表。created_unverified/listed 不升级为 saved。
- callback 在明确拒绝、匹配列表完成和 close 时抛 CancelledError，均锁存 inactive/failed、结清 waiter 并向 owner 传播原异常；重复 close/timeout 不递归再发布。Future 返回值被拒绝且不悬挂命令。callback 捕获各重入入口的拒绝后，外层发送转换仍完整且只发生一次。

## 必须保留的接线边界

1. `wait()` 返回完成时快照，完成后 `close()` 不倒写该结果；独立测试明确观察到返回结果 active=true、当前 command.active=false。此为已声明接口行为，不是 owner 当前仍活跃的证据。HTTP await 后必须在共享请求锁内重新核当前 client/epoch/selection_id/phase/意图归属。
2. 05 不携带请求 ID。即使传入正确 intent，纯模块也无法分辨同一 Manager 中旧的协议响应。root 必须保证同 Manager 生命周期一个意图，不能新建协调器绕过，也不能把缓存 02 当随后真实响应。
3. owner 唯一 reader、实际写前守卫、02 请求来源、owner finally close、write/drain 故障、共享锁、恢复账本、真实拒绝/成功、重登与只读存档核对均不在本次通过证据内。此模块没有自动生命周期接线或重试能力。
4. 返回 Future/Task 的 callback 不符合同步 callback 契约；协调器会拒绝其返回值并结束自身。callback 自己已创建的异步工作仍由其 owner 负责清理，测试显式取消合成 Future。不能把异常处理理解为替调用方管理任意异步任务。

## 独立测试与验证

新增 8 项独立测试覆盖上述组合路径；没有改写原测试来迎合实现，也没有将公共架构尚未接线视为生产已经支持。

```sh
python3 -B -m unittest discover -s tests/unit -p test_manager_creation_command_review.py -v
PYTHONPATH=tests/unit python3 -B -m unittest test_manager_creation_command_review test_manager_creation_command test_character_creation_intent test_character_creation_intent_review test_character_creation_draft test_character_creation test_character_name_policy test_client_creation_templates
```

结果：独立 8/8 PASS；含 T176/intent/意图独审/draft/parser/name-policy/模板纯测试的相关回归 114/114 PASS。没有运行全仓、资源、浏览器或实服测试。审查交付后停止写入，后续公共接线与真实验收归 root。
