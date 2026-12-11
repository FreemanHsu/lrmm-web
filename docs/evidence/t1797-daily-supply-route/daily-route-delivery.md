# T1797 日常路线纯模块交付

基线 `ae23e38a2f92dd3774b39321f275ae7ab64642e4`。本轮仅写 `web/daily-route.js`、`tests/js/test_daily_route.js` 与本 evidence 目录；主代理独占 runner/UI 接线。未访问浏览器、localhost、游戏服务、数据库或进程状态，未提交。

## 接口和范围

`window.DailyRoute` / CommonJS 导出 `edge(map,destination)`、`plan(frame,edge)`、`valid(frame,checked,actualPlan)`。仅允许目的地 023/057，当前地图沿 023—006—003—057 选择下一条有证边。没有传输、计时、UI 或独立步行循环。边的 source attr/bbox 与 arrival 验证区域见 `walking-navigation-proposal.md`；arrival 不用于生成移动或出生位置。

`frame={live,world,data,nav,sim,collision}`，其中 `collision === live.collision.current`。`plan` 成功返回 `status:'ok'`、安全下一段 `goal`、`edge`、`context`、精确 `actors/targets`。其它状态为 `unavailable`（当前上下文不满足）、`no-route`（无安全下一段）、`at-exit`（当前位置已经在当前目标门格；零移动，不能声称切图完成）。

主代理已约定调用：`command(checked.goal,{route:'native',maxSteps:8,maxNativeSteps:9},null,p=>DailyRoute.valid(freshFrame(),checked,p))`。guard 必须在重新计算实际 plan 后、track/send 前同步执行。切图、取消、超时和每段到达等待属于主代理复用的原 runner，本模块不续接新图。

## 约束

当前 map/resource SHA、active collision 完整投影、epoch/entry_generation/revision、live generation、owner revision、nav/world/sim/actor/motion 对象与当前位置均绑定。flags 与 metadata 私有副本用于识别原地漂移。ready、主人存活、整队 idle、pending/操作互斥均要求满足；未知字段或缺失上下文不回退历史坐标。

仅在规划副本上屏蔽非目标 `attr>=100` 格。每个候选门格必须在有证 source bbox 内、当前 metadata 恰好为目标 attr、当前可走。A* 只选下一段候选；实际计划仍调用现有 `planPartyMove` 的 native8/native9，且每个实际移动 actor 的本地和 reported cell 到目标分别通过原 `findNative`，路径长度不超过17/49点并全程符合门 mask。当前 reported cell 不会被本地终点替换。variant1 不参与移动 actor，但保持原 targets 成员序列规则。

发前 `valid` 再验同一上下文、同一 mask、同一各 actor native 路径、同一 actors/targets 与 checked.goal。复制 context 或改实际 plan 不提供绕过途径。没有新增未知地图/门，也不把 A* 成功当作 native 成功。原算法的八邻步 fallback 只接受剩余 A* 成本严格减少，不引入假想两步跳板。

## 离线验证

`daily-route-test.log` 记录六张方向案例。资源分别读取现有 `web/maps/{023,006,003}/world.json` 和 `web/world.json`；只读，未生成或修改缓存。projection/主人/宠物/起点全部是离线构造，不是当前服务快照。

|方向|合成起点|下一段|单次耗时 ms|
|---|---|---|---:|
|023→006|214,120|206,124|93.98|
|006→003|226,186|218,186|134.44|
|003→057|73,35|80,43|73.05|
|057→003|101,85|109,85|2.73|
|003→006|24,182|32,179|75.66|
|006→023|56,217|62,209|24.24|

本机所测六次均低于200ms，保留既有门候选 A* 次序和完整门/native检查。该数字不是所有设备或不可达动态图情况下的性能保证。

新增测试还覆盖20类前像漂移、整列错误门不可穿、目标 bbox 缺 attr、A*可行但 native失败、reported宠物路径过长、篡改实际plan/context、已在门格、未知图和权威flags不受污染。全部通过。相关既有 `test_navigation.js`、`test_party_navigation.js`、`test_map_collision.js` 全部 exit0，日志分别为本目录 `daily-route-{navigation,party,collision}-test.log`。

这里只证明合成 fresh frame 的六边下一段及拒绝边界，不声称整程到门、当前宠物实际跟随、服务器确认或实际切图。主代理仍需用正常页面 fresh frame 逐段运行，并在每次服务器切图后停止等待玩家下一次选择；原始有限实证范围见先前提案。

交付文件与所读资源 SHA 见 `daily-route-delivery-pins.json`。交还主代理顺序审阅后接线验收。
