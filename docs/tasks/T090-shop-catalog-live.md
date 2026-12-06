# T090 · 只读目录真实浏览器验收脚本
基线b88bcf0+root当前T086/T089工作树。子agent只写tests/browser/test_shop_catalog_live.py及本任务单；不得执行脚本或任何网络/SQL/浏览器/游戏/关进程，也不提交。先读CURRENT/CONTRACTS、T086/T089、tests/browser/test_npc_live.py（只读不可import其顶层）、test_manager_login_live.py/test_selfheal_visual_live.py及web/shop-ui.js/world-player.js/gateway/shop_session.py。root持未来游戏租约并运行。当前HTTP91460/f5760f7离线，磁盘新目录尚未加载。
写CLI --output必填新var路径，root事前确认网关代码。目标真实Chrome自有arlen1707：仅login、普通移动112→111（既有出口22,178）、接近111杂货商人resource66/(175,120)，只读目录，close/refresh/同ID防重/旧epoch本地拒绝、一次自己的断线恢复、正常relogin与logout。禁止攻击/技能/拾取/物品/9D/付费传送/SQL/修改服务。所有8宠30物品与T063 before.assets/T082一致；金币4172224935保持。初始可112或111，其他图停止；起点不硬写旧cell。原核心/装备/药水986保护。
采用短步nav.find+findNative与live pending/模拟route空门禁；每次读当下权威session/map，正常过112→111后采用新落点，不猜固定。接近66停距<=12且visible，目标取175附近可走格，不能走中心3x3阻挡；服务端reported_near16仍最终校验。有界时间/步数/重复位置停止，异常finally强制正常logout，仅关自己的连接；失效时先保留报告，不自动经济重发。首次测试不战斗，不攻击位置污染。选择当次entity.key不得写死索引。
记录真实9C目录全部原字段/slot顺序（21条sale有重复，不排序去重，不假设价格/税率、3704并不在66表）；对照现服数字sale种类/数量可report，不预造订单。目录received后同IDHTTP最多回缓存无新9B；刷新同epoch目录无新9B。close确认hidden，无9B/9D；手动重新open一次；过期close不得关新目录。旧epochopen本地拒绝无新9B；fault只自有zone，恢复不得自动打开/重发9B且资产/金钱不变；可手动再open确认新流。最后正常relogin无9B自动请求，再正常logout。实时pending-close只有实际观测到pending才计覆盖，不制造/不把已received关闭当pending验证。
API/事件记录仅白名单结构、source SHA/HEAD/Chrome/每段map/cell/epoch/packet counts/资产金币，绝不保存config token或原auth数据。source_hashes_stable，禁止游戏发送opcode核对（只允许64/69/72/9B/heartbeat）。浏览器错误必须记录；截图实际目录前后只无凭据UI。import现有safe函数state/force_own_logout/assets可，勿import顶层执行模块。程序无实际运行交付说明与py_compile即可；root负责审查/运行/归档。

子任务已交付待主验（2026-12-07）：新增 `tests/browser/test_shop_catalog_live.py`，强制新 `--output var/...`，仅在main运行。完整读取上述接口和参考；未import有顶层执行的NPC脚本。脚本按实时epoch/map和pending/模拟route空门禁短步移动，单段最多6个A*格、native路径最多8步，单图180命令/360秒/重复位置3次停止；切图发生在idle等待内外均接收新111权威落点。每段保护T063的8宠30物品/3704槽18×986和金币4172224935，并以T082成功记录校验基线。T089只读数字行从 `docs/evidence/t089-bumai-shop-context.json` 读取，9C保留全部解码字段、重复和slot顺序，只报告kind/resource多重集对照。

预备真实流程：初始登录→必要的112出口→111接近当次可见66→首次目录→同ID缓存→同epoch refresh→received关闭→显式第二目录→拒绝旧close→一次自有zone fault→恢复无自动目录→拒绝旧epoch open→显式新流目录并关闭→正常relogin无自动目录→正常logout。仅白名单HTTP POST可通过浏览器拦截，游戏发送只允许64/69/72/9B/heartbeat；每段及失败清理前写报告，异常finally强制正常logout，只关闭本浏览器和自有会话。截图局限商店panel，不采集凭据页。source SHA/HEAD/Chrome、结构化API/事件/资产证据入报告，不采集config/token/认证原包。Chrome console诊断单列，只有对应明确serverRejected且实际HTTP400的两次旧请求拒绝可豁免，pageerror及其他HTTP/console错误仍失败。

仅执行 `python3 -m py_compile tests/browser/test_shop_catalog_live.py`，通过；未执行脚本、浏览器、网络、SQL、游戏或进程操作，未提交。主通知当前网关已更新为HTTP93333/5eb8c1f且offline，由主独占T090游戏操作权；加载代码与磁盘指纹的运行前确认仍由主负责。运行入口：`python3 tests/browser/test_shop_catalog_live.py --output var/t090-shop-catalog-live-<fresh-suffix>`。

待验边界：本交付无真实9C证据；pending-close明确covered=false（只统计实际pending事件，不制造延迟，不把received-close当pending-close）；无购买/卖出/价格税额推算、52通知异常、SQL serial复核、其他NPC/其他玩家操作。脚本全部行为仍需主审并持租约实际运行后归档，py_compile不是功能通过。

主复审修正测试预期：实际bridge.py明确拒绝为409，不是400；已统一409和serverRejected双证，未修改网关或放宽其它错误。已有favicon.ico缺失404为无关装饰请求，单独记录cosmetic_http不算玩法失败，其他资源/JS错误仍失败。root已加载5eb8c1f到HTTP93333、持唯一T090操作权，起始仍112/(78,89)、8宠30物品/金币保护，脚本尚未运行。

主验真实PASS：HTTP93333加载5eb8c1f，脚本66dcd4a。20次短移动112→111，新66落200,119，再至176,116；当次NPC5:2/resource66。三次手动9B→9C21行、tax100，含重复项且与T089种类多重集相同；806实际slot0/13/base100。同ID缓存/刷新无9B、关闭无游戏包、旧关闭/旧epoch明确409、一次本连接断线恢复与正常重登不重放。8宠30物品/4172224935GP始终一致，最终111/(176,116)、offline epoch6、游戏租约释放。主看过真实截图。pending-close仅离线覆盖，实服本轮未覆盖；无9D/购买/新SQLserial证据。
