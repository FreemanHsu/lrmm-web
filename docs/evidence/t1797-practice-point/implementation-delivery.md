# T1797 practice 地标实现交付

基于22546c3b，只修改 `web/daily-route.js`、新增 `tests/js/test_daily_practice_route.js` 及本目录证据。未修改UI/共享文档/缓存，无服务、SQL、HTTP、浏览器、实服或提交。原 `review.md` / `pins.json` 保留原只读审查含义，本文件追加实现阶段。

## 接口与边界

- `edge(map,'practice')`：057→003→006→023复用原六边链；023返回独立 `kind:'practice'`、anchor203,149/radius2/bounds201..205、147..151。原023/057/supply行为不变。
- `plan(frame,edge)`：复用当前point候选、native8/9、每个actor local/reported双路径、实际目标成本严格下降、fresh绑定；023内部屏蔽全部出口，包括原023的104。到达返回 `status:'at-practice'`，没有服务许可、怪物选择、攻击或召唤。
- `arrived(frame,edge)`：practice严格read通过，local在当前通行非出口候选格，position_valid为true且无需resync，reported T等于local，reported C→T仍通过原native及49点同mask预算。允许C保留上一段起点；不套用NPC near16，不运行A*。supply继续沿原reported_near16包络。
- 缺失/漂移状态、未知运动、错图、原生寻路失败仍拒绝。caller不能扩大半径。原003→006已知116,142角落no-route保留。

## 验证

执行 `DAILY_PRACTICE_FIXTURE=var/daily-loop/practice-entry04/state.json node tests/js/test_daily_practice_route.js` 与 `node tests/js/test_daily_route.js`，均通过。后者包含原六边首段、补给、入图seed、20类漂移和原角落no-route回归。`git diff --check` 通过。

新增测试覆盖独立地标/跨图链、到达不运行A*、C不等T保留、target不等local拒绝、超reported预算拒绝、位置无效拒绝、reported路径/目标含出口拒绝、10类fresh漂移、全部出口遮蔽、native失败、伪造半径拒绝、64段上限内实际资源完整模拟。

|输入|段数|末local|末reported C/T|最大规划耗时|
|---|---:|---|---|---:|
|实际生成023地图+合成主人33,170|23|201,147|194,145 / 201,147|45.088ms|
|原冻结practice-entry04原样hydrate|23|201,147|194,145 / 201,147|43.072ms|

模拟每段更新C=本段真实合成起点、T=新目标、revision递增，不把C改T；保持原碰撞输入不变并核每段native/guard/strict下降。完整输出见 `implementation-tests.json`、`implementation-regression.json`。

只证明离线主人单人路径可行。原配置区域不能证明当前有197；未证明当前出战208整队通行、实服逐段确认或往返。root负责UI/共享walker接线与当前真实状态验收。正常页面到达应提示选择fresh可见怪物；无目标时不沿历史实体或坐标盲追。

## 指纹

- `web/daily-route.js`: `e96dec7c00535e2e516328510f43d640506c47c17406e72f7380fb649fd13d91`
- `tests/js/test_daily_practice_route.js`: `ee5f6e57bb018b737e16cf3da678653958fc61c2121434cbdad4b18c604c12e4`
- `docs/evidence/t1797-practice-point/implementation-tests.json`: `f477f069e99327ae4baef26e146f5aa2a8d2cdb6cb0c62facdcebf48434911b4`
- `docs/evidence/t1797-practice-point/implementation-regression.json`: `41ed8c811c95a02ff2fb7fd176ce9a972006067d7d0047df925c07dc99875656`
- `var/daily-loop/practice-entry04/state.json`: `28be16f12bdb43b29b9bbffa2c0bfd48fd0e203da79a92d526773c47d6a5eca4`
