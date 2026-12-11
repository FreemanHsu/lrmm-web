# T1796 日常导航碰撞变化候选只读审查

2026-12-11；审查当前未提交的`web/world-player.js`候选，运行环境由root保持offline1037。只读代码，执行指定离线JS测试；没有生产/测试修改、网络、浏览器、实服操作或提交。其它不相交paint改动不在本审查范围；以下三个目标函数在读后复核SHA未变。

**结论：在所读实现及27组合成回归范围内，未发现需要阻断集成的错误续发问题。** 不等于已部署实页验证或整个导航系统无缺陷。

- `dailyRouteGuard`把world/epoch/stream/entry、成员对象与代次、owner roster、地图资源身份绑定到本次导航。碰撞更新只允许同entry且revision递增的active投影，核对解码尺寸及nav旗标一致；下一段仍重新调用DailyRoute.plan/valid，不复用旧checked计划。计划到发送前的碰撞漂移仍被valid拒绝。
- `dailyMovementObserver`只对当前`/api/move`的同一post/pending/activePartyMove/原plan开放碰撞变化后的完成观察。真实LiveConnection.movePost的requestId来自有效HTTP响应；仅HTTP成功不能证明完成。候选同时要求move.sent、movingPost结束、movementUncertain空、wait清空，并核每个参与者的新motion_revision、相同request_id、相同原目标及已应用的actor.motionRevision。
- gateway.send_move只给目标改变的成员建立pending，authoritative_update仅在slot和target匹配当前pending时标request_id；HTTP返回`{request_id,epoch}`。候选不要求不存在的sent:true，也不把任意75/76或相同坐标当本段ACK。OwnerMotionCommands额外要求新目标、写入门、实际sent及匹配revision；候选要求当前owner proof恰为初始generation+1、kindmove/confirmed、对应目标与motion_revision，攻击/其它命令、错误归属或跨entry会停止。
- entrySeed只把已由DailyRoute.read严格验证的原66静止角色缺省revision视作比较基线0，且等ACK期间原motion JSON必须不变；不写回或伪造motion_revision。完成条件仍要求真实新revision/request_id和owner proof。初始entry seed不能直接被判到达而续发。
- `walkBoundedDestination`在下一段边界拒绝pending/movingPost/本地未完成运动，check(true)拒绝unknown；等待期间仅容许当前in-flight标记存在，observer还绑定本次post。缺HTTP、缺ACK、unknown、取消、frame gap保持原截止/停止语义；没有重发同段或延长15秒期限。非daily调用未提供observer时仍走旧moveProgress。

**有意保守的可用性边界，不能伪装成通过**：碰撞变化后，即使某宠物目标未变、gateway不为其建立新pending/没有新76，observer仍要求每个参与者的本段ACK，因此会等待并最终停止；重复主人目标也可能无法获得confirmed owner proof。这限制候选能自动继续的场景，但没有放松发送安全。不能用pending为空、人物动画到位或HTTP成功替代缺失证明。未变化碰撞仍沿原共享moveProgress契约，未被扩写。

验证命令`node tests/js/test_daily_collision_replan.js`，exit0，输出27个PASS，末行：

```json
{"suite":"daily collision completion candidate","cases":27,"result":"passed","scope":"offline synthetic transport and actual DailyRoute/native/trackPartyMove; no live acceptance"}
```

覆盖HTTP/归属ACK/本地到达后重新规划、严格entrySeed、普通宠逐个确认、更新后出口墙、缺ACK/错误requestId、unknown、stream/entry/map/world/roster/代次漂移、其它命令、计划改动、15秒超时、frame gap、计划到发送碰撞漂移。测试使用合成command/HTTP/ACK；本审查另外逐读真实LiveConnection和gateway归属链，但没有新增端到端传输实测。

函数SHA256按UTF-8连续源码切片计算，包含起始函数声明及至下一个标记前的空白/注释：

| 起点 → 终点（不含） | SHA256 |
| --- | --- |
| async function walkBoundedDestination( → async function travelToTeleporter( | `0ba010ddbcd2d2510c8673fc037a50e3ab3cd22a6786c1e5145d7351e35066ea` |
| function dailyRouteGuard( → // Daily-only observation. | `35dfa6af883139a743c604ff5dc455504f835a4afbed3fceec673a9abbf0882b` |
| function dailyMovementObserver( → function previewDailyRoute( | `8a313ccc1259153766e6f7c3d1404cf90652b7a3e8f1ebb2f0698277e6c7afa1` |
| function trackPartyMove( → function validOwnerMotionProof( | `254fcbbe02c525fd713bd9169f6a97b04e665aeb48b0bcc30962951e4387ad65` |
| function command( → async function playReplay( | `96b9688bfe5078067fdd200d44dd28b6dc41cd23d71b541cf52cb3e0eb654087` |

所读依赖全文件SHA256：

| 文件 | SHA256 |
| --- | --- |
| web/live-connection.js | `e927c59985f8ed13b93fdfd424c56e54c6aad261336f176bf2a7be4e31897483` |
| web/daily-route.js | `e96dec7c00535e2e516328510f43d640506c47c17406e72f7380fb649fd13d91` |
| web/map-collision.js | `551a13779b153e5e5f6120a8ff93d7b2c469ca7524dcd2a2dcb1ced0a7470258` |
| web/navigation.js | `b679eddc11368cb43249330d7ece41ebfe430de721e7657cb1781c0d42593030` |
| gateway/standalone.py | `58ecf0fe567f82ad5878d0e072e7890a8be9452164845367db9641fd15dbfdc6` |
| gateway/owner_motion_commands.py | `6909cd7a8159022d198a80e20f34b2ed6c8e14b7a2ffc1d34e8aa296871422db` |
| tests/js/test_daily_collision_replan.js | `15862280648ed6c9d980bdc9164a3a6d9605f48b36364daf9c0a926bc6a484fa` |

仅新增本报告，完成后停止写入，待root顺序集成验收。
