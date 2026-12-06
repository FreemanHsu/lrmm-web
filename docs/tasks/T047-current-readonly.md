# T047 新提交真实只读登录验证
基线0aa3fa3；唯一实服执行者主agent。已确认自有网关72780、父72773、cwd主仓库、HTTPoffline且connected=false；只重启该进程及启动脚本自有SSH控制连接，不触碰共享ZoneServer。
角色arlen1707，操作前离线112/(78,89)，8宠、19背包+11装备，基线t036-core-partial-sql/inventory-sql。允许登录、查看口袋/肖像/装备和正常退出；无移动、战斗、拾取、穿脱或消费。运行tests/browser/test_current_client_readonly.py；检查真实原图和8宠/30物品一致、禁止操作包为零。租约已释放。

结果：PASS，真实Chrome、新网关78919加载0aa3fa3；八宠槽位/种类与30条物品记录精确一致，20格口袋中5个原图及slot4肖像正常，实际铠甲/武器/颜色与es017加载。主agent目视截图通过。禁止操作opcode计数全0、JS异常0、正常退出epoch2/offline。证据t047-current-readonly.json及两截图。没有新的穿脱8A/B或技能实服结果；不是原Windows同场景像素对照。
