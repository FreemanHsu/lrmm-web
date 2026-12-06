# T026 NPC阻挡与文本集成验收（主agent）
基线1a3c727，当前worktree变更；T022/T023静态结论已审阅，未把静态研究当新实服结果。
实现：gateway/navigation_blocks.py提供地图有效范围内3×3 mask7；standalone在权威NPC出现/位置更新记忆中心，world.npc_block_centers跨可见性删除保留，新66清空；加载flags副本叠加；npc_blocks SSE携带当前完整中心集；网页Navigation私有base副本，hydrate替换、新事件叠加，所有查询/伙伴channel共用flags。新阻挡取消未开始预测边，不伪造服务器移动。
自动拾取接近及传送步行遇重复无进展最多3次后停止；普通地图点击本来只发送一次。未知纠正不命名为NPC错误。
T024独占npc.py/npc-ui/test文本；T025独占entry.py/pet_snapshot/newtest；主agent独占其它集成文件。未生成缓存/未动原资源。
验收计划：默认离线、原失败案例Nav+网关无包拒绝、visibility持久/epochreset、实际111角色旁只读打开281/显示换行/不向已知阻挡发送72/刷新恢复；测试租约另登记，无付费选项、无消耗。

独立T027发现两P1均修复并复验：在途预测终点新增阻挡时，自由权威cell纠正清除失效边；新66清seen避免孤立旧68满足新入图，同时ready要求pet_snapshot.complete。默认143Python+JS通过（var/t026-final-default.log，无地图跳过）；最终实际数量以日志为准。
首次离线Chrome等npcUI初始化30秒超时，诊断静态资源完整/无初始化JS错误，正在复跑；不把该失败写成通过。原EXE/ZoneServer/地图五源NPC阻挡、文本三源复验均通过。
离线Chrome复跑通过：正文@@空行、按钮内换行、原ID256、纯文本无HTML、未核验选项禁用、phase清窗。初次初始化超时未再次出现，原因未证实，保留为偶发启动待观察；不是通过修改超时掩盖。

实服租约：主agent独占当前配置自有账号/角色arlen1707；目标NPC281旁导航/换行/快照恢复；历史前态111/(133,87)，3704槽18×986。执行前已核对旧PID68022 cwd本repo、HTTPoffline且connectedfalse，安全终止其自有网关，启动681af67。无agent游戏权限，结束条件正常下线、库存与六宠身份不变，记录新进程及报告。

真实验收完成：网关70814加载681af67，Chrome真实登录111/(133,87)，原132,88 rawflag0叠加7，网页command与API均拒绝，72发送数无增加；132,87→133,87安全往返；281只读A7的@/@@换行与原ID2..7保持，付费选项全禁用。实际六份120字节记录与完整快照；自有断线重登后库存、六宠身份一致、NPC阻挡重新建立，正常下线。3704仍18×986，无消耗/转移。
第一次实服脚本在ready后立即要求NPC已出现而失败，0经济操作且正常下线；NPC可见性在69之后异步到达，脚本修为等待本epoch已观察281再断言。失败报告单独保留t026-npc-visibility-timing-failure.json；生产代码未为消除断言而改变时序。
实服租约已释放。当前自有网关70814/127.0.0.1:18800离线，源码仍681af67，尚未加载T028未提交纯模块。证据t026-npc-placement-live.json/png；离线Chrome独立证据t026-npc-text-browser.json。
剩余边界：未观测NPC仍未知；动态NPC搬迁/地图服务重载/其它动态占位不在本次验收；无新原Windows运行截图/字体ACP对照；零宠与冲突仅离线；核心获取尚未实现/未实服。
