# T1029 多成员子集移动只读审查

基线：主库 `/Users/jun/Repos/lrmm-web`，HEAD `5524fa30`。只读检查源码/合同；未运行产品、测试、网络、HTTP、SQL、服务、账号或缓存操作。唯一产物本报告。遵从 root 决定：独立精确 `POST /api/move-members {epoch, actors:[{slot,generation,target}]}`；2..4 个严格有序、不同、当前有效成员；原73/74逐条；一个 request_lock 和一次 owner motion reservation；72和单选入口保持。

## 可复用的最小边界

1. `gateway/selected_move_plan.py:41` 的 `build_selected_move_plan` 已严格验证每个 actor、u8目标、当前完整有效 roster，并冻结身份/目标、生成73或真实active-slot74。新增极薄批计划即可：先严格 list、长度2..4、slot升序且唯一，再对同一records/motions快照生成 tuple[SelectedMovePlan]；所有单计划共用同一完整roster。保留 public()独立副本，不接受尾字段，不把generation入原包。不要用 `build_owner_move_plan`，后者要求完整roster并生成72。
2. `gateway/standalone.py:1011` 的 `selected_move_current` 是可复用每行资格：完整roster、owner存活、选中宠代次/variant0/HP/status、target==reported C且C!=T拒绝。每条最终write应同时检查全部选中计划、原连接/epoch/world/entry、ticket、同一collision token；不要只检查当前行而让未发成员换代后继续。
3. `standalone.py:1020` 的 `send_move` 可借鉴前置门禁、request事件、超时恢复和按成员attack_stopped，但不能作为批循环函数调用。新 `send_members` 负责一次reserve、一次request_lock、一次预验证全部计划和全部目标、一批pending生命周期，循环最底层send动作。
4. 精确位置更正：`send_motion_action` 在 `standalone.py:974`；`gateway/client.py:394` 是 `GameClient.send_guarded`，进入 `Connection.send:35` 的实际socket锁，guard发生在frame/chain/writer.write之前。无需也不能在外层先持zone.lock再调用send_guarded（锁不重入）。request_lock不是socket锁；心跳可在各原包之间运行，无需把原包拼成一个payload。
5. API分派在 `standalone.py:1349` epoch路径表和 `:1352` 单选旁增加独立精确分支；对epoch排除bool。新方法锁内再次核epoch/ready并保留skill/shop/inventory/dialog门禁。不能通过新端点绕过旧pending。

## motion ticket 与失败归属

- 在等待request_lock之前reserve一次：含owner用 `move`，纯宠用 `pet_move`；仅owner计划调用prepare(ticket, ownerTarget)一次。既有类只认这两种，不新增未被UI接受的kind（`world-player.js:647`有效proof形状）。纯宠也要reserve，使旧主人证明失效。
- 逐条复用 `send_motion_action(payload, guard, motion_ticket=ticket)`，每次显式传同一个ticket。漏传会触发 `reserve('other')`，把unknown锁存直到fresh66；每行重新reserve则相互废弃主人73的证明。prepare重复会把已加入targets的目标变成非unique，不能每行重复prepare。
- 含owner严格排序使73先于74。`OwnerMotionCommands.gate/sent`（`gateway/owner_motion_commands.py:36`）对同ticket重复调用目前可容忍：只有75通过observe才能给owner revision，76不会提供owner资格。但外层必须确保后续行失败时令整批unknown/partial并回收连接；不能留下首条73已confirmed而批失败仍online的状态。
- `send_motion_action`覆盖单次await中的OSError/ProtocolError/Timeout/Cancel以及drain后守卫变化，但不覆盖两个调用之间由批循环自身抛出的ValueError/取消逻辑；新批方法需包住整个发送阶段，并以“任何最终gate已通过/可能write”为不可重发边界。gate通过后write/drain异常只能说结果不明，不能把“send没返回”视为零发送。
- 保留捕获的client/world/zone/epoch/entry和本批pending身份。恢复只能针对该操作自有连接，不能事后访问 `self.client.zone` 误关已替换连接。旧操作不得set_phase/清pending覆盖新entry；测试应明确验证这一点。既有helper在owned=false时只丢弃旧结果，批外层须明确处理已经写出的旧连接归属，不能无条件清当前全局状态。
- 第一条完整返回、第二条write前被守卫拒绝：明确“部分请求已发送，结果需重新同步”，不是整组失败未发送。第二条write后drain失败：第一条已发送，第二条未知。可保留 attempted_slots / completed_write_slots / unknown_slot 的内部/响应诊断，但“drain返回”也不是服务器执行成功。现HTTP统一错误文案仅字符串（`LiveConnection.post:58`），至少错误文案明确partial/unknown；若加结构化字段，前端post也需保留它们。不自动重发任何剩余行或整批。

## pending 的两个关键陷阱

### 后端：未写成员不能提前确认

`standalone.py:952` 的authoritative_update只按pending中的slot+target匹配；`:1059`旧实现一次预置所有changed成员。直接复制到多包发送会使未来尚未write的宠物早到76清掉它的等待，还可能在批未结束时令self.pending=None。

推荐最小扩展仅影响带batch标志的新pending：保留一个批对象及sending标志；每个最终write gate同步arm该行的changed等待（目标等于当前T的行不等不存在的start ACK），而不是POST时预arm所有成员；每行记录write时的motion_revision/必要RX floor。只接受arm后、同代、较新revision、匹配target的权威更新。全部已收但sending仍true时，不移除批对象；最后一行完成后设置sending=false，再判断是否结束，否则安装一次本批超时。早到75/76仍可更新权威状态，但不能确认未发行。

若为少改代码选择一次预置所有目标，至少增加armed_slots和sending屏障，并在authoritative_update中明确检查。slots字段表示预期集合还是实际arm集合须文档一致；用户要求pending只包含实际发起成员时，应另存planned_slots，不把计划集合冒称已发集合。目标与当前T相同不意味着本批无HTTP在途。

`set_phase:337`会清pending且entry_generation++；超时必须像原`:1071`那样核操作身份和捕获context，不能旧超时取消新批。只有本批所有原包发送完且实际等待集合为空，才能移除其发送屏障。

### 前端：旧失败不能清新pending

`web/live-connection.js:235` 的moveActor catch只核generation/epoch后 `pending.clear()`。同entry里A的pending被SSE清空、B已创建新pending、A的HTTP随后失败，则A能误清B。新增moveMembers必须捕获自己的Set/operation token，catch只在 `this.pending===ownPending`（加context核验）时清理；所有移动入口共用操作token更完整。还应有独立POST-in-flight门，避免同目标计划pending为空时并发新批。至少测试所有目标不变的批仍不能因pending.size==0而被同一页面重入。

`live-connection.js:211`现在每个有效update都 `pending.delete(slot)`，没有请求/目标归属；只复制该策略会被无关76提早解锁。新批应保存每槽预期generation/target及新revision，并在有request_id时匹配本批请求（HTTP返回可能晚于SSE，要能暂存/关联）；这是本地等待，不是原协议ACK。后端仍是最终屏障，前端不能凭delete宣称批成功。

## 纯导航与页面接线

- `web/navigation.js:109` 的planActorMove复用通行channel、motionReference、native安全路径和有限步长；`:86`的planPartyMove是72历史跟随队形，不能改造成子集原偏移算法。
- T1027已证部分组：按owner→宠0..2，首参与者落点击点；后续宠物按activeSlot偏移 `(x+activeSlot-1,y+(activeSlot&1))`。换成移动slot s：后续宠为 `(x+s-2, y+((s-1)&1))`。例如[0,1]为owner(x,y)+宠0(x-1,y)；[1,2,3]为宠0(x,y)、宠1(x,y+1)、宠2(x+1,y)。不是按子集索引重新编号，不是每个成员都点击点，不是owner历史跟随。
- 新纯planMembersMove应先核升序唯一2..4，再沿首参与者可达native候选点回退，逐候选计算全部固定原偏移，用各自channel检查所有成员native可达/步长；全部通过才能产出一个共享安全段。单独planActorMove各自缩短会破坏原队形和统一目标。边界偏移出图/宠物channel不通行必须失败或选择更短共同段，不可clamp/wrap坐标。
- `world-player.js:610` planSelectedMove在同一memberContext下核subset每个slot/generation，全部计划逐行查reported C歧义。`:698`改为显式all→move、single→moveActor、subset→moveMembers，未知/none绝不fallback72。只改MemberSelectionUI模式会被当前规划拒绝或错误走72。
- `trackPartyMove:630`/`partyMoveProgress`已按plan.actors度量实际参与成员，可复用；成功POST只表示已发送，不是抵达。部分失败保留“部分/未知”状态展示，不能用笼统rejected掩盖已经发包。`moveSegmentMessage:669`当前非single文案写“整队”，subset需写“所选成员”。只对实际写出的成员发actor限定attack_stopped；不要清整队combat target或发无actor的attack_stopped。
- 显式mode all仍72；subset含全部四成员仍按root选定新入口发73/74，不能偷偷按数量改all。模板解析为1成员应规范成single，0成员none；仅subset2..4走新端点。

## 有意义的有限离线验证

1. 纯计划：长度0/1/5、重复/逆序slot、bool/浮点/越界target、额外字段、旧generation、缺槽/variant1/未知variant拒绝；稀疏[0,3]输出73再74 activeSlot2；[1,3]仅74；public深拷贝；完整roster换代（含未选variant0）使整批失效；旧72与single字节完全不变。沿 `tests/unit/test_selected_move_plan.py` 扩展。
2. 实际Connection锁测试：使用 `tests/unit/test_owner_motion_commands_integration.py:23` 的MotionHarness（真实Connection、合成writer），在第一/第二/最后写前以及drain中改变代次、死亡、collision、entry、ticket。核每个payload确切顺序与数量，无锁重入、无重复发送、无后续74、partial/unknown、只关自有zone。别只mock send_guarded为立即成功。
3. owner ticket：request_lock等待期间新意图撤销旧98；同一ticket贯穿73+74；仅真实写后75+成功drain可形成owner证明；纯宠从不形成owner证明；后续74失败使旧证明不再可用；漏ticket路径不得被正常批触发。沿commands integration的既有75/drain测试扩展。
4. pending：第一行drain期间提前注入未发第二成员同target76，不得确认第二行；第一行75早到不能释放sending屏障；全部未变T不等待不存在ACK但仍有HTTP在途门；部分changed只等那些已arm成员；最后ACK早于最后drain也正确结束；超时/旧failure不能删除新entry或同entry新请求。沿 `test_selected_move_session.py`、`test_owner_motion_send_supersession.py`。
5. JS导航：默认5/6/7稀疏组合偏移、首参与者是宠、两collision channel、边缘偏移、共同安全段、未选演员对象完全不变。沿 `tests/js/test_selected_member_movement.js`。
6. JS transport/页面：严格body只一次POST /api/move-members；无前端循环/api/move-actor；all/single/none路由回归；subset四人不误72；SSE先完成A、B进入、A旧POST失败不能清B；同epoch refresh/换代/死亡使选择none；HTTP失败不重试、不将本地动画当确认。刷新零移动POST。

本报告为静态集成建议，未声称上述测试已运行或通过。
