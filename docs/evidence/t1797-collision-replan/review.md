# T1797 日常导航碰撞更新候选（未集成）

**建议root审查本目录candidate.patch；不建议单删整程collision identity guard。** 候选只在隔离副本实现daily completion观察，不改共享移动证明、战斗包络、生产文件或缓存。未作浏览器/网络/实服/服务重启/提交。基线4307c9b7，读取world-player.js SHA见pins。

## 为什么不能仅删除整程守卫

原 `startDailyRoute` 把初始collision identity锁到整条路线；`trackPartyMove`（原world-player.js:749–755）又把每个已发段的nav.flags/ref、collisionRevision/current锁入current()。`moveProgress`第一步因此在新revision后返回invalidated。原runner每100ms查看结果，从reached到下段plan没有await；“已确认后的纯段边界”窗口很窄。只放宽整程守卫既不能证明当前段已完成，也不能消除多数行进中NPC更新导致的停止。

## 候选边界

共享walker只新增可选 `observeSegment(next,movement)` 回调，返回此段的观察函数。legacy路径仍用原moveProgress；仅daily传入dailyMovementObserver。原command、trackPartyMove、moveProgress及validOwnerMotionProof/currentOwnerEnvelope源码逐段字节比较完全一致，见unchanged-contracts.json。观察器没有HTTP、发送、驱动、重放、位置写入或清除pending功能。

日常路线捕获同world/epoch/stream、data/nav/sim/主人对象与身份、slots/ownerRevision、actor对象/slot/generation及宠物generation/variant/resource。投影仍须active、相同map/entry/资源profile与尺寸，revision严格增加，当前flags与nav一致；未知/非法碰撞、身份/成员/entry/stream变化拒绝。guard允许**观察**新合法投影，不能借它沿旧路径发送。

新碰撞出现后，只在以下证据全部满足时返回daily专用“本段完成”：

1. 同一activePartyMove、travel token、原plan/actors内容、原transportWait及原movingPost token。token的path必须为普通 `/api/move`、epoch/stream及data.actors与原plan一致。
2. 原HTTP完成（movement.sent=true、movingPost已结束、无movementUncertain）；原token取得整数requestId，pending为空。单有HTTP成功不够。
3. **每个参与actor**最新75/76具有相同generation、比发送前更大的motion_revision、request_id等于原HTTP requestId、target等于原plan对应target；本地actor.motionRevision已追到该条投影。坐标相同或pending被清空不能替代这组证据。接收前出现target/action变化拒绝。
4. 主人的owner_motion_eligibility是原证明generation+1、同epoch/entry、kind=move、confirmed=true、target/revision与该次主人报告一致，position_valid=true且无需resync。stop/attack/另一意图或多一次generation均拒绝。
5. sim更新队列为空；原plan的参与actor经原 `N.partyMoveProgress` 全部本地空闲并到达各自原终点。C保持服务器的上一段起点，**从不要求或制造C=T**。

无新碰撞时观察函数在任何prepared检查之前直接使用原moveProgress，缺少观察器证明不会改变旧完成语义。新补成对测试：宠物目标原已相同且无新76，无碰撞可按原语义继续；碰撞变化时缺该成员新ACK仍不续发。另测prepared缺失时无碰撞原路径正常完成。发生碰撞时它不改变共享moveProgress的invalidated结果；也不让战斗ownerEnvelope取得新资格。下一段必须重新执行现有DailyRoute.plan/read/valid；双C/T native、8/9预算、strict成本下降和全出口mask均不变。plan→dispatch之间再变collision，旧checked仍零send拒绝。

`check(true)`只在段边界原pending/moving/local idle条件通过后执行；实际command验证边界再次执行check（含frame gap）。等待仍沿原100ms观察和15秒timeout；取消、可见性/5秒frame gap与unknown都不续发。不会重发原段。

## 协议证据及限制

- `web/live-connection.js:284–302/321–334` 普通move同步建立pending与movingPost token，保留原data/epoch/stream；HTTP成功后token.requestId来自经过post校验的回执。`post:82–104` 不完整或失败回执保留movementUncertain。
- `gateway/standalone.py:1023–1061` 仅当前pending目标吻合的75/76才添加其request_id；revision递增，旧entry/旧generation投影不会继续deliver。`send_move:1144–1162` 的原pending只包括target改变的成员。
- 因此**同target成员可能不产生新的75/76**。候选在碰撞变化场景仍要求每个参与者新ACK：若缺失则等待到原timeout并停止，不借旧ACK或同坐标补证。此保守限制尚未通过实服队伍验证，root应明确接受后才集成；不能宣称所有NPC revision都会无感续走。
- 合法入图seed的raw motion_revision可缺失：候选仅沿已经DailyRoute严格read绑定的同一原始未改变记录临时比较为0；raw不改。新ACK仍须真实revision/request_id。null/非法revision不会取得seed路径。
- 此观察器证明原移动请求完成，不证明新碰撞下旧路径是可行路径；旧段已经发送，不允许为新图重发或绕路。若当前原目标变不可走，后续fresh plan仍拒绝。

## 离线验证

27组新对抗测试通过（candidate-adversarial.txt）：合法collision后先等待HTTP/ACK再fresh第二段；普通主人+宠208分别确认；合法entry seed不改raw；缺宠ACK不续发；新投影出口墙在完成后使新plan拒绝；wrong request ID即使坐标相同仍拒绝；有ACK无HTTP等待超时；unknown、stream、entry、map/world、roster/actor、手动movement对象替换、无效碰撞/bytes、stop意图、动作/target/原plan变化均停；frame gap停；plan→dispatch漂移零send。

候选测试直接使用当前真实DailyRoute/native及**原trackPartyMove/moveProgress**，仅transport/clock/actors合成，地图057原metadata配合合成flags以隔离分支，不声称完整实图可达或实际ACK回放。C逐段保持前起点。

原test_daily_walk.js直接对原生产源码通过：13基础/移动reservation组、15生命周期/UI组；候选副本也保留这些断言通过，只增强UI fixture的明确身份字段并指向副本。原test_daily_route.js、test_daily_practice_route.js均通过。git apply --check candidate.patch通过，**没有apply**。

## 交付与root最小验收

- 候选完整源：`var/daily-loop/route-candidate/web/world-player.js`。
- 回归副本：`var/daily-loop/route-candidate/tests/test_daily_walk.js`。
- 对抗测试：`var/daily-loop/route-candidate/tests/test_collision_replan.js`。
- helper独立核阅副本：`var/daily-loop/route-candidate/daily-observer.js`（集成时不新增script，已内嵌候选world-player）。
- patch及输出/PIN在本目录；生产文件未动，不含自动部署。

root审查后可先顺序应用候选并将测试迁入正常runner，再在独占安全会话用正常页面产生同entry NPC碰撞更新：核原HTTP requestId、每位成员75/76归属、原终点到达、新collision下第二段checked与一次发送。若任何证明缺失必须停止；不以只有画面坐标相同、旧共享ownerEnvelope失效或重新登录补证。当前未做实服验收。

最终复核命令（已执行通过）：

```sh
node var/daily-loop/route-candidate/tests/test_collision_replan.js
node var/daily-loop/route-candidate/tests/test_daily_walk.js
node tests/js/test_daily_walk.js
node tests/js/test_daily_route.js
node tests/js/test_daily_practice_route.js
git apply --check docs/evidence/t1797-collision-replan/candidate.patch
```

原三个测试针对未修改生产源码；候选walk测试只改source输入路径与加强UI fixture，无断言删除。候选对抗测试读取候选runner/observer及原共享运动函数，调用实际DailyRoute/native。仅完成离线验收，等待root顺序集成。
