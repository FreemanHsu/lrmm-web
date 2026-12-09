# T884 · 113/114当前自然怪物配置只读提示

T881 actual01探路跨已知出口、actual02真实114两次内部移动仍无当前可见怪，两次均零98且正常下线（473/475）。不重复登录猜坐标；root在当前无游戏会话下，复用已验证s_mob字段与owned_console_query读取固定113/114全部六组配置及mob_able，至多64行/20字段、两zone，未知/溢出/退出失败不认完整。不查账号表、不写DB/规则；配置仅用于正常步行提示，不能造运行对象或技能目标。两SELECT非原子快照，不据零可见称环境不可用。

工具check_area_damage_hunting_maps.py、输出var/t884-hunting-maps-01.json；读取后将现map metadata对应layer转为候选正常内部位置，施放仍要求fresh可见真实怪。root唯一实服/SQL操作权，原13单次预算尚未使用。
