# T166 同 Manager 模板读取独立离线审查

状态：下列冻结工作树的有限独立复核通过，3 个确定复现缺陷均由 root 修复并独立复验；交付待 root 主验收。不是实际 HTTP、浏览器或实服模板验收。

## 范围与隔离

基线 `49792d8cbc696c7d83eaa90c2b85d7c6b3817483` 加 root 当前未提交的 T165 实现。已读 CURRENT、CONTRACTS 的 T156–T159 与模板约束、T159 原半帧问题、T165 接口说明，逐项审查 `client.py` 的 `selection_templates`/`_select_on_manager`/06 移交、`manager_template_request.py`、`character_selection_session.py`、standalone 新模板路由及两份原模板测试。

本任务只新增本报告与 `tests/unit/test_selection_templates_review.py`。未修改生产代码、其他测试、git 或配置；未读取账号配置或操作缓存。执行 Python 时设置 `PYTHONDONTWRITEBYTECODE=1`。全部身份为合成字符串；真实 Connection 仅接内存 StreamReader 与假 writer，真实 API 方法仅作内存函数调用。未开 socket、HTTP 服务、浏览器、游戏、SQL或操作运行中进程。没有调用 StandaloneBridge 的运行目录初始化。

## 确定复现与修复

### R1：HTTP 等待者取消把有效 lobby 永久标为 unavailable

初版 `read_character_templates` 在 HTTP coroutine 捕获 CancelledError 时发布 unavailable。底层 `ManagerTemplateRequest.get` 虽 shield 原 future、同 Manager 仍解析并缓存了 03，但会话状态不会再恢复 ready。后续模板和选角均拒绝，玩家只能取消合法连接。

独立测试 `test_http_waiter_cancellation_does_not_poison_completed_templates`：调用真实 route/session/client；确认仅一次 03 write，取消 HTTP waiter，再喂完整 03；底层结果已存在，公开状态在 100 个事件循环步后仍非 ready，初次 FAIL。

root 改为会话拥有 `_load_character_templates` task，HTTP 只 shield 等待；相同 loading 请求共享任务，任务完成向当前 context 发布结果，invalidate 取消拥有的任务。独立复验：HTTP 取消不取消底层读取、不重发 03，最终 ready 可读取缓存；多个等待者结果相互独立。

### R2：03 drain 阻塞时 close 不能及时终止选择循环

初版直接在选择循环中 await `manager.send`。内存 writer 的 drain 保持未完成时，即使 `client.close()` 已返回，循环仍停在 send，闭锁事件不能唤醒它，模板 future、选择与读取任务继续存活，直到 15 秒发送超时。

独立测试 `test_close_interrupts_template_send_blocked_in_drain`：真实 Connection 写入一次 03 后暂停 drain，调用 close，100 个事件循环步后 run 仍未完成，初次 FAIL。与 R1 首次总结果为 **0/2 PASS**，两个失败记录保留于本报告；不是服务器时序推测。

root 改为拥有独立 send task，与 closed 事件竞争，仍有 15 秒发送边界；finally 统一取消并 await 清理。复验 close 及时失败、取消模板 waiter/choose、停止 reader，未发送 06。另验直接取消 owner 后所有本测试新建 asyncio tasks 均已收敛，无残留任务。

### R3：load 已完成但 HTTP 尚未恢复时，旧请求仍返回成功

R1 修复后，`return deepcopy(await shield(task))` 缺少 await 后重验。完成回调在 load 发布 ready 与 shield HTTP coroutine 恢复之间替换 epoch/client/context，旧 HTTP 仍返回成功；新 lobby 本身未被覆盖。

`test_completed_load_invalidated_before_http_resume_cannot_return_success` 用 task done callback 确定插入这一调度间隙，首次 **12/13 PASS**，失败为预期 ValueError/CancelledError 未抛出。root 增加 shield 返回后的 request_lock 内 context、未提交 future 与 task 归属重验；最终该窗口拒绝旧请求。

## 最终验证

以下检查均由 T166 实际执行，未冒充 root 的全量验证：

| 检查 | 结果 |
| --- | --- |
| `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_selection_templates_review.py -v` | 16/16 PASS |
| 同上，`-p test_selection_templates.py` | 7/7 PASS |
| 同上，`-p test_character_selection_review.py` | 3/3 PASS |
| `git diff --check` | PASS |

独立 16 项覆盖：唯一实际流 reader；09 半帧期间请求 03；03 半帧期间提交选择；有模板缓存后 09 半帧原样移交真实 06 等待；多等待者/取消/防御性缓存；写锁排队时关闭与选择的写前重验；发送及响应超时；未知/畸形/重复 03 与09；03前后共享64条通知上限；旧结果、新lobby和HTTP完成窗口隔离；loading 与选择并发；关闭/取消中的全部内存任务清理。

超时检查把公开常量 `SELECTION_TEMPLATE_TIMEOUT_SECONDS` 临时 patch 为 0.01 秒，以验证实际超时和清理分支；未真实等待 15 秒。两个阶段分别有 15 秒边界，不能称为单个总共 15 秒的承诺。真实 06 移交测试的 `_open` 抛 ReachedZone 哨兵；只证明执行到该位置，未建立 Zone。

原 `test_selection_template_integration.py` 已审阅，其执行由 root 单独负责。独立测试使用轻量 FakeBridge 加真实 API 方法，不通过初始化桥接对象写运行目录。

## 确认的接口与边界

- POST `/api/characters/templates` 严格接受当前 `{epoch,selection_id}`；身份验证在锁内，loading 共享同一会话任务，缓存与结果均深拷贝。
- GameClient 在原 Manager 仅发一个只读 03；选择循环是唯一收包者；只有请求后的完整 03 与严格解析的09可消费，未知、重复或畸形响应失败关闭链路。
- 选择完成不取消仍拥有包头的 reader，移交到06循环；正常旧无03路径的 T159 回归继续通过。总09计数移交仍保留。
- HTTP 请求取消只撤销消费者；会话取消/关闭会撤销拥有的工作；旧成功或失败不能写入替换 lobby。失败 unavailable 不自动重发，loading/unavailable 不允许选角提交。
- 未新增05编码或玩家模板UI。当前结果只是基础模板读取，不代表创建门禁、槽位关联资产、名称过滤、27/28字节兼容或耐久创建完成。

限定范围内未发现仍阻塞离线验收的缺陷。真实 socket 反压、真实 HTTP 生命周期、浏览器 SSE/多标签、实际网络断线与服务端行为、实服长等待和资产/SQL均未验证。发送期间的接收处理可等待发送返回或其有界超时，不能据离线检查宣称所有网络故障都即时发现。

## 冻结指纹

SHA-256；复验时 HEAD 仍为上述基线。

| 文件 | SHA-256 |
| --- | --- |
| `gateway/client.py` | `6b4a5358de4e2dcea3aca7b5b09bb090ef0c81ead089abde9839e1caa038650e` |
| `gateway/manager_template_request.py` | `29eb2dbc5908bdfc7ba9b4c02f9d0b5992e98bb3f6a890059e204b805d4d29c1` |
| `gateway/character_selection_session.py` | `27c3b18b8629d1ec6703a73ad3b4b867ce8ab5cc427c16da4d057dfac6eef024` |
| `gateway/standalone.py` | `3a5d2b97b604c1e2c1bfcf3a8501f603e82fb7870f18d11c83c701c3de496332` |
| `tests/unit/test_selection_templates.py` | `44f4257fc342141b1c520ce29b92c49235630c5f199320920647d1ee128e0b11` |
| `tests/unit/test_selection_template_integration.py` | `1cea05107fe082bd0f60aaa7e3fa576566931a3fc0cf573b8a724569947344e1` |
| `tests/unit/test_selection_templates_review.py` | `e44487291fcfbac08081172b1f7fff6a93da8ca0732cb4da48913b820c74bcc4` |
