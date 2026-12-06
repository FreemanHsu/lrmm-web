# T021 宠物口袋完整快照屏障的有限调查
仅静态研究，主仓库当前HEADdbbbf37；独占docs/research/core-entry-barrier.md、tools/research_core_entry.py、docs/tasks/T021-core-entry-delivery.md。必读T020研究、gateway/entry.py/standalone.py/client.py、tests/fixtures/entry-packets.json。
问题：核心新增拾取要知道20槽口袋的原空槽；现ready等待66/68/4a/46/44/ce及出战槽。历史入图fixture明确66→6条67(3出战3口袋)→68→4a→46→44→ce，但不能仅凭单样本证明所有合法空/满口袋、同/跨zone重登都已枚举完。
目标：从当前ZoneServer SendMyHenchData调用链和队列/TCP顺序证明哪条入图消息可作为0/3出战及0..20口袋67完整枚举屏障；有无其它入图路径/尾随67；查原客户端对应入图逻辑。给出应在何时标pets_snapshot_complete以及必须重置的边界。顺带确认121字节record保留/raw_hash合适，不展开所有成长字段或宠物管理。
限定交付精确地址/SHA/调用顺序、已有fixture验证、未解决问题与建议最小测试；不能动公共代码，不读控制台/登录/请求/缓存，不输出凭据。主agent目前NPC实服唯一操作权，任何agent不得同时游戏操作。
工具必须默认archive-only模式清楚标识，关键摘录/选定机器码归档；完整二进制校验接受显式路径。避免仅/tmp依赖。有限任务完成即交付，不需提交。
