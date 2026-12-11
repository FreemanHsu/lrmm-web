# T1739 最后增量：真实 UTC 租约余量

根仅在原recall执行elapsed<150000门后增加一条 `expires_at_utc - now(UTC) >= 150 seconds`。逐字移除该唯一新行即得到先前已审SHA `d1bccfe06566a7ca5cabe985ac19b570a4a292f942b16531b5208f31f00b8353`；其余代码未变，ROOT_REVIEWED仍False。新增门位于认证/logout分支返回之后，因此不限制正常cleanup。

AST只提取该实际require行，固定纯内存UTC时钟验证：149.999秒拒绝，150秒与150.001秒接受。原执行150秒门、单次recall、300秒总预算与cleanup均保留。此前报告指出的UTC余量缺口已闭合，本次有限范围无剩余确定阻断；仍须root独占冻结/启用/真实前像验收，未产生现场通过结论。

最终所审wrapper SHA256：`d58fbc04fd9f0b9dc52c27aac90c1dae9fa3359f22d4a164b2265a3738adfc28`。

原REVIEW/旧checks/source manifest保留。增量证据见 `lease-margin.diff`、`lease-margin-checks.json`、`lease-margin-check01.log`。本增量未import或执行wrapper；一个附带只读路径glob因无匹配返回zsh错误，不影响源码读取或三边界检查，未访问现场。
