# 11C01 自研合成旧档双升级与回退

工具只在 `/Users/jun/.codex/worktrees/client-11/lrmm-web` 根运行。使用 [lab.py](../lab.py) 登记的安装名、SHA256SUMS、二进制和内容 ID。候选目录限 `/Users/jun/Documents/lrmm/c11lab/<安装名>`。不读取安装目录的 var，不调用 control，不连接现有数据库，不启动游戏或管理服务。v0.10 参数不变。

## 输入

- c11lab 与安装根均由当前用户所有、权限 0700。使用独立复制的安装文件，单链接，拒绝软链接。逐件核清单，server 和 web 下不得混有清单外文件。
- c11lab/v09.dump 是私有 0600 单链接副本。只接受[历史合成 e2e 样本](../../v010/recovery/README.md) SHA-256 `38f972e900f4fa1e46fed304438d19de5acb4e223d3594688e9997af52dcfe95`。禁止传原服、试玩服或其他库输入。
- 需要本树已准备的 var/s1/go 和 var/s1/buildcache、本机 Homebrew PostgreSQL 17、Go 和 Python 3.11+。禁止 Python 优化模式。Go 离线构建，审计 SQL 只从核过摘要的模板和内容表生成。

## 操作

```sh
python3 -B -m unittest -v server.acceptance.client11.upgrade.test_run
python3 -B -m server.acceptance.client11.upgrade.run --help
```

上面只运行模拟文件测试和源码校验。实际操作由主会话在准备好输入后单独执行。以下 base 对应主线复现包，最终签收须换成 lab.PINS 登记的新候选安装名。

```sh
python3 -B -m server.acceptance.client11.upgrade.run base
```

首行输出 c11lab/upgrade-xxxxxxxx 私有证据目录。每次运行新建目录，依次执行 upgrade-1、upgrade-2 和 rollback，阶段第一行日志给出一次性 PG 目录。复核时替换下列示例名。

```sh
python3 -B -m server.acceptance.client11.upgrade.run base --review upgrade-xxxxxxxx
```

每次调用[历史 trial](../../v010/recovery/upgrade.py) 都由其自行新建 `/private/tmp/lrmm-v010-up.<8位随机串>` 私有根、独立 e2e 数据目录和套接字。此路径也是[回执复验程序](../../v010/recovery/replay.go)的固定校验条件。PG 不监听 TCP，55437 只是各自套接字的编号。在本进程内临时绑定已核定的快照路径，调用后恢复原绑定，不改写旧工具或证据。

## 复核条件

1. 三个全新簇分别恢复同一输入，验证环境、schema 13、规则 15、旧内容、8 个账号、6 名角色、2,850 GP 和 30 份回执。对照 33 表行数及排序后的整表 SHA-256。
2. 前两簇分别 inspect、activate、migrate，核 schema 15、规则 16、内容 ID、原 33 表无差异、新复活与收集流水为空。执行 [42 项账本检查](../../v010/audit/README.md)，两次聚合结果必须相等。各读回 30 份历史回执，9 笔同号同摘要为 REPLAY，9 笔改摘要为 ID_CONFLICT。仅 login_leases 摘要允许随临时租约变化，最后无有效租约。
3. 第三簇只读回原快照，要求指纹和 33 表一致，不对已写入新数据的库降版本。每簇先按原工具的 PID、数据目录和进程命令核对后停库，再读 pg_controldata 确认已停及系统标识各不相同。
4. 全部满足才生成 report.json。复核命令只检查已留存的聚合结果和报告一致性，不重新访问 DB。私有日志、临时数据库及快照不得入库。失败保留现场，先查分阶段 run.log。若 PID、数据目录或命令归属不清，不强停，不覆盖，不在原簇重跑。

本样本不覆盖野宠、战斗等新资产。新资产、好友、会籍和撤权仍要由含对应对象的另一合成样本复核。冲突样本、恢复后同次登录 7200 秒、增量保存与写后撤回独立记录。回执复验在 store 层执行，不代签网页或 HTTP 重试。
