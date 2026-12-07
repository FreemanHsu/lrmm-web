# T259 — root只读查询失败后的自有console恢复

共同代码ade5307；仅tools/inspect_reward_console.py与独立3项mock测试。T250-01第4条schema_u_hench_1的泛化错误不足判断具体阶段，前3条已正常退出；root继续持有唯一账号/console操作权，未发生任何其它执行者实服操作。

01仅连接固定mini console并发送一行空行，4秒/65536B界限，远程只输出prompt_kind及计数，未发SQL/凭据/命令，识别shell。02固定钉住失败报告及01报告SHA，重新核offline6/close5和shell，唯一发送exit并确认login，owned_shell_closed=true。所有网络原文只在远程内存，不输出到日志。不是停止服务或杀进程；未改变游戏数据。

两个执行时的源码版本与报告SHA逐一复算匹配并归档evidence/t259-reward-console-recovery-01；v1是只分类版，v2加入显式关闭模式。当前工具仅改清晰docstring，不冒充历史源码。原SQL失败报告保留为evidence/t250-starter-reward-save-01.json，不能从失败推导数据库资产变动。后续T260给SQL工具增加严格脱敏诊断，再执行只读检查。

3项离线测试通过：仅空行、完整shell后唯一exit并等待login、非shell提示绝不exit。该工具固定绑定本次第4条结构查询失败/最终offline6，不作为通用console接管器。其命令不是用户正常游戏入口。
