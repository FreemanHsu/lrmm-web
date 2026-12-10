# T1118 根封装有限只读审查

结论：新业务派发/恢复链未见阻碍；有一项小型 lease 真类型收紧建议，尚未修改主库。actual execute 的 lease 身份条件接受 slot=2.0。before_offline_epoch 和 before_last_close 也沿 Python ==，建议改真 int/strict_equal。预算字段均已有 type is int，600秒间隔、UTC偏移、120秒启动窗口、runtime/部署/源hash绑定已核。该缺口不扩大角色或动作范围，但不符合明确真类型前像要求。候选最小补丁见 lease-types.patch，root自行应用/复验。

## 新派发与callback检查

flow.run各stage与wrapper许可表一致；fresh先独立认证归属再核完整历史/当前资产，confirmed只接受逐目标完整confirmed并精确等于当前收据，之后才切换revived/实际debit。MOVE仍是epoch+actors，不要求UI UUID；资源28、fallback119/108、最多12步、当前navigation重算及最后dispatch验证，已有approach pacing后fresh刷新可见NPC。OPEN/PAY UUID在dispatch真类型/canonical检查。PAY剥离UUID后严格等于完整20槽selection且再比bulk_before_confirm，CLOSE只完成后一次，resync只完整付款且关闭后一次，精确epoch body。

真实旧Base.guard在最后prewrite后将操作状态预留，OwnedSession.guard先armed=None、登记request、save再continue_；enter continue_即may-send，异常不回滚。未continue才恢复recovery等私有预留，仍留错误、停止业务，因此不会盲重发。新resync预留self.recovery及post_resync stage在真正派发前完成。当前ctx/完整资产变化由最后prewrite拒绝。

## cleanup和源漂移

复用原m.make_session/auth/normalclose，无新认证实现。失败清理只可采用已证明fresh/post_resync拥有权，不为通过资产比较放宽业务派发；非本人epoch/transport/身份不close。已close请求计数禁止再发。源码变动阻止业务；原OwnedSession对logout有源集合例外，但新wrapper/lease hash依然严格，若它们漂移将保守留下root_action_required而非越权清理。已知复用设计，不在本次扩改。

## 离线证据与限度

probe.py只AST提取实际build_session，以内存Base和既有真实纯fixture执行新prewrite；12项通过：正确move/open/pay/close/resync放行，改变move目标、13步、重复open/pay、20槽空位前像变化、float金额、已预约resync拒绝。另直接求值实际execute lease条件复现slot2.0接受。原认证栈未重测，不是HTTP/browser/实服结果。未调用runner.main/prepare/execute、loading.local、真实lease、socket、浏览器、服务、认证或进程检查；只读源和历史sanitize fixture，仅写本tmp目录。

探针命令：PYTHONDONTWRITEBYTECODE=1 python3 /private/tmp/t1118-root-envelope-review/probe.py

主库读取HEAD为bac42a48a725edd1509440d28980df47a3941f78；审查源码及产物SHA见SHA256.json。完成后停止，不改主库。
