# T592 — 三珠任务1正常提交与恢复验收驱动

基线9d0e1e2，仅离线实现指定driver、unit与本记录。root独占实服、Chrome、API、SQL、进程、registry、config、cache；子任务未执行任何联网/游戏动作。只有root显式执行开关才能启动Chrome。import/help/digest/preflight不联网、不读取账号。T591 report/rootproof/offline191三SHA固定在driver，前像逐字段含完整16背包/六原宠原字节及origin、无装备/出战、Lv10/HP44/free24/SP5/GP282476、三珠槽13=356/14=354/15=355各1、任务1=1；最新位置只接受新66的003[186,53]，不复用旧75/UUID。

## 玩家功能与接口

正常登录/slot2选角→新66/68/43核355保存及全部资产→003当前collision双native路径到attr103原矩形x19..21/y179..187→实际B0/新66/68/43与代次证明回057 layer101 x173..177/y81..89→靠近当次kind5/resource210德比[163,89]→正常choice1菜单/choice12预览取消零POST→同菜单重新预览，仅一次UUID提交→实际42 task1 1→2与精确原A7、matching confirmed收据→close→第二次正常choice1只读完成正文且无12/无candidate/确认禁用→close→刷新零POST→唯一生产resync的新66/68/43 task2与全资产→正常logout。

原Lua T558行66–72不消耗珠、不增加金币；3000GP仅注释，保留原A7文字但不预期钱增加。实际缺珠拒绝只能记录原refusal后停止，不声称成功，不重发，不强发隐藏菜单；缺珠真实覆盖复用T569，不能为了再验而丢弃当前珠。完整SQL日志/switch保存由root另核，浏览器报告不冒充SQL。

只用既有生产接口：login、characters/select、live.move、npc/open、npc/close、quests/action、resync、logout；npc/select总被禁，12走正常预览/任务意图。菜单revision/当前NPC索引/完整candidate/UUID/epoch绑定，发送前再GET当前状态，明确GET与POST并非服务端原子操作，最终门禁由生产gateway负责。允许GET config/state/events与当前静态文件，所有POST必须显式armed且精确body；不增加生产协议/UI。

## 有界验证与归属

最多1login/1select/1任务mutation/1resync/80move/900秒；仅两次choice1及一次choice12。003规划域x19..198/y20..205，057复用x155..181/y75..100，不添加怪物墙或出生框。A*仅选路径；生产Navigation.findNative从模拟参考点和真实reported cell双验，其他attr≥100禁止，103只允许原矩形。Simulation仅节奏/选点，匹配新75/request_id/generation/epoch与唯一SSE wire_update才是移动证据。伤害、金币、MP、时效或宠物任何偏移都立即停业务并记录失败，不补药、不补资产。

复用T569稳定normal UI/asset/receipt/preflight helper；T578现有NAV、原子SSE单次drain、event(epoch,id)去重及精确自有cleanup复制到本driver，不导入旧driver或运行其旧pin。生产纯依赖为movement_guard.reported_near和quest_action原文字常量，NAV直接调用web/navigation.js；源摘要覆盖gateway/web与三份pin及三个交付文件。

连接attempt与B0公共epoch分开：预计fresh191→attempt192→B0公共193→resync新attempt194→offline195；每步仍以实际B0/entry/last_close证明。未知结果禁止重发；自动恢复仅在已分派本次submit、旧attempt精确close、单zone、同角色/type/map、新retry=旧+1且新epoch=旧public+1条件下归属，最多只读等待8秒后关闭自己的新连接。其它retry/替代角色/缺close证明拒绝清理并报告root_action_required。消费过的logout不再发；cleanup成功不把失败改passed。旧收据保持prior_session，不能用新43补ACK。

SSE一次JS调用交换队列，避免读取和清空之间丢事件；有界overflow即失败。刷新前drain，刷新后重绑observer；保留当前42/A7/receipt与每个新43、B0/75及状态快照、静态SHA和截图。root另审当前raw非认证包/截图，driver不读公共抓包缓存。

## 可复现调用（只由root执行）

先集成冻结最终commit、启动匹配源的fresh offline191 gateway并取得独占lease。lease字段：owner=root/status=active/character=1707120702/slot=2/source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=191/offline_state_sha256/account_ref='configured test account (not emitted)'/purpose含T592/非空expected_end。

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest_submit_live_driver.py -v
python3 -B tests/browser/test_quest_submit_live.py --print-source-digest
python3 -B tests/browser/test_quest_submit_live.py --preflight-only \
  --source-commit "$T592_COMMIT" --loaded-gateway-commit "$T592_COMMIT" \
  --source-digest "$T592_DIGEST" --before-epoch 191 --gateway-pid "$T592_PID" \
  --exclusive-root-lease --root-lease var/t592-root-lease.json \
  --root-lease-sha256 "$T592_LEASE_SHA" \
  --offline-state docs/evidence/t591-offline-final-state.json \
  --offline-state-sha256 eccb1df698af70ab1ae3767486c2e1f5a5c6d539dced33076fffb129d75fc50a
```

实服将`--preflight-only`替成`--execute-quest-submit-live --output var/t592-quest-submit-live-01`；目录必须不存在。失败不可直接重跑此offline191入口；root先归档新状态及结果，再决定新的具体授权和前像。

## 交付与清理

专项离线结果待本记录末尾补充。浏览器真实路线/任务提交/恢复均尚未执行，不能把合成测试当实服通过。无独有必要var产物；此树仅三文件需集成。里程碑验收集成后root核对cherry-pick补丁等价、无未提交/独有成果、停止使用，归档必要报告截图及可复现材料后清理本任务worktree/临时分支；主集成/main/活跃任务保留，不推送或改main策略。

## 离线交付结果

26项专项全部通过（2.189s，无skip）：三份历史pin与最新66位置、完整资产漂移、当前NPC/revision/范围、42+A7/UUID双证及精确拒绝、单mutation/80moves/单resync预算、发送前变化门禁、原子SSE drain与overflow、003实际collision双native与不造怪物墙、错误gate/假103、B0新代次/43、旧attempt和自动/显式恢复cleanup、替代角色/错误close/额外retry拒绝、预览取消/无重复提交、正常提交报告、刷新零POST与旧收据恢复、source/PID/lease/offline预检。`--help`、`--print-source-digest`和diff空白检查通过。主树集成/缓存变化后root须重新生成source digest，不能沿用子树摘要。

成功report兼容公共核验字段`actual_game_server=true/synthetic_events=false/source_commit/source_hashes_stable/protected_assets_verified/normal_close_verified/ended_offline/root_action_required`，以及唯一`steps.before_normal_close`全状态和`terminal_state`；`submission={before,after,body,receipt}`保存本次42/A7证据对应前后像。`protected_assets_verified`初始false，只在完整正常退出和全部门禁通过后置true。拒绝保留rejected收据但整体failed，不恢复为成功。`selected_sql_save_verified=false`明确浏览器边界；T590/T596等root只读保存结果另行绑定。

## root 实际验收（0b31d26）
actual01 passed。fresh191→192/003[186,53]，18次真实75反馈（SSE与计数；原capture不保存75原包），一次B0→193/057[173,85]。NPC210预览取消零POST；唯一UUID277e41ab-ce2f-4b9a-879c-2f5917650301提交，真实42state2+A7双证confirmed。完成菜单无12/无候选；刷新零POST；恢复关闭连接attempt192而非B0公共193，新attempt194/66+68+43保留task1=2与全部资产，旧收据仅prior_session不补ACK。正常close194→offline195/retry1，自有52895网关已停、五端口无监听。root重新核冻结源/静态字节/九截图/原始包，目视提交、完成菜单、恢复三图；review_quest_submission_live.py可重现。证据evidence/t592-quest-submit-live-01及t592-root-verification.json。原文3000GP与实际注释奖励差异保留，实际GP282476、三珠与所有其他资产不变。任务日志/隐藏开关SQL由T596后续独立观察，本报告selected_sql_save_verified=false保留，不改历史。子任务26项root离线已通过；T597独立复核无阻断。
