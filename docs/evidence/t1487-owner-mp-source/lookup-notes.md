# 只读定位记录

1. 首次zsh使用docs/tasks/T1212*无匹配导致该rg未执行；T1212有效资料实际在docs/evidence/t1212-active-vital-mechanism。
2. tools/research_inventory.py旧常量临时路径/private/tmp/lrmm-growth.eTFN7n/ZoneServer.asm已不存在；两次rg及ls结果报缺ASM，未读取或生成替代内容。改查仓库已归档var/research-sources/ZoneServer及ZoneServer.asm，两者逐SHA匹配原常量。
3. 一次宽行号摘录落在不相关相邻函数，未用作结论或收录窗口；最终仅按精确地址提取12窗口。
4. 没有运行服务/EXE/SQL/网络/进程控制，没有读取system.dat、记住登录或凭据文件。以上仅文件定位错误；不冒称存在运行回归。
