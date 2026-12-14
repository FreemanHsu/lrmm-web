# 候选服归档与隔离恢复

本包仅管理自研候选服。安装程序向 `New(root, pgbin, "lrmm_s1_candidate")` 传入受信任的绝对路径，禁止将 HTTP 参数用作安装配置。管理接口只接收动作和已列出的归档名。定时备份与管理后台应共用同一个实例，避免并行大文件操作。

## 启动前检查

- root 为本机规范路径，不能含符号链接、逗号、单引号、反斜线或换行。root、var、s1、candidate 由运行账号拥有，禁止组和其他用户写入。root 下的 `var/s1/candidate/{data,socket}` 必须已存在，权限 0700。建议进程 umask 0077。
- 候选服使用 PostgreSQL 17 和 UTF-8。本地账号为 `lrmm_s1`，端口号 55437，仅在 `root/var/s1/candidate/socket` 提供 Unix 套接字。必须将 `listen_addresses` 置空。数据目录、数据库名、账号、套接字、端口、服务端版本与编码均在连接时核对。
- pgbin 指向专用 PostgreSQL 17 的 bin 目录。允许 Homebrew 安装前缀的符号链接，解析后的 bin 目录和 initdb、postgres、pg_dump、pg_restore 由运行账号或 root 拥有，禁止组写和其他用户写。工具本身须为普通可执行文件。启动环境清空 PG* 变量，包括服务、主机、用户、密码、连接选项等。子进程使用固定参数与精简环境。
- 检查恢复路径 `root/var/s1/restores/r12345678/socket/.s.PGSQL.55437` 总长不超过 103 **字节**。过长时使用更短的候选安装目录。禁止通过跳转到其他实例目录来缩短路径。
- 新建 backups、restores 及归档子目录均为 0700，文件为 0600。归档含完整存档、账号散列和社交数据。备份目录与恢复目录均不得挂入网页静态目录、提交代码库或公开分发。

## 备份与验收

1. 调用 `Save(ctx)` 或 `Run(ctx, "backup", "")`。备份前检查可用空间至少为数据库大小的两倍加 512 MiB。使用只读可重复读事务导出快照，通过 `pg_dump --format=custom --snapshot` 将同一份快照写到私有临时目录。在线写入无需暂停。
2. 写入后计算 SHA-256，重新读取核对，再执行 `pg_restore --list`。文件与目录同步后，以整目录重命名发布。Save 成功返回 `b-<UTC>-<16位十六进制随机数>`。目录为 `root/var/s1/candidate/backups/<归档名>/`，含 `database.dump` 与 `metadata.json`。
3. 核对 metadata.json 的 name、database、postgres、schema、database_bytes、bytes 和 sha256。at 为源端事务开始时间，completed_at 为完成校验的时间，均为 Unix 毫秒。software_sha256 为执行备份的程序文件摘要，manifest 为内容版本。rules_version、rules_digest、accounts、characters、gold、bank 与导出事务使用同一快照。跨主机比较时间前需核对时钟。
4. `List()` 只返回名称、归档字节数和快照时间，按时间倒序。列表检查归档目录、文件权限、元数据和长度，跳过 .partial- 临时目录。整文件校验在发布及恢复前执行。SHA-256 用于检查损坏，不能证明来源可信。只恢复本实例生成、保管链完整的归档。
5. 目录可读检查无法替代恢复演练。需实际执行恢复、开服登录、存档对账及再备份。记录源快照时间、最后一笔确认写入时间、恢复开始与完成时间、验证结果和未包含的进度。持续检查容量。本包不自动清理旧备份或失败材料。

## 隔离恢复

- `Restore(ctx, name)` 校验文件后，要求恢复卷剩余空间至少为数据库大小与归档大小中较大者的三倍加 512 MiB。在 `root/var/s1/restores` 下独占创建新的 r 加八位随机十六进制目录。拒绝覆盖、复用或指定现有目标。
- 新目录内创建 data 和 socket，以仅 Unix 套接字的独立集群、同名空库执行 `pg_restore --single-transaction --exit-on-error`。核对规则、内容版本、账号数、角色数及随身和银行余额。仅给本次创建的 postgres 子进程发送快速关闭信号，等待退出后才写入 `restored.json` 并返回绝对路径。`Run(ctx, "restore", name)` 供管理页调用，目标可按 restored.json 中的 name 核对。
- 完成后集群处于停机状态。后续演练仅从返回的目录启动，使用该目录下的 data、socket 以及固定的候选库名。启动前检查 restored.json 和目录归属，确认没有存活的同目录实例。独立演练进程使用独立端口与服务标识，禁止覆盖当前候选服。恢复目录的 postgresql.conf 已持久化套接字路径，搬迁前须重新核对配置。
- 失败时保留已创建的私有目录。错误中给出隔离恢复路径时，在该目录排查。缺少 restored.json 的目录不得作为完成恢复的依据。若进程异常中断，仅检查本次隔离目录的实例状态，禁止根据未知 PID 操作其他实例。
- 开放写入后，使用旧归档直接覆盖会丢失新进度。先保全现状和新增写入，在独立环境验证兼容性，并按获批的增量补录或前向修复方案处理。该包不执行正式切换、旧服停机、用户存档迁入或旧实例清理。
