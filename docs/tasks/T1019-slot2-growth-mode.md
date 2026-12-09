# T1019 · slot2 固定成长模式

基线 `a19f02cc`，独占分支 `codex/t1019-slot2-growth-mode`。只离线适配既有 `test_pet_leaf_collection_live.py`，新增 `--growth-only` 分流；原 T618/T613 函数、类、默认 main 的 AST 与原入口之前的文本前缀保持不变。无 AGENTS.md。未登录、访问网络/SQL/API/Chrome、启动服务、修改公共产品/OwnedSession/配置/捕获器。root 保持唯一实服权限。

## 固定行为

复用私有加载的原 T613 会话引擎（登录、精确 POST 守卫、源冻结、双成员导航、停止、认证恢复、正常关闭）与 T618 settlement_batch、pet stat reducer、原75/76验证；新 GrowthRun 只提供本次前像、口袋1转换、有限战斗与保存策略。没有复制新的登录或传输实现。

1. 读 root 明确接受的完整 baseline 和独立 fresh offline。历史报告只提供预期资产；新 roster 必须 slot2/name1707120702，fresh66 与六份原67及全部资产重新核验；不能沿旧 epoch/entity/generation。地图只023，未满20才成长。初始口袋1必须208/Lv16..25/state0/满HP，实际level/XP/全字段精确匹配本批root接受的baseline（首批664为Lv16；后续升级后必须新报告/新proof，不能沿664），六口袋无活动宠；口袋5的278/Lv35/state1保持。
2. 一次正常宠物面板 pocket1→active0；精确当前 expected_source、唯一8D、8F→完整BC、完整前后像及生产 PetLifecycle 原包重放。召唤拒绝/未知不重发，不复活/药品。
3. 对当前197普通战斗；先只读等至多3秒容纳 fresh 实体到达，必要时复用 `layer4_goals` 当前碰撞元数据的最多3个导航提示；若为空，只使用下文精确pin的历史原197接收位置 `[189,126]` 这一个 navigation_only 提示，最多24段总导航。历史提示不是出生框或攻击身份，途中必须重新取得fresh197才可攻击。当前目标 C 与 T 两端都要通过 owner/pet 的 reported/paced 双 native、≤25格、无gate路线。静止 entry 未给T时只核其已报告C，移动目标不要求静止。数字键2单选当前active0；正常怪物下拉与攻击按钮仅一次POST。20秒普通攻击，原死亡/成长先到允许固定最多2秒只读结算尾；不延长攻击或向未决目标再次发送。无击杀就正常stop并结束。
4. 默认 `--max-kills 1`，仅允许1/2/3。下一只必须上一只同代目标唯一请求、原7B/7C本宠正伤害、原6E死亡、owner及本宠正B6经验、稳定XP范围及全账本闭合后才可发送；每次重建binding/floor，目标代次不复用。达到20、第一次主人受伤、任一成员半血/死亡、未知/竞争结算、异常恢复或任何未证明资产变化停止新业务。逐事件生命守卫保留曾受伤/危急事实，B8回满不擦除。继承570秒业务截止，保留30秒关闭预算（总600秒）。
5. 一次正常召回active0，按服务器实际首空槽核；本次固定六宠布局的首空是1。控制子序列必须唯一53→8E→新完整67与当前收据；允许已经原包与完整资产账本双重证明的BC/BD夹带，其它opcode拒绝，其他五宠严格保护。不整理槽位、不重发召回。至多一次现有 production owned resync，核旧连接关闭、新epoch/fresh66及原67，并以结算后账本比较；正常退出。保存差异记录完整 before/after，不替换预期、不修复、不称通过。HP/MP回退不会被豁免。未知动作直接沿既有 owned cleanup 关闭，不能用恢复完成旧收据。

没有357掉落、拾取或任务2成功要求；当前任务字典整体固定比较（fresh664 的任务2为2）。不实现返003、skill18、278复活、加点、学习或自动farm。passed 仅表示至少一只有限成长、召回/独立新entry保存核验与正常关闭均完成，不等于到20或18施放完成。

## 全资产与原包

成长资产比较沿用原字段级 accounting，保留全部 player字段（只按原定义单独处理位置/entry身份）、库存/装备、skills与allocated_sp、SP、任务、六宠。另固定原44、synthesis_techniques及complete标志。owner B8完整level/free_points/base/next/14stats与B6累计u64字符串逐序应用；46/SP仅同结算真实升级可变，BE仅同死亡一次实际绝对金币；BC/BD由原字段接收证明。宠物仅current active0可成长，原origin/raw hash不被重写成新67；宠B8的两保留字节存 `reserved_hex`，不是自由点。

`--growth-raw-capture` 必须指向 root 已启用的正常 RX JSONL，行形状 `{epoch,received_ms,data}`。驱动只从开始offset读取，不创建/修改capture、不读/输出TX私有身份。root须让正常捕获包含46；公共旧白名单不含46，因此缺失会在第一处原包核验拒绝，不降级成“原46通过”。原66重新解析；每条owner_pets按原body及实际sequence重放生产PetLifecycle并完整比较SSE；owner B6/B8/BC、BE、combat逐接收时间对照，原66+B6/B8/BC/BD/BE/6E折叠核最终主人字段，46/SP链及6E死亡顺序独立核。相关字节保留在report，完整捕获仍由root归档。

raw/资产失败报告不会伪造通过。恢复 `differences` 保留完整新旧投影，因此也含已核合法的新entry identity/revision和96..99原允许差异；`recovery.verified` 才表示受保护功能字段与完整原记录规则通过。HPMP/未知raw字节/库存/技能差异仍失败。

## root输入与命令

`growth-baseline-proof` 必须为 root 单独生成的严格报告：

```json
{"status":"verified_slot2_growth_baseline","report_sha256":"<64hex>","source_commit":"<40hex>","baseline_step":"final_assets","baseline_state_sha256":"<canonical SHA256>","full_other_assets_verified":true}
```

canonical SHA是既有driver digest（sort_keys、紧凑分隔、allow_nan=false、默认ensure_ascii）。proof/report的完整SHA分别由CLI绑定，source必须完整40hex，step必须唯一；报告还须actual_game_server=true、synthetic_events=false、正常offline关闭、errors为空。原 `accepted_fresh_slot2_prerequisite_preimage` 不直接冒充此接口。root已提供 fresh664 的独立 `growth-baseline-proof.json`；这份历史观察不能作为新请求身份。

fresh offline支持两种精确形状：新进程retry0/last_close=null，或已正常关闭的同进程offline（last_close.epoch=before_epoch−1、complete=true、roles恰login/manager/zone、zone_connections=0、无handoff）。后一种保留已SHA绑定的非负retry，并要求lease新增 `before_owned_close` 精确等于该last_close；本次初始认证传入该前驱关闭证明，不能当成新null-close启动。仅growth私有模块的offline hook放行；共享helper与默认入口不改。当前lease其它字段与T618一致但purpose含T1019，source/loaded commit、gatewayPID、slot2/name、before epoch及offline SHA仍精确绑定。root合并后重新计算digest；当前HEAD与实际运行后端等价需root独立attest，并如实另记真实startup_commit，此修改不伪称重启或放宽source/loaded=head。

```sh
python3 -B tests/browser/test_pet_leaf_collection_live.py --growth-only --print-source-digest
python3 -B tests/browser/test_pet_leaf_collection_live.py --growth-only \
  --growth-baseline-report var/t1015-slot2-observe01/report.json \
  --growth-baseline-report-sha256 "$BASELINE_SHA" \
  --growth-baseline-proof var/t1015-slot2-observe01/growth-baseline-proof.json \
  --growth-baseline-proof-sha256 "$PROOF_SHA" \
  --growth-baseline-source-commit f1428539d6d97ccb625d0443a862a02b57e721bf \
  --growth-baseline-step final_assets \
  --growth-raw-capture var/transition-packets.ndjson \
  --source-commit "$LOADED_COMMIT" --loaded-gateway-commit "$LOADED_COMMIT" \
  --source-digest "$SOURCE_DIGEST" --gateway-pid "$GATEWAY_PID" \
  --before-epoch "$OFFLINE_EPOCH" \
  --offline-state "$FRESH_OFFLINE_PATH" --offline-state-sha256 "$FRESH_OFFLINE_SHA" \
  --root-lease "$LEASE_PATH" --root-lease-sha256 "$LEASE_SHA" --exclusive-root-lease \
  --max-kills 1 --preflight-only
```

先上述离线preflight，再相同输入将 `--preflight-only` 替换为 `--execute-pet-leaf-live --output var/t1019-actual02`（必须新目录）。输出短摘要含status/kills_verified/growth_save_verified/stop_reason/ended_offline；完整report保存原始steps、raw重放链、全资产差异和关闭证明。没有任何参数可选择其他角色/宠/地图/物品或解除有限上限。

## 离线交付

18项T1019专项：默认AST和原前缀字节不变、fresh严格前像/proof/新offline隔离、升级后下一批新baseline与旧proof拒绝、六宠召回首空1、全资产负例、raw PetLifecycle、宠B8保留字节、owner原66+B8/B6/46/BD、缺失/错误原46拒绝、原actual226先成长后伤害、禁止未决重发/拾取、1..3与24段上限、生命伤害不被回满掩盖、移动目标C/T双端路径、跨entry宠HPMP差异、一次超时attack后一次stop。原T618的45项回归保持通过。help/digest、diff whitespace及精确文件范围另核；结果在 `var/t1019/check.json`。

`var/t1019/original664.json` 仅从root已观察的664 capture取一份原66与六份原67，并pin完整report/capture/source；不是新的实服观察。unit中的46、转换和成长消息明确为synthetic，只验证离线逻辑。没有实服成功声明。交付提交后停止，实际有限执行/独立根审/合并与worktree清理由root负责。


## actual01后的有限修正

root独立执行actual01：fresh667正常召唤208、正常召回，零move/attack/XP，offline668。原report仍failed，SHA `442017456477eec1f8888cc621eee319204532cf96cac81418fefcce263ebe07`；RX SHA `154fbd127c1f423da20dc5f46a19541cbc896c65900fa6baccac87bce71dbae2`；root-review SHA `40247b5abfa0a1658ab7e9c43eca606b9e191d639f55b86d68b3d65438ee4eba`。本子任务只读复核，未执行该实服或修改原档案。原失败来自严格三opcode检查未接受实际 `[BC,53,8E,67]`；完整growth_raw_proof与growth_assets已独立重放通过，修正只放行经同样完整证明的BC/BD夹带，不忽略整组stats，不接受未知/重复控制包。

actual667当前metadata只有0与gate101..104，`layer4_goals=[]`。fallback只从既有T618 actual226档案解码一份原6C（received_ms=2125688693.99175）：resource197、cell[189,126]、target[190,124]。只返回cell为导航提示，runtime提示不含历史id/entry_generation。三文件在growth_hashes中冻结并按以下完整SHA再核：

|来源|SHA256|
|---|---|
|docs/evidence/t618-pet-leaf-actual01/report.json|0d30bafbd831be97158bdb076b8646be7ed2525442fdcd3fd3682c33393a4ffd|
|docs/evidence/t618-pet-leaf-actual01/transition-packets.ndjson|507157a2ef09fd8deb2b706e359f8728130fcea6d511f9307dac9664dd37d952|
|docs/evidence/t618-root-verification-01.json|5c365ae86dc79f427a9a6ac96492fdec77302a649f544b4087f49afaaa770dd9|

历史source为 `8c865dd3296d0e931e6bf00ab449e423f9101473`，原rootproof为 `verified_pet_kill_growth_and_unpicked_leaf`。不把历史197存在或击杀证明搬作本次目标。goal实际传给原q.navigation，逐段取得当前collision/paced+reported无gate native，再核本宠到该短段target的双native；actual01记录状态的离线首段为[166,51]，owner/pet各13格。这只是离线旧状态计算，并非下一连接已移动/路径仍安全，更非一段直达[189,126]。途中每次取fresh197，取不到则有限正常结束；不扩大地图或寻找生成框。

同进程668复用的lease示例附加字段：`"before_owned_close":{"epoch":667,"complete":true,"roles":["login","manager","zone"]}`。单独fresh offline完整SHA与lease仍绑定；缺此字段、不完整/错epoch/错roles关闭均拒。原664资产在root已核actual01末态一致且下一fresh仍完整重核时可继续作为保护资产基线；一旦实际成长或其它已允许资产改变，下一批必须新的完整baseline/proof。

修正后24项T1019专项和45项原回归通过；新增actual01真实BC/召回双重重放、未知opcode/BC字段篡改拒绝、原历史pin变动拒绝、0/gate metadata单点fallback、当前短双native分段、提示不能成为攻击binding、已关闭gateway经实际LOGIN guard/budget与auth前驱验证，以及缺lease prior-close拒绝。原默认AST和原前缀字节仍保持。独立修正证据在 `var/t1019/followup-check.json`，不覆写首版check.json。提交后停止，由root执行下一有限批。


## actual02诊断与显式recall-only收束

root actual02已归档，source `4b8aa1cb355e3e22067db84057900ad312dc34a0`；原failed report SHA `b7514e57e7284b19923b789095fa1664488e33a72c30963fa9eea456b6d30300`，RX SHA `c21edc1c4a29edfd503818679d086cd729a4569e31fe1a149b6368fe719f006e`，root-review SHA `cd76cf781d8d40cf94ee60b5886b986ed425a863dabc8842316ca7be083cc57a`。本修订未改这些原文，也未进行新的实服。十段导航后唯一actor0攻击HTTP200，原36/40正伤、当前197死亡、双B6各+2600，主人15→16/25700、宠16→17/31869；随后实际宠HP71/143、MP21/52，触发既有半血停止。B8本身先满143/52，之后BC及BD变化逐包保留；不将后值归因于B8或反击damage0，也不改产品解释。

**超时诊断边界。** 原click只等HTTP200，源码没有等待combat.target出现；保存的raw_current_proof已包含攻击之后473/474两条combat，排除“尚卡在点击等待目标出现”。fight仍kill_verified=false且无after/STOP，说明结算闭合前后续inspect未完成。这一区间存在GrowthRun与继承q.Run.inspect重复的3秒SSE barrier；原错误只存TimeoutError类型，没有栈、required id或观察水位，不能证明究竟是哪一次等待、更不能把RAF认定为已证根因。cleanup后来收齐到743，完整raw/资产/settlement由root重新核过，不回写原fight成功。

只在GrowthRun中改为单一固定最多3秒只读SSE同步，100ms轮询真实window.t613LastSeen，不依赖wait_for_function的默认轮询机制。每次保存 `observer_sync.stage/epoch/required_event_id/observed_event_id/ready_state/overflow/complete` 及 `inspection_stage`；缺证仍停止，不放宽原包/账本/2秒结算窗，不自动重发。原q.Run/Run/default AST不改。实际02终态shape（目标已移除、B8先于末次伤害、半血）已离线通过新inspect的全部原包/资产/audit检查；这是检查修复证据，不是重放游戏或已证浏览器超时根因。

新增显式 `--growth-only --resume-recall-only`，仅收束root新签当前活动208前像。禁止MOVE、STOP、ATTACK、SUMMON、PICKUP、技能与消费；预算只允许LOGIN、SELECT、一次RECALL、至多一次RESYNC、LOGOUT。不要求半血宠恢复到可战斗，也不降低普通growth模式满血起点/半血停止。活动0/208/Lv16..25/state0、其余五口袋含278/35/state1严格固定；fresh完整66与六宠原67重新核当前身份与成长，原主人保存位置只接受actual02最后已证native路径[178,134]→[180,122]的13格，不使用旧world.player.cell[166,39]，历史entity/generation不带入新请求。active row budget与latest motion budget分别核，不混用。

该模式要求新的 `verified_slot2_recall_baseline` proof，而非放宽普通成长proof。除原report/source/step/stateSHA/full_other_assets_verified外，必须 `raw_replay_verified=true`、`normal_close_verified=true`、`terminal_state_sha256`、`allow_current_vitals_for_recall_only=true`，以及精确 `allowed_vital_fields={"owner":["hp","stats[10]","stats[11]"],"active0_208":["hp","stats[10]","stats[11]"]}`。root已签 `var/t1019-actual02/recall-baseline-proof.json`（SHA `0bb5c1192288fe0f40f944df5ca1b293b2f381614bd4b3864fdd2ba14668add7`）。原failed报告的normal_close_verified=false保持；proof及完整terminal证据只授权本次显式召回模式。

fresh可按root明确授权记录owner/当前active208的HP、MP合法[0,max]差异后，只使用新完整原包确认的当前真实来源召回。其余原字节、成长level/XP/base/next、max HP/MP、budget、装备/身份、技能/任务/原44/技巧/全部经济及其它五宠仍严核；原origin成长字段按已证明当前投影对新67核，不制造67。差异写 `initial_current_vital_differences`，不覆写历史前像；只要存在此差异，`growth_save_verified`全程false，即便后续当前召回后存档比较相等也不称旧前像完整保存。其它字段变化记录 `initial_resume_comparison_failure` 并停止。召回后仍按原53→8E→新67、实际首空1及一次resync全账本核；保存差异不修复。

另增 `--wait-natural-full-seconds 0..120`，默认0，仅resume-recall-only可指定非0。fresh核清后可最多120秒（且受总600秒余量约束）只读观察活动208自然HP/MP；每次经过同一原包、账本和SSE水位核，期间零POST。实际收到满HP/MP就结束等待；到时未满也正常召回，死亡停止等待。没有自然包不改数，不把等待当强制治愈；已有half-health停止事实保留。结果含before/after/elapsed/reason/zero_POST/healing_inferred=false。

root命令沿上面的完整参数，将baseline改为actual02原report与新recall proof，source改为该报告完整source，step为before_owned_cleanup；增加 `--resume-recall-only --wait-natural-full-seconds 120`，先preflight，再显式execute至新输出目录。当前offline670的lease须绑定前次owned669完整close。新报告mode=resume-recall-only、kills_verified=0，`recall_only_completed`单列收束结果；有initial vital差异时status=partial且不称保存通过。没有新增登录框架或独立driver。

最后，GrowthRun局部覆盖close_normal：只有继承的完整offline/归属/源稳定/资产校验成功返回后才设置normal_close_verified=true并保存，异常路径不置真。历史actual01/02的false不修改；以后真正正常收束的报告可再由root签作普通成长资产基线。

修订后34项T1019专项及45项原回归，包含实际02原形状重放、SSE缺证诊断、root签名与显式模式、fresh仅限HPMP差异/其它字段拒绝、旧原主人路径、零战斗消费预算、自然等待到期不造满值、差异不称保存，以及close成功/失败标记。证据独立存 `var/t1019/actual02-diagnostic-check.json`，不覆写原失败与既有check。交付后停止，root独占下一次实服。

## T1025成长召回前复用自然观察

本节覆盖上文“非0只限resume”的旧限制：普通growth也可指定既有`--wait-natural-full-seconds 0..120`，默认仍0。只在停止战斗之后、至少一场完整结算已核、主人当前满血且非死亡、历史健康停止仅无或宠半血时，召回前复用同一原包/全资产只读观察。宠半血立即停止新战斗，等待完只召回/恢复/退出，不进入下一场。等待期间主人受伤或任一死亡立即结束观察，未知账本仍抛错退出；原600秒总上限及30秒清理保留不变。无新POST、道具、技能、回复推算或服务器修改，不保证120秒内回复满；没有已核击杀或主人受伤时不进入此等待。原resume预算与允许差异范围不变。

T1025独立只读审查发现并修正：旧宠半血原因不能遮住随后主人伤害（含两次轮询间受伤后升级回满）。health扫描完整当前事件并优先保留主人伤害；等待资格和循环都拒绝该历史原因。主库34项成长及45项旧驱动通过，独立3项定向通过；见evidence/t1025-root。未将本次检查当新实服。
