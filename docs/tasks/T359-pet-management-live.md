# T359 宠物召唤→收回正常玩家闭环验收工具

状态：**prepared，仅离线实现，未执行本工具的实服操作，待root验收**。
本任务只新增 `tests/browser/test_pet_management_live.py`、
`tests/unit/test_pet_management_live_harness.py` 和本文，没有提交。
root唯一实服权限保持；没有访问18800、凭据、SQL、console、网关进程或共享缓存。

## 前置与资产比较

不把“8115可复活”或地区磁盘配置korea当成真实成功。工具要求root显式传入真实T354报告路径及SHA，
核实际C3/A4/85单次计数、完整confirmed收据、10→9、slot1的A4派生投影、所有其余资产、
工具历史Git来源；原报告若失败，必须另有固定T361退出证明。历史记录保留，缺证据就拒绝启动。

编写期间root报告T354唯一C3实际已确认，但整体工具在reload未点击正常同步入口处failed，
且旧cleanup读取api/config的64KiB界限未容纳当前配置。**不能重跑卷轴消费，也不能把原failed改passed**。
root另行T361在自动恢复后的epoch39/retry4核完整资产和prior_session原confirmed，并唯一正常logout至offline40。
本工具接受这个**原失败消费证据+独立成功关闭证据**组合，不把任何状态改写，不宣称Chrome刷新已成功。
已仅只读root明确提供的两个脱敏报告，纯门禁及历史Git-source核验均通过，没有连接游戏。

- 原T354：SHA `045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d`。
- T361关闭：SHA `f475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828`；
  工具SHA `5b59f8a3854e32e0b89da9b5855527bb8dc73749584bdd7cc01d135e6666061c`。
- root计划归档 `docs/evidence/t354-scroll-live-and-recovery/consumption/report.json` 与同目录的 `close.json`。
  开发核验读取的是root指定原var路径；未制造或修改任何evidence文件。

组合门禁核39=35+4、真实retry4（绝不临时归零骗过验证器）、actual ready/oneZone、T215完整新120B、
其余全量资产/原奖励收据、历史confirmed显式prior_session、当前entry零C3、唯一logout和完整close39→offline40。
下一次T359要求root先独立fresh启动为retry0、offline epoch至少40，工具不重启、不替root操作。

正常进入专用slot1/name1707120701/type0/map057/hero lv1，核全12背包、装备空、gold0、六宠、
技能/任务/完整屏障及永久奖励收据。重登只允许epoch、player.entity_id、宠物会话generation与投影元数据变化。
T215复活后的新67应反映record30从1→0和stats10/11取原max12/13；工具比较真实新120B与该精确语义，
其余每个原字节保持。旧A4的origin仍是休眠原包，不能要求新origin/hash等于旧hash，也不声称永久身份。

## 正常可操作路径

正常登录→选slot1→点宠物面板→选口袋1/空出战0→取消并证明零POST→重选确认一次召唤。
必须实际8F与完整BC计数、同request_id和source_generation的权威confirmed收据、全量资产核对后，
才能通过正常收回select/confirm发一次8C。收回必须实际53/8E/完整67及权威confirmed，
目的槽由服务器首空决定，当前应0；不会额外移回原槽1。

若明确收到90且尚无8F/BC转换、完整资产不变、严格匹配的rejected收据，则记录
`outcome=level_rejected`、`bounded_management_confirmed=false`，正常结束。
这种`status=observed`只表示准确观察到拒绝，不表示召唤收回闭环成功。
任何未明/冲突/超时均failed；不自动重发、不消费卷轴或9F、不移动战斗/领奖/经济操作。

确认后最多一次普通网页reload，并点击现有“同步当前连接”按钮（GET/SSE）重新接入，
核原收据、完整资产和动作包计数未变，然后正常退出。`page.evaluate`仅只读现有UI字段；
所有游戏操作仅通过正常DOM click/select。截图限自身召唤/收回小面板，不截图其他玩家。

召唤允许目标从真实BC更新stats/synergy；收回复用T270/T278对基础原字节、装备和真实67的语义。
目标duration/budget仅在已证明的转换范围内可不同，完整原记录都保存；其余五宠、物品数量/附加字段、
金币、角色、位置、技能及任务严格不变。有序归属由冻结的生产观察器证明，公开累计计数本身不证明包顺序。

## 冻结、一次预算与安全清理

默认import/help/digest不联网。运行需root独占lease、完整工具commit/digest、独立已加载gateway commit、
当前offline/close/zone数（或显式fresh启动证明）、原报告路径/SHA和全新专属var目录。
实际HTTP静态响应逐文件hash比对；前后源树和HEAD不变，运行前核所有tracked bytes属于冻结commit。

HTTP POST只允许login/select、一次summon、一次recall和logout；异常时同owner lobby cancel与logout共享一次关闭预算。
预算在转发前消耗，未知投递不再尝试。源码白名单拒绝卷轴、9F、移动、战斗、宠物移动、奖励、resync等动作。

不明结果先保留同epoch/retry0/同角色/同地图的最终公开资产、operation及计数，再关闭捕获的自有连接。
记录不要求ready，也不会把最终看见confirmed的UI失败升级为正常验收成功。
每次cleanup读取、尤其读取认证配置后的再次读取，重新检查完整owner/map/epoch/retry；
替代会话不记录、不接管、不关闭，明确`root_action_required`。

## 离线验证与限制

```sh
python3 -B -m unittest discover -s tests/unit -p test_pet_management_live_harness.py -v
```

当前17项离线测试通过，包含成功路径及90拒绝的完整正常UI模拟、一次预算、缺包/缺收据、
T215前置记录变动、其它资产变动、前置报告拒绝、SHA绑定、源树/响应冻结、异常最后观测、
替代epoch/角色/map、config读取间owner更换及关闭不重试；原failed与独立T361组合、双SHA绑定、recovery资产/历史收据/关闭被篡改时拒绝。网络、subprocess、运行文件和真实浏览器均被mock禁止。
合成fixture仅在unit内存，绝不写入实际报告或docs/evidence；不是实服证据。

未证明：真实8D/8C是否被服务器接受、实际召唤/收回顺序与UI、重登后的真实资产、数据库保存、
Windows对照、任意断线恢复、全部等级或长期时效。T356磁盘korea只减少等级未知，不保证实际成功。
本工具验证的网页刷新不是故障注入或第二次游戏登录。

## root独占运行入口（未运行）

先由root集成并验收T363共享cleanup配置上限4MiB修复（复用原helper，不在T359复制），
提交与冻结本工具、独立fresh进程/loaded来源核查。
`--print-source-digest`只离线读取当前源码/资源；下列占位值必须替换为当次真实值，不能复用旧loaded或epoch。

```sh
.venv/bin/python tests/browser/test_pet_management_live.py --print-source-digest
```

```sh
.venv/bin/python tests/browser/test_pet_management_live.py \
  --exclusive-root-lease --fresh-start --expected-zone-connections 0 \
  --source-commit <工具完整40位提交> --source-digest <当前64位摘要> \
  --loaded-gateway-commit <独立核验的40位加载提交> \
  --expected-offline-epoch <fresh当前epoch至少40> \
  --revive-report docs/evidence/t354-scroll-live-and-recovery/consumption/report.json \
  --revive-report-sha256 045a3e72ddc0e35ffc045903921050051b3ef166139098e4fd8ee78700cd318d \
  --continuation-report docs/evidence/t354-scroll-live-and-recovery/close.json \
  --continuation-sha256 f475aa81c00ada0fd364155fb3a1bf6e1e1eb9beef60ba61031de946fd5e1828 \
  --output var/t359-pet-management-live-01
```

报告明确保留 `prior_original_status=failed`、原/接续两SHA和`prior_browser_refresh_verified=false`。
本轮成功必须另有实际召唤与收回各自proof、完整资产、正常刷新同步和正常关闭；不会借T361替代本轮验证。
输出必须全新，不覆盖失败材料。API根地址固定回环，脚本无任意目标/任意动作入口。


## T366 默认105秒受控在线观察增量

在正常召唤/收回（或准确等级拒绝）及reload→同步核验后、logout之前，默认执行独立
`observe_online_quiet`。真实monotonic累计至少105秒（硬核不少于100秒），每次正常Playwright等待最多5秒，
至多32次GET `/api/state`；总体原240秒截止增加固定120秒，保持360秒上限，不逐轮续期。
不新增游戏POST、不操作client、不模拟心跳或消息。每轮核同epoch/retry0/connected/ready、
完整最终资产、所有相关operation、包计数单调及游戏发送计数不变；正常协议None心跳允许并记录。

每轮先保存最终自有观测及公开接收计数差异，再验证；断线、重试、资产/收据变化、计数回退、
额外POST或时钟停滞均失败，不升级成功，交给既有安全cleanup。105秒内外界消息可增加，
此时仅 `sustained_online_verified=true`、`observed_condition=online_with_incoming_traffic`；
只有整个窗口Zone接收包计数不变才标记 `pure_zone_silence_verified=true`。
当前公开state没有精确最后Zone接收时间，显式 `last_zone_receive_available=false`；
不读取私有last_rx，不把轮询时间假造为真实收包时刻，不证明TCP层没有零碎字节。

增量离线验证后共20项通过（0.551秒）：注入单调时钟完整走105秒，22次样本且每次等待≤5秒；
正常无消息与持续有消息分开分类；95秒断线保留最终readyfalse及失败样本；
资产/operation/发送计数/POST变化和停滞时钟拒绝。完整正常UI成功/拒绝两分支均实际运行此函数、
仅时间等待为mock，不增加POST。本任务未执行真实静默验证，最终是否有超过90秒的真正Zone包静默由实服报告决定。


T365独审P2修复：原T366从首次GET发出前计时，若该GET耗时6秒，105秒总耗时仅有99秒的计数观察，
会过早标记纯静默。现以首次完整GET返回时刻作为计数证据起点，首样本elapsed=0；
另记request_start_monotonic、first_sample_monotonic、preflight_delay_seconds，首GET耗时不计入105秒。
每次GET的完成时刻在写报告前采样，整体360秒截止、32样本与5秒单次等待不变。
新增6秒首GET回归必须总耗时111秒、首GET之后完整105秒/22样本，旧停滞时钟及断线用例保持。
修复后仅跑本工具定向21项（未重跑全量、未实服），结果见交付消息。
