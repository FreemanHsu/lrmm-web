# T1797 route-timeout03 离线性能复现

**结论：当前冻结帧的纯规划稳定约87–97ms，不能复现3秒点击超时或12秒网络显示迟到。存在可测的同步A*重复计算性能欠项，但不能据此断言它是这次15秒移动等待超时的根因。** 本次只读基线 `b4e22dbc409da8c14b8eb98fc9110e396e0754ff` 的源与冻结状态，没有生产/缓存修改、HTTP、浏览器、实服、数据库或进程状态操作。

## 输入、复现方法与实际下一段

输入 `var/daily-loop/route-timeout03/state.json` SHA `0c18ee867f03b70c20da375e22d27946b9e93713fd11c4de225275e466b83777`，006 / epoch1010 / entry5，主人reported C195,193，T187,193，revision5，position_valid=true，pending=null。源模块 SHA `029af97f80d00062b98813aa378cdb894b227c7fe8a04da5cc3d9b0b9e377eab`。

复现命令（离线）：

```
node docs/evidence/t1797-daily-route-supply/route-performance03-audit.js
```

脚本对真实冻结 collision 使用原 `MapCollision.decode`；按原 hydrate 的C起点、T目标、budget4/deadline、`motionRevision` 与 `bridge_ms-received_ms` 重放本地 `Simulation.move`。冻结bridge差182708.55ms，hydrate上限仍为原300000ms。本地结果为187,193、action0、route空；**原motion的C195,193/T187,193完全保留**。这不是新的服务器位置或完成收据。

当前边006→003，四次规划均 `ok`，下一段179,193。原native本地路径187,193→179,193共9点；reported路径195,193→179,193共17点；mask与发前valid均通过，剩余合法门成本142.627417降为134.627417。脚本没有发送该目标。

## 测量与热点

三次未插桩耗时97.244 / 89.188 / 86.727ms；一次按原方法包装计数的运行89.912ms。实际重新planPartyMove加valid约3ms。完整原始结果在 `route-performance03-audit.json`。

|插桩项|调用|耗时ms|访问节点|
|---|---:|---:|---:|
|当前起点向98个合法目标门格分别A*|98|85.922|259781|
|实际下一段目标到门的下降检查A*|1|1.005|2604|
|全部native调用|10|0.109|768（原函数计数口径）|

A*占本次plan约96.7%；98个source门格都返回ok，路径前8格相似，但门候选枚举仍先完整完成。`Navigation.find` 每调用新建65536长度的Float64 g、Int32 parents、Uint8 done并初始化，99次累计约80.44MiB typed-array分配（不含heap/路径对象）。这是**反复创建全尺寸工作数组并多次搜索**，不是“99次每次遍历全部65536格”：本例真实累计访问262385节点。

以同C/T、同本地hydrate，只将碰撞输入换成实际生成资源静态bytes的明确合成对照为85.209ms，同目标、同99次A*、同节点数。实际投影与静态资源有194个flags字节不同、metadata相同；本路线搜索结果没有受这些差异影响。对照不能替代真实overlay门，只用于解释本次开销。

既有 `test_daily_route.js` 本次通过（`route-performance03-existing-tests.log`），六边首段约90.79 / 136.96 / 77.91 / 3.77 / 75.70 / 25.51ms。以前完整模拟发现003→057某fallback约253ms，保留在原 `t1797-daily-supply-route/full-route-audit-review.md`。当前帧的87–97ms与既有同图范围一致，没有数量级跃升。

## 与15秒超时的关系和证据边界

`world-player.js:518` 共用walker先执行 `chooseNext()`、command，再设`performance.now()+15000`；等待期间每100ms查原movement handle。它不会在等待这段移动时反复调用DailyRoute.plan。`previewDailyRoute`也是一次点击一次同步plan，`paintDailyRoute`不调用plan。故本帧孤立约90ms规划可以短暂阻塞交互，但尚不能解释12秒迟到或3秒点击未完成。

冻结后台 `pending=null` 和浏览器显示T，不能替代浏览器 `activePartyMove.current()`、sent、transportWait.confirmedRevisions、projectionPending、live.pending及实际actor route/action的同时前像。本次离线hydrate只证明这些bytes可产生到T后的合法本地状态，不证明原浏览器15秒内这些完成条件全部满足。

原render循环位于 `world-player.js:1072`：每帧增量限200ms，visibilitychange还会清last/accumulator。若页面存在其它长任务、后台帧节流或显示循环迟滞，本地动画进度与wall-clock等待期限可能分离；这是待主代理现场证据确认的方向，不是本次已证根因。也未把网络UI的12084ms直接解释为某个协议延迟。

## 最小修复与定位建议

1. 优先在现有纯 Navigation 中加**同一masked graph的多目标最短距离/路径查询**：目标集合仍来自当前bbox内attr准确且channel0可走的98格，用一次反向多源最短路得到全格合法门距离及下一步，替代逐门98次A*。primary/fallback实际native目标可直接查询同一距离场严格下降。复用同样8邻、斜角限制和边成本，保持原路径语义；这只是纯规划数据计算，不新增runner、传输或自动detour。
2. 距离场限本次fresh frame，或只按当前map/resource/flags/metadata引用与revision/edge强绑定缓存；任何漂移立即丢弃。原actual plan local/reported native、路径预算、context和发前valid继续执行。不能为了快只挑一个静态近门、放宽出口mask、把C强改T或提高超时冒充确认。异步让出/Worker可以改善响应，但不能替代减少重复搜索和回主线程后的fresh复核。
3. 在定位本次超时时，主代理可对**自有页面**暂存chooseNext耗时、command返回时间、每次progress状态与等待原因、最后rAF时刻和wall-clock差；只观察原handle，不重发。需要区分“规划长任务”“动画没到”“响应/确认没绑定”后再修具体路径。没有这些同时证据，不建议把15秒统一加长或宣称规划导致此次断点。

本轮只给建议，未实现算法替换或改变超时。交付SHA见 `route-performance03-pins.json`。
