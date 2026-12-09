# T1103 · 首次 slot2 主人 F4376 有限驱动准备合同

状态：有限离线编码完成，未登录、未执行任何游戏操作。独立树t1103/分支codex/t1103-delayed-f-live-flow，共同基线7571b8a4。root 负责冻结最终源、runtime/lease、唯一实服、审计和完整关闭；本合同不授权本子任务实服。

## 1. 已核历史，不能代替 fresh 前像

读 `var/t1090-pet18-other-actual02/report.json` 的 `steps[step=final_assets].state`，不是不存在的顶层 final_assets：epoch772、slot2角色1707120702/type0、057、(88,113)、GP8004676、HP73/73、MP15/15。六宠均storage1，槽0..5；背包18条，无4376，历史首空槽13。terminal epoch773/offline、normal_close_verified=true。

报告 SHA256 `582ce126a017a4f24ce7565adfa316032cfe427204b1a9eac409543e273b6954`；原包 SHA256 `720fd945e567037955636c57bd546d477665138f3c800491c97e8ed107e87a8b`。本次只提取最后快照，不把原报告的 observed 状态改为 pass，也不重新声称全部原包已审。

T851 actual02 原 failed 证据经现有 T852 `evidence()` 离线核验：当时4376买2、槽19用后剩1、BD03/11=15，原报告/原包固定SHA及双证均通过。T852恢复报告 status=passed、正常关闭、recovery/protected_assets_verified=true，报告SHA `d8159704921b8978368aaee4bb39af9b252a29e62f2dc577bbfb5c4d7bd52c00`。这些是既有普通背包入口证据，既不能证明当前有药，也不能证明新F入口。

新执行必须从 root 当次已核完整 offline/close 出发，重新正常登录、选择 slot2，按当次完整66/67/68/43/44冻结资产。禁止把 epoch772、坐标、槽13、旧50GP单价、GP余额、旧source/hash作为动作依据。新前像如有4376，走已有首堆用1分支，采购/移动预算降为0；如没有，才允许下述一次采购。历史资产差异单独列出，未知资产变化先停报root，不用历史值覆盖新快照。

## 2. 文件归属与显式模式

| 归属 | 允许变更 |
|---|---|
| 驱动子任务独立树 | `tests/browser/quickbar_member_item_flow.py`，在现有流程内增加 keyword-only `mode='slot0-owner3704'` / 显式 `mode='slot2-owner4376'`；默认完整保留旧行为。新增 `tests/unit/test_quickbar_delayed_member_item_flow.py`，必要旧unit兼容断言；`docs/tasks/T1103-delayed-f-live-flow.md` 与独占 var/t1103 离线日志。 |
| root | T1052 root envelope 的新独占适配产物（建议 `var/t1103_root_runner.py`）、runtime/lease、源指纹/HTTP源验收、实服唯一入口、归档、公共任务记录。不得原位覆盖旧 T1052 封装和原证。 |
| 只复用不改 | `live_owned_session.py` / `live_navigation.js`、`test_mp_consumable_live.py`、T852恢复驱动、gateway/web/client/standalone 与公共缓存。 |

不复制新的 transport、认证、导航或采购驱动栈。原 T1052 `CHARACTER='arlen1707', SLOT=0, ITEM=3704, PROFILE=zero-delay, stat10/hp/full` 不可用于新模式；不能临时改模块全局常量。旧3705/T679基线与T851“必须无药、买2、剩1、退出重登”也不能沿用为新流程。角色选择slot2与主人actor slot0是不同字段：新模式仍以 Digit1 选择主人actor0，绝不选宠slot2。

## 3. 当次边界与资源合同

模式固定角色slot2/name1707120702/type0/map057；无活动宠，fresh六口袋完整集合固定当次身份/120B原记录/hash。完整ready、connected、online、pendingNone、无拾取/战斗/未决经济操作。主人唯一latest actor0、当前epoch/entry/generation、权威位置有效、无position_requires_resync；每次动作前与dispatch再核，不接受旧代重新出现的同ID。

明确冻结 root context `{epoch,retry,transport,map,entity_id,entry_generation,attempt}`；正常恢复仅凭现有认证/完整关闭证明采用新context。完整14 stats及alias、有界HP/MP、主人存活；初始43/44、背包、装备、金币、任务、技能、宠物完整投影基线在fresh记录。root lease max_seconds600；flow资产观察显式max_seconds600，不能继续默用旧180导致有界采购后假失败。不得延长lease或重置起点。

唯一4376能力须真类型逐字段吻合：`profile_id=ordinary-character-stat-delayed-v1,item=4376,target=3,quantity=1,stat_index=11,stat=mp,maximum_stat=max_mp,amount=20,client_delay_ms=231`。沿用 delayed_state 的same-item-client-delay-v1形状/epoch校验；新增实际使用门禁须确认当前同IDremaining、blocked、capacity共同得出的有效delay为0。缺字段/null/bool/NaN/旧epoch均不是0。复用现有 shared delay UI 与原sender；未知或正值不武装POST，不排到期自动使用。允许有界等待正常UI可用，届时重新冻结首堆、选择和全部上下文，最后callback/dispatch仍重核。

源记录必须完整八整数 `{slot,item,count,option,option_level,duration,synergy,synergy_level}`，slot0..79、count1..999、五附加字段全0。全背包按数值槽排序取第一4376；坏首堆直接停止，不能跳后堆。fresh已有药只用一次；新买药只买1、用1，源最终删除，不能把不存在的槽填成count0。

## 4. 无源时唯一NPC90采购，最大500GP

复用 T851 正常页商店及 `navigation/npc`：最多12次普通主人移动、每次一条原 `/api/move`，无宠无切图；规划路径2..17点、权威报告路径及碰撞fresh，单次应答8秒、pacing<=12000ms（既有250ms余量）、全程受600秒lease约束。仅正常前进/侧向接近，不重发超时目标。既有(100,104)只能在NPC未可见时作为有限导航提示，绝不证明NPC存在/接近/价格。可见NPC90必须唯一且存活；开店前重核完整已报告路线距当前NPC<=16，不能仅看推演终点。第12次移动后应再核近距；已到达可继续，不因旧 for-else 自动判失败。

最多一次 `/api/shop/open`，fresh `npc_key`/resource90，0x9B计数+1；新的0x9C必须由原parser还原并与当前catalog逐字段相同（npc/mode/tax/items），revision/request_id绑定当前epoch/owner/NPC。唯一kind2/resource4376行、mode0、tax_ratio真整数100、base_price真整数>0、当前purchase capability允许该profile。可信价格来自本次实际9C、能力和当前UI报价相互一致，不取历史50GP或自行推定别的税率。

固定quantity1，`total=base_price`（税率100），`0<total<=500` 且fresh余额足够；这是旧T851双件<=1000的单件上限，不是声称服务器当前价格500。源仍不存在，首个实际空槽以fresh全68/当前背包计算并再次核。采购预览/取消零POST，再选择同一当前行，唯一buy请求：`{epoch,npc_key,expected_resource:90,revision,slot:catalog_slot,expected:{kind:2,resource:4376,base_price,tax_ratio:100,quantity:1,total,profile_id}}`；原商店sender发唯一9D。

必须当前request_id的shop_operation confirmed，原窗口唯一85为完整新4376×1/首空槽，实际BE为fresh_gold-total，双证及完整资产差分均吻合；仅余额变化/HTTP200不足。任一unknown/conflict/timeout停止后续用药。确认后一次正常shop-close（不另计zone写）。原 `delayed_purchase()` 固定2件、`delayed_use_proof()` 固定剩1，不可原样调用；只在本flow增加小范围数量1逻辑，复用相同parsers，不修改历史helper。

## 5. 唯一F1及原证

正常DOM绑定F1 `item:4376:0`；主人caster0/page0，Digit1唯一当前owner成员。正常pointer预览与取消零POST，不能用pointer确认替代F动作。保存快捷槽binding、member revision、owner身份/generation/entry、源八字段及delay，按F之前再核唯一成员与正常UI可用；每次按键均keyup，防repeat。只一次F1，经当前quickbar→公共CharacterStatItemUI→既有 `/api/inventory/use-stat` 原sender。请求仅 `{epoch,source_slot,expected,request_id}`，UI生成canonical UUID；禁止伪造目标/额外profile字段绕过当前合同。

raw起始完整行offset应在before_use fresh快照之前取得；窗口用epoch、before_use.bridge_ms、结果snapshot.bridge_ms及有限字节end共同裁剪。收据当前request/source/epoch（epoch在外层state，不要求不存在的receipt.epoch）、profile/stat/index和observed source+stat两证。原85精确count-1或count1时清槽，原BD03/11记录MP值；期望值min(beforeMP+20,maxMP)，不得用68/BC补ACK。原84只以受守卫完整HTTP意图和zone:send:132+1证明，RX文件不能伪称抓到84。若自然MP变化使窄期望无法判定，保留原包/异常，停止而非重用或放宽资产判定。

按F前安装既有只读真实gameplay.event观察器，原handler原样执行，最多20条；记录同epoch4376真实positive remaining<=232、shared delay UI与结果文案，最多观察3秒，finally恢复handler。错过231ms窗口标为“delay登记观察欠项”，不改成功收据、不再按一次F补证；完整双证已确认时仍可正常硬刷新/完成态恢复并关闭。不能把本轮满MP消费称“回复20”。

## 6. 全窗口资产、恢复、退出及预算

分别保留 fresh、每次move、catalog、before_buy/purchase_result、before_use/use_result、reload、before_resync/recovered、final_assets。相邻及初始到当前的完整保护资产比较；唯一允许的经济差是买入+1/GP-total、使用-1。主人HP/MP自然上升单列、不接受任何再次下降；全部六口袋宠HP/MP/装备/身份保持精确，不能借用旧slot0活动543计时或活动宠活力豁免。既有白名单inventory duration只允许原有界规则，未知计时不自动放行。跨entry原67仅沿用已审96..99连接字段差异并记录，不能忽略其它raw；全43/44与其余保护资产相同。

一次硬刷新零POST，同epoch/source/writes/receipt，不可自动重发。只有confirmed当前双证及完整差分通过才能一次 `/api/resync`；重新完整66+全部67+68+43/44、正确角色、六口袋、源最终数量/删除、GP相符；新zone仅0x64/0x69认证，无84/9D/move重放。正常退出一次，核offline、worldNone/latest空/无pending、zerozone、完整login/manager/全部zone关闭链。无需退出后再登录，不复制T851额外重登。

成功HTTP序列：已有源=`login,select,use-stat,resync,logout`（5次）；采购源=`login,select,move×0..12,shop/open,shop/buy,shop/close,use-stat,resync,logout`（8..20次）。硬刷新/绑定/选择/pointer取消不增加POST。旧epochzone认证64/69外只可移动0x72(114)×0..12、开店0x9B(155)×1、采购0x9D(157)×1、用药0x84(132)×1；shop-close零zone。不要沿用T851初版错误0x75移动计数。若fresh已有源，所有move/shop计数必须0。

业务任一步未知即停止，无第二购买、第二F、补发移动、第二resync。root原once guard在进入route.continue_时保留may-send证据，即使随后异常也不回滚预算。失败只尝试仍可证明本人context的正常logout；已dispatch logout不再发；恢复未知/身份变更无法安全adopt则保留root_action_required，不借旧entry关闭别人的连接。pending时不使用resync作为补ACK手段。

## 7. 编码前应冻结的窄验收

显式模式/角色与actor槽区分、旧3704默认兼容；已有首堆/坏首堆/同ID多槽；无源买1、首空改变、价税真类型、超500/余额不足/旧9C/重复85或错BE；清槽85与两证两序/缺证/旧epoch；owner唯一成员revision变化、delay0→正/null/旧代及最终callback拒绝；正确114预算与第12步到达、无第13移动；源/GP/宠raw/任一主人MP再次下降；硬刷新零写、只一次完成态resync、no retry/close已派发不重发。纯离线fixture/实际parser测试，不运行浏览器或实服，不修改旧failed结果。

准备结论：历史最后背包无4376，因此执行设计须包含“fresh再次确认无源后NPC90普通买1，上限500GP”的可选分支。实现只增现有F flow显式slot2/4376模式与有限采购桥接；root封装独立核新模式全部字段和预算后才可实服。

## root派工授权

编码共同基线为本task提交。root确认本合同有限范围：现有flow显式slot2-owner4376、新窄unit、本task与独占var/t1103；不改公共sender/导航/缓存或主库。fresh无源时可在root实际lease内普通买1件、总额<=500GP，属于用户已授权测试服虚拟资产，不再逐次询问；本子任务仍无任何实服权限。最多12次既有移动、单次F/恢复/退出、完整资产与120B守卫。完整合同已根审；适用AGENTS须先查，完成有限commit后停止待验收。

## 离线交付与root对接

`run(x, raw, entry_offset, *, mode='slot0-owner3704')` 默认不变；显式 `mode='slot2-owner4376'` 才允许可选采购。现有 `current/choose/entry_proof/receipt_proof` 接受同名keyword mode；`asset_observation` 增加mode/bought/spent，在同一初始600秒窗口容纳唯一买1/用1。新模式允许正常move ACK的reported cell!=target，不改任何权威坐标，仍要求position_valid/no resync/no pending/唯一主人与六口袋；主人generation0合法，宠generation继续>0。

纯helpers：`delayed_ready`、`purchase_plan`、`purchase_proof`、`window_packets`、`check_selection`、`owner_vital_window`；只读UI `normal_selection` 与既有流程采购桥 `acquire_delayed`。purchase_plan强校当前ordinary-4376-v1/max_count999/ordinary-zero-v1能力，真正新9C行/税/余额/首空；purchase_proof复用原inventory_delta/gold_update，两序均可、重复85/BE不放行。原T851/T852 helpers未改。

root boundary新增阶段：`before_move(fresh,s)` / `after_move(s,after)`，`before_open(fresh,s)` / `after_open(s,catalog)`，`before_buy(catalog,before)` / `after_buy(before,after)`，`after_shop_close(after,closed)`。其余fresh/before_use/after_use/after_reload/before_resync/recovered/before_close沿旧接口，全部必须返回True。root须在实际dispatch独立重核context、lease、预算、当前源/首空与最新成员revision/delay；本flow不替代root封装。

移动使用原body `{epoch,actors:[{slot:0,generation,target}]}`，不加UI UUID、不使用OwnedSession的fresh=True（请求ID来自gateway回复）。shop-open/shop-buy/use-stat沿原UI fresh UUID；resync/close沿既有原API。pacing后重算fresh可见NPC，最后第12步到达再核near。没有新增transport、认证、导航、catch后业务重发、独立CLI或浏览器启动。

新增report：quick_item_mode、maximum_gp（有源0/无源500）、quantity_bought、total_price、purchase_proof、purchase_cancel_zero_POST、pointer_cancel_zero_POST、normal_selection（含revision）、delay_events/delay_registration_observed/delay_observation_debt。原target_item、quick_item_proof、quick_item_asset_observations、fresh_raw/recovery_raw保留。每次新模式observe包含owner_wire_vitals：从fresh至当前完整实际BD03/10/11及恢复66逐相邻核验，终态后下降又上升仍留decreases并停止。新entry另用实际43 parser与44 payload核对；不以不存在的initial_sections['0x43']为依据。未知delay或原包缺失停止，错过正231ms观察仅登记债务，不额外消耗。

命令：`python3 -B -m unittest discover -s tests/unit -p 'test_quickbar*member_item_flow.py' -v`。29项通过：新16项、旧13项；包括实际历史入图66/全部67/68/43/44、双方原包两序、买1清槽、首堆/首空、真类型/价税、自然MP后再下降、12步末次near、原move形状、已有源完整F/reload/resync、无源完整buy1/F/reload/resync内存流程、unknown buy/use无后续业务与再次run拒绝。内存流程只代替浏览器对象；不称新实服、正常Chrome或公共callback实测，公共末次delay守卫由root既有T1096/T1100验证负责。

原失败保留：unit-01为13项新测试失败，原因是本驱动误把主人generation0当无效；修为真整数>=0后unit-02的26项通过，补采购全流程/原43/44后unit-03的29项通过。没有改历史实际failed状态。日志SHA256：

- `var/t1103/unit-01.log`：`63803954edb1a81633bb3ee6dfc73024000e1575228a4cbfd2cf6cbf8224937d`
- `var/t1103/unit-02.log`：`018fbcb9e53951571cd64ba459d15768b94c2e54bc656c0bcafc2bf0ae2ba268`
- `var/t1103/unit-03.log`：`740a41264630d8d5f2158b5737656d98cf0186ff4bdfa4abd5c50104bc3e729b`

仅四个授权文件交付；var/t1103指纹与全部原始日志保留。无HTTP/Chrome/SQL/实服/进程/共享缓存写，无主库或旧树改动。root集成/封装/运行前独审，子任务有限commit后停止。


## root集成与首次实际（原包独审已完成）

660e1f0已顺序集成为b51ce52e，root主库29项相关离线通过，未重复整套8035默认回归。T1105有限15例审查发现并在实服前修正：普通move没有UI UUID；历史六宠必须全120B核；业务资产失败不能阻断已证明自有连接的正常cleanup adopt；lease须精确600秒及gateway PID绑定。原反例与修后probe保留，不当作产品实服失败。静态验收两次工具假设错误（虚构文件名/把生成缓存当git blob）原件保留；修后205backend/274cache/26HTTP核同，零游戏写。

root封装SHA f29eb6309155d9b09423895a3f77b6b3519f903835ab95793c712aef61895175。源b51ce52e，后端22b9927d、网关53029/SSH53028。774正常选slot2，在原有位置(88,113)完整reported-near允许NPC90，零移动。当前9C slot10真实单价50；正常预览取消后唯一9D买1到首空13、GP8004676→8004626、原85+BE双证。正常F1绑定4376、Digit1单选主人，pointer预览取消零POST；唯一F1原85=850d00与BD=bd030b0f00，当前收据confirmed。主人当时满MP15，只确认消费，不称回复20。

观察到两个真实同epoch delay_state事件remaining4376=232（配置231；不声明严格计时误差或容量边界通过）。硬刷新零POST/原收据保持；775一次完整恢复仅64/69认证，无药/购物/移动重放；776正常退出last_close775三角色complete。八HTTP全部200，完整55原RX、17在线快照、537执行源稳定。root独立逐原生命周期/采购/消费与全资产核对通过，实际截图已目视；T1107独审通过：55行原RX中两条SP记录为同时间重复捕获，共53个唯一包事件，17快照逐原重建相符。

操作权已released，记录var/t1103-lease01.json；原报告SHA b8b2228c235e571184912a37fd6b1195d16a3a468d3b8f8a7a8c4db9c1868714，原报告保留observed_delayed_F_item_recovery_requires_root_review不改写。证据归档docs/evidence/t1103-delayed-f-actual01。无SQL/Windows/其它55项/宠F/一般活动宠vital保存结论。
