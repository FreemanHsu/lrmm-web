# T760 · root学习验证脚本有限独立复核

只读审查主库1cab292+root未提交tests/browser/test_learning_playable_live.py和tests/unit/test_learning_playable_live_driver.py；T758隔离实现尚未合入，不评其未提交代码。目标：核新--learn-targets 4/8或4,8分支的单次经济发送、前后金币/SP/技能/全非目标资产、结果不明停止、恢复不重发/正常退出；检查有没有会导致额外消费或错误“通过”的具体问题。原强击路径保留，source_hashes/OwnedSession共用。

必读T759、本脚本/共享live_owned_session、T757已归档两行配置以及现SkillLearningSession已确认调用顺序相关小段。基线旧T704只作工具历史，fresh自有slot2名称/类型实际核验，不借历史坐标/金币写入。费用当前4=30000/8=6000GP，SP0/新level0。root唯一实服权，全部虚拟资产已授权。

只允许写本任务文件追加review结论；不改任何代码/测试/公共记录，不创建worktree，无联网/SQL/Chrome/账号/缓存/原资料写入。不启动任何游戏或进程。可执行纯14项driver单元；发现具体缺陷给文件行/触发/最小修复，不要求全经济套件重复跑。返回有限结论/未验边界，完成停止。不得将只读审查标真实验收。

## 有限独立复核结论（2026-12-09）

已读 T759、T757 及归档两行配置、完整 driver/OwnedSession/14项专项，以及当前 SkillLearningSession 的 candidate、pending 发布、单次发送、四回执完成与恢复顺序；未读取 T758 隔离代码。实际主库 HEAD 为 `1cab2928d5c0dde180db2722594ca55f505dae5a`。本轮没有发现可具体复现的额外消费或错误通过缺陷，有限审查可供 root 验收；不代表目标技能已实服通过。

- `test_learning_playable_live.py:267-279,285-306` 使用当次 roster 的 slot2/名称/type 核验，以及 fresh 完整资产前像；4/8分别仅扣30000/6000GP，SP不变、新技能恰为level0/allocated_sp0。全技能保留重复行比较，完整背包、角色稳定属性、宠物属性与装备、任务、Full44/合成技术均核对；MP明确仅检查有效范围，位置及实体编号按共享恢复语义不做资产恒等比较。已有技能1/2不被历史基线固定值阻挡。
- `live_owned_session.py:62-112` 在发送前核对精确意图、新UUID与源码冻结并消耗 armed，一次确认最多放行一条POST；未知/错误立即抛出，外层只走正常退出，不继续第二学习或重发。driver 的区服累计预算要求每项学习只增一次A6，且无升级、施放、物品等额外opcode。菜单路径本身排除201，preview/cancel不放行POST。
- 旧阶段误判专项：driver `:296` 的终态等待没有单独筛request_id，但当前 `SkillLearningSession:393-396` 在发送等待及HTTP返回前已将当前operation发布为pending，`:299-300` 又严格验证当前skill/request_id/完整expected与observed；因此不能用前一技能的confirmed通过第二项验收。四种实际原包还受发送前文件offset和当前epoch限制，A7另核当前NPC/request/revision。
- `:310-316` 只做已完成操作的显式恢复，要求新epoch完整快照、精确累计资产和仅100/105区服握手写入、仅一条resync浏览器POST；正常退出须由共享close验证离线、完整last_close及零zone连接后才标passed。源码漂移仍允许logout。保留原默认强击路径，本次不重新启动旧实服验证。

纯检查命令 `PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_learning_playable_live_driver.py -v`：14/14通过。没有启动浏览器、游戏或后台服务，没有网络、SQL、账号、原资料、缓存或其他代码/记录写入。

审查字节SHA256：driver `cbe40be93a0c9eeeacba4d72345c0d3c72bf6743f51d71a9dd3b3e690431d0b1`；专项 `4f4ef6c2c7298cd145acbc1cddd5152fc48dd338b6788f92c8110ced7d3e9640`；共享OwnedSession `3cc129ce0fcbb5c39c17ed45f5b5dad55272168bca3fb0e6fe74f961845b22fd`；SkillLearningSession `2ad62cf89edaa020b14064f29e0f2601174323fc0b648d332b2d89c392d8548f`；T757归档 `4562774c949c9f510968df08e6156688350248862a36c30897c17d56cec6fd0c`。

未验边界：T758集成后的候选/UI和正常Chrome交互、真实4/8学习及恢复/保存、拒绝/部分结果断线/随机切点、原MYD静态字段解码、升级与施放。14项为纯守卫/资产专项，不冒称整条driver已用仿真或真实会话执行；根应继续既定T759正常页面与有限实服闭环，无需因本结论重复全经济套件。任务完成，停止操作。
