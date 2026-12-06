# T089 · 当前111杂货商人目录前置
root独占只读控制台租约，游戏HTTP91460/f5760f7保持offline。仅读当前NPC66（已T088 type2/map111/175,120）、其全部sale数字行和3704配置；原N0066.sct已SHA926b3e...2b39确认menu_type2/杂货商人/买@卖。目的采用通用9B/9C机制在已支持地图验证，避免为单一90先依赖付费传送。工具check_bumai_shop_context.py、输出var/t089-bumai-shop-context.json；无游戏/金币/物品操作，结束退出console并释放。

已主验：66/type2/111/(175,120)，21条sale_type2/buy_ratio50，含重复且无3704；原menu_type2与买@卖同机制。console_logged_out=true，SQL租约释放。根接入66只读policy并通过shop_capabilities把已审map/name/open发布到页面，UI不复制NPC号分支；18组Node、6整合Python通过，完整回归/Chrome进行中。无购买、不去重目录。
