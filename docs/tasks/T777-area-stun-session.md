# T777 · 固定群体昏迷会话闭环

基于root提供冻结提交独立树；必读CURRENT、CONTRACTS末T774节、research/t773-area-stun-mechanism.md、新area_skill/area_stun_intent/area_stun_profiles/area_stun_observations，以及monster_stun_session/fireball_session/相关fixture。T775纯模型已root集成复核，当前固定配置已确认；成功MP+95、99仅早拒绝，目标名单逐项保留，不声称效果实际新写入。

仅拥有gateway/area_stun_session.py、tests/unit/test_area_stun_session.py及本任务；root拥有standalone/client/capture/公共纯观察与前像字段排除/其它既有文件。新AreaStunSession(MonsterStunSession)可复用已证公共上下文/锁/guard，不放宽旧4/8。主接口：init_skill_session/reset_skill_entry/check_skill_idle/finish_skill/observe_skill_stats/observe_skill_alarm按旧继承惯例；cast_area_stun、area_stun_capability_view、_area_stun_profile（默认None，由rootprovider）、observe_area_stun_result(body)、check_area_stun_continuity。root会在95包路由observe_area_stun_result，在公共reduce后check_area_stun_continuity，HTTP新endpoint；client已有send_area_stun_guarded。

实体观察生命周期优先覆盖现reset_monster_observation/remove_monster_observation/invalidate_monster_observation(s)/observe_monster_skill_end，先super保留4，再自身11。独立area_stun_observations已提供，发布同代entity.area_skill_observations。95每行仅写发送时冻结且接收时相同key/resource/entry_generation的当前怪；无身份者target:null，不造实体。中心失效整次unconfirmed，副目标失效仅失去关联；unknown/重复结果不投影成功。95若先MP，处理前保存可用operation局部，不能finish清pending后丢掉对应本次观察。

冻结/guard至少原角色、完整技能/配置、主人静止/位置/中心HP与代、角色资产、world/client/zone/owner_context/entry generation、共享锁与RX屏障；计时task及网络写入guard须实际Connection锁内复核。发送前冻结全部可见可归属怪物身份，正常观测元字段不能当资产变化（自身selection剔skill_observations/area_skill_observations/received_ms，但保留权威字段）。共享request_id跨全部技能不能复用，旧char/history/新epoch不会补ACK。超时/未知/单证/断线仅关闭当前自有连接恢复，不重发；缓存同一次完全相同request按旧约定，不产生第二98。角色source允许13位，与monster中心≤1023分开。

实服避免其他玩家/宠物受范围波及由root测试调度，不伪改原PK过滤。UI与正常页面由root接。固定配置4.5秒只说明，不本地结束。对已有明确成功指示的同效果4/11中心可以保守拦截，不能把未知当无效果，不扩研究所有覆盖。

测试：沿旧生产fixture/真实Connection写锁模拟；你的树standalone尚未接area，必要测试以显式AreaStunSession+旧bridge harness绑定，不修改旧文件或声称完成最终95 dispatcher验收。root随后补实际production dispatch测试。覆盖单98、MP/95双顺序/空混列表、拒绝/99成功未知、malformed95/迟旧包、中心换代/副目标换代、源与请求隔离、写锁等待guard变化、连接/超时task隔离、旧结果/新char、45按skill结束与新entry未知、完整非目标资产不变。

禁止网络/实服/SQL/Chrome/配置/cache/原目录/进程控制/递归代理。主库venv可用，无配置/cache不算回归。交付提交、tests与真实边界、必要var产物hash、task更新；完成停止，root审查集成后才验收。

## 离线交付 · 2026-12-09 · 待root集成验收

新增`gateway/area_stun_session.py`，继承MonsterStunSession，沿共享请求锁/skill_intent/请求表/CD/历史/恢复链；公共方法按任务约定，可信provider默认None。固定11/lv1与MP110由已提交模型冻结，95总1+相邻本人MP双证；空列表、逐行1/14保留，99只早拒绝。95在结束pending前处理本次局部operation；不修改HP、不公开value、不增加active_skills11、不以4500ms结束。

真实Connection写锁guard重验完整角色/技能/配置/资产/中心/静止位置及上下文，并刷新RX屏障、冻结当时可归属怪物key/resource/generation。只有接收时仍同代对象得到逐行target；其余null且保留原kind/id/raw_result，中心换代整次未确认，副目标换代仅失去归属。现独立观察模型共享原≤1023身份边界，95其它13位怪物ID仍保留未归属；角色source独立支持8191。生命周期先super保留4，再独立11成功指示/45按skill结束；新entry未知、旧角色收据隐藏、迟包/旧timer/旧zone不补ACK或关闭替代连接。

新增`tests/unit/test_area_stun_session.py`共39项。显式AreaStunSession+旧production bridge适配器补95与包尾continuity，真实GameClient/Connection framing和写锁；**不声称当前基线standalone已具备最终生产95 hook**。涵盖单98/并发去重、MP/95双序、空/混/中心不在列表、未知/重复/畸形95、99早拒绝与99成功不替代95、source13位/错误源与中心/RX隔离、写锁期间新副目标冻结/资产和配置变化拒写、中心与副目标移除换代、相邻MP自然增长、45跨技能/死亡、新epoch/char/owner/zone/timer、断线/超时/取消/晚drain错误、完整非目标资产保持、共享历史/限额/忙态、距离与已观察同效果保守门禁。

根venv离线运行：
- `test_area_stun*.py`：60项/0.537s（含本次39项）。
- `test_area_skill.py`：8项/0.028s。
- `test_monster_stun_session.py`：44项/0.537s。
- `test_fireball_session.py`：164项/2.801s（含原共享技能回归）。
- 共276项通过；`git diff --check`通过。首次source13位夹具错误是直接修改frozen dataclass，已改dataclasses.replace并重跑，不修改生产模型以适应夹具。

仅本任务、新会话、新测试三文件；无专属var产物，无网络/实服/API/SQL/Chrome/配置/缓存/原目录/进程操作。最终production dispatcher/API/shared capture、旧4/8观察元字段排除与真实样本由root负责。未验随机/真实行14/空名单/PK/范围边界/覆盖/切点/Windows表现继续沿T774欠项，不阻塞本离线交付。交付后停止，等待root审查集成；未自行清理工作树或分支。
