# T1768 · 纯认证失败与独立正常取消

从offline975发起一次自有login HTTP200；976、977 manager结果0，978结果1。原选角检查因连续重试超过两次而拒绝，随后清理也因缺少每个早期complete close观察被拒，原report保持failed_cleanup、normal_close_verified=false。未选角，原zone捕获为空，622执行源/2opaque逐字核同。

根只读确认进程、源、缓存、HTTP及无他人使用后，认证自身已因选择超时经过979到980；无manager6或zone。首次取消缺本机X-Bridge-Token，HTTP403在业务派发前被拒；第二次沿正常页面配置令牌流程，仅发送当前epoch/selection_id的cancel，HTTP200，完整close980/login+manager、offline981。令牌仅内存使用，不在报告、日志或提交中。

根审重新核所有脱敏认证元数据、原报告/执行归档、零zone/零业务及fresh运行现场后释放981。早期完整close观察仍缺，当前正常关闭单独成立；原失败不被改写，不声称新角色资产或保存验收。974仍最新游戏前像。

[原证与根审](../evidence/t1768-owned-auth-cancel/)。T1769后续修复仅取消清理，不放宽选角资格。
