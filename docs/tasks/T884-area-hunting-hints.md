# T884 · 113/114当前自然怪物配置只读提示

T881 actual01探路跨已知出口、actual02真实114两次内部移动仍无当前可见怪，两次均零98且正常下线（473/475）。不重复登录猜坐标；root在当前无游戏会话下，复用已验证s_mob字段与owned_console_query读取固定113/114全部六组配置及mob_able，至多64行/20字段、两zone，未知/溢出/退出失败不认完整。不查账号表、不写DB/规则；配置仅用于正常步行提示，不能造运行对象或技能目标。两SELECT非原子快照，不据零可见称环境不可用。

工具check_area_damage_hunting_maps.py、输出var/t884-hunting-maps-01.json；读取后将现map metadata对应layer转为候选正常内部位置，施放仍要求fresh可见真实怪。root唯一实服/SQL操作权，原13单次预算尚未使用。

当前9ba0c02固定查询通过、两控制台正常退出：113/114 mob_able均1，10行全部六组保留；114资源412/386/418在原layer1、385/423在layer2。原map114已缓存ordered_regions中最近layer2 x70..93/y175..201，actual02最后正常目标[38,200]仍在区域外。新增hunting策略用当前config的layer和原region只选步行候选，至多18段、每步全队native内部路径门禁、真实可见怪就停止并一次fresh位置同步。无怪物构造、没有从配置指定目标ID；真实施放仍fresh校验。8驱动专项与113/114真实缓存出口反例通过。
