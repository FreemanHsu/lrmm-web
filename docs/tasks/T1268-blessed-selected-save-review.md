# T1268 · 1027/9003 固定所选保存有限只读审查

结论：最终冻结版本在本次范围未发现阻塞。只读检查及纯matcher反例，不执行wrapper的 `--check` / `--execute`，不导入root封装，不调用attest、凭据loader、console、网络、SQL、浏览器或游戏。未重审产品或重跑44项；未修改T1259树及任何共享实现，无提交。此结论不是实际保存已读。

最终 `var/t1265_selected_save.py` SHA为 `0d79a12d629a69da2a42cf43f378a524c5ee1d5d1c77bfe755d983cc04fc92dc`。初读PINS=None安全停止的草稿，之后仅按root通知核最终13项PINS，全部磁盘SHA核同。`var/t1268/review.py` 59项本地检查首轮通过；证据 `audit.json`、`review-01.log`，审查前后12个直接来源SHA一致。没有捏造失败日志。

- `var/t1260/selected_save_matcher.py` 的QUERY与T1237原固定SELECT只差1018→1027、9004→9003，query.sql/query-design逐字核同；SHA `f34f23c02b4c32cb13591786af438d9bf9102f02e85b11f05392855e0c76e694`。唯一owner1/order0/type0/BINARY arlen1707，物品域仅1027和9003；19列，LIMIT3是溢出哨兵，恰两行才接受。所有socket的所选行数、1027行数/总量及所选地址全部item计数仍核，不能提前WHERE筛目标槽而隐去额外行。无新schema探测、其它角色或多查询。
- matcher SHA `51f2ec9eb54e43468cdd9fde2b002ff1e4243448ce3d89993edf10c39411ddff`；expected固定完整八字段：袋0:13的1027×86，aux/duration全0；装备2:2的9003×1、option8/10、duration0、synergy194/25；GP4164079835。expected由唯一819 `root_failed_current`读取，与实际C3 expected_after、正常穿回映射及已保存期望相同。原三笔receipt/public、唯一HTTP200完整body/UUID和所有原包行引用逐一核同；局部模型序号不冒充真实write/SSE floor。
- 19列均要求真int，未知/缺/重/第三行、错误地址/计数/七物品字段/GP、bool/float/NULL/字符串均不能匹配。串号范围0..2^64−1、保持十进制文本，只作新读值，不与wire造前像或跨物品唯一性假设。59项中的SQL rows全是synthetic，未作为实际数据库结果。
- wrapper第19–38行在凭据前检查全部PIN、原failed精确原因/正常关闭/source稳定、独审83个true、根接受audit、源tar、旧lease released、当前源码与已审差异及完整expected。全部590个原执行源逐文件重算变化集合仅T1259 helper，恰等根audit reviewed_helper_changes；这不把当前helper当原执行helper，也不改原failed。根audit与`docs/evidence/t1261-root-acceptance/root-audit.json`字节SHA同。
- 第40–53行复用原owned attestation：deployment源码/缓存/HTTP、PID启动时间/cwd/loopback/noHTTPusers、当前offline完整字段；本wrapper再严格等原terminal并指定820/lastclose819完整login/manager/zone。该在线前件由root未来执行，本审只静态核路径和已保存原offline，不声称读取当前服务。前像、PID、source与时间记录进独占active lease；既有out/active/released任一存在即拒第二次尝试。
- 第56–74行仅一次`run_fixed_query(..., allowed_queries=(QUERY,))`，无业务POST或自动retry。私有transport只允许exact以SELECT开头、≤12KB单行query，沿原有fresh login-only console；已有shell则拒。一次mysql后正常exit回login才确认console_logged_out。异常只关闭所属socket，不向未知shell盲发exit；结果不匹配/异常不伪造成功。finally做结束attest；完整成功还需前后source、全部PIN、offline一致及正常console退出。正常退出且状态/来源稳定时可release即使字段不匹配，此时complete仍false，符合“完成观察不等于匹配”的边界。
- 凭据仅在所有本地/现场前件与lease写入后载入内存，继承echo-off握手，不放argv；wrapper仅记录异常类型，transport抑制异常stdout/stderr。保存字段是所选数字rows/serial与非秘密指纹，无原console或凭据正文。没有执行任何loader验证实际凭据。

有限边界：运行时现场/console正常退出、实际rows、前后稳定仍须root一次真实执行确认。本审不提供重查权限，不证明收益、完整数据库、崩溃保存或活动宠HP/MP回退已修复。原T1255实际报告始终failed；根有限接受与后续所选保存各自独立记录。产物冻结后停止，等待root。
