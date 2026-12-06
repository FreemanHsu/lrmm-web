# T027 有限独立复核
基线1a3c727+当前worktree，主agent已集成T022/T024/T025。
只读审查gateway/standalone.py/navigation_blocks.py/pet_snapshot.py/entry.py/npc.py，web/navigation.js/world-player.js/npc-ui.js/live-connection.js及相关tests。必读docs/research/npc-approach-block.md/core-entry-barrier.md/npc-text-format.md和docs/CONTRACTS.md。
目标：找真实回归/竞态/错误完成标记；尤其NPC阻挡可见性/epoch/静态flags污染/所有channel，运行中添加阻挡与预测，宠物68屏障不可早于完整枚举/不能提前69，文本raw与原ID/非法编码/权限。
允许离线测试；禁止修改生产/其他测试/联网/实服/控制台/进程/缓存。只写docs/tasks/T027-placement-entry-review-delivery.md，问题及时发主agent。不要为未知机制发散为全客户端审查。子任务未完成总体目标。
