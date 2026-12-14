# 数据包与数值发布

本树只负责隔离候选。需要已生成的 web、独立 Go 模块缓存与 PG17。以下命令在分支根运行。不要在运行中的目录替换二进制和页面。先在另一构建目录编译，再用该目标版本及其匹配的网页检查待升级的停服副本。

## 扩展和审查

保留 v07.json 的历史字节。编辑 extension.json，格式 2，base 为 v07 的内容指纹。键须小写、唯一，不能写 null、附加脚本或多余字段。ID 只增不改义。items 声明名称、说明、堆叠、回收价和可选商店价。pets 声明种类、级别、种族和开放核心。spawns 以三位图号、层、格、物种定义出生点，drops 为物品与百分比。recipes 的主副顺序不可交换，后四项为产物、双方额外等级与费用。quests 按依赖顺序写入，需求为物品和件数。任务 401 是最小端到端例子。

```sh
cp server/content/v010.json var/v010/prior.json
server/contentctl build
server/contentctl check
server/contentctl diff var/v010/prior.json
server/contentctl simulate
server/s1 test
```

构建先检查跨表引用、双向可达、扩展落脚点、掉落与商店、任务及背包容量、合成闭包、地图和精灵指纹，再写 v010.json。check 重建后逐字节比较，diff 校验旧目录的内部摘要并列出变化段。采用输出的 from 和 to，不能拿整文件摘要代替。simulate 按三套预设比较固定输入，口径见[管理页](../acceptance/v010/admin/)。实玩时长和分段经济另跑多种子模拟。客户端无权改变战斗或资产。

## 隔离世界

空库首次启动记录标准版。已有库停服、备份并检查恢复点，再使用与目标匹配的程序。在本轮本地 e2e 环境执行以下步骤，FROM 和 TO 必须为两个不同的完整 64 位指纹。

```sh
server/s1 stop e2e
server/contentctl inspect e2e "$FROM" "$TO"
server/contentctl activate e2e "$FROM" "$TO"
server/s1 start e2e
server/s1 health e2e
```

inspect 只读，需要持有该世界的独占锁，校验旧数值、真实位置、物品槽与堆数、宠物与核心计数、技能、任务、有效地面物。activate 重查后执行追加迁移，再按当前版本事务提交规则、审计和回执。迁移本身有独立事务，发布失败后不能假设数据库结构未升级。检查最新版本和审计再决定是否重试。v07 的两个新增倍率只在严格匹配旧发布格式时补 100%。只有 e2e 可以使用测试档。管理页只改同一内容版本下的数值，回退须重做预览。

## 撤回

停服，用目标历史程序和资源，在独立数据库副本上先执行 inspect，再执行 `server/contentctl rollback e2e "$FROM" "$TO"`。必须存在已审计过的历史目标，按其完整数值新增版本。候选安装内使用随包二进制，在安装根以 LRMM_FROM、LRMM_TO 传入相同指纹，运行 `./lrmm inspect candidate` 及对应动作，另须校验集群身份与包摘要。若数据库结构、程序或已落库对象不兼容，保留现有版本与全量备份，先做方向明确的转换和逐项核账，或把原备份恢复到匹配历史程序的另一空环境。v0.9 不能直接读取本版扩展数值和新资产。快照以后的新增进度须单独保留，不能覆盖旧档或承诺零损失。
