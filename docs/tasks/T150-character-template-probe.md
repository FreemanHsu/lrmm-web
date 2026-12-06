# T150 单次只读 Manager 模板 probe（离线准备完成）

2026-12-07；共享 checkout `/Users/jun/Repos/lrmm-web`；准备基线 HEAD `bc762f709e3a1995585f3e41b802e5f96d0335ff` 加 root 冻结的未提交 T148 `gateway/client.py`。仅新增本任务单、`tools/probe_character_templates.py`、`tests/unit/test_character_template_probe.py`。未提交，未改任何公共实现。

已阅读 T148 任务单、CONTRACTS T146、T146 任务单、GameClient.creation_templates 及其认证/关闭路径、T142 browser probe 安全证据与参数模式。准备阶段没有读取 config.local.json 或凭据、访问 18800/实服、运行 Chrome、读取原镜像、调用 SQL 或进行真实 03 查询。

## 执行边界

工具 import 只加载标准库，不导入 client/settings，不实例化网络对象。`--print-source-digest` 纯离线，只打印当前 `gateway/*.py` 加工具自身的逐文件 SHA-256 映射摘要；不得与执行参数混用。未授权参数、错误 digest、已有输出及不在仓库 var 内的路径都在任何网络之前拒绝，错误不回显参数。

实服操作由 root 审查后持独占 offline 账号 lease 执行，必须同时传入 `--exclusive-root-lease --read-only-templates --source-digest <精确当前摘要> --output <全新var子目录>`。标志仅记录 root 持锁声明，工具不声称自动获得跨进程锁。新输出目录保留已有结果；不会复用已有目录或跟随输出路径中的符号链接。

首个网络操作固定 `GET http://127.0.0.1:18800/api/state`，禁用 proxy 和 redirect，要求 mode standalone、phase offline、connected false、ready false、epoch 为整数。此后再验源码和 commit 稳定，才导入 GameClient 并执行一次 creation_templates。无 HTTP POST、配置 API、选角、zone、05/06、SQL 或自动重试。

实例 `_open` 守卫仅允许 `(login,22005,100)` 和 `(manager,21286,29)`，每角色最多开一次。每条连接 send 在原发送函数之前校验不可变 bytes、wrapped 标志、opcode、精确长度和一次性顺序：login `0a/15/1b`，manager `00/02/03`；02 与03必须精确单字节。失败尝试也占用发送位置，不重发；原 send 的锁内 guard 保留并叠加 client 未关闭条件。没有修改 Connection 或 GameClient 类级全局函数。

创建模板方法自身 finally 关闭，工具 finally 再关闭 client，且逐个关闭所有已取得的自有连接，即使前一个关闭出错仍继续。工具对 client.close 与并行逐连接等待分别设3秒边界，逐连接等待前同步撤销全部 writer。证据逐连接记录 close 返回与 writer.is_closing，同时要求客户端粘滞 `_close_wait_incomplete` 明确为 false，任何先前关闭不完整均不能因后续 close 返回而宣称成功。工具不登录、注销或关闭 HTTP gateway。结束后再次只读 GET，要求 gateway 仍是原 offline/epoch；再次核对逐文件源码 SHA 与 git HEAD。任一清理、源码/commit、epoch 或网关检查失败即失败，不重新发起账号操作。

## 证据白名单

报告仅保留 parser 的 template `{type,str,dex,aim,luck,points}`，character `{slot,type,level}`、角色 count/occupied_slots、固定阶段、已白名单 Manager 登录结果、role/direction/opcode/length 计数、关闭证明、offline/epoch 与源码/commit 指纹。模板保留03到达的记录顺序与 wire type；不排序、不预设 count 为4、不映射职业名称。角色列表也保持收到顺序。

不写 name、stats、pets、auth bytes、票据、配置、header、token、原始03、未知尾字节或其散列。失败仅固定工具 reason 或外部 exception type，不输出外部异常消息、traceback 或上下文。工具仅记录发送 metadata；原始认证与响应字节只在既有客户端内存中存在。

## 离线验证

`.venv/bin/python -B -m unittest discover -s tests/unit -p test_character_template_probe.py -v`：20项通过（所有连接、HTTP状态与返回数据均 synthetic）。

覆盖独立进程 import/digest 的 socket 审计阻断、无 client/settings 导入；参数无网络及不回显；摘要稳定与变更；fresh var 路径、已有目录、逃逸与符号链接拒绝；固定 loopback GET、空 proxy、redirect拒绝；所有非法 Manager opcode、02/03扩展payload、重复发送及错误端点在原发送/打开前拒绝；原 guard 保留；trace仅metadata；03类型/顺序保留、名单脱敏、错误值拒绝；模拟双层关闭、逐连接关闭兜底、挂起关闭限时与所有writer撤销、客户端粘滞关闭失败拒绝成功；首GET→单次client→末GET顺序、已有输出保持、初始非offline拒绝、前后源码/epoch漂移失败与异常消息脱敏。

仅运行本工具离线测试与语法/空白检查，未启动默认整仓回归或真实 probe。真实模板、Manager结果、角色实际count/slots、当前实服行为仍未验证。root 应在 T149/T150 审查与源码冻结后刷新摘要，再决定单次执行；工具磁盘摘要不证明后台 gateway 已加载哪个版本，但本工具不复用后台 GameClient，也不变更其会话。


Root实际验收：首轮d253c91收到02后排队09而严格退出；已完整关闭/HTTP offline4不变，报告t150-character-templates-live-01归档。经T153固定Manager20源窗证明09公会标记消息，root7e50d57修复后第二轮PASS：03四模板（type0..3、四属性4、points5），auth1/实际只发00/02/03各1，close完整、source稳定、HTTP前后offline4。报告t150-character-templates-live-02。无05/06/Zone/SQL，无创建或资产操作；两次操作权均释放。失败未重写为通过，第二次是新冻结版本的单次实验。T152独立实证复核另记。
