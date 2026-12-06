# T022 NPC附近服务器移动纠正的有限调查
仅静态/已有证据研究，不改公共代码。独占docs/research/npc-approach-block.md、tools/research_npc_approach.py、docs/tasks/T022-npc-approach-delivery.md。
当前NPC实服基线dbbbf37：111地图资源281在133,89。原静态nav判132,88可行，但从133,87请求132,88后，真实服务器先75/76确认目标，再回报cell/target133,87；自有测试循环已被主agent正常下线停止，0条A6、无资产消费。证据docs/evidence/t019-npc-approach-failure.json及corrections.json，原始脱敏事件var/standalone-events.ndjson，按需筛选不要全量读。
目标：结合原EXE/ZoneServer移动与碰撞函数、NPC放置/占位逻辑、地图111资源，确认根因是否NPC动态占位（当前仅假设）、占位范围/生命周期/客户端标记以及最小可实施修复。不要猜邻域几格、扩大所有NPC碰撞，也不要修改测试使失败消失。必要原源路径见research_inventory.py/T014。
只做有限因果与修复契约，若证据不足明确未知；具体代码/浏览器/实服由主agent后续实现。主agent目前独占账号重试只读NPC对话，禁止agent登录/移动/控制台/服务修改/缓存生成。关键机器码/参数证据永久归档，复验默认archive-only与显式完整源检查区分。完成即交付3文件，无需提交。
