# T179 — 创建角色会话适配器

## 范围与状态

新增 `gateway/character_creation_session.py` 及专属离线单元测试。仅适配当前选角会话、纯请求构建器与 ManagerCreationCommand；没有 HTTP 路由、socket、SQL、配置读取、原资源读取、进程操作或真实创建。client/standalone/选角选择守卫由 root 接线。

## 接口与所有权

- `init_character_creation(creation_policy)` 在会话对象初始化时调用一次，路径由调用方固定提供；每个创建请求调用 `load_policy`，不能用请求输入或配置替代政策。
- `create_character(obj)` 在共享 `request_lock` 内检查当前未提交选角和 ready 的同会话03，以私有完整02/03构建意图，再同步调用 `client.queue_selection_creation(intent, on_change=..., guard=...)`。
- `guard()` 在实际写前检查同 owner/context/client/epoch/selection/future、模板对象及内容、角色列表。实际认证Manager所有权、唯一reader、05写入和后续02处理仍由 client 负责。
- on_change 只向当前 owner 发布 `creation_operation`，并将其加入当前 `character_selection` SSE。所有公开值深拷贝，旧回调不能投影新选角。
- HTTP只 shield 等待独立 `command.wait` task；HTTP取消不撤销命令。返回前再次持共享锁核验原context与owner。新02换代后旧HTTP明确拒绝，不能借旧结果选择新角色。
- `creation_blocks_selection(context)` 必须由正常选择入口在共享锁内调用。queued/pending/unknown，以及旧选角中已listed的创建成功都阻挡旧列表选择；已知name_taken/slot_occupied及未发送cancelled允许原列表选择。同Manager不能再次创建，由client及当前owner共同约束。
- `invalidate_character_creation()` 应在选角失效前调用。撤当前owner和operation，不取消reader、命令、HTTP等待或其他selection任务。root随后清空selection。

## 未明结果与重发限制

所有已入队 request_id 保留于会话对象进程生命周期内，普通logout/newlogin不调用初始化、不清记录。sent pending在失效时保存为unconfirmed；05成功但未得到匹配完整新02保留created_unverified/未listed。`creation_previous` 首个未知记录不被后续失效覆盖，任何新create均拒绝；新lobby既有角色选择不受该历史锁阻挡。已知拒绝和成功listed不会在失效时降级为未知。尚未发送的prepared取消不产生unknown锁，但其request_id仍已消费。

这是内存防重发措施，**不是磁盘耐久账本**；进程重启后不能依此证明旧创建可安全重试。05成功与02listed也不证明数据库已保存。真实发送、重登和独立持久化核对由root另验收。

## 离线验证

`python3 -m unittest discover -s tests/unit -p 'test_character_creation_session.py'`

14项通过：请求及false-bool拒绝、政策拒绝、固定路径、27字节意图、SSE快照隔离、单次意图、跨login重复ID、HTTP取消、写前模板变更、旧callback隔离、await后换代、prepared取消、pending未知跨login、created_unverified缺02、超时锁存、共享锁重验及已知拒绝不降级。

测试使用明确的合成政策validator seam及合成02/03，不把合成测试称为原政策或实服验收。

Root接线追加：固定RUNTIME journal在构造时恢复旧未知/水位，queued及实际mark_sending callback同步持久化；损坏只禁创建。原pure验证在queue前专用CreationNotSubmitted返回明确not_submitted，重复/旧身份/未知不能冒充未发。creation_last_result单独发布已列出旁证；新增root 6项全链临时文件与真实内存Connection测试通过。
