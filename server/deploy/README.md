# macOS 候选服进程管理

仅用于本机与 Mac mini 新建的独立候选部署。运行账号使用自己的普通 macOS 用户，所有命令在安装根目录执行。脚本只使用系统 Bash 3.2、macOS 命令、独立 PostgreSQL 17 和本项目二进制。无参数只显示帮助。

## 快速安装与联机

从开发工作树执行 `server/deploy/package "$PWD/var/s8/全新包名"`，只传这个未执行 prepare 的目录。新目录用 0700 权限，分别核对 SHA256SUMS 本身的可信摘要及 `shasum -a 256 -c SHA256SUMS`。在新根执行 `./prepare /opt/homebrew/opt/postgresql@17/bin` 或指定私有工具目录，然后 `./control init`。本机可先用 `./control foreground`，另开终端执行 `./control monitor`。不要把已初始化的 var 打包到另一主机。

- mini 缺少 PG17，Homebrew 预览显示会升级共享 readline。使用开发机现有 17.12 的独立副本。两机均为 Apple Silicon。开发树运行 `python3 -B server/deploy/pg_runtime.py "$PWD/var/s8/新的运行库目录"`，仅在复制件上改为相对动态库路径并作本机签名，核对 pg_config、codesign 与全新 initdb。将此目录复制为目标根下 pg17，核对 PGSUMS 及全部文件，传给 prepare 的参数为 `"$PWD/pg17/Cellar/postgresql@17/17.12/bin"`。它只用于本项目，不带共享数据库、默认服务、扩展宿主或自动更新。更新运行库须重新构建、验证签名和空库恢复。
- 本机打开 [游戏](http://[::1]:18974/?mode=remake) 和 [后台](http://127.0.0.1:18975/ops/)。两者指向浏览器所在机器。运营者须在部署机器本机访问后台。viewer 看状态与精确查询，operator 可建号、禁用、启用、发公告，maintainer 另有规则发布、回退和归档。首次凭据仅在 var/s1/candidate/initial-access.json，0600，交接后转入本机密码保管并轮换。服务读取 operators.json 的散列。更新凭据时通过本机受限文件向 `./lrmm operators` 传入相同 JSON 结构，验证输出、权限和角色后停候选实例换文件再启动。密码不放在命令行、链接、仓库和聊天中。
- 默认没有网络入口。若要授权两条路径，在该机 var/s1/candidate/network.json 写入 0600 的 JSON 数组。每项 local 为该机已配置的私有 IPv4，clients 为获准设备的精确 IPv4 数组，局域网和 100.64/10 分开。禁止通配、端口映射或公网监听。启动前执行一次 `./lrmm cert candidate`，经已核验主机的 SSH 把公开 server.crt 和输出的 SPKI 提供给指定设备，私钥只留本机。证书有效期 90 天，过期或地址变化须先停止本候选，归档旧密钥对，重新生成并核对后再接入。定期复查 DHCP、Tailscale 身份与名单，撤权时停用账号并移除路径配置后重启。
- 经核验的指定设备可使用单独 Chrome 数据目录，限定到这一把公钥，访问 `https://候选私有地址:18976/?mode=remake`。例如在 macOS 终端先从已核对的公开证书计算 PIN，再用下列命令启动。核对 PIN 与机器上生成时的值一致，不接受任意无效证书。服务本身无需隧道、Python 或旧版网关。

```sh
PIN=$(openssl x509 -in mini.crt -noout -pubkey | openssl pkey -pubin -outform DER | openssl dgst -sha256 -binary | openssl enc -base64)
# 手工比对已核验的 SPKI 并将 GAME_HOST 设为选定地址后执行
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" \
  --user-data-dir="$HOME/Library/Application Support/LRMM-Candidate" \
  --ignore-certificate-errors-spki-list="${PIN:?}" --no-proxy-server \
  "https://${GAME_HOST:?}:18976/?mode=remake"
```

## 部署前

1. 选择自有绝对短路径，仅含英文字母、数字、点、下划线、短横线和目录分隔符，长度最多 55 字节。根目录及上层部署目录不得接受组或其他用户写入。拒绝把候选目录链接到其他部署。确认本机端口未被其他服务占用，冲突时保留原服务。
2. 根目录放置 `control`、`lrmm`、`server/`、`web/` 及候选包所需资源。运行 `chmod 700 control lrmm`。建立所属账号私有的 `var/s1/candidate`，权限 0700。把 PostgreSQL 17 的 bin 绝对路径写入该目录的 `pgbin` 单行文本文件，权限 0600。允许 Homebrew 前缀，最终目标及所需工具必须由运行账号或 root 拥有，且不可被组或其他用户修改。
3. 管理账号文件在 `var/s1/candidate/operators.json`，使用单独的凭据生成流程，权限 0600。脚本清空继承的 PG* 环境变量，导出指向本部署的 LRMM_PGBIN 和 LRMM_OPS_FILE。不要把密码写进参数、服务定义或日志。
4. `/bin/bash test-control.sh` 只检查语法、路径规则、环境清理和两份内存中的 plist。该测试不会验证服务能否在本机运行。

## 手动运行

| 命令 | 行为 |
| --- | --- |
| `./control init` | 仅首次执行。仅接受全新空 data 和 socket。创建独立 PG17 集群和 lrmm_s1_candidate 库，验证后停止。 |
| `./control db-start` | 仅启动已登记的本部署数据库，供独立管理命令使用。 |
| `./control foreground` | 先启动数据库，随后以前台进程运行候选服。按 Ctrl-C 结束后再用 stop 核对并停库。 |
| `./control start` | 手动后台启动，检查游戏与管理入口。 |
| `./control status` | 检查 PG 身份、应用进程、本地健康检查和管理首页。异常返回非零。 |
| `./control monitor` | 追加进程 CPU、驻留内存、卷余量、库大小、连接、规则版本和角色数。 |
| `./control backup` | 调用候选二进制创建一致性备份。容量、归档格式、校验和及对账规则见 archives 说明。 |
| `./control restore 归档名` | 恢复到新的独立目录。成功后已完成校验和停库，不替换当前世界。 |
| `./control stop` | 核对 PID、用户与完整启动命令，发送 TERM，等待退出并检查是否还有数据库客户端，再仅停止本集群。 |
| `./control rotate` | 停机状态将非空的日志改名归档，保留历史。 |

运行目录固定为 `var/s1/candidate`，包含 data、socket、cluster.id、server.pid、postgres.log、service.log、launch.log 和 backups。集群只监听本目录 Unix 套接字，端口号 55437，初始化账号 lrmm_s1。候选服务的本机探针是 `http://[::1]:18974/healthz` 和 `http://127.0.0.1:18975/ops/`。脚本不配置外部转发。游戏 TLS 入口与管理访问隔离由部署层核验。

## 恢复演练

先从源部署执行 restore，记录新恢复目录和 restored.json。另备独立安装根目录及其二进制、内容、pgbin 和管理账号文件，保留 data、socket 为空。**在新根目录**执行以下命令，用实际路径替换示例。

```sh
./control adopt-restored /Users/example/source/var/s1/restores/r1234abcd
```

脚本只接受恢复流程生成、已关闭、带完成标记的 PG17 副本。验证目录、库名、集群状态与系统标识，复制到新目录，固化新套接字路径并保留停机状态。保持原恢复目录不动。复制期间不要对源恢复副本进行写入。确认新目录下端口可用后显式启动。固定端口的两个游戏实例不能同时占用同一主机地址。备份原服、正式切换、覆盖存档及清理旧实例均不在该脚本范围内。

## 可选用户级 launchd

- `./control plist` 仅在候选目录生成并校验两份 plist，不注册服务。
- 先停止手动进程。确认运行账号的图形会话存在，再显式执行 `./control bootstrap`。仅向当前用户的 LaunchAgents 新增以 `local.lrmm.candidate.<根路径摘要>` 开头的 supervised 和 scheduled 两个定义，拒绝同名文件和已加载的同名服务。若中途失败，先检查安装状态再显式 bootout。
- supervised 由 launchd 在登录时启动并保持运行，异常退出后按 15 秒节流策略重试。应用启动时检查数据库并按需启动，失效 PID 由 PostgreSQL 自行核对。scheduled 每 21600 秒尝试一次备份。检查 launch.log、备份目录及每份 metadata.json，按业务要求监控备份间隔和卷余量。休眠、退出登录或任务失败可能延迟备份，手动模式下无定时任务。
- `./control bootout` 先核对已安装定义和加载路径，卸载本部署备份任务与服务，移除对应用户 plist，再核对停机状态。升级前使用旧版脚本执行该操作。切勿直接停止受 KeepAlive 管理的进程。
- 用户级代理依赖图形登录。它不能证明无登录开机启动、整机断电恢复或主机级高可用。验收时分别记录真实进程重启、数据库恢复、登录代理和未测项目，无需重启共享主机。

## 值守与升级

启动时自动归档超过 10 MiB 的已关闭应用日志和数据库日志。长时间运行的进程仍持有原日志描述符，需监控磁盘并安排停机轮换。日志和备份均保留，清理另行决策。并行控制通过 control.lock 目录互斥。若遭意外中断，先核对本部署是否仍有控制、恢复或备份任务，确认无运行者再手动处理遗留空锁。遇到未知 PID、目录或数据库标识时停止处置，禁止强杀、清空或重新初始化。

升级前完成一致性备份和独立恢复演练，记录程序摘要、规则与存档版本。停止本部署，保留旧程序与资源，核对升级目标后原路径安装新版并检查状态。若升级后开放过写入，优先保全新增进度，再演练前向修复或增量迁移。严禁以旧备份直接覆盖当前世界。
