# T1667 · 023无活动宠有界接近197

基线c48a1b07；只读CURRENT/有效CONTRACTS、既有导航/成长源码及固定归档。只写本目录；无新测试套件、网络、浏览器、SQL、游戏/服务动作。当前offline926/slot2六口袋。下述是root接线建议，不是新路线已验证。

## 最小可复用入口

1. root先完成003→006→023原门与完整entry认证/资产核验。006/attr101原出口x230..234,y182..193，023新66到达范围x28..35,y168..177来自`test_map113_live.GATES014`；实际新66位置、owner generation及当前碰撞以本次收到的为准。
2. 无活动宠时调用 `test_pet_leaf_collection_live.growth_search_goals(s)`：先 `test_natural_leaf_live.layer4_goals(s)` 从**当前**collision metadata等4且flags可行的格子按距当前latest.target排序，至少间隔8，最多3个提示。不是新怪出生框，也不筛当前entity必须在layer4。
3. 若当前metadata无layer4，该函数复用 `growth_history_waypoint()`：固定T618三份report/raw/root-proof SHA，重解epoch226唯一原6C，返回023/[189,126]/navigation_only及source metadata，**不返回旧id/generation**。这是现有已验有限导航提示；不能直接对该坐标攻击或把到达视作见怪。
4. root继续既有 `test_fireball_live.walk(x,goal,transition=None,limit=...,candidate_guard=...,stop_when=...)`。`PLAN`正常网页 `worldPreview.planMove(goal,{route:'astar',maxSteps:1..8,maxNativeSteps:9})`，`walk`冻结options/body后经OwnedSession.write和 `worldPreview.command`，保留当前__ownedPartyContext、正常75、currentplan/dispatch及严格资产门。`candidate_guard`只能筛尚未发送计划，不重发已执行段；内侧move排除任何gate，根仍对raw reported/native/角色身份/健康逐段核。
5. 每个完整短段后重新读取当前197。无宠不能使用现 `fireball_growth_once.CANDIDATE`（它需要sim.pets slot1和motion1、选择single宠1，必然空）。最窄root只读判据复用 `fireball_prerequisite_growth.current_target(s,key,map_id='023')` / 旧 `q.target` 的当前身份，外加当前网页owner本地位置和原latest.cell分别到当前怪cell及target的原native路径均可行、≤25点、全metadata<100，限制当前距离≤24，current epoch/gen/HP正、local routes/segment idle及无pending。它只证明“可以尝试下一准备段”，不授权attack。
6. 满足上述条件即结束无宠导航；保留完整检查点后正常pocket1→active0。原召唤及owner seed/fullmotion需T1664/T1665和root完整回调核；不可自己把latest C/T或deadline改成stationary。召唤后用当前宠的正常CANDIDATE重新证明同代197几何，再进入已有一次attack/完整settlement/recall三轮机制。召唤改变可见性、target换代/死亡或宠路径不满足时不得沿先前主人路径强行攻击。

`stop_when(s)`可以只读访问root当前page，任何getter/资产错误须立即抛出；不能吞成“没怪”。函数在每轮开始检查，前轮正常walk已有local reached/原75检查；初次调用还需root已核local idle。UI local reached只是正常动作结束，不等于服务器arrival或保存。

## 旧实际路线及限额

`history.json`直接从两份gzip归档抽取：

- T1019 actual02/epoch669：初始023[166,39]，**先召唤**，10段owner+pet正常移动，目标依序 `[166,51],[166,63],[166,75],[166,87],[166,99],[166,111],[166,123],[166,135],[178,134],[180,122]`，采用原[189,126]导航提示后取得当前197。它并非从本次左下arrival范围出发，也不是无宠路线；不能复制这10个目标当新航点序列。
- T1019 actual05/epoch676：初始[180,122]，零walk、两只当前197，各主人/208+2600。说明旧近区可见过197，不证明未来该处生成/数量/安全。原actual02还发生宠半血并停，风险不能抹掉。
- 旧 `GrowthRun.approach_enemy`：fresh最多3秒只读等待，最多3个不同当前目标；无候选时最多3个layer4提示（无layer则仅1个历史提示）；整个growth最多24导航段，旧每段goal_prefix最多12路径步，native≤17点/reported≤49点。旧总体600秒含30秒关闭储备，570秒后停新业务。

建议新root将**023无宠接近**单列最多24次正常短段/≤300秒、最多上述3提示（fallback仅1），且受其整个路线租约总限额约束。新公共walk每段≤8与旧12不同，24段只是一条保守上限，不保证从新arrival能达历史近区。全部候选/所有提示耗尽、无当前197、当前路径不安全或资产/健康异常，正常退出并保留真实末态；不为凑样本无限绕行/重登。此300秒为建议执行预算，不是原协议常量；root可在合同收紧。不得将路线剩余段数重置为另一个无限预算，也不暗增到原零move成长租约。

## 不能原样复用的地方

- `GrowthRun.normal` 已登录/选角/认证并在Lv>=20直接关闭，且先summon再approach；当前角色已Lv20。整个旧CLI不可执行来满足本需求。
- `GrowthRun.approach_enemy/pace/walk` 依赖活动0的 `pet_navigation`、双actors/75+76、GrowthBudget一召唤等状态；无宠只复用提示选择/当前target/纯导航思想，不调用旧method冒充兼容。
- 旧 `test_natural_leaf_live.Run.walk` 走 `worldPreview.live.move([target])`、自己的armed/budget及t613Events授权；root当前OwnedSession/normalcommand应继续走现 `test_fireball_live.walk`，不复制其私有登录/事件栈。
- 旧 `navigation(s,goal,gate=None,pacing=False)` 是纯当前snapshot→Node NAV计算，可核reported原native和pacing；它要求owner position_valid、budget1..32、elapsed≤600000，NAV内侧metadata<100/12秒pacing、17/49双路径。`remaining_ms`只是节奏估计，不可作为server arrival或改变raw source。当前rootcandidate/dispatch几何仍是最终写门。
- 旧scope要求278/variant1、旧成长目的未满20；最新925不能套它。T1664新map profile/当前全资产ledger负责，不削HPMP/六原67/库存/44/skills/SP/计时保护。原任务1/2已完成，不拾叶/重交任务。

## 未闭合与交付

从新arrival范围到当前197的完整当前路径、此刻NPC障碍/怪物、HP风险、召后宠双native均未验证。当前无活动宠只降低移动复杂度，不证明安全。无怪必须如实停止，不把第三轮494误作197或单纯异步等待问题。root沿原owned认证与多门完整资产桥接，不能用此导航建议替代。

`extract_history.py`仅读取固定归档；`extract.log`与`source-sha256.json`可复现历史路线。初次临时只读输出将walk.before误当dict而报AttributeError（实际为两actor列表），未写/修改原件，最终提取器显式验证list；不属于产品/游戏失败。未扩新驱动或测试，现停止。
