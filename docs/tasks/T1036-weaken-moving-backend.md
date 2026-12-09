# T1036 · 技能9移动怪后端

基线544116fa；独立分支codex/t1036-weaken-moving-backend。输入为root有限实施指令及T1034只读合同 `/private/tmp/t1034-moving-weaken-contract.md`，原证T975和技能5修订先例T1003。仅修改gateway/monster_stun_session.py、必要9/相关运动单测与本任务单。无网络、实服、数据库、角色操作、服务或共享缓存修改；不新增驱动。

## 固定接口和边界

`POST /api/skill/owner-weaken`的expected严格为skill/level/mp/target_motion_revision，revision为0..2^53-1的非bool整数且与当前目标相同；target仍key/resource/entry_generation三字段。配置、固定9 sender、纯intent与shared request_lock复用。9仅新增主人权威静止＋当前移动怪候选；原静止怪T970主人运动路径保留，4/10不扩。reported C范围为有限请求门，服务器最新current/射线/关系决定结果，不声称执行时必成功。

同值78/ABA/6E及代际变化撤销写前旧选择；最终Connection write guard重复核验。写后只核身份与观察会话，不再比较运动revision，不吞原MP/99收据。未知不重发，只恢复自有连接；不把5的HP/伤害收据移给9。

## 有限验证计划

离线真实Connection夹具验证HTTP/写锁两个等待窗口、revision形状/范围、合法移动怪一次9、双动拒绝、原静止怪主人包络及4/10不扩、写后运动与同代死亡双证、旧代/替换连接归属、去重。运行9/4/10相关定向回归，不跑默认整套。日志保存独占var/t1036；原失败及修正原因保留。完成后补实际结果。

## 实现与实际验证

产品只改 `gateway/monster_stun_session.py`：9严格四字段expected、当前目标完整位置与motion_revision核同；主人非静止时目标仍须静止才可沿原T970。原 `_monster_stun_current`/纯intent/sender未改，write后78/6E不撤销旧MP+99身份；4/10原三字段与静止怪范围保留。UI和现有browser驱动尚未同步，由root集成；不能单独部署此后端后声称正常页面已支持。

- `var/t1036/moving-01.log`：初版新增10方法全通过。外层命令随后错误使用zsh只读变量status导致包装命令exit1；测试自身是OK，后续改为独立变量t1036_test_exit，不改原日志。
- `var/t1036/related-01.log`：146项，1 failure+1 error，均为 `test_owner_bind_session.py` 跨族9请求仍旧三字段（一个应通过的9发送，一个冷却断言先被形状门拒绝）。root明确授权修正该文件中两方法/三处9构造；4/10形状未变。不是放宽产品门以迁就测试。
- `var/t1036/related-02.log`：158项全部通过，含最终新增12方法、9session/host/intent/client、4session、10session、owner motion commands integration及send supersession。共享生命周期按各技能执行，不将数量说成158种独立原协议语义。

最终命令：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit python3 -m unittest test_owner_weaken_moving_session test_owner_weaken_session test_owner_weaken_host test_owner_weaken_intent test_owner_weaken_client test_monster_stun_session test_owner_bind_session test_owner_motion_commands_integration test_owner_motion_send_supersession -v`。

新增12方法覆盖：实际固定9 frame；移动后两序双证与同代死亡；新6C revision0/静态6A无T；缺/多/坏/越界revision与safe上界；坏位置形状和reported8/9格；request_lock及Connection.lock窗口的同值78/ABA/6E；同ID换revision拒绝；静止owner+动怪允许、双动及4/10动怪拒绝；4/10拒9专属字段；新owner move/stop/attack撤销未写98；已写98不被后续拒绝move抹除；实际0/3/14有限终态与零重发。旧9测试继续覆盖换代、旧entry、换连接不误关、超时、预write旧99、所有现有等级与两序。

无实服结论；没有默认整套回归或缓存生成。原包不携revision，8格reported门不保证服务器处理时距离/射线；服务器可能拒绝，未知只恢复不重发。root集成需同步正常UI和旧browser驱动9 expected字段（旧证据不得改写）。
