# T578：有限自然采集与战力观察 driver（离线交付）

基线1a79f4f，独占`tests/browser/test_quest_collection_live.py`、`tests/unit/test_quest_collection_live_driver.py`和本记录。只复用T560/T569有限导航、归档、独占lease和确切连接清理片段，未导入历史driver链。已读CURRENT、CONTRACTS、T575/T571/T573/T569/T572及对应T569/T572 root证据。root实际集成后必须重新冻结完整HEAD、源digest和已加载gateway PID，不能拿本子任务提交代替实际运行提交。

## 正常玩家有限流程

固定T569实际报告、offline168、root验收及T572五SELECT/root验收SHA。fresh gateway168必须retry0且last_close为空，不能把历史offline168/retry1当fresh。正常login/select slot2，首新66严格057[169,89]、1707120702/type0/lv6/HP22/MP15/4100、任务1=1、13原物品/六口袋宠/无出战宠保持。

通过当前碰撞双native与实际75去057[180,84]门101，只允许已验B0进入003；每次用当前collision，不把旧003入口或离线可达路线作当前事实。003限定搜索近layer2矩形141..151/145..158，安全路线避所有metadata>=100门和当前怪物3格。候选路线143,154→146,150→148,156只是计划；最多80次move含stop，预留4次停止用量。全流程870秒业务上限，另留30秒正常关闭；单目标最长20秒，最多3次普通攻击，禁止重复同一已观察key。没有可达路线/目标即partial，不无限巡逻。

当前目标绑定epoch/key/entry_generation/resource252/level/max_hp与请求前完整HP实体。依赖root新增a02c5ee的`entity.entry_generation`：每个6A/6B/6C实体entry单调递增，78/6E/伤害更新保留；它是客户端观测entry代次，不是服务器永久ID。未知/移除/换代/身份变化或任意连续采样HP回升终止本目标。实际自身combat伤害+当前死亡才能记录observed_kill，不推演战力/伤害。HP≤半血立刻普通stop，结束业务并正常退出；没有有界击杀可以只交能力观察partial。

停止攻击后健康时做唯一一次生产resync；若当前有珠且位置确被战斗污染，通过正常地面列表/拾取按钮触发，此次必须只有resync、零81。恢复新66/68/43、实际旧attempt关闭、当前资产/任务1=1保持；选中drop必须清空。恢复前明确要求没有任何普通拾取操作：本驱动不把旧confirmed/rejected收据漏掉，也不以新68补ACK。此后重新选择当前drop，禁止复用旧选择。

至多3个当前自然354/355/356普通drop；先有界双native接近与真实75位置证明，再正常列表/按钮生成唯一UUID+完整expected。只允许`/api/pickup`，绝不核心拾取。真实85+本人87+当前SSE receipt confirmed、recovery_required=false与完整单槽数量守恒共同确认。服务端实际槽与所有新记录附加属性原样观察，不硬编码首空13或属性0；旧堆除count外全部保持、其它物品/装备/六宠/技能/钱包严格不变。旧代次/HTTP未知/partial或conflict/unconfirmed/confirmed但recovery_required，立即停止所有业务，仅关闭有归属证据的自有连接，不补偿/重发。

唯一恢复发生在拾取前，因此恢复证据覆盖战斗后当前资产和任务进度，**不宣称本次拾取已通过第二次重登入库验证**。报告明确`post_pickup_save_verified=false`。没有自然珠、战力不足、位置无法证明均partial+具体停止原因；只有当前双证采集且一次恢复/正常关闭均完成才是该有限子范围passed，不是任务完成/齐珠提交/完整原版复现。

## 角色变化与证据

逐个真实SSE重建B6/B8 `player_growth`、BC `player_stats`、BD `vitals`、46 `skills_state`等角色字段，完整对比player而非忽略全部成长字段；BE gold事件必须仍是原4100（没有金币拾取授权）。原宠物完整记录严格保持，不把正常角色成长扩展为宠物转移授权。完整before/after快照、有限非认证SSE、所有允许POST、actual75、战斗与拾取记录和唯一序号截图均写新var目录；共享raw capture完全由root另行归档，driver不读写。

精确可见性限制经root确认：新66解析不公开`experience/base_experience/next_experience`，实际B6/B8若增补这些字段，恢复后缺失只列入`recovery.unexposed_growth_fields`并保留`growth_ledger`，不补0、不推保存成功。其它新66公开字段仍逐字段严格核，HP/MP自然差异没有证据则失败。root须独立核原B6/B8/46/BE/66和最终快照；报告保持`raw_packet_review_required=true`。

地图B0使public epoch与连接attempt不同，cleanup分别记录并核关闭身份：初始attempt169、入003public170；唯一恢复后两者新171，再正常logout到172（实际以真实B0和恢复结果核，不臆定跨区连接）。异常自动重连或无法证明归属时保留failed/root_action_required，不猜epoch、不关闭其它连接、不重复logout。driver不停止服务。

## root执行与独占lease

```sh
python3 -B tests/browser/test_quest_collection_live.py --print-source-digest
python3 -B tests/browser/test_quest_collection_live.py \
  --source-commit "$T578_COMMIT" --loaded-gateway-commit "$T578_COMMIT" \
  --source-digest "$T578_DIGEST" --gateway-pid "$T578_GATEWAY_PID" \
  --before-epoch 168 --exclusive-root-lease \
  --offline-state docs/evidence/t569-offline-final-state.json \
  --offline-state-sha256 01c354aa7660e527a455be12a0b43ecc114192ba9639d73be0db72d3620c213a \
  --root-lease "$T578_LEASE" --root-lease-sha256 "$T578_LEASE_SHA" \
  --preflight-only
```

实际仅把`--preflight-only`换成`--execute-collection-live --output var/t578-quest-collection-live-01`。必须新目录，不覆盖旧证据；partial退出码0与passed严格由报告区分，failed退出码1。失败后root先保存实际当前状态再定下一独立范围，不能换输出路径重跑旧基线。

lease必需owner=root/status=active/character=1707120702/slot=2/current source_commit/loaded_gateway_commit/gateway_pid/before_offline_epoch=168/offline_state_sha256固定上述值/account_ref=`configured test account (not emitted)`；purpose含T578、expected_end非空。离线help/digest/preflight不联网、不读取凭据/config/registry、不发现进程、不建输出。source护照冻结gateway全部Python、web JS/CSS/根JSON/map world与本任务三文件及固定证据，执行前及每次业务请求重核。

## 离线验证与清理边界

`python3 -B -W error -m unittest discover -s tests/unit -p test_quest_collection_live_driver.py -v`：13项纯测试通过，无skip。覆盖80包含stop/3攻击/3拾取/单恢复/UUID与目标不重复；实际entry代次与移动变化；全部角色/原物品/宠物/技能漂移；真实双证/SSE/槽守恒与未知新属性；旧堆全部字段与新68不得补ACK；fresh/历史offline区别；B0 public/attempt自有清理与logout不重发；离线门禁；无怪partial及半血无恢复；三个经验字段精确可见性；禁止raw/API副作用。复用旧T560实际003碰撞只做离线首段试算25,183→37,183，不是新实际移动证据。

未执行Chrome/实服/API/SQL/凭据/registry/config/缓存访问或修改、进程发现与服务控制；仅读取允许的已归档证据/源码，未生成共享地图缓存。没有独有var产物。提交后停工，root集成/有限验收后依里程碑规则核补丁等价、无活跃使用和独有成果，先归档必要实际证据再清理本树/临时分支，不推送、不改main。


## T579复核后的有限修正

临发POST门禁现在重新GET当前公开state；ATTACK保持原epoch/key/entry_generation/resource/level/max_hp绑定，并重验当前存活与角色半血门槛，绝不用新target替换原绑定。MOVE核原latest/collision未变及当前健康；PICKUP核当前健康、完整drop代次和实际近距证明。读取失败或任一变化阻断请求并只自有关闭。报告保留紧凑`dispatch_observation`（epoch/retry/phase/HP、目标或drop、latest、collision代次/摘要）；完整before快照仍保留。这是临发公开观察，**与服务器实际处理不原子**，不宣称消除了全部竞态。

20秒攻击预算从点击前开始，HTTP等待消耗同一预算；超时不重新发攻击，也不另起20秒，只按已证明身份关闭。拾取不明若触发生产自动恢复，失败清理仅在已派发同attempt拾取、旧public/attempt/retry、精确last_close、当前online ready、同角色/type/map及单Zone继承全部吻合时关闭一次新连接；不产生第二次显式resync或任何业务重试。自动恢复尚未ready、身份或拓扑不能证明时仍保留root_action_required，交root处理。

修正后16项纯测试通过（1.867秒），新增Mock当前state半血/死亡/换代/resource/epoch/读取失败均零continue，MOVE健康和PICKUP代次变化零continue；模拟HTTP耗时15秒验证总攻击仍20秒；自动恢复关闭及旧close/角色/map/retry/Zone异常拒绝均覆盖。未启动浏览器或服务、未访问实服或共享状态，仍无独有var。

## root实际01（失败保留）
855757e实际fresh168→169057169,89→B0/public17000323,179，18move后driver Unsafe reported path，零attack/pickup/resync，正常logout/closeattempt169→offline171/retry0。最后75为142182→140180，原native路径ok，resource5/4:66走近141183触发额外3格避让。原HP22/GP4100/所有13物品/六宠/技能/任务均保持；327非认证包、源码和加载静态及18唯一wire由root核。此失败不改判成功。evidence/t578-root-verification.json与原报告；root只在offline后停自有43163，五端口已free。下一次以新66核真实保存落点，从003继续，不把旧player.cell当当前位置；取消driver虚构动态禁行但保留地图规则与健康停止。
