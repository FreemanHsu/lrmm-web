# v0.10 网页投影与持久化快照核对

将 web_audit.py、web_audit.sql、test_web_audit.py 放在同一目录，建议 server/acceptance/v010/web_audit/。本工具只构造单条 SELECT 并解析聚合结果，不启动浏览器、连接数据库、写文件或改变角色。仅限隔离的自研 015 候选，不向原服、试玩库、其他候选或客户环境执行。

## 接入点

历史 s8e/browser.py 使用 s6/reconcile.py 的 summary，再经 s8e/run.py 中的 reconcile 调用 server/acceptance/audit.py。旧 summary 丢弃图鉴、预览、绑定余额与套装。旧 reconcile 只保留背包 id、kind、qty、slot、bound，以无个体值曲线判断宠物。旧 check 假定任务日志只有三个键且每次完成都新增一个授权。v0.10 有 material_miss、可重复悬赏和 015 新字段。保持历史调用不变，v0.10 在取 summary 前直接取完整的 world.reset(page) 结果。该对象应包含 world.player 与 world.game，对应网页 remake-pets.js 和 remake-economy.js 接收的投影。若浏览器驱动已持有同形快照可直接使用，不能用裁剪后的 s6.summary。

以下为上层隔离验收驱动的示例。guarded.query 须在同一个会话核实候选身份和连接路径、控制只读权限并开启 REPEATABLE READ READ ONLY，与 s8e/run.py 的 query(statement) 接口一致。不要复用历史目录、固定库名、账号、登录、启动或写原始账本的逻辑。由调用方在现有候选会话内核实角色归属，限制作用域，使用受信的 public 及 pg_catalog，禁止输出查询、页面原文或带实参的异常栈。

```python
import json
from pathlib import Path
from server.acceptance.v010.web_audit import web_audit

catalog = json.loads(Path("server/content/v010.json").read_bytes())
thresholds = web_audit.curve("server/internal/combat/catalog.go")

def observe(page, guarded):
    snap = world.reset(page)
    # 在此处用该轮网页实玩的已授权账号集合核对 snap["world"]["player"]["id"]。
    proof = web_audit.capture(snap, catalog, thresholds)
    rows = guarded.query(web_audit.query_sql(proof))
    return web_audit.verify(proof, rows)

before = observe(page, guarded)
# 按独立运维手册执行重启或异机恢复，重登同一角色，尚未继续游玩。
after = observe(restored_page, restored_guarded)
web_audit.compare(before, after)
```

- 两次观测都先停战、停止移动与自动恢复，等最后一次游戏操作及位置落库，再在同一位置取快照。流程中若发生新写入或角色恢复，先解释差异，不能简单循环至通过。compare 比较同版本、同配置、同角色且没有新业务提交的两份证据。恢复后继续游玩须另取一次 verify，不能期待摘要不变。v0.9 合成旧档应先迁移至 015 再核对页面。
- 默认按实玩标准规则独立复算。如果进行非默认规则的单独验收，显式传入 capture(..., rates=...)，字段为 core_percent、mix_percent、fusion_percent 和 revive_gp，来源须为已批准的当次发布配置。切勿以页面展示值反推规则。catalog 取完整发布配置，经验阈值取该二进制对应的 Go 源码。两端要使用同一份工具和配置。
- 仅 verify 返回的 format、fields、digest 三项可写入验收档。proof、SQL、快照和数据库行都只在进程内短暂保留。中间哈希可被穷举，不构成匿名化。字段错误通过 Mismatch 返回固定字段名，不包含玩家信息。请勿把原 SQL 放入命令行、证据包或公开日志。

## 检查范围

1. 31 个核对字段包括基础属性、位置及层、成长、钱包和绑定余额、装备、背包、仓库、技能、任务、标志、宠物、核心保底、合成技巧及图鉴。仅剥除物品展示名和已单独复算的宠物衍生字段。装备实例保留 upgrade、misses、bound、槽位和实例身份，宠物保留 IV、装备与完整永久状态。JSONB 哈希按 UTF-8 键长及字节序规范化，区分布尔、整数、字符串、空值和缺省字段。
2. 根据市场基础属性复算装备加成、并列最高属性优先级和每套达标后的单次加成，对比有效属性及激活套装。按种族与个体值向零取整，复算定位、能力、核心概率、保底、有效等级、血蓝上限及向上取整投影、力量增量与升级门槛。真实永久血蓝上限按数据库原值比对，兼容历史成长差异。
3. 页面 PetDex 可由存量名册先行补显，RecipeDex 可再由双亲、技巧与任务补显。SQL 在 PG 内独立重建这层投影，015 collection_ledger 同时按原值检查首行、版本、前后连续、终态与图鉴单调性。逐一核对解锁有向配方、物种、名称可见范围、书页、口袋主副配对、条件、费用、结果等级、继承与保底。页面只投影当前能显示的组合，未显示的 mix_miss、mix_bound 不应强行清零，其持久状态和完整图鉴日志进入恢复摘要。
4. 与独立全库 audit-draft 工具配合。后者在停写期间负责毛额复活、交易、流水、回执、奖励、保底及表摘要，verify 和 compare 分别执行。此处只证明指定网页角色在采样时与持久化一致，不能独立证明每次扣费、历史重放、总活跃时间、DOM 实际可见性或全库无漂移。页面角色名、消息、短期报价、技能冷却等不进入证据，预览的距离条件依赖页面 near，未重算地图路径。网页恢复摘要包括完整 character_assets.state、投影所需基础字段和该角色 collection_ledger。匿名聚合摘要差异可能由未展示字段引起，需在隔离环境内排查。

## 离线回归

```sh
python3 -B -m unittest -v test_web_audit.py
python3 -BO -m unittest -v test_web_audit.py
```

测试全部使用本文件夹内构造的合成场景和模拟返回，不使用任何已有档案、私有证据或数据库。包含摘要规范、负数截断、属性及保底、字段丢失、预览异常、查询注入、错误角色范围、隐私泄漏和恢复摘要漂移。接入后须由已获授权的候选验收驱动复验 PostgreSQL 17 查询与真实网页投影。
