# 猎人 MM Web · 客户端十一联合包操作手册

**[试玩前请读](PLAY.md) · 斜线不能私聊**　请点击好友的“私聊”，核实频道和收件人再发送。rc7 不识别旧斜线密语。在“附近”输入 `/角色名 消息` 或 `/w 角色名 消息` 时，同图附近玩家可读到整条内容。本版三端实测见 [150](matrix/runs/20261223-150-announce.json)。本轮确认保留明确频道规则，旧斜线命令延期。分发目录另附同内容的 PLAY.md，与 tar 并列，程序包不变。

适用本机受控试玩候选 rc7。服务端运行平台为 Apple Silicon macOS，依赖 PostgreSQL 17，浏览器兼容性单独验收。默认只开放本机回环。新世界从零开始，不导入 1707。此处只说明操作和验收标准，实际状态见[验收记录](../../../server/acceptance/CLIENT-11.md)。

## 换版、恢复与浏览器缓存

同一地址曾运行其他版本时，先让玩家保存下线并关闭全部旧标签页。新版本和撤回演练优先使用各自独立的浏览器配置。在原配置复用地址时，先关闭该站点所有页面并清理对应的 HTTP 缓存，再打开新页。不要删除游戏存档。按本手册核对程序与文件清单，并在浏览器网络面板确认关键脚本来自当前安装。遇到版本提示、画面异常或资产不符，停止写入，保留记录，核对服务版本及原操作回执。

首页禁止缓存。旧安装可能已有同址静态脚本缓存，仅更新首页不能保证子资源同步换版。rc7 标准解包后 050 热重载重新传输了四份地图资源，详见[同机性能报告](performance.md)。S9-A 用独立副本验证内容切换，未覆盖任意静态网页脚本的同址替换。

## 包与重建

|对象|SHA-256|
|---|---|
|lrmm-client11-macos-arm64.tar，893880320 字节|`ed1aef3cc8fb8f04f8d2ca31fd0ab633a1310d5d8c6b974fbd65cfc13cdcc990`|
|包内 SHA256SUMS，563 项|`06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d`|
|lrmm|`ffc5d6abff7d4b3b3f08439cfdc920435c58096c3625a377889f0750adfff07a`|

交付目录 `/Users/jun/Documents/lrmm/client-11-rc7/`。外层 SHA256SUMS 核 tar，包内同名文件核候选内容。开发树使用本地已授权自研版缓存，按 [MAIN](../../../server/acceptance/v010/MAIN.md) 核 926 项及跟踪文件，准备隔离 Go 离线依赖。重建时使用十一分支完整版本 22d0b0a1，含 rc7 发布摘要、分发工具和同版 PLAY.md。运行代码源自 f4f0ef4c，该较早提交的打包摘要仍指向 rc6。构建使用 Go 1.27.4、Python 3.14.4。项目根执行，两个输出目录必须全新。

```sh
set -eu
umask 077
server/contentctl check
server/deploy/package "$PWD/var/rebuild11"
python3 -B -m server.acceptance.client11.distribute "$PWD/var/rebuild11" "$PWD/var/dist11"
cp docs/evidence/client-phase-11/PLAY.md var/dist11/PLAY.md
cmp docs/evidence/client-phase-11/PLAY.md var/dist11/PLAY.md
test "$(shasum -a 256 var/dist11/lrmm-client11-macos-arm64.tar | cut -d ' ' -f1)" = "ed1aef3cc8fb8f04f8d2ca31fd0ab633a1310d5d8c6b974fbd65cfc13cdcc990"
```

打包器只写清单与逐项核过的包文件。12 月 22 日从相同运行代码独立构建两次，内层清单和外层 tar 逐字节相同。12 月 23 日又按本手册在新目录重建，tar、外层清单和 PLAY.md 与分发件逐字节一致。相对 rc6 只修改同源 POST 的来源策略，服务端程序未变。没有开发库、PG 数据、密钥、账号、预置存档或 D 实验内容。清单摘要固定后若任何一项变化须另立版本、重新评估受影响的验收。

## 首次安装

独立短路径，绝对路径最长 55 字节，目录及父目录不得允许组或其他人写入。应先核游戏和管理端口空闲，遇到冲突即保留在用服务。以下命令只用于新空世界，恢复目标用后文流程。PG 17 工具路径按实机选定。

```sh
set -eu
umask 077
cd /Users/jun/Documents/lrmm/client-11-rc7
test "$(shasum -a 256 lrmm-client11-macos-arm64.tar | cut -d ' ' -f1)" = "ed1aef3cc8fb8f04f8d2ca31fd0ab633a1310d5d8c6b974fbd65cfc13cdcc990"
shasum -a 256 -c SHA256SUMS
dst="$HOME/lrmm11"
mkdir -m 700 "$dst"
tar -xf lrmm-client11-macos-arm64.tar -C "$dst"
cd "$dst"
test "$(shasum -a 256 SHA256SUMS | cut -d ' ' -f1)" = "06e3cc0a9e160bbb7bb17701ee87aa045ebb68711f556fea06ea37e71320773d"
shasum -a 256 -c SHA256SUMS
./prepare /opt/homebrew/opt/postgresql@17/bin
./control init
./control foreground
```

另一终端在同根用 `./control status` 和 `./control monitor`。管理页 [127.0.0.1:18975](http://127.0.0.1:18975/ops/) 用本机 operator 单独创建合成玩家。首次凭据仅见本机 0600 文件 `var/s1/candidate/initial-access.json`，按[部署说明](../../../server/deploy/README.md)保管和轮换。游戏在 [IPv6 回环 18974](http://[::1]:18974/?mode=remake) 用普通玩家登录、建角、选角、领取补给。先“退出并下线”，验证保存后再关页。管理身份不作玩家使用。

## 升级、备份和恢复

- v0.9 的演练只接受[固定合成输入](../../../server/acceptance/client11/upgrade/README.md)。在两个新簇独立恢复相同文件，核 33 表、schema 13 和旧规则后依次 inspect、activate、migrate，目标 schema 15。比较两簇、42 项账本检查和历史回执。第三个新簇复读旧输入验证退回。`--review` 只复核既有报告。六类冲突另用[异常合成存档](../../../server/acceptance/client11/abnormal/README.md)的 `--postgres` 在全新集群执行。任何不一致隔离副本，不能用旧程序读取新增资产。该流程没有授权升级任何真实服。
- 以下是独立安装的人工步骤。确认只有一个写入端，所有用户保存下线，原请求号和回执相符，登录租约全部释放，两完整采样窗口待存清零。核进程命令、PID、根目录、集群号和游戏账本。执行 `./control stop`，再 `./control db-start`，核停写前后快照一致。只有数据库运行时执行 `./control backup`，核归档 metadata、程序、库名、规则、人数、GP 与 dump 散列。
- 在源根运行 `./control restore 归档名` 得到新的已停机目录，核 restored.json 与源元数据相同。复查源账本和运营审计后用 `./control stop` 停源库。另解包并 prepare 到独立根，跳过 init，在新根运行 `./control adopt-restored 恢复目录绝对路径`，再 db-start，核新集群号、角色投影、关系、全部账本、备份与恢复审计。源端新增 backup 和 restore 两条 success。目标端仅多出快照截点那一条 backup pending，不能在目标端寻找此次 restore success。用源端审计、归档摘要、新集群号及全账比对确认接管。异常保留两个现场和请求号，归属不明不得强停。
- 仅数据库运行时，应用层的 `status` 和 `monitor` 会报告离线。源端和接管端都在各自安装根用 `./control stop` 停库。接管后由目标根的 `prepare` 提供本地管理员凭据，不能沿用源端管理员凭据。
- **写前撤回**。保持新端未接玩家且停库，原端仅启动库重核原快照及审计，确认无新增写入后停库。再显式选择唯一验收端。
- **写后撤回**。原端继续关闭。先在当前端核实新增请求及保存记录，重复停写、完整备份和独立恢复流程。用保有增量的新副本核重启前后角色和强化装备，再开放该副本做单次回售验证。保留所有旧快照和增量，不以较早备份覆盖新进度。此项仅限兼容程序的副本切回，跨版本降级阻断另见 D。

[本轮自动化演练](../../../server/acceptance/client11/recovery.py) 专用于 c11lab 白名单和开发树下已核验的 var/rc7 包，不能直接用于上文的 `$HOME/lrmm11`。每次须用未使用过且摘要一致的目标根。脚本完成接管、只读回看并停两端，另在私有目录保存合成组凭据副本和 `目标名-source.json`。rc7、restore3、withdraw3 和此前的 restore2、withdraw2 都是封存现场，不能原地重复演练。
