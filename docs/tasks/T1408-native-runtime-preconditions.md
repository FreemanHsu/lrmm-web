# T1408 · 原Windows运行前件增量核查

用户已恢复桌面并授权必要时自行解锁；本轮未使用解锁信息。Fusion窗口现可绑定，原生单键与鼠标可用；paste存在来宾剪贴板晚一拍，必须显式Ctrl+A/Ctrl+V并看实际命令再Enter，不能盲发多行。最初typeText未可靠进入来宾、单Shift_L工具拒绝；只开了自有PowerShell，未启动游戏。

fresh来宾IPv4 192.168.134.128/24，无MixMaster进程/相关TCP连接、无临时192.168.1.80地址。当前PowerShell非管理员。桌面LRMM1707快捷方式Target为WindowsPowerShell、WorkingDirectory为C:\LRMM1707-comparison，Large/Windowed均true。实际Large程序C:\lrmm1707\猎人mm客户端\MixMaster.exe SHA666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a，与研究原版同；比较目录另一EXE276850c0…不是实际Large目标，未运行。

play.ps1与testnet-full.ps1仅hash核同本地已存脚本；未运行。一次旧启动脚本定段读取含内嵌登录参数进入工具输出，已即时告知，未使用/复制到产物/提交；后续只取路径/flags/hash，不输出参数或配置正文，不读取system.dat。

本机首次ifconfig vmnet8假设错误原记录保留；fresh发现192.168.134.1实际位于bridge101。原四监听22005/21286/20167/20168均空；自有4466HTTP和4465SSH五loopback端口如部署。网页仍offline861/完整close860，与T1405 released一致。尚未启动native passive relay、guest映射或游戏；IP/端口/进程后续操作前仍需fresh核。下一合同T1410有限审查原客户端活动宠正常退出/重入样本，不能用本前件取代实际生命/保存证据。
