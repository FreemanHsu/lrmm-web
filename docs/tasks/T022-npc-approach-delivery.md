# T022 有限调查交付

已完成，2026-12-06。只写指定三文件，无提交，无公共代码/缓存修改，无实服、登录、移动、控制台或服务操作。

- [因果报告](../research/npc-approach-block.md)：原服务端Create与原EXE共同证明NPC放置的3×3/mask7，281/(133,89)阻挡132,88；Move先发目标、ComPathFinder后查阻挡、Stop回原地，能确定性解释已有纠正。保留未读取实服内存/调用栈的限制。
- [复验工具](../../tools/research_npc_approach.py)：永久内嵌37段机器码/分发表/反汇编、30格XMP原参数、6条既有事件及来源SHA；默认archive-only，不依赖临时完整源；显式full-source验证五个源文件并逐字节匹配，无静默降级。
- 生命周期边界：Create增计数；Destroy/Reset/Open/Closing和已查移除路径没有减阻挡。客户端明确6A标记，不能谎称6B/6C同一路径；不能按实体不可见立即解除地图占位。上界255循环byte回绕未完成运行时验证，报告明确限制。
- 最小修复：独立NPC放置层、同地图epoch去重保留、共享导航查询、对话范围内的有效停止点、服务器原地纠正后终止无限重发。没有只改测试目标来消除失败，也没有实现公共修复。

已通过：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_approach.py
PYTHONDONTWRITEBYTECODE=1 python3 tools/research_npc_approach.py --full-source
```

实服NPC对话验收仍由主agent独占；本任务完成即结束，不继续占用账号或承担系统实现。
