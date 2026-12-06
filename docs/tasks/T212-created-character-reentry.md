# T212 · 已初始化新角色的被动正常重登入验收工具

2026-12-07，分派生产基线6168fa8。状态：**仅工具准备与离线mock通过，等待root审查冻结和实际执行；不是实服通过。** 独占修改本任务三个文件，没有共享生产代码修改、Git操作、真实HTTP/config/Chrome/SQL、服务或进程操作。没有调用或重跑已完成的T193首次入图main，也没有执行旧T200 SQL工具。

## 固定范围

新角色slot1/name1707120701/type0/level1，现已完成首次入图且T200存档init_pos_layer=0。唯一正常流程：正常页面manualLogin（`#character-login`）→实际02两行及旧slot0完整公开行SHA保护→明确勾选slot1→一次06→真实130/(134,157)完整online→本人HUD/空PetUI与真实资源检查→正常logout。正常POST严格login/select/logout三次，不提供参数改变角色、地图、操作或目标。

不移动、不触发NPC对话、不召唤、不拾取、不施法、不执行资产操作、创建、首次初始化或SQL。允许只读技能面板本地打开。固定旧02保护来自T186归档；它不是旧slot0资产SQL重验。首次入图T193工具保持原样且严禁重跑。

## 历史锚与当前代码

工具固定读取归档，拒绝替换路径和字节变更：

- T200 `docs/evidence/t200-created-character-entry-save-01.json`，SHA256 `7ca5527da66b88d64a4bc76d3d2d415a3b10b05c3d3db7adddf35aa772d6082b`。
- T193 `docs/evidence/t193-created-character-entry-live-01/report.json`，SHA256 `9b815deda1b8f59b938add894b1e7c2d19a87e8dac573589f683e23bffc8fc9a`。
- T186沿用既有固定字节pin及旧02完整公开行摘要。

T200成功/read_only/console_logged_out及完整阶段、同serial/创建字段、init_layer0、存档130/(134,157)/gold0与六表空资产条件逐项核对；serial只内存比较，不复制进新报告。T193初始及退出前稳定资产摘要必须同为`ff4103795673f4a800c26d609eaf32d0a51eacf4b517e595a9a934914e4bb02c`。另读当前已导出的map130静态256×256 flags，固定(134,157)须可通行；不把预览127/128当出生点，也不把静态格写入live state。实际66、page/sim与已存档坐标必须分别吻合。

这些是**历史证据锚，不声明旧SQL执行于新代码，也不要求旧gateway摘要等于新代码**。当前源码/生成资源以本工具独立摘要钉住，包括所有gateway Python、web JS/CSS/HTML、导入helper、地图130和实际web静态资源，另保留实际HTTP200资源文件SHA并结束复核。每正常POST前与执行结束检查source及commit一致。

root必须核实实际加载新backend，再传完整`--source-commit`及`--loaded-source-digest`。磁盘摘要和root声明不是自动证明正在运行进程的版本。本工具不重启网关；当前历史31196旧665360d不被当作加载了6168fa8。新进程的epoch不保证为0：创建适配器会从已完成记录恢复水位。root实际已核48d38eb新版39791/39784启动后offline1/retry0；该1来自固定T186创建epoch1，未发生本次游戏连接。参数必须声明实际预期epoch，不允许更换目标或动作。生产未改，工具修订只需重新冻结，不要求再次重启。

## 未来执行门禁（本次未执行）

```sh
python3 -B tests/browser/test_created_character_reentry_live.py --print-source-digest
python3 -B tests/browser/test_created_character_reentry_live.py \
  --exclusive-root-lease --allow-passive-reentry \
  --source-commit <root实际冻结并加载的完整40位commit> \
  --loaded-source-digest <上述摘要且root核实已加载> \
  --expected-offline-epoch 1 \
  --output var/t212-created-character-reentry-live-01
```

所有参数缺一拒绝；独立digest模式不能混用执行参数。输出必须全新仓库var子目录，拒绝已有目录、越界、符号链接。固定origin`http://127.0.0.1:18800`，第一网络请求只能无代理/无重定向GET state；必须standalone/offline/connected false/ready false、root预期epoch/retry0。已有会话拒绝，不启动Chrome、不关闭他人。非零初始epoch通常要求先前完整关闭；唯一无last_close的例外是下述固定已完成创建水位的新启动状态，不能将任意null close解释为安全。

只允许GET现有静态资源、config/state/events；POST按固定阶段/body/ownerctx；拒绝远程、端口变化、query/fragment、WebSocket、其它方法/路由。login/select各一次预算，logout/cancel共享一次close预算，派发前消费，不因异常补发。真实SSE必须浏览器GET及200；无mock、状态注入或替换页面行为。Manager00/02与唯一06、Zone64/69严格次数，禁止所有其它Zone动作，retry必须全程0。

## 页面与NPC的证明范围

复用T193纯快照、外观与HUD校验：实际map130/本人坐标、地图注册及ground/object资源、精确`0:0:0:8569`头像supported且图像ready、80背包槽/20宠物槽、金币和空装备/skills与页面一致。正常入口结束前再次比较实际空资产摘要。

PetUI必须绑定真实world、无selection/flight或pet_operation、来源下拉仅空占位、三个空active目标、确认和取消禁用、20个空pocket槽且无core图像。来源/目标下拉是否整体disabled仅记录，因为当前正常存活空宠状态可以展开但没有可选来源；不将它误断言为必须整体禁用。没有点击召唤按钮。

若正常renderer drawOrder包含实际kind5/resource383，且当前图像ready和完整sprite bounds处于游戏canvas内，则核对实际state相同resource/cell、`npc:383`→`np028`→`npc/383.png`与profile及实际HTTP200资源。只从renderer已加载image提取其当前frame，保存`npc383-renderer-frame.png`，明确标注**isolated loaded renderer frame，不是世界画面截图或Windows视觉比对**。不绘制虚构实体、不调用动作、不改变canvas/DOM/角色状态；不会纳入foreign玩家或名字。该图不能证明遮挡/世界合成像素。

无可见383或图像未ready记录`npc_coverage=partial_unverified`，不伪造出现、加载或全验收；被动登入主流程仍可passed，root必须连同该覆盖字段报告。仅本人status/position/gold与空PetUI、空pocket DOM裁剪，无世界canvas、全页、其他玩家、账户列表或认证资料。

## 失败、清理与证据

复用T193 pure Once/owner cleanup，不调用T193 main。只在准备派发自己的login后取得清理责任；失败waiting优先同identity cancel，online只正常logout。清理前及读取token后再次检查本轮epoch/retry，变化时停止并标root_action_required，绝不关闭被替换会话。close预算已消费不重发。正常结束须last_close同轮epoch、complete=true、精确login/manager/zone，offline epoch+1且retry0，等待页面正常断开文案。

runtime报告只保存白名单公开摘要/固定路径/状态码/包计数/阶段，不保存原state/config、token、serial、raw02或外部异常文本。preflight CLI异常也按固定stage与异常类型脱敏。源/资源漂移、浏览器异常、请求被阻止或未完整退出均失败；失败证据保留，不重登/补偿/写库。

## 离线验证

```sh
python3 -B -m unittest discover -s tests/unit -p test_created_character_reentry_harness.py -v
```

**29项通过。** 完整main只在内存HTTP/Chrome mock中运行，覆盖正常三POST/真实接口SSE门禁的合成证据、画面失败保留初始观察再logout、lobby失败仅cancel、owner丢失不清理、初始已有会话零POST/零Chrome/零清理。纯检查覆盖inert import/参数、digest不运行Git/HTTP、offline epoch/retry、固定归档字节、静态格与实际66坐标、旧02保护、空资产、PetUI、NPC实际kind/resource/cell/映射与缺失partial、禁用动作opcode、一次预算、cleanup owner及脱敏。历史fixtures仅导入纯构造器，旧T193 main未调用。临时mock截图字节不是真实图像证据。

交付后由root审阅冻结；本任务准备不代表新backend加载、实服重登入、召唤、NPC奖励或当前SQL验收。


## root重启后水位修正（仍未执行T212实服）

root在48d38eb生产基线重启自有网关后，实际GET公开状态为offline1/retry0/last_close null/packet_counts空。`gateway/character_creation_session.py:42`的`init_character_creation`会用既有完成记录提升epoch和selection序号，故旧“新进程必为offline0、非零必有close”假设错误。本次仅改T212三个文件，没有读取journal/config、执行网络/游戏/SQL或操作进程/Git；生产不变。

`offline_preflight`的固定新启动分支要求：

- root显式预期epoch必须与实际相同，且实际为1；standalone/offline/connected false/ready false/retry0。
- `creation_last_result`严格字段集合、类型和值等于固定T186归档公开记录：request_id `deb012e1-81f9-43d5-80d6-5fa6cd480fe1`，epoch1/selection_id1/slot1/name1707120701/type0/head8569，status created_unverified、phase completed、listed/sent/active均true。只比公开state，不读取实际journal。
- transport严格为last_close null、manager_login_result null、zone_port null、zone_connections整数0、handoffs空列表，无缺字段/额外字段或布尔冒充整数。
- world/map/character_selection/creation_operation/creation_previous/pending/transition/dialog均null；characters/latest/transitions空列表；creation_unavailable false、dropped_old_updates整数0、packet_counts严格空字典（即使计数值0的残留key也拒绝）。

第一GET和实际login派发前都重验，报告保存`offline_preflight.kind=fresh_boot_fixed_creation_watermark`，不复制完整创建记录。任何损坏/不同身份/未完成创建、遗留packet、Zone/Manager连接迹象、世界/选择/动作痕迹均拒绝；last_close存在但complete=false不能走新启动分支。正常完整close分支保持原有边界。

新增6项测试（含字段矩阵subtests）：只用公开值无需文件/网络、新启动锚与T186字节pin一致、完成记录各字段损坏/缺失、包和游戏/创建活动、连接痕迹/缺transport字段，以及完整main mock确认epoch1→2→3且只有login/select/logout。当前总计29项通过；此mock不代表真实网关已登录。
