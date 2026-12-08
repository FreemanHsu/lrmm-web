# T841 · 既有3/7自用有限实服驱动

分工基线73e87ed；root随后集成NPC资源至6ebfe41，生产操作仍由root独占。本任务只改`tests/browser/test_self_effect_family_live.py`、既有对应unit文件、本说明及`var/t841-review`，无worktree、无提交，无Chrome、网络/API/SQL、游戏、配置、缓存或进程操作。当前仅离线交付，不是3/7真实成功记录。

新增显式`--existing-self-family`，原无flag main/run及全部原函数AST保持不变。`--self-check`为纯离线专项，拒绝与execute/output/pid混用；实际执行须同时给existing模式、execute、正gateway-pid与全新`var/t841-self-effect-actual*`直系目录。仍用OwnedSession登录、唯一已武装POST、原包截取、快照和正常退出，无新传输/恢复框架。

root执行形状：`python3 -B tests/browser/test_self_effect_family_live.py --existing-self-family --execute --gateway-pid <root-owned-pid> --output var/t841-self-effect-actual01`。本任务未执行此命令。参数pid是root attestation，不冒称驱动验证了进程租约；启动/独占/capture由root控制。

## 有限玩家流程与预算

正常选择slot0 arlen1707，读取当次完整角色、18技能、19背包、11装备、八宠、44/技法、本人效果与MP；当前须在113、存活、整队静止，无战斗/拾取/移动未决，两精确已学能力为3lv5和7lv5，fresh MP至少100。历史MP915不作前像。任何fresh不符停止，不改选slot2、不学习/加点/购买/用物品/移动/战斗，不重试技能。

正常I依次3lv5与7lv5，每次预览/取消零POST，再新预览和一次98。3为50MP/effect3/5500ms/6000ms共享冷却，7为50MP/effect5/6500ms/7000ms。确认只接受本次request_id/epoch/skill/level的MP、99和45三证；原包独立核当前owner相邻BD扣50、匹配99成功与本人45开始，保存完整MP观察序列。相邻MP先自然增加再扣50可接受；多次或其它下降失败。开始后只有实际45 action1结束才继续，不以duration计时结束。3的结束5500ms早于冷却6000ms，因此结束后另以当前bridge_ms和已确认收据started_ms+cooldown_ms+250有界等待；这是发送节奏，不是结束证据。

两次完成后一次resync、正常退出、正常重登、最后正常退出。HTTP严格有序九次：login、select、cast3、cast7、resync、logout、login、select、logout。原zone写计数只增两次152；恢复与重登各仅100/105，无重放。三次entry均核实际完整66与当前owner空效果，不能补旧ACK。预览、已确认、恢复、重登各保存正常页截图。失败仍尝试本人正常退出；已发送却未核完的logout不会再发一次。

## 资产与证据边界

复用stable_assets固定全部非MP主人属性、GP、经验、技能/SP、背包/装备完整其它字段、宠物身份/等级/经验/属性/装备及44。T840已确认3/7仅影响服务器受击计算，本次无战斗；不为假想效果放开其它14属性。未知变化停止并留原快照，不由驱动预测或补正。

时效沿T489已证九计时项：背包940/1411/1412/1050/4225/1051的type2，以及装备9315/9001/9485的type1；只能正值递减，且不超过本次实测elapsed+5秒量化余量。其它含背包type1和宠装备时效精确不变，不能将所有duration直接忽略。全流程上界360秒，超时停止。

主人仅允许当次50MP消费和自然MP回复。活动宠HP/MP允许自然回复，口袋宠仍精确。每次已取快照同epoch均与前一观察比，非消费下降失败；恢复/重登允许自然增量回到fresh保护底线，HP/MP跨epoch差异逐项另列`cross_epoch_vitals`，低于fresh非消耗底线仍停止。设置`natural_gains_persistence_claimed=false`，不把恢复后的差异抹去或声称持续回复保存。主人HP保持精确；各运动slot与自己的fresh cell/target比，不新增宠与主人同格的队形规则。

现有public stable_assets不包含存档serial或原始记录未定义字节；本次不是SQL保存验证。原包/全部快照保留以供root复核。缺少拒绝、未决切点、同槽覆盖、反伤/减伤实战、低级或学习、原视觉音频等均继续欠验，不因为两次自用完成而标整个技能完整。

## 离线验证与交接

`python3 -B tests/browser/test_self_effect_family_live.py --self-check`：17项通过（原7、新10）。包含原函数AST与73e87ed精确对照、当前profile/资产缺失及漂移、九timer有限递减边界、同epoch回复下降/跨epoch单列及底线、MP单次消费、各宠自身位置、原BD/99/45归属与扣费、完整66恢复、九HTTP预算、参数禁止执行边界。真实CLI运行，无Chrome或API。输出存`var/t841-review/self-check.txt`；另存离线摘要/hash供root归档。

root另将T810 actual03历史完整fresh_assets送入新资产函数，适配通过；此为历史形状复用，不是fresh执行前像。本任务完成后停止写入，由root有限复核并执行实服，过程中只以新的实际证据更新任务结论。
