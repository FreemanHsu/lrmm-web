# T088 · 当前返回商店路由只读核验
root独占控制台/SQL租约，游戏HTTP91460加载f5760f7保持离线（磁盘商店工作树未加载）。固定查询111..114的s_gate和s_npc数字字段；仅读取部署quest41.lua SHA，与T085原脚本交叉核对。无游戏/数据库写入/共享服务重启/物品或金币操作。其他agent均只离线。输出var/t088-shop-route-context.json，console退出后释放。

已主验：当前6条gate闭合于111–114，NPC281/type51/111/(133,89)，56与66为type2；两部署quest41 SHA均匹配4dabc8e6...b81ae。首轮查询成功但文件名误写quest41.lua过滤为空；未把空当部署缺失，改为quest41_实际名后复核通过，原失败输出保留var。console_logged_out=true，租约释放。
