# S0 研究索引 · 1707

**2026-12-13**　[验收报告](ACCEPTANCE.md) · [分类计数](coverage.tsv) · [交叉复核](c/review.md) · [首版设计](../../server/design/README.md) · [计划](../../server/ROADMAP.md#s0)

|问题|调查和复算|后续直接使用|
|---|---|---|
|A 原始版本与运行关系|[部署与分组](a/README.md) · [370 项](a/assets.tsv) · [摘要和配置](a/sources.json)|单进程取舍见设计|
|B 存档和静态表|[字典说明](b/README.md) · [表](b/tables.tsv) · [字段](b/fields.tsv) · [索引](b/keys.tsv) · [SQL 线索](b/sql.tsv)|[映射与合成读写](../../server/migration/README.md)|
|C 哪些图能走、哪些资产可引用|[全内容](c/README.md) · [地图](c/maps.csv) · [门](c/gates.csv) · [引用](c/references.csv) · [分表计数](c/coverage.csv)|[057 最小数据](../../server/world/README.md)|
|D 哪些选项会改档|[脚本研究](d/README.md) · [文件](d/scripts.tsv) · [NPC](d/npcs.tsv) · [任务](d/quests.tsv) · [调用](d/calls.tsv) · [动态候选](d/dynamic.tsv)|七任务决策及回归|
|E 旧服规则能确认到哪一步|[机制](e/README.md) · [352 项](e/features.tsv) · [43 类](e/mechanisms.tsv) · [代码入口](e/calls.tsv)|[逐组取舍](../../server/design/rules.tsv)|
|F 网页需要什么|[两端核对](f/README.md) · [输入摘要](f/sources.sha256)|[接口、状态、事件和样例](../../server/contract/README.md)|
|G 如何发现多发少发|[证据链](g/README.md) · [原报告指纹](g/sources.json)|[比较器与反例](../../server/regression/README.md)|
|H 怎么选首发规则|[客户端逐图、掉落与设计核查](h/README.md) · [逐项归属](h/coverage.tsv)|[模块、模型、事务、阶段门槛和 S1 顺序](../../server/design/README.md)|

## 版本与证据

SNAP 表示 LAB/server-test/run/root-read.raw 的只读 ext3 内容，镜像内使用绝对路径。LAB 为本机 /Users/jun/Documents/lrmm，REPO 为本仓库。初始 HEAD e97cf4cb，工作树已有并行修改，Web 最终抽取时 HEAD ad569f43。以实际读取的 [引用摘要](references.sha256)、各组来源摘要与文件偏移为准。对话、静态函数、历史实测、持久化证据和新规则不互相替代。没有登录、连接现役服或执行原始程序。

共同键是 id，source 为路径、代码行、表块偏移或跨表键。verified 核实当前列明的窄结论，partial 有部分可验证证据或存在异常，unknown 未取得所述关联，excluded 表示明确排除。行状态按表内问题解释，例如 A 关注实际使用，D 关注文件是否成功解析。分类清单每行四列之和等于该行总数。表、行、脚本调用、功能观察点和历史窗口不是同一种计量单位。

## 复验

在仓库根使用 Python 3.11+ 标准库，禁用优化模式以保留断言。下列命令不更新清单。

```sh
python3 -B server/check.py
python3 -B research/s0/verify.py
python3 -B research/s0/verify.py --full
```

首项可独立复制 server 后运行。第二项使用仓库资料，无需镜像。第三项另需本机 SNAP、LAB 下客户端 map、Homebrew debugfs 和 Apple objdump。全盘复算耗时较长。各组脚本的 --write 只供确认输入版本变更后再生成对应输出，总检查的 --publish 只刷新覆盖表和引用指纹。发现并行工作树变化应先核对差异。研究目录从不作为新服运行依赖。
