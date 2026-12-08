# T765 · 有限角色复活实服驱动独审

共同cfc7247后root未提交工作树，主库只读评审指定tests/browser/test_hero_revival_live.py，连同live_owned_session.py/test_fireball_live.py/已冻结CONTRACTS/T761证据/T764任务。只允许本任务记录输出，不能改任何生产或驱动、不能网络/实服/SQL/Chrome/进程/配置/cache/原目录，不执行驱动。root唯一实服权。

有限目标：寻找会多消耗/乱发、旧操作误确认、错误资产通过、实服未知仍继续新动作、异常未关闭的具体缺陷。只评当前角色15级/宠全口袋/无装备/057→003自然死亡/唯一C0/回城/移动/正常重登闭环，已有导航与所有权工具复用不重做系统审计。核读实际代码，报告可复现位置/影响/最小修复；若无具体问题即报告有限无发现和未验证边界。没有权限执行真实验证；完成即停止。不递归代理。

## 2026-12-09 独审结果

仅静态读取指定驱动、OwnedSession、已审walk、complete及冻结T761/C0契约；为核实计数和资产投影，只读查看现有entry/standalone的相关字段。未运行测试或驱动，未联网/游戏/SQL/Chrome/进程检查/配置/cache操作；仅改本任务单。root同期维护驱动和独立测试。

1. **P1，已由root修复并静态复核：任意异常在死亡后被吞，允许未明继续C0。** 首次读取版本 `test_hero_revival_live.py:44–68` 用覆盖整个导航/资产/目标选择/attack/stop的 `except Exception`，只要随后 `dead(s)` 成立便继续。例：attack/stop HTTP超时或非200之后真实死亡，即仍可走C0。最小修复是只在walk调用处接纳明确的死亡导航中止，全部HTTP/资产/其它异常向外终止。root已改为当前 `walk_or_observed_death:36–45`，仅捕获两条精确本地导航AssertionError，并要求当前完整死亡、无guard/pageerror、每个已提交请求HTTP200；当前 `run:56–74` 的attack/stop已不在捕获块内。已复核，不要求重研导航或扩展实服。

2. **P2，已由root修复并局部静态复核：重登可在地点/生命恢复错误时标通过。** 修前 `test_hero_revival_live.py:92–96` 只核固定资产、累计经验、HP>0和C0零重放；`protected:18–28` 特意排除了地图/位置/HPMP。因此同资产但重登地图003、HP1或MP0仍满足 `relogin_verified=True`。当前 `:92–93` 保存已审walk完成后的实际地图与本人latest.target，并写入expected_saved_location；`:95–97` 明确要求重登地图/cell精确匹配、`hp==stats[10]==stats[12]>0`、`stats[11]==stats[13]`，同时保留固定资产和经验比较。原缺口关闭，无需扩展操作范围。root报告四项driverunit通过（含P1不能吞HTTP/Timeout）；本独审未自行运行或据此声称实服通过。

其余有界路径静态无具体新增阻塞：OwnedSession guard在dispatch前消耗一次授权并生成全会话唯一请求ID；正常取消不授权POST；C0只一处调用且没有自动重试；恢复确认要求当前唯一request_id、confirmed、非prior_session、新epoch与to.epoch，之后才进行移动；同GameClient切图保留packet_counts，重认证清空，C0计数检查与当前契约相符。完整固定资产比较覆盖GP/库存/装备/六口袋宠主要资产/技能SP/任务/0x44，Lv15累计经验独立核对。正常两次close均须OwnedSession确认offline、连接关闭完成及zone_connections=0后才能passed；失败外层finally仍尝试关闭并记录cleanup_error，无法关闭时不宣称关闭成功。

边界：本任务不代替root驱动单测、真实死亡/C0/B0/新66原包核查、选定保存核对；高等级损失、特殊图、其它断线切点与Windows原窗仍是既有欠项。原包当前仅归档并计算hash，真实性原包核查仍由root本批验收负责，不以本独审认定已完成实服。

结束状态：两项具体发现均已修复并静态复核；限定驱动范围无剩余已知阻塞。已停止，不扩审或开展实服。
