# 测试导航

在仓库根目录执行 `make test`。准备好本地依赖后，`make test-acceptance` 额外运行验收工具的离线单测。两条命令都不会启动游戏或连接数据库。具体依赖见[验证说明](../docs/VALIDATION.md)。

| 目录 | 用途 | 运行边界 |
| --- | --- | --- |
| [unit](unit/) · [js](js/) | 素材解析、界面和游戏逻辑 | 默认离线检查 |
| [integration](integration/) | 内容对账、账本读取 | 覆盖率可离线检查，账本读取限定隔离库 |
| [e2e](e2e/) | 登录、跨图、战斗、交易、社交和管理界面 | 用 `server/s1 browser` 在独立工作树创建测试账号 |
| [e2e/client](e2e/client/) | 客户端专项驱动及单测 | 真机流程只允许登记过的安装和身份 |
| [performance](performance/) | 浏览器性能与多人负载 | 性能记录需匹配浏览器版本、场景和脚本摘要 |
| [recovery](recovery/) | 快照、恢复和回放核账 | 只使用指定隔离环境及合成存档 |
| [fixtures](fixtures/) | 离线矩阵和审查样本 | 不提交真实账号、日志或存档 |

## 选择场景

`server/s1 browser` 与 `server/s1 s2` 都调用 [world](e2e/world/browser.py)。已有场景命令继续可用，脚本和所需账号数以 [BROWSER_SUITES](../server/s1) 为准。调用前确认测试实例没有其他使用者。

浏览器场景通过[窗口操作](e2e/windows.py)点击启动按钮和标题栏。控件移入独立窗口时，用 `expose(page, selector)` 打开所属窗口，保留原有的操作回执和资产核对。

- [`field`](e2e/combat/field.py) 从城门双向实走六图，记录沿线怪物、湖边点击、尸体、补位和重返。[`field-input`](e2e/combat/controls.py) 核对选角、单击攻击和 Z 拾取。
- `s3` 至 `s6` 分别覆盖战斗、市场、宠物和任务路线。
- `s7a` 至 `s7e` 分别覆盖社交、组队、奖励、交易和公会。
- `s8a`、`s8b` 覆盖管理操作和角色成长。发布、恢复与增量验证使用各自的安装限制。

Go 包内测试和依赖 Go `internal` 的辅助程序留在 [server](../server/)。[版本验收](../server/acceptance/v010/)保留发布所需的仿真参数、核账脚本、复验步骤与受控样本。专项驱动不在日常测试中执行。

[湖边双核](e2e/pets/individual.py) 用 `server/s1 s16` 在全新 e2e 账号正常收集两枚泡泡龙核心。校验 1024×768 和 1360×920 的格位、满血石化、单次付费、双击、存取、头像、升级及重启。产物在 `var/individual/browser`。独占运行，完成后使用 `server/s1 stop e2e`。

[技艺窗口](e2e/pets/journal.py) 用 `server/s1 s16c` 独占 e2e。覆盖双页、种族筛选、七卷书和 1024×768 费用可见性，截图见 `var/journal/browser`。完成后使用 `server/s1 stop e2e`。

[博士鹰双线](e2e/pets/branches.py) 用 `server/s1 s16d` 独占 e2e。两名新角色分别走恶灵和大象露比，读取七卷、比较同一对亲宠培养前后、逐笔重放合成请求。两人完成后共同重启，核对地面、入袋、消费、谱系与分档经验。产物在 `var/branches/browser`。完成后使用 `server/s1 stop e2e`。

[连续合成](e2e/pets/chain.py)使用 `server/s1 s15` 启动，独占 e2e。新建角色按实际巡逻和自然掉率收集，分别记录地面核心、宠物实例、培养、付费和两次合成。重启会使原登录失效，重登后按 `var/chain/browser` 中的前后快照核账。与 [S5](e2e/pets/browser.py) 和多人交易依次执行。
