# T132 · 稀疏出战槽的宠物渲染与战斗位置

2026-12-07，源码基线 `abd24c5`。依据 [T129](T129-pet-actor-integration.md) 已静态确认的真实 active 槽与 motion slot 映射，本轮只修复 `GameplayUI.pet`、`GameplayUI.pos` 及其共用纯查询 helper，并增加离线回归。未修改 `world-player.js` 或 `live-connection.js`。

## 修复行为

`hydrateLive` 已将 wire motion slot 写入 `actor.serverSlot`，但 `sim.pets` 是紧凑数组。原 `pet(a,index)` 用数组 index 查 `world.pets['0:index']` 和战斗键，原 `pos(key)` 用 `sim.pets[kind]` 查位置；例如只有 active2 时，唯一 actor 的数组 index 为 0，却应读取 `0:2`、战斗键 `2:owner`、motion slot 3。

新增 `petActor(slot)`：slot 必须是严格整数 1..3，`world.pets['0:'+(slot-1)]` 必须存在，且 `sim.pets` 中必须恰好一个 actor 满足 `actor.serverSlot===slot`。不存在或重复均返回 null，不选择任意一个 actor。

- `pet(a,index)` 保留第二参数兼容调用但完全忽略它。确认 `a` 是该槽唯一的当前 actor 后，按 `serverSlot-1` 读取真实 resource、status 和 combat key；脱离 sim 的同槽对象也不会借用当前 actor 身份。
- `pos(key)` 对己方 active0..2 按 `active+1` 查询上述 actor，并返回其位置；容器缺宠、动作缺失、无效槽或重复槽均返回 null。己方角色、remote actor 优先级及实体格坐标回退保持原路径。
- 返回语义：有 world 但 actor 无效/歧义时，`pet()` 返回 true 表示“此调用已处理，无需继续画”，本方法零绘制。生产 `actorDraw` 在 falsy 时会画默认宠物，因此这里不能返回 false/null。无 world 返回 null，继续允许原离线示例绘制；有效 actor 的资源不可用时仍返回原 `sprite()` 的 false，保留原有资源回退。

## 离线验证

`node tests/js/test_pet_actor_slots.js` 通过。VM 加载真实 `gameplay-ui.js` 的 prototype 方法和真实 `sprite`，从 `world-player.js` 读取原 `actorDraw` 函数验证回退约定；仅替换资源、canvas 和视图数据，不启动 DOM、浏览器、网络或游戏。

覆盖：全部 8 种 active 占用子集及其全部 16 种排列；不同资源、不同位置、死亡状态与独立攻击 combat key；忽略恶意第二参数；缺失/字符串/小数/越界/非数值 motion slot；每一个槽的重复 actor；不存在的 active pet、只有 pocket pet、只有容器无 actor、脱离 sim 的 actor；异常槽零 sprite/默认绘制；己方角色与 remote 两种位置路径、同 id 怪物和缺失 remote；有效宠物缺资源与无 world 的既有回退。

同轮运行并通过：`test_core_ui.js`、`test_inventory_ui.js`、`test_inventory_transfer_ui.js`、`test_equipment_ui.js`、`test_gold_ui.js`、`test_skill_ui.js`、`test_selfheal_ui.js`、`test_shop_ui.js`、`test_npc_ui.js`，以及 `node --check web/gameplay-ui.js`、`git diff --check`。总测试入口 `scripts/test.sh` 的接入由主任务处理。

## 边界

仅证明真实渲染/位置方法在合成离线数据下的槽位映射与回退行为；未作管理操作或实服稀疏槽验收。没有添加或假设 actor generation，槽复用后的旧 actor 与新 pet 的代际归属仍待生命周期接线。本轮也不修复 67/8F/53 动作增删、未知 update fallback、72 参与集合/队形、pending 清理、攻击循环或移动确认；这些仍按 T129 的独立范围处理。

## root审查
主agent审查全部实现及核心测试，独立专项19Python与稀疏槽JS通过；接入默认脚本后712Python+全部JS通过，地图无跳过。仅离线，尚无实服稀疏宠物操作验收。
