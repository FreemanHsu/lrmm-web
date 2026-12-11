# T1769 · 自有纯认证连接的取消清理

T1768原选角限制阻止采用第三次认证，符合原范围；同一限制用于清理却无法取消当前自有连接。新增`tests/browser/owned_auth_cancel.py:cancel_boundary`为纯证明函数，无网络或发送权限，输入沿原有有界脱敏认证读取器。

仅一个自有login HTTP200、原offline起点、连续最多六次epoch/retry、每轮原manager结果与完整认证包/阶段顺序、当前选角publication/计数/selection_id精确一致，且始终无manager6/zone/世界/业务，才返回cleanup_only。六次限额对应既有run_session失败上限。早期complete close观察缺失明确保留false，当前上一次实际close仍须匹配；不能授权选角、重登或资产操作。

原T1033选角采用函数不变，也不把取消证明加入其known边界。根接线沿既有正常页面disconnect、令牌、双写前及完整关闭验证；不重启服务，不修改产品游戏规则。原T1768五次认证脱敏元数据可回放，原选角仍拒；未知事件、世界/zone/manager6、重复/缺失包、边界/顺序、计数/选择/请求身份变异均拒。当前为离线证明，自动取消实际仍待下一自然失败边界，不为验收制造失败。

17项相关检查通过；T1770根接线有限检查证明取消记录独立、重复检查不重复登记、原选角仍拒；9个业务/资产/readiness函数AST未变。最新981纯认证零业务连续性和974保存前像明确连接，原实际失败不改。证据见[evidence/T1769](../evidence/t1769-owned-auth-cleanup/)。
