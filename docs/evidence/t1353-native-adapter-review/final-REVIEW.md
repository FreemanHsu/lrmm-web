# T1353 · 最终接入接口审查附录

本轮只读主树候选 native_capture.py、bridge.py 的显式入口、T1350合同及已修两native模块；新原件独立保存在 final-*，不覆盖初报告/T1351反例。无实际socket/监听/VM/凭据/私有配置/服务操作。

## 已确认并修复的关闭互等

原候选 native_capture.serve 先await server.wait_closed，再cancel/join连接handler。当前Python3.14.4标准库的Server.wait_closed等待listener已close且全部客户端已断开；旧顺序会等待仍由handler持有的client，而handler要到wait_closed返回后才取消，形成互等。

final-probe.py用实际两模块和假stream，假Server精确模拟标准库等待客户端关闭语义；正常取消serve后原候选停在server.wait_closed，双reader未cancel。原final-probe-01.json保留blocked=true；测试仅为回收自身任务，随后人为释放假Server，明确不当作产品正常完成。

root调整为停止accept→逐listener close隔离异常→cancel/join handler及拒绝清理→并行有界server.wait_closed，并记listener失败计数。相同probe修后final-probe-02.json：blocked=false、没有测试侧释放、双writer关闭、最终日志写入、无剩余task。该修后反例通过，不重跑root整套62项。

## 拒绝连接回调的异常边界

原候选 accepted 在拒绝peer时直接writer.close，没有try；close抛出会逃到asyncio默认callback错误处理，且跳过安排有界wait_closed。final-reject-01.json仅用合成异常确认异常类型/消息逃逸，不包含真实凭据或任何真实流。

建议这次立即close同样隔离固定异常，仍安排已受上限约束的close_unrelayed。peername读取/形状异常应归入固定拒绝，不输出原异常；不得因peer读取失败继续建立loopback上游。后续修后结果另存02，不能改原01。

## 显式空路径不能退到可注入默认入口

原 bridge.__main__ 判定为 `if args.observe_vitals:`。`--observe-vitals ''` 解析结果是空串，选中默认main，反而创建HTTP与可注入旧Bridge。正常有效路径不受影响，但显式被动模式不应因未赋值shell路径而变成旧模式。

final-cli-probe.py仅编译/求值该if条件AST，不执行bridge/import副作用/main/asyncio.run。原final-cli-01.json确认None与空串都选默认。最小修为按是否提供参数判断（is not None），并拒绝空路径；缺参数才允许原默认模式。固定错误不得触发默认fallback。修后另存02。

## 其余有限结论与限制

静态路径已隔离Bridge/Session/HTTP，四固定私有VM listener与loopback映射从旧PORTS传入；被动模块不读account/local_config，Zone每连接新observer，Login/Manager OpaqueObserver不解码。原观测竞态修后同步feed位于write成功与await drain之间，成功计数仍在drain后；T1352事件构造异常已纳入固定失败边界，不能外泄解析器异常。

CaptureJournal独占0600、16MiB界与4KiB尾摘要预留；事件来自固定元数据/已过滤observer，无未知RX/TX正文。上限/写错停止记录而不主动中断已接受原流；部分写行或最终写失败可能损失证据，不能声称崩溃耐久。64总连接/16活动/16拒绝等待任务是明确接入限额，超额立即拒绝，不称全部连接均已wait_closed。

未重复全套测试、未检验实际端口或Windows采集。同步文件IO/emit卡死无硬时间保证，非协作await吞取消仍可能超出wait_for界限；原退出TX语义、SQL保存确认与活动宠生命债未解决。当前是有限源码/无socket反例审查，不是部署许可或真实采集。

最终有限结论：已识别三项均已修复；本范围没有剩余阻塞。final-probe-02 保留关闭顺序通过；final-reject-02 确认异常不逃出、wait_closed已尝试、无哨兵日志；final-cli-02 确认显式空串不落default，另静态核CLI在运行分支前用strip校验空白并parser.error固定拒绝。本轮未执行bridge CLI或任何listener。root报告64项通过仅作为其检查记录，本审计未机械重跑。

最终源指纹见final-source-sha256.json。已完成并停止；后续实际前检/启动仅root负责，不继续扩边界。

最终关键源码SHA：

- `gateway/native_capture.py`：`ab7f4860023c55d8058a7778503219d52e9950b30a16f09b656ae2c29a437c24`
- `gateway/bridge.py`：`58d8e5079c37415cd34e5d57caea86201f2a06cfa4d307519a9c1daeb4f0244b`
- `gateway/native_passive_relay.py`：`85b312719411a11e2e4186d6712ff21dd8409cd3af7d7441afb1b954f5adf87a`
- `gateway/native_vitals_observer.py`：`703d15214adebd62c73360c8f984935430b20f5e86e491dafb343d0646d19209`
- `docs/tasks/T1350-native-passive-root-integration.md`：`756aa80e29752595e56566c36bdcafa8cb175845ce08dcd063ac39583861359e`
- `tests/unit/test_native_capture.py`：`5e4cca58f23466e1ff13eaef2cf074c7b75bd570c1e1a56694f49be387f3f876`
