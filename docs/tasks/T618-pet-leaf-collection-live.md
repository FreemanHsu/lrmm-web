# T618 · 宠物普通战斗自然取得357

有限交付，仅新增 driver、离线专项和本记录；基线8ce3899。root唯一实服、浏览器、API、配置和缓存操作者。复用已提交T613认证、3候选/24导航段/40移动含stop、单20秒战斗、600秒会话与一次恢复/正常关闭；私有加载T613模块并显式绑定T618策略，不改共享模块或生产代码。

普通输入继续要求真实且根审T616：passed、actual_game_server/real_browser=true、synthetic_events=false、source_verified_before/after=true、preparation_confirmed/pet_summoned=true。唯一steps.before_normal_close完整状态给出当前HP/库存/全六宠；必须active0/resource208/Lv16，pocket1..5且0空，无357。offline_state与close_identity精确绑定。根审proof必须绑定report_sha256、terminal_sha256、source_commit，并确认full_other_assets_verified/preparation_confirmed。所有路径、SHA、源码与offline epoch参数化，不读取旧PIN作当前前像。

正常UI取消owner-attack、选中pets-attack，唯一actor0及实际active generation攻击当前entry_generation的197。接近使用正常live.move双成员目标，当前主人/宠物各自reported与paced native无门路径，实际75/76按各槽generation/motion_revision/target/received_ms与计数独立核验；原76不要求不存在的主人position_valid字段。只接受前置唯一actor0请求、原目标代次及两秒内同目标死亡/自身正伤害完整结算批；死亡与伤害允许任一先后，普通357仍须死亡后两秒两格内真实70；70无owner字段，不宣称协议归属标签。其它掉落全部不操作，目标或代次改变立即停止；随机未出357或未杀死保留partial，不无限farm。完整owner_pets SSE按原opcode/sequence/received_ms、连续revision、固定generation/origin及精确provenance变更验证，BC/BD/6E及T619B6/B8不能忽略整个原record/装备/身份。原packet ledger由root独立核验，SSE不假装原body抓包。

战后正常UI至多一次召回active0到服务器首空pocket0，原53→8E→完整67和当前pet_operation共同确认。召回未证则partial，归档完整现场和关闭结果，绝不重发经济操作或造口袋。召回后唯一恢复复用原生产路径；战斗位置污染且有leaf时走正常pickup按钮的零81恢复，清旧选择并绑定新generation后才拾取一次。85+本人87+当前confirmed收据及完整库存增量才collection_confirmed。成功末态六pocket无active、任务2仍1，形状兼容T615（tool=T618，根审消费者须显式允许）。恢复发生于拾取前，未证明拾取后重登录保存。

跨entry全120B逐行重解析；仅既证T37396..99允许差异。active转换来源允许既证地址/variant/stats/synergy原记录与当前投影区别，同时所有当前功能字段严格相同；预算/装备/时效未知差异不放行。后续宠物成长按T619明确接口核验，未支持成长必须partial并交root审查，不改public接口或猜值。

## root运行参数

`--preparation-report/--preparation-terminal/--preparation-proof`各配同名`-sha256`；另外必须提供新网关实际fresh离线的`--offline-state/--offline-state-sha256`，不能重用历史preparation-terminal；`--preparation-source-commit`为实际T616冻结源码；`--source-commit/--loaded-gateway-commit/--source-digest/--gateway-pid/--before-epoch`为当前root已验进程，`--root-lease/--root-lease-sha256 --exclusive-root-lease`绑定当前独占权。先`--preflight-only`，再显式`--execute-pet-leaf-live --output var/新目录`。`--help`和`--print-source-digest`完全离线。未提供真实未来输入不执行preflight、不伪造报告。

## 验证与保留范围

已提交任务初版5d063f5，按root授权merge已提交依赖596dc226534e0bc06c767839dc587c816cc8a5bb后验证；依赖merge不作为任务补丁交付。23项离线专项全部通过（最终2.216秒），涵盖真实生产PetLifecycle的合成B6/B8/53/8E/67重放、正常UI选择、75/76、完整资产负向、随机无leaf、召回未知partial；这不是实服成功证明。`--help`、动态digest及diff whitespace检查通过。未登录、未调用API、未开浏览器或访问网络；真实准备、T617正常UI、T619成长投影、023宠战能力、随机357、召回和恢复均待root冻结集成后实服。

本任务必要产物均为三个提交文件，无私有var产物。验收集成后由root按里程碑规则核补丁等价、clean和证据归档后清理本任务worktree/临时分支；当前仍待验收，保留。


## T621审查后的fresh离线前态修正

旧版本preflight错误把历史T616 terminal用作当前网关offline输入；真实历史含retry>=1与已关闭last_close，正常新网关LOGIN要求retry0/last_close=null，两者不能混用。追加独立fresh输入与SHA，preflight分别精确验证历史根审关闭和新网关fresh形状，两者epoch必须等于before_epoch。root lease的offline_state_sha256只绑定fresh；报告input_bindings和运行时冻结同时保存历史三文件与fresh文件。normal及LOGIN guard在原严格offline检查之外，再核当前完整fresh状态与独立root观测一致（仅bridge_ms/last_event_id是可变观测字段），没有修改生产登录或放宽旧关闭证明。

27项离线专项3.142秒全部通过。新增测试按T616真实形状保留历史retry1/非空完整last_close，覆盖fresh成功、历史错用、错误epoch/SHA/lease绑定，以及normal实际click→继承LOGIN guard→一次budget的执行路径；没有mock掉offline拒绝。历史terminal在normal和guard均零业务拒绝。只新增修复提交，不改已有历史；仍无实服、API、浏览器或网络操作。


## T616 actual01根审失败桥接与静止零预算

root已执行且独立审验T616actual01：三个经济动作均真实confirmed，恢复224后仅因active67 record61 budget3→0触发旧比较器assert，正常owned cleanup至offline225/retry1。**不得重跑准备**。原report SHA固定为`f3d421a4b04b339d2264d0fb3ef4f9a8978c75504b479df549b5706781233728`；只有这一份已授权失败可进入新桥接分支，其它失败仍拒绝，原成功准备路径保持。

沿现有CLI三输入读取`docs/evidence/t616-pet-preparation-actual01/report.json`、`docs/evidence/t616-offline-final-state-01.json`及`docs/evidence/t616-root-verification-01.json`，各自实际SHA仍由root参数绑定，proof自身SHA不硬编码。强制proof status=`verified_preparation_with_active_budget_reentry`，精确原source/digest/验证文件数、原包ledger hash、三confirmed动作/一次恢复关闭、reentry_verified/owned_cleanup_close_verified/source_verified_after/no_unresolved_economic_result等。proof baseline_step/recovered_step必须唯一`before_owned_cleanup`，完整state canonical SHA、两active origin hash及[61,96,97]差异/预算3→0明确相符。用真实224完整状态作基线；不修改原failed、三个false完成标志、原raw，不创建`before_normal_close`。新报告显式保存preparation_baseline来源。独立fresh225/retry0/last_close=null及lease绑定要求继续保留。

预算0仅在真实fresh静止seed的窄条件下允许几何bootstrap：同代active0/variant0/原view budget0、motion_revision0、owner_stationary_report/position_valid=true、主人与宠物cell=target相同、当前66 tick、尚无72/76、pending为空。直接向原导航传入未改写budget0；必须返回单格reported_path、相同planning_cell和remaining_ms0，不推演移动速度。首move仍按双native/no-gate与真实75/76核验；76后使用其权威motion budget，不继承口袋3、不修改完整67。非静止、已有运动、未知或首76仍0均拒绝，保留实际状态供root处理。

最终33项离线专项4.274秒全过。新增六组直接读取主库已公开actual档案，未复制大报告到子树；覆盖桥接正反例、失败原文不变、224/225历史与独立fresh225分离、严格零预算seed、非静止/未知拒绝，以及生产decode_update解析的合成首76预算替换。首76测试是离线合成，不冒称本次真实移动。仍未进行实服、API、浏览器、网络、进程、配置或共享缓存操作。


## actual01结算时序修复（独立提交）

冻结8c865dd的actual01原报告仍failed，原状态和events未重排或改写；真实226一次双75/76及actor0请求后，实体197/4:179/gen15死亡id128，357的70 id131，主人B8/B6/SP、宠物B6、BE先到，最后7B id149在死亡后约32ms到达。原driver错误要求先伤害，未进行拾取；实际357出现不等于collection_confirmed。

T618本地独立按原接收顺序重建完整主人资产，不再把宠物事件改成actor3交旧owner helper。唯一请求必须先于结算，绑定epoch/key/entry_generation/resource；唯一死亡、自身正伤害及成长/金币在最多两秒同目标结算批内关联，外来正伤害、其他死亡、重复请求、换代、缺失或超时均拒绝。对先到死亡/成长的半批，先逐字段核全部当前资产，再仅只读等待剩余期限，不发新业务、不假造伤害；终态必须闭合真实链。普通20秒战斗预算不增加新攻击，末尾最多两秒仅接收结算。掉落归因复用同一批证明，保留70无owner标签的既有限制。

成长后active新67只增加原35..60（level及三个u64）与旧origin可不同的窄比较；新packet每个功能字段必须精确等于已由原SSE验证的当前投影，原字节/完整hash仍保存。budget、92..95、装备等不扩大豁免。

38项离线专项4.191秒全过：直接读取actual原包与SSE，核B8/B6/7B解析和死亡→70→7B原顺序、完整owner/pet资产、半批只读等待、超时/外来伤害/错代/重复请求/资产突变，以及实际宠物XP23569→28769后严格新67比较。此提交尚未扩展actual01后续输入，未执行网络、实服、API或浏览器。


### 已闭合结算后的目标离开

root审查指出已完成结算后死体正常6D不应使原资产证明失效。只在完整结算边界内要求原binding代次及无移除；边界后有明确6D时允许死体缺失，同key重入必须另有真实新generation实体事件，不能再作为旧攻击/旧掉落的新归属。批内6D、换代、竞争仍拒绝；没有后继移除证据的缺体也不放行。等待期限固定锚定首death/reward，不随晚到伤害移动；Run首pending本地deadline同样锁定。40项离线专项4.273秒通过，包括批后移除/新代和批内反例、固定两秒超时。原actual报告不变。


## actual01后续尝试输入桥接（独立提交）

仅新增接受原T618 actual01报告SHA `0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd`，不重用T616旧资产。沿用三个preparation参数，root proof必须为`verified_pet_kill_growth_and_unpicked_leaf`并绑定真实source/digest/验证文件数、完整baseline state SHA、历史terminal SHA、完整资产/源码/正常owned close/真实移动与宠战证明。唯一`before_owned_cleanup`226保持active0/5pocket；实际terminal227与独立fresh227分别严格验证，root possible_owner_cells必须等于实际有限native路径。原report继续failed，原错误与未pickup/未召回/未reentry事实不改写，proof本身SHA继续由CLI绑定。

新报告明确保留来源tool/status/step。新尝试events/fights/pickups为空，不继承旧ground归属，不把实际已出现而未拾取的357宣称完成；最多一次新宠战等原上限不变。新66未暴露主人experience/base/next时复用既证`recovered_assets`规则，只记录unexposed字段，不硬填旧值、不宣称主人XP跨entry保存。宠物28769成长后的新67仍须通过所有功能字段及既定原字节保护。

44项离线专项4.620秒全过。新增四组直接读取已公开actual原报告、terminal与rootproof，覆盖精确桥接/篡改与重放拒绝、226/227与独立fresh227、新尝试无旧事件归属，以及初始66遗漏XP但其它资产仍严格。此前40项保持通过。原始公开档案未修改、未复制到子树；无实服、API、浏览器、网络、进程、配置或共享缓存操作。真实新entry、后续随机357双证拾取、召回与恢复仍由root独占执行。本任务必要产物仅三个受控文件，验收集成后的worktree清理由root统一处理。
