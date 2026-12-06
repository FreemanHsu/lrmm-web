# T077 · 当前普通商店配置核验
942566a基线。主独占SQL/控制台租约，游戏HTTP88943/9afa807 offline epoch6，角色无连接；子agent严格静态研究。固定SELECT NPC90位置/type、全部3704售卖引用及普通物品价格/堆叠，再核对正在运行ZoneServer SHA；禁止任何库写、服务重启或游戏请求。工具tools/check_basic_shop_context.py，凭据只在内存传stdin，无原控制台输出。报告var/t077-shop-context.json，输出后退出自有控制台login并释放租约。

PASS并释放SQL租约：当前90/type2/map57/(100,104)，唯一3704售卖引用90/type2/buy_ratio50，3704价格10000/maxCnt999/require_level0/restrict_type262；运行两ZoneServer及磁盘SHA匹配T066研究。两次控制台操作均退出login，未改库/重启/游戏请求。静态倍率得基础5000，但当次9C目录槽/税率/营业仍未知，不能以SQL替代实服目录。
