# T771 · E06背包整理有限原版行为确认

目标：补新功能覆盖队列中E06具体空缺，确认1707是否存在背包整理/排序入口、快捷键/取消与实际请求；如无独立请求，核原操作是否客户端连续move以及确认机制。不可借同类游戏猜设计，不把没找到写成不可用。基线93f1aed。

先读README、CURRENT、CONTRACTS背包段、FEATURES E01–E06；按需读gateway/inventory*.py、web/inventory*.js、tools已有原版研究入口。原资源和客户端/服务端在 /Users/jun/Documents/lrmm，只读；先rg查现有研究证据，不重复迁移和全量反汇编。有限定位UI/协议与原函数，足以决定可实施语义即停；未知单列。

仅拥有本任务、docs/research/t771-inventory-sort-behavior.md、必要tools/research_inventory_sort.py和自己var/t771-research。共享主树，不git提交，不修改生产、他人文件、配置、缓存、原目录；禁止实服/API/SQL/Chrome/控制进程/递归代理。root仍唯一联网操作权。

交付：原入口与条件、操作/消息/权威状态、失败取消/恢复已知边界、来源hash、可复现命令、最小实现方案；若无支持证据则准确列已查范围与下一最小调查，不伪完成。完成即停止待验收。

2026-12-09交付：有限静态调查完成待root验收。见`docs/research/t771-inventory-sort-behavior.md`、`tools/research_inventory_sort.py`与`var/t771-research/static-evidence.json`。复用T003/T102的手动拖放/数量契约；10处字面push83、2118份SCT、game.ace背包34控件名称与候选资源上下文已核。独立自动整理/排序入口未证实，不等于不存在；不新增生产或推断连续move。报告列明确下一最小UI控件映射调查。两个只读研究命令通过，无联网/实服/SQL/Chrome/进程/缓存/原目录写入，无git提交；已停止待验收。

root复审后仅补来源可复现性：工具支持`--server-dir`，默认优先主库`var/research-sources/`完整同SHA副本再回落历史tmp。显式参数复跑通过；工具最终SHA `842d495a02312df228ec8946f7c32fd99e9d03ea205ac3b05f3488811e5f5744`，tmp路径输出SHA `b87ef3a0762fae6208672741fdc664b2020d748cc496cd8842a06ecdc84d7c12`。未复制原来源，root可归档持久副本后记录新路径产物hash；不继续扩研。

root验收：已将同SHA ZoneServer/asm复制至ignored var/research-sources，用显式--server-dir复跑；除来源path外输出逐字段与代理相等。持久路径版hash82081c9a2d6defc03d1dbc9fdb36a27b58701a254f89bc3187658d9f557048ac，归档evidence/t771-inventory-sort-source.json；不把源路径变化当行为差异。E06保留未知自动入口，仅手动复用旧验收。代理停止，无树需清理。
