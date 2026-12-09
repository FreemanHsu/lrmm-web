# T1045 有限神树交接编排

基线 `727d0a41`；依赖 root 公共导航 hook `3acf9c5e`（本树等价提交 `819b1d25`）。本任务只交付 `tests/browser/tree_handoff_flow.py`、窄 unit 与本文。未启动浏览器、未读凭据、未访问 HTTP/SSH/SQL/实服，未执行流程、未操作服务、未改变主库。实服结论为空，交付待 root 验收。

调用 `run(session, raw_path)` 或 `HandoffFlow(session, raw_path).run()`。输入必须是 root 已 fresh 认证选择 slot2/name1707120702/type0 且完整 ready 的 `OwnedSession` 派生实例；组件不登录、登出、读 config、建立浏览器或连接。成功返回写后恢复的完整 state；失败先存当前状态与原异常，再抛出供 root 接管，绝不重试或自动清理。`session.out/report/save` 是 root 本批独占产物目录；组件不使用固定历史角色前像。

## Root 适配边界

派生实例须实现 `handoff_boundary(stage, before, after) -> True`，缺失/False即停止。参数是深拷贝，不用于修改真实 state。root guard 仍须在每次实际 dispatch 前核 source/runtime/lease/连接归属、阶段、路径与次数预算；此回调不代替 guard，也不把只读 epoch 变化当成鉴权证明。

| stage | 组件调用时机 | root责任 |
| --- | --- | --- |
| `fresh` | 任何动作前，before=None | 本次已完成认证/slot2身份绑定、源/lease/ready及本次原66/67等完整捕获 |
| `transition` | 四个门各自完成结构与动态67计数检查后 | 当前门认证、B1/旧新Zone及连接链归属；成功后推进root上下文 |
| `confirm_before` | 最终预览重新取候选及完整资产检查后，点击前 | 冻结当批唯一tree-handoff许可、剩余预算与前置保护 |
| `pre_resync_before` / `post_resync_before` | 唯一相应resync写入前 | 核准当前连接与恢复预算、登记源连接关闭责任 |
| `pre_resync` / `post_resync` | 新完整ready后，继续任何动作前 | 严格当批认证事件/允许的单次manager拒绝例外/完整原close链证明；推进新所有权 |

root需将组件与依赖、五张地图原资源/manifest、实际root壳加入冻结源清单。必要依赖包括本模块、`live_owned_session.py`、`test_map113_live.py`、`test_quest2_return_submit_live.py`、`test_quest2_017_live.py`、`test_self_effect_family_live.py`、`test_fireball_live.py`、`test_pet_heal_live.py`、`live_navigation.js` 及其实际导入依赖。组件不会擅自改变已经安装的浏览器请求guard。root负责退出；已发送关闭不得重复。

## 有限执行与原证

fresh起点仅003/006/023/059/017，对应后缀至017；其它起点停止。总上限140移动段、1800秒。前两门原样使用 `GATES014`，后两门使用T615 `GATES`，arrival为None并由公共 `Flow.validate_gate_arrival` 覆盖核证，不创建虚构落点框。整个 `Flow.walk`、PLAN、idle、实际request_id/generation反馈、原75/66证明及碰撞失效等待均直接继承；没有复制导航循环。T615门结构核验将固定六宠数替换为本次完整roster长度，保留B0/B1、66/67/68/43/69、配置端口、entry_generation、旧新连接链与transition匹配。

017接近使用同一PLAN门屏蔽与walk。当前唯一251对象坐标优先；125,87仅无可见对象时的规划提示。其周围八个7格偏移只作有限安全目标预览，首个可规划目标最多12段，合计仍受140限制；最终必须当前唯一NPC、完整reported_near、host唯一候选及权威C=T。不自动换图或绕过不足条件。若C!=T允许一次独立写前resync；C=T时禁止消耗该预算。resync复用既有正常live.post与OwnedSession.write，不替换post、不注入状态。

每次比较保存完整状态及initial→current、previous→current未归一化差异，再使用既有完整asset投影和完整120B PetView重解析核验。GP/SP/技能/公开任务/物品/经验/装备等精确相同；没有经济或技能扣减例外。owner自然HP/MP增加逐项记录，下降或超界即停；没有战斗、技能、效果污染许可。bridge_ms有限单调，已知 `EXISTING_TIMERS` 库存计时项逐项要求相同profile、严格整数、正值递减及累计/相邻观测下降均≤elapsed+5。未知计时项即停。宠物120B及完整解析资产精确比较；**宠装备计时变化或96..99等原字节变化均停root复核**，没有移植slot0/resource543/3709或T373历史特例。原raw不会因归一化被改写。

正常任务面板预览→取消必须0POST/0业务发送且busy释放。重新fresh候选再预览；确认前保存attempt，五字段候选冻结，UI正常confirm生成UUID，`OwnedSession.click(..., fresh=True)` 在实际dispatch前以规范新UUID补齐并精确冻结六字段。最多一次tree-handoff路径attempt，HTTP拒绝/超时同样消耗；没有npc open/select、旧quest_action、宠物、技能、经济或后续NPC动作。

捕获offset早于最终水位状态；终态完整快照先保存，再核当前epoch/entry/六字段归属、唯一A6计数增量、may_have_sent/write_sequence/严格新observed.sequence和原A7完整89B/精确正文。RX文件本身没有sequence列，因此序号来自宿主耐久收据，原A7独立以offset/epoch/received_ms归属并用既有 `TreeHandoffIntent` 原parser重放；不冒称独立TX原包或raw自带序号。其它合法回复、unknown、storagefault或资产异常保留原件并停，不借恢复或新UUID重试。

仅通过精确reply_observed后继续硬刷新：等待live与两个任务UI绑定当前代次、0POST/0业务增量、同epoch/entry/transport及同收据，页面仍显示“保存结果尚未核验”。再最多一次写后resync，立即保存前当前native saved_path、完整前后资产及新66证明；root核认证/关闭链后，收据必须prior_session=true、原结果不变、journal_revision只前进、prevents_repeat=true、blocks_actions=false，禁止重发且不造成一般操作永久锁。隐藏三字段始终未知/false；不声称隐藏10增量或保存成功。

## 离线检查与限制

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p test_tree_handoff_flow.py -v`：15项通过，初次日志 `var/t1045/unit-01.log`；后续修正真实owner投影不保证存在mp别名，最终日志另存unit-02。覆盖有界计时/previous回退、GP/技能/任务/未知字段、原宠哈希及opaque差异、动态roster门、错门代次/端口/67计数、原A7/旧包/错NPC/重复/截断/水位、历史单调与非永锁、root回调缺失、禁止重复run、C=T禁写前resync、确认失败前attempt落盘且无重试/自动close。

初次本树git cherry-pick/py_compile受sandbox拒绝，未产生业务动作；随后仅为root提供的hook申请受控写入成功。离线import通过。未跑默认全套、未执行真实流程；剩余root壳认证/连接边界与实际raw归属、正常UI交互及当前完整资产均待root审查和独占执行。
