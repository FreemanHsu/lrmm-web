# T081 · 当前Login/Manager镜像
主独占控制台只读租约；游戏HTTP88943/9afa807 offline epoch6，其他agent仅离线T080。仅读取正在运行LoginServer/GameManagerServer的/proc/PID/exe SHA，对照T076固定源；不读内存/会话票据/账户数据，不发登录，不改库或重启。工具check_login_context.py及现有安全控制台helper的固定login_fingerprint分支；输出var/t081-login-context.json，结束退出login并释放。

主验PASS：LoginServer2248/GameManagerServer2262运行exe均匹配T076哈希；console_logged_out=true，控制台租约释放。首次pidof分支未匹配完整两进程，未生成通过报告；改用/proc/exe basename白名单后通过，未据此认定服务不存在。证据docs/evidence/t081-login-context.json。
