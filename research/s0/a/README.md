# A · 哪套数据真正参与运行

在仓库根执行 `python3 -B research/s0/a/inventory.py --full`。需 Python 3.11+ 与本机 e2fsprogs。全盘复算约 9.37 GB，省略参数仅检查大小并重算业务成员。默认与已存结果逐字比对，明确追加 --write 才更新清单。脚本只调用 debugfs 默认只读 ls/cat，按 inode 读中文文件，ELF 只拆节表。见 [输入与配置白名单](sources.json) 和 [逐文件清单](assets.tsv)。id 为 SNAP 绝对路径，分组以 myzone 的 **行序** 为准。

## 版本和职责

SNAP 是 LAB/server-test/run/root-read.raw，ext3 clean，debugfs stats 显示最后写入 2017-07-30，和 2026 年的操作盘分离。LAB/server-test/1707服务端实测.md 第 3、11–25、48 行记录原包 SHA、CentOS 5 / MySQL 5.0.95-log、12 月 1 日本机试验、2 日迁移及重启观察。档案记录的初始迁移盘摘要 62360aee… 与本文件用途、时间及格式均不同。没有查询迁移后的在线状态。配置版本串各自解释，不能当作同一构建号。

|SNAP /root/Desktop 顺序与相对 /root/mm2/server 的程序|静态与历史证据|可用结论|
|---|---|---|
|1 → lgs/LoginServer|lgs.cfg MYVERSION 3.85500，ftplist.cfg，Member、S_Data|登录入口 22005，32005 接管理服。认证细节不迁移|
|2 → gms/GameManagerServer|gms.cfg EXE_VERSION 2.04，zsgate.cfg，gamedata、S_Data、LogDB，LS_PORT 与上项配对|角色列表和选角入口 21286，30186 接区域注册。交叉参照 gateway/character_selection_session.py 与 docs/research/login-manager-rejection.md|
|3 → zs1/ZoneServer|zs.cfg GMS_NUM 21、GMS_PORT 30186，myzone.cfg，map，script|20167 进入世界。使用静态表、角色存档，另配置 Member、Web_Account 及 LogDB。LOGDB_ENABLE=false、USER_SAVE_FLAG=true，不能由开关推出已保存。参见 docs/research/core-save-and-rates.md A|

三者均 ELF32 i386 动态链接，符号表含 2599 / 3491 / 5343 个条目，仅前两者有 .debug_info。Zone 内还有 event.cfg 字面量，zs1 根未见此文件。事件是否由别处加载需在隔离副本记录打开路径，不能由字符串推断活动开启。MONEY_RATE 10000.0、ITEM_RATE 1000、CORE_RATE 100、EXP_RATE 100 是快照配置原值，EXP=false 另列，不直接换算成概率或现役倍率。ZC_MAXCLIENT=1200 不作容量承诺。

LAB/server-test/run/start-services.sh 以监听就绪串行放行，历史来宾 rc.local 调用，MySQL 随系统启动。start-zones.sh 把第 3 步换成 zones-a、zones-b，奇行 101、偶行 100，后者改为 20168。进程共享 zs1 程序、key、连接配置、地图和脚本链接，日志与地图列表分开。历史 inotify 确认去重 201 个实际打开文件与当时清单相同，未取得逐次日志来重新证明当前内容。SNAP 的 zs2 为空。

## 去重与边界

- 分母 370 个启动、程序、配置及区域资源文件。213 个核实其路径、内容或配置归组，125 个 Lua 仅核实文件，是否触发另查 [D](../d/README.md)。排除 27 个不在启动列表的 XMP、5 个波浪号备份。228 个 XMP 共 186 种摘要，201 个列入的文件共 164 种摘要，其中 13 组存在同内容多编号。仍按地图号关联门和 NPC。125 个脚本摘要各异。
- 同名目录不等同数据源。/var/lib/mysql 下 116 份表定义见 [B](../b/README.md)。/root/mm2/server/gamedata 有 49 个同名 frm，逐一 SHA 均不同，不能据此推断每张逻辑结构都不同。只以系统库路径为快照基准，禁止拼接副本。data 下 12 组 cfg 及一组 lua 年代目录另计，未由启动脚本选择。cypher 工具、密钥、连接密文、运行日志及玩家内容均排除在业务文件分母之外，不导出。核对真迁移输入需取得停写一致副本后复核数据库路径和版本。
