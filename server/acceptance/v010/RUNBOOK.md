# v0.10 独立候选操作手册

此版本限 Apple Silicon macOS 和 PostgreSQL 17，实测 17.12。开发机和 mini 的同名测试安装各有合成数据。试玩请从干净包新建独立世界，勿复用那些账号、目录或其他工作树的数据库。本轮只用回环端口。未配置 network.json、启动代理、反向代理或正式世界。

## 拿到包

下文使用独立验收时的原包。主线合入后，本机从仓库根下的 `var/merged-20261217/server-v0-10/var/v010/final/package` 取包。其他机器请将示例中的 `pkg` 改为持有的同版包绝对路径，保留校验步骤。[主线重建包](MAIN.md)的网页与此包有差异，摘要单列。

该目录 为未初始化的同版包，约 850 MiB，562 个校验条目。含可执行文件、控制脚本及发布后的页面和资源。无数据库、运营账号、凭据、测试工具或原始客户端。运行不使用仓库、Go、Python、旧网关或研究目录。生成资源仅供项目授权环境使用，未放入 Git。

|对象|SHA-256 或内容 ID|
|---|---|
|SHA256SUMS|1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3|
|lrmm|4070c17f701a92b8e47681fc0f0cc7db790e280a025f91b2d71f575c44f8b52d|
|server/content/v010.json 文件|6d7bc9eb1da5f0e11b798619e192e3b79cd942a4a27df5e19a9c21dcf092030f|
|运行内容 ID|dbb26e58ac19911d1e1c29b91cf5a5d7e755633330520927130e30fd47ea54fa|

需要重建时，在带授权缓存的独立工作树按[扩展资源说明](../../world/v010/README.md)核齐 81 图及物种。用 `server/contentctl check` 和 `server/deploy/package "$PWD/var/v010/new-package"`，输出绝对路径应不存在。用同样 Go 工具链复核清单。任何二进制、内容或运行资源变化均另作版本验收。原始素材和测试存档不作为发布输入。

## 空白世界与首次登录

确认本机 18974 和 18975 无监听者，冲突时保留已有服务。按[部署说明](../../deploy/README.md)准备 PG17 工具。下面从本机树根执行，每次都使用新根。先检查可信摘要，再运行包内脚本。在同一个终端保留输出的 root 变量。

```sh
set -eu
umask 077
pkg="$PWD/var/merged-20261217/server-v0-10/var/v010/final/package"
pin=1e10ed4f11fb753766a1ff7f5db71dbab1d382704eb96182468a2adfee0075e3
test ! -e "$pkg/var"
test "$(shasum -a 256 "$pkg/SHA256SUMS" | cut -c1-64)" = "$pin"
root=$(mktemp -d "$HOME/lrmm-v010-demo.XXXXXXXX")
cp -Rp "$pkg/." "$root/"
cd "$root"
pwd -P
shasum -a 256 -c SHA256SUMS >/dev/null
./prepare /opt/homebrew/opt/postgresql@17/bin
./control init
./control start
./control status
./control monitor
```

1. 管理凭据只在该根的 var/s1/candidate/initial-access.json，权限 0600。按部署手册转交、轮换和保管。使用本机 [管理页](http://127.0.0.1:18975/ops/) 的 operator 建独立玩家账号，预览并确认。不要在命令行或聊天发送密码。游戏和后台身份分离。
2. 打开 [新 Web](http://[::1]:18974/?mode=remake)。登录、创建角色并选角。057 先领取 GP、装备、补给和首宠，装备武器与防具，派出宠物。接 1、401，步行到 003。琥珀球给碎玻璃，三珠在完成 1 后保留到接 2 时扣除。回 057 交付。组队与交易使用第二个独立浏览器配置和新账号。选怪后开启辅助，换图、目标失效或停止战斗时复核状态。路线详见[实玩](play/README.md)、[工坊](workshop/README.md)和[五段](high/README.md)。
3. 玩家用“退出并下线”，确认保存。管理员在**对应安装目录**检查在线、待存与异常。结束前创建备份，另存归档名及摘要。仅对身份已核实的本次安装执行 `./control stop`。续玩时回原安装目录，核对目录和清单后使用 `./control start`，不要再次 prepare 或 init。

### 停服异常

本轮 mini 第一次停服在应用退出过程中报过 PID ownership mismatch。按[停写记录](soak/ENDURANCE.md)处理。遇到此提示先停止操作，查该安装根 var/s1/candidate/server.pid、对应进程完整命令和用户、监听、专用集群系统号、数据目录与套接字。PID 已被其他进程占用或归属不明时不得发信号、删文件或强制停库。若原应用确已退出、端口已释放、旧 PID 不存在、该根专用 PG 仍匹配且无外来连接，回到同一根重试一次 `./control stop`。确认该根应用和 PG 均已停再启动。

## 规则和内容变更

- 即时数值发布用维护员的[规则管理](admin/README.md)。先核对当前版本、世界和差异，再预览确认。旧预览收到冲突时重新加载。按审计读回，需要撤销时对兼容的历史版本重新预览。测试预设限定隔离测试世界。禁止把倍率或其资产带回标准世界。
- 新物品、宠物、任务、出生点从 [S9-A 发布手册](../../content/PUBLISH.md) 的 extension.json 开始。在源码副本按 build、check、diff、simulate、回归、打包顺序操作。用两个内容 ID 做检查，文件 SHA 只用于验包。先在独立恢复副本、游戏停服、数据库运行时用同一目标程序 `./lrmm inspect candidate` 及 `./lrmm activate candidate`，两条命令均需指定 LRMM_FROM 和 LRMM_TO。检查审计、规则修订与存档后才启动该副本。迁移可能已经提交，异常后先查状态，不能盲重试。管理页没有通用内容编辑器。
- 撤销当前数值不回滚玩家进度。撤回内容必须由能识别目标内容的版本在副本上重新 inspect，再执行 rollback，保留审计。不兼容时保留现场与所有备份，单独验证转换。v0.9 不能直接读取本轮新增资产。历史快照只恢复到当时的状态，先对备份后新增交易和进度作出处理决定。

## 备份与恢复

1. 源根运行 `./control status`、`./control monitor`。`archive=$(./control backup)` 后记下 `"$archive"`，完整保存 var/s1/candidate/backups 下该目录的 metadata.json 和 database.dump。按[归档说明](../../internal/archives/README.md)复核时间、程序、内容、版本、容量和 SHA。备份可能含敏感数据，异机保管须用受控路径并独立管理密钥。保留最新两份、七天内全部、此后至 30 天按 UTC 每日最新一份。实测仅给轮换计划，不自动删除。验收期间 mini 有独立值守进程，手动安装不会继承调度。正式值守前另行安排六小时备份、每日异机归档、恢复验证和告警。
2. 在原安装用 `./control restore "$archive"` 仅创建并停下新的恢复集群。若异机验证，在目标机先用上面干净包步骤执行到 init，执行 `./control db-start` 和 `./lrmm migrate candidate`。将完整已核对的归档目录放在该目标根的 var/s1/candidate/backups 下，目录权限 0700、文件 0600，不能覆盖任何同名副本。执行 restore 并记下返回的绝对路径，检查 restored.json。
3. **再建一个安装根**，从同版干净包复制并运行 prepare，到此为止。不要 init。令 RESTORED 为上一步的已关闭恢复目录。执行 `./control adopt-restored "$RESTORED"`。原安装和已恢复目录均保留。核对同一主机的固定端口可用，再启动新根并先做停写[核账](audit/README.md)。同一份快照的 20 张表与规则摘要应该一致，在线快照不能直接与后来继续写入的源库等同。
4. 先核对角色资产、回执、任务和位置，再让隔离测试角色做一笔可确认的新操作。重启对比[网页投影](web_audit/README.md)、新增流水及未变项。失败时只停止本轮演练副本并保全它，原安装未切换。具体证据见[旧档及新资产恢复](recovery/README.md)。本轮未启用正式服务或跨服导入。
