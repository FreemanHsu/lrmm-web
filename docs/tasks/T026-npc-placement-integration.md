# T026 NPC阻挡与文本集成验收（主agent）
基线1a3c727，当前worktree变更；T022/T023静态结论已审阅，未把静态研究当新实服结果。
实现：gateway/navigation_blocks.py提供地图有效范围内3×3 mask7；standalone在权威NPC出现/位置更新记忆中心，world.npc_block_centers跨可见性删除保留，新66清空；加载flags副本叠加；npc_blocks SSE携带当前完整中心集；网页Navigation私有base副本，hydrate替换、新事件叠加，所有查询/伙伴channel共用flags。新阻挡取消未开始预测边，不伪造服务器移动。
自动拾取接近及传送步行遇重复无进展最多3次后停止；普通地图点击本来只发送一次。未知纠正不命名为NPC错误。
T024独占npc.py/npc-ui/test文本；T025独占entry.py/pet_snapshot/newtest；主agent独占其它集成文件。未生成缓存/未动原资源。
验收计划：默认离线、原失败案例Nav+网关无包拒绝、visibility持久/epochreset、实际111角色旁只读打开281/显示换行/不向已知阻挡发送72/刷新恢复；测试租约另登记，无付费选项、无消耗。

独立T027发现两P1均修复并复验：在途预测终点新增阻挡时，自由权威cell纠正清除失效边；新66清seen避免孤立旧68满足新入图，同时ready要求pet_snapshot.complete。默认143Python+JS通过（var/t026-final-default.log，无地图跳过）；最终实际数量以日志为准。
首次离线Chrome等npcUI初始化30秒超时，诊断静态资源完整/无初始化JS错误，正在复跑；不把该失败写成通过。原EXE/ZoneServer/地图五源NPC阻挡、文本三源复验均通过。
离线Chrome复跑通过：正文@@空行、按钮内换行、原ID256、纯文本无HTML、未核验选项禁用、phase清窗。初次初始化超时未再次出现，原因未证实，保留为偶发启动待观察；不是通过修改超时掩盖。
