# T375–393阶段承接历史

以下为归档时CURRENT全文；其中旧进程、活跃标记、路径只表示各阶段历史，不代表当前事实。当前以docs/CURRENT.md为准。

# 当前持续任务

完整复现1707原客户端，交付长期可用猎人MM网页客户端。总目标未完成，不报整体百分比。范围FEATURES，公共接口/授权CONTRACTS，历史PROGRESS；本次前完整状态见tasks/T369-374-current-history.md及其前序历史索引。

## 仓库、运行与操作权

- 主库/唯一集成位置 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；main仍保留143063a，无remote/适用AGENTS。当前提交以Git为准，最近6c3f6b7接受保存与出售契约、d0be34c出售纯模型、1654516 SQL工具、75fa55e重登差异、01869d8重登工具、d4b3b9f旧提示修复、529347e在线静默修复。
- 自有网关**PID80279/父80184/session41464**，cwd主库，仅回环http://127.0.0.1:18800，**实际loaded 2f19f8560649cf1941a542b849235f69803d6bbc（76 Python文件）**。root已逐字核所有网关源与该commit，证明evidence/t390-loaded-runtime.json。原72437/72427在fresh offline48/close47完整复核后退出，旧session19552 exit143；首轮普通bind受刚关闭TCP TIME_WAIT影响，实际无任何监听，SO_REUSEADDR五端口均可用后正常脚本启动，未停止未知进程。
- **T392正常穿脱后offline52/retry0/world=null/connected=false/ready=false，last_close51 complete（三连接），zone_connections0**，装备capabilities/operation/history已公开；尚无本批实服88/89，不把加载成功当玩法验收。旧offline48/close47是前进程历史。下一操作须fresh GET，root唯一执行。
- root唯一游戏/SQL/console/进程/cache操作权；目前无在线角色，子agent仅离线。普通运行`LRMM_PYTHON=.venv/bin/python sh scripts/start.sh`，配置与缓存可用，无Windows运行依赖，不停止未知进程或抢占端口。出售生产接线已运行，T379单次实服已主验，T383存档与T384正常重登已核，下一普通装备穿脱。

## 最新角色资产与保存

专用uid1/角色slot1/type0/name1707120701，hero serial7716319698333339649；最后真实入图epoch47为057/(107,108)、level1、HP16/16、GP275、称号1、无出战宠、装备空。

- **当前11背包**：0=8326×1(duration10800)，1=8593×99，**2=8115×9**，**槽3已空（唯一出售5904×1）**，4..6=5905..5907各1，7/8=5908各1，9/10=5909各1，11=5910×1。T379实际收入275GP，其余槽位数量不变。
- 六宠全部口袋/装备槽0：**槽0=208 lv16 variant0 HP121/121 MP35/35**（T354复活、T359从出战0收回服务器首空0）；2=208 lv16 variant1 HP126，3=208 lv16 variant1 HP136，4=327 lv38 variant1 HP717，5=278 lv35 variant1 HP514，19=341 lv38 variant1 HP689。其余T304交换布局保持。
- **T370实际固定九SELECT保存核对通过**：目标SQL serial7716366045677772802已hench_order0/state0/HP121/MP35，8115槽2×9，其他已选字段与预期一致，零differences。348源/20离线采样/正常console退出已root核，evidence/t370-pet-management-save-01.json SHA945c67633c55c0c2dfed9f8001a8d76904064d981a1a17f73e87e1fa8479508e。仅selected fields；未证明last_check_time等未选列、原子保存队列或崩溃耐久。
- T248奖励墓碑b3162d4e-a9ee-4fa7-85f2-18b4a65e124f / SHA704a1dcb3dedcc3f9d47034fef8627876ead173c0ee0e9b37cf7bd27a0cfdb43不变，不重复领取。旧806购买授权已执行，不重复使用。
- arlen1707未动：历史T175为111/(176,116)、GP4172224835、8宠31物品；806槽17未使用，3704槽18×986，6162槽5×1，107槽6×3，170槽10×1。旧SQL T128不冒充本轮新实测。

## 已验子范围及保留失败

- T354唯一C3/A4/85 confirmed，卷轴10→9；整工具因未点正常同步及旧cleanup64KiB界限failed，T360续验epoch守卫拒绝零POST，T361恢复资产核对后正常退出。原报告全部保留，未重复消费。T363已修合法config至4MiB。
- **T359真实正常召唤/收回通过**：工具82ca3d8/loaded529347e，8D→8F+BC，再8C→53/8E/67首空0；取消零POST、reload后正常同步、105.029秒零Zone接收/3空心跳、同epoch41/retry0、资产不变、正常offline42。root295源/58响应/6图主验，evidence/t359-pet-management-live-01/report.json SHA480b5ac73273481e78f6ce45c674a54db407b7d75c751ff3818c2441358bb3a0。T368已修确认后旧选择提示，7专项/16收回/15口袋JS通过并登记默认脚本，未重做资产操作换截图。
- **T369原重登报告仍failed**，SHA81cd440e106c0b32a2cc88b42f75f387e7319c5993c69fc6952001d491332e0b。实际ready完整前像仅槽0 wire96..99由20912e00变00000000，其余716B与全部解析资产不变，正常cleanup offline44；后续面板截图/正常工具结束路径未执行。T373证明wire96来自局部封包对象而非真实H+58，Windows不消费为功能状态；root核4原源/5完整窗/12锚。仅接受固定失败报告的功能资产重入子范围，不宣称全720B一致，不推SQL计时归零，不为passed重登。T370只对该固定两SHA/固定4B差异建立证据桥。
- T364静默误断修复：69成功后首字节可等待，帧开始后有90秒期限，心跳30秒/发送3秒并监督失败；20新传输/54既有client、默认2984 Python/90.065秒及全部JS通过、无资源跳过，T367独审。首遍全量与T366编辑重叠的2个mock失败保留，稳定第二遍通过。此后新工具/提示/纯模型有各自相关回归，未把旧完整套件当新全量。
- 原T330正常移动/受阻/恢复、T334正常面板/画布/390px等可靠证据复用，不重复区域研究。NPC正价9F仍未实收，完整复现的其他缺口保持矩阵。

## 当前出售批次与文件归属

- **T379真实单件正常闭环已主验**：工具76aa669/loadedc550099，09:34:18–23UTC。NPC90实例16，唯一9E；实际原包9c10010232→850300→be13010000，源槽3移除且GP0→275，其他11物品与六宠全720B严格不变。正常预览取消零POST、reload后同步相同收据/零动作、正常退出offline46/close45。报告evidence/t379-shop-sale-live-01/report.json SHA c5c24499ffd9c9d744815b473dfc8b6f2a2aad1c03f60b04ce3a22a7d7f9d8b9，root核307源/59响应/4图并额外保存原包。收据0012b8cc-c3b8-4e28-9424-a3544af11443；**不再为验收重复出售**。
- 跨entry复用T359解析功能状态；只有已解释wire96..99差异，保留原包/哈希，不把T369失败改passed。T379当前entry交易全720B无排除。
- **T383固定九SELECT已root实测主验**：工具e0782d8，361源指纹/20次offline46/close45采样稳定，九查询且console正常退出；GP275、11物品/槽3已无记录、6宠及其它所选字段零differences。evidence/t383-shop-sale-save-01.json SHA4ac0374a45eee42742a0c48a6e9c5233bfbd917e76d2e35001520181e76d0e28。仅selected fields，不冒充原子队列/未选列/崩溃耐久或重登。agent已停写，无需重复SQL。
- **T384实际正常重登已root主验**：工具8171938/loadedc550099，唯一login/select/logout，epoch47真实入图，正常商店历史只读收据、背包GP275/11槽且3空全部可见；所有解析资产及本次全720B一致。正常offline48/close47完整，无9B/9E/资产操作。root核311源/59响应/2图；evidence/t384-shop-sale-reentry-live-01/report.json SHA472d6e6adacae1157a89f6f1d52941dfcce3da88c0d5f1466de654eb8b50ecae。agent已停写，不重复重登。
- **T385调查已停写并root主审**：docs/tasks/T385-equipment-intent.md，root重核4完整原源SHA/8机器窗口/旧T175报告，evidence/t385-root-static.json。88源85→角色BC→自己8A→可能宠物BC；89返首空85→角色BC/可能宠物BC→8B。普通不交换，level/type限制必须显示；专用lv1现有奖励装备需5级，arlen旧lv200的6162候选需先正常脱槽6的9004，必须fresh读资产，不用旧坐标/装备当现况。
- **T386纯模型已集成待本批清理**：隔离worktree `/Users/jun/.codex/worktrees/t386-equipment-intent/lrmm-web`，branch codex/t386-equipment-intent，base05aa504；仅新gateway/equipment_intent.py、专属unit/doc。已fa8a515→e2b98ab，agent停止/树干净无ignored，root审完整模型并64项装备相关通过。复用现codec；assets_confirmed仅双证，不是全宠物效果/保存。树暂留装备里程碑清理，不再写。root之后公共session/UI接线。
- **T387当前配置已root实际主验**：工具a902434固定一次查询/3offline48样本/正常console退出，三物品等级5/102/140、普通无时效slot6条件及hero0 mask201318434与原版静态预期一致；evidence/t387-equipment-configuration-01.json SHA1aabc8865782aa83e79d2dbf6ee8a150f25062b70e081c1d036e95adf3e412fd。root新增equipment_profiles内部provider与2测试通过，未接入运行网关。无需重复SQL。
- **T388已交付停写并集成**（52a7d21→fe24d18，root审152行/定向24组和全部42条默认Node通过；原子任务22组）：worktree `/Users/jun/.codex/worktrees/t388-equipment-ui/lrmm-web`，branch codex/t388-equipment-ui，base d5abfb4；仅新web/equipment-ui.js、既有tests/js/test_equipment_ui.js追加保留原被动测试、专属doc。正常bag内单步穿脱/限制/取消/收据恢复；无实服权，root持HTML/dispatcher/shared gate所有权。
- **T390 root公共接线**：前端已6de777c，正常bag穿脱入口、snapshot/SSE、sharedbusy、同步防重入paint；gateway/standalone.py已接T389真实生产链待提交，已loaded 2f19f85，尚未实服验证。记录tasks/T390-equipment-production-integration.md。
- **T391已root主验并停写**（Chrome159离线7组、61源/5图核验、390px可达、零错误，已归档evidence/t391-equipment-browser-04）：主库独占新增tests/browser/test_equipment_offline.py、专属doc与var/t391-equipment-browser-*，基线6de777c前端，只本机离线Chrome合成数据，无实服/SQL/凭据权，不改生产；root保留后台与总文档所有权。
- **T392已交付停写待root执行**（root审550行正常UI/请求预算/完整前像/清理，11专属离线测试通过）：主库仅新增tools/check_equipment_live.py、tests/unit/test_equipment_live_driver.py与专属doc，离线编写root用9004单次脱下/单次穿回浏览器驱动；必须fresh资产、未知停止后续，不允许子agent运行实服。
- **T393已只读复核停写**：实际Standalone blob与2f19f85相同，无新增阻断；额外2项实际单次观察/新66撤销旧pending验证通过，专属doc归档。无实服权。
- **T389已交付停写并集成**（248a28b→052defb；root删除测试临时接线后实际95相关通过，完整默认3178Python/101.815秒和全部JS/资源通过，无跳过）：worktree `/Users/jun/.codex/worktrees/t389-equipment-session/lrmm-web`，branch codex/t389-equipment-session，base1614216；仅新gateway/equipment_session.py、tests/unit/test_equipment_operation_session.py、专属doc。继承ShopSaleSession保持旧生命周期，共锁/真实write guard/资产双证+BC03/合法宠物属性投影/未知恢复；root持Standalone/HTTP/SSE/provider接线权，子agent无实服权。
- T375 UI65ad75a→6833f3b、T376 session ce2e049→15af005已主验集成c550099生产接线；两个旧工作树及分支/附件本里程碑已安全清理。T381只读审查停写，关键问题已解决；T382实际Chrome8组合成离线验收通过，报告evidence/t382-sale-browser-02。两文件浏览器结束后仅busy提示改正有精确差异记录，不冒充全源码重测。
- 默认3079Python/102.702s通过；首JS卷轴旧夹具缺新sale组件失败，改真组件后完整默认JS重跑通过，无资源跳过；新增HTTP/mode隔离后176shoptests通过；T379工具13专项通过。测试日志var/t380-*，详tasks/T380-sale-production-integration.md。生产可信价格来自T378当前只读配置，实际9C倍率50和85/BE权威结果本次均核实。

T372/T377原证据已主验：9B npc01→5B9C type/ratio，单件6B9E→85mode0→BE，GPcap4200000000；5904..5910非堆叠count1、附加全0、base550/825、原SCT列19=0不触发值2禁售、restrict列20=2的bit0未设。真实配置已T378核，仍须当次9C；收入由后端可信profile+当前9C给UI，不用购买tax/count解析卖回复。当前仅普通5904–5910单件机制及一件5904真实正常/刷新子范围；真实拒绝/未决断网及其它出售机制仍待，正常重登和SQL所选字段已核，不称完整出售系统已验收。

T347已实际只读配置：057/111 mob_able0，112/130为1，<=3级8个候选都在130（resource1/2/3/4/5/204/205/206、基础级1）。T371未发现已证057→130正常回路，保留缺口、不判本环境不可用；不重复SQL确认旧gate或扩大地图调查，优先NPC出售正常经济闭环。原057→111→112路线可用但112战斗安全未证。

## 里程碑清理与授权

T358已清理31旧任务worktree/分支/附件，T374已清理1套。本里程碑T380再清理T375/T376两套：已停止、原提交与cherry-pick逐文件/patch-id相同、无未提交/未跟踪/忽略产物，Git bundle先保存var/milestone-archives/t380，再非force移除tree及相应本地分支并取消附件；evidence/t380-sale-worktree-cleanup.json。清理时仅主库worktree、main及codex/1707-complete-client保留；随后按下一任务创建T386活跃隔离树/分支，必须保留；T383/T384在主库的独占成果已集成，无独立树；T385已停写归档，T386活跃保留。

用户已明确允许测试服任意虚拟资产使用，无需逐次审批；仍不得现实付费、删除重置角色存档、DB/规则概率/GM写入、共享中断、无关玩家交互或对外发布。凭据仅既有helper内存/输入流，不进stdout/argv/报告/截图。不修改旧目录，不重跑已完成操作凑证据。

## T390实现里程碑清理追加

T386/T388/T389三个任务实现已root审查集成并通过当前默认回归、T391离线Chrome、T393独审；不代表实服装备已验。三个执行者全部停写、tree无tracked/untracked/ignored改动且无var，原提交与cherry-pick完整patch/文件一致；先保存var/milestone-archives/t390/accepted-equipment-task-branches.bundle并verify，再非force remove worktree和expected-SHA条件删除仅对应task refs，附件已解除。证据evidence/t390-equipment-worktree-cleanup.json。仅保留main/current集成分支，T392活跃无独立树、主库独占三文件保留。上述条目的worktree路径仅历史证据，不再是活跃目录。

## 当前实服操作安排

root独占现有自有账号的slot0 arlen1707，目的仅验证当前9004槽6单次脱下、独立确认后单次穿回、刷新及正常退出。使用PID80279/父80184/session41464、loaded2f19f85；开始前仍需fresh offline48/last_close null核验。旧T175资产仅候选，必须以此次入图前像为准；不重复其它购买/卷轴/奖励/出售。第一步结果不明即不执行第二步，保留现况并恢复核对。T392其它执行者无任何实服权，脚本尚未运行。

T392-01实际入图epoch49正常退出，无装备POST：工具误把完整装备范围裁为0–10而拒绝合法slot11，已修14并新增回归；原failed报告归档。当前arlen实读111/(176,116)/level200/GP4172224835/HP39543/39543，背包20槽、装备11（槽6=9004×1 option8/10 synergy194/24 duration0），8宠；这仅本轮入图观察。尚未执行穿脱，下一轮fresh状态为准。正常offline50/close49，root仍持下一步唯一操作权。

T392-02普通9004穿脱真实主验已通过（工具e593c10/loaded2f19f85，10:17:38–43UTC）：epoch51，equipment6→pocket19→equipment6，双完整收据各一次，normal reload零重发，正常offline52/close51三连接complete/zone0/retry0。115源/62实际静态/6图核验和实际12包顺序均root核，evidence/t392-equipment-live-02/report.json SHA e5e8f86bbc5d828943c07af0f406092aa4ef4771478da6db069cc4e8238fc14c. 最终arlen111/(176,116)、GP4172224835、20背包/11装备全部布局恢复，9004完整附加不变；HP37609/max39543（脱下上限降低，穿回不治疗），8宠合法BC已投影，身份/原始source不变。具体pet最新数值见报告after_public，不沿旧T175 HP。SQL/重登尚待；不要重复穿脱只为补图。
