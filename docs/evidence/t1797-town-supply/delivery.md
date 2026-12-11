# T1797 057城内补给规划交付

基线 `dc76bb03ede68194e3214c81d0f00056d941a339`。本轮只改 `web/daily-route.js`、`tests/js/test_daily_route.js` 和本专属 evidence；没有改UI、runner、gateway或缓存，没有提交、HTTP、浏览器、实服或进程操作。

## 接口和到达含义

新增 `DailyRoute.edge('057','supply')`，返回 from/to均057、kind=supply、anchor=(100,104)、Chebyshev半径4、bounds=[96,104,100,108]。其它地图的supply与未知服务目标均返回null；调用者不能修改radius/bounds扩大范围。原六条地图边及其接口不变。

anchor来自 `docs/evidence/t691-mp-actual03/report.json` steps[5..11] 对NPC90位置的历史观察；源SHA `ba75545f51a8ed91b2b609f2136132e13a4301949fd4da64d723d903a3138d98`。只保存地图规划地标，**不保存或复用历史NPC entity key，不据此打开服务**。

`plan(frame,edge)` 复用原mask/A*/native分段规划与strict成本下降。供给目的地是半径4内当前可走、metadata<100的格子，全部attr>=100（包括全部出口）屏蔽。当前NPC障碍由原collision.flags提供；不会因目的地或NPC外观而忽略阻挡。

新增便宜的 `DailyRoute.arrived(frame,edge)`，仅supply可能返回true：必须经过原严格read/fresh字段、当前格在半径4内、当前格可走且非出口、owner position_valid且无需resync，并且reported T等于本地格，C/T通行且围绕anchor满足既有 `reported_near(...,16)` 的保守包络。它不调用A*或native寻路；单元测试将这两个方法替换成抛错stub后仍可判到达。

`plan` 在同样到达条件满足时返回 `{status:'at-service',edge,requiresFreshService:true}`；若本地已在近点但reported包络不成立，返回 unavailable/service-motion-unconfirmed。`valid`不会把at-service当作移动许可。

这只是**已到补给规划近点**，并非服务可用或成功进入商店。主代理建议文案“已到补给附近，请选择当前商人查看商品”。实际NPC存在/资源/位置/身份、角色与经济互斥、9C目录仍由现正常页面/服务检查决定。

主代理接线建议（仍共用原runner）：

```
const edge = DailyRoute.edge('057','supply');
chooseNext: () => DailyRoute.plan(freshFrame(), edge)
arrived: () => DailyRoute.arrived(freshFrame(), edge)
validatePlan: (checked, actual) => DailyRoute.valid(freshFrame(), checked, actual)
```

原command参数仍native/maxSteps8/maxNativeSteps9。arrived只读，不发HTTP、不延时、不重放请求。planner对全部实际目标严格下降，local/reported各native路径与17/49点预算及绑定漂移检查不变。

## 冻结真实碰撞下的完整离线模拟

`supply-audit.js` 只读冻结state，通过 `MapCollision.decode` 和原hydrate本地移动逻辑恢复actor；后续逐段使用plan→actual native→valid→本地Simulation.move，并生成**合成**下一报告：C保留该段起点、T为该段目标、revision递增。原文件和原C/T没有修改。collision/已观察NPC集合固定不新增，不能替代走动后新出现NPC的实时投影。

|输入|初始local|原reported C/T|结果|
|---|---|---|---|
|town-path-refusal03，epoch1012|154,91|159,86 / 154,91，revision3|9段后at-service；末C107,104/T104,104|
|recovery03，epoch1013|154,91|154,91 / 154,91，缺revision原入图seed|首段及全部9段通过；末C107,104/T104,104|

两次第一段均154,91→155,96，原native路径绕到156,92→156,93→156,94→156,95，避开已观察NPC331中心154,93附近阻挡。之后155,97→147,99→139,100→131,102→123,103→115,104→107,104→104,104。每段fresh实际目标成本下降，末arrived=true。以上是离线证据路径，**不能作为新会话固定请求序列执行**。

town冻结帧有11个已观察NPC，collision flags比生成资源静态flags差86字节。包含163,89、162,96、154,93、146,93、150,93、148,93等障碍；当时没有观察到NPC90，故本模块也没有服务可用性结论。完整两份模拟每次plan+arrived合计最大约36.8/39.5ms。

当前两个冻结样本没有安全停止点；若实走遇到新的collision revision、成员变化、未知运动或no-route，应由原runner停止后续发送，等当次已发移动结束，再由玩家正常手动绕障或重新规划。不能因为离线走通而屏蔽新NPC，也不能重写C=T跨越障碍。

## 验证与源指纹

新增测试覆盖supply API限制、当前NPC占位、全部出口屏蔽、服务近点到达、reported包络拒绝、position_valid、当前碰撞漂移、全部近点被阻挡、不能扩大radius，以及arrived零寻路。原daily-route所有测试与party导航回归通过。

`exit-regression.json` 重跑旧六边完整模拟：023→006 26段、006→003 23段、003→057 28段、057→003 1段、006→023 22段到门；003→006保持12段后local116,142、C112,143/T116,142的no-route，未退化为循环或放宽通行。

冻结原包SHA：

- town-path-refusal03 state：`11da19510c08336032077a813f559f07a1b3fc4417086596739d6ba1701ecd95`
- town-path-refusal03 packets：`40bcbb394986a1a8b61139f075699c924fe24e99c74d16203e69d0af9e3ee698`
- recovery03 state：`356c852c9d5811f7ea5b63b64ff7382651e4deb85613e5654aa3a59c92188425`
- recovery03 packets：`a819bfb95aa0d34f3e024c9eacb6aa66ac9ead274e4994ce273c4d9849ae1e3a`

产品源码SHA `3dc9502470ff92071ad77a7f5ece2836d8090d60de6f498a7613b63be67b9f4f`，与两份模拟及旧六边回归记录一致；其余文件指纹见 `delivery-pins.json`。交还主代理顺序审阅与正常页面接线验收，不宣称已实际接近商人或取得9C。
