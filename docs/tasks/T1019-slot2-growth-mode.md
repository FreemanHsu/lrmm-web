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
