# T818 · 地图113规划停止的有限离线复现

2026-12-09，输入为 `var/t810-map114-actual01/report.json` 的完整 `failed_current`，源提交 `4b60483a613c8d57f45cb8ff9c9b52326333a646`，报告 SHA256 `a4d37deb460c8dbd9271ec7845c6e150a3753492186c68b533f741caee9cc885`。本任务仅写本记录与 `var/t818-review/`，无提交，无生产或共享 driver 修改，无网络、API、Chrome、SQL、凭据、进程、缓存、游戏操作。

## 具体根因

直接执行现有 `test_map113_live.py` 的原 PLAN 字面量，结果为 `No safe goal route`。不是 `planPartyMove` 的产品拒绝，也没有证据说明原碰撞阻塞：四名角色当前起点的原 `flags_b64` 都为0。新近383怪物 `4:99` 位于 `[182,106]`，owner `[180,109]` 与pet1 `[179,109]` 的切比雪夫距离均3，driver私有 `<4` 避怪遮罩将当前起点置7；`safe.find` 因起点被遮罩而直接blocked，尚未调用产品 `planMove`。

复现使用快照完整 `map_collision.flags_b64`（含当前已观察NPC碰撞），而非静态导出网格。actor从已到达的 `latest.target` 重建，不能把 `latest.cell` 的上次起点当成当前位置。四名角色当前坐标为 `[180,109]/[179,109]/[178,109]/[177,109]`，generation为0/1/2/3，三宠variant均0。历史从原生 `findNative(latest.cell,latest.target)` 的最后三前驱重建，owner history为 `[179,109]/[178,109]/[177,109]`；完整重建路线在结果文件。adapter直接加载生产 `Navigation` 及 `world-player.js` 原 `planMove` 函数，后者调用生产 `planPartyMove`，不移动模拟角色、不改变碰撞或快照。

## 已通过的最小候选

`var/t818-review/PLAN-candidate.txt` 是供root审查接入的完整候选字面量，尚未写入共享driver：

1. 私有避怪网格仅豁免当前队伍已占位格，仍保留原碰撞flags；硬地图边界、metadata及gate/bounds限制不变。
2. local原生路线仅可在当前已占位格形成已有 `<4` 前缀；对每个怪物逐步要求 `distance(next) >= min(4, distance(previous))`。处于 `<4` 时不得靠近，达到4后不得重入；目标必须恢复所有怪物 `>=4`。安全区内仍按原规则维持4格距离，不额外禁止从远处正常接近到4。
3. reported原生路线完全保留原 `every(allowed)`，包括起点在内全部 `>=4`；不豁免历史起点或历史路径。任何不能满足此要求的输入继续停止。
4. generation、原生两路检查、local/reported 17/49格上限、8步/9 native步参数不变。资产保护、总预算、意图发送、原包与恢复核对均不涉及改动。

同一失败快照在候选下返回owner `[186,110]`，pets `[185,110]/[184,110]/[183,110]`。每名角色local路线7格、reported路线15格；八条路线均在原碰撞允许格且metadata<100，不经过gate。owner和pet1相对383的local距离序列均为 `3,4,4,4,4,4,4`，reported最小距离4；pet2/pet3全部local也>=4。所有最终目标对全部当前怪物>=4。

四个有限反例均拒绝：新进入未占位的距离3格、向怪物靠近到距离2、先退出到4再重入另一已占位的距离3格、reported起点距离3。候选不会把这些格当作通用通行豁免。

## 复现与交付

执行 `node var/t818-review/replay.js`，输出/断言原失败、候选成功、八条路径原碰撞/非gate/距离/预算约束及上述反例，详细证据写入 `var/t818-review/result.json`。输入报告保持不变；模拟/碰撞/快照规划前后相等断言通过。脚本只读共享源码和历史报告，只写本任务var。

本任务至此停止，由root选择接入driver、冻结并执行后续真实流程。离线成功仅证明此快照存在符合候选规则的下一段意图，不证明114已进入、整个横穿可达、怪物后续不会移动或实服资产/恢复已验收。必要复现材料需与actual01报告一起在里程碑清理前归档。

root已复跑旧PLAN失败/候选成功/四拒绝反例，并将候选接入现有test_map113_live.py；生产导航/网关未改。新增预览错误的有限文本记录，避免以后仅看到Playwright Error而丢失原因。归档脚本初次相对require路径错误已纠正，集成候选逐字相等及反例再跑exit0，原失败实档保留。见docs/evidence/t818-route-replay/replay.js（从repo根运行）。后续actual02必须fresh新66，不重发旧请求。
