# T136 浏览器主人宠物传输

状态：本地实现与 JS 回归完成，仅待主验收；未做实服验收。

## 基线与文件归属

- 工作目录 `/Users/jun/Repos/lrmm-web`，分支 `codex/1707-complete-client`；开始 HEAD `fcf3a9e6b5596d465d7a1485be7981f8e74a26f6`。未发现适用 AGENTS.md。
- 独占修改 `web/live-connection.js`、`tests/js/test_live_connection.js`、本任务单。没有修改 move/post API、standalone、world-player、GameplayUI 或其他测试期望，没有执行 git commit。
- 已读 CURRENT、CONTRACTS 的 T134/T136、`gateway/owner_pet_session.py`。开始时已有未提交 CURRENT/CONTRACTS/standalone 修改及 T134/T135 任务单、OwnerPetSession、owner_motion_delivery/owner_pet_session 测试。本任务把 T134 mixin 作为接口依赖，未修改这些文件。
- 共享 checkout 在主 agent 工作期间前进；记录时 HEAD 已为 `54ca64ec5907e8f9b9691648f8935f90f71c3827`。主 agent 仍有其他文件改动，本文只验收本任务范围。

## 行为

- 有 `world.pet_roster_revision` 的快照先验证完整 roster、稀疏动作槽与 generation 对应关系，再建立独立 `ownerRevision` / `ownerPets` 和 latest 副本。没有此字段保留历史 fixture/legacy 行为；未建立 owner 基线及 close 后为 `ownerRevision=null`、`ownerPets={}`。
- `owner_pets` 仅在 ready、当前 stream/generation 和严格相同 epoch 下处理。revision 必须是非负安全整数并严格递增；旧 revision 完全不改变状态或事件游标。
- 先验证全部移除、新增、取消等待槽以及最终完整 roster。验证 storage/真实 slot 地址、键、正安全整数 generation，motion 槽 1..3、motion_revision 与 cell/target，以及重复/悬空动作。移除必须匹配当前 generation；同事件替换须用较新 generation。任何当前坏事件抛固定 `Invalid owner pet state`，不部分更改本地投影。
- 全量候选验证后提交 motion/targets/slots、owner 副本，再通知 onEvent。所有 actors_removed 对应槽都删除本地 pending 等待，不生成 ACK、不写 received、不调用 onUpdate；pending_cancelled_slots 仍须是 removed 子集，仅表示服务器诊断。同代属性更新保留现有 motion 对象和路线。
- 已有 versioned motion 的 update 只接受严格当前 epoch、同 generation、严格递增安全整数 motion_revision；旧动作不会更新位置、target、received、pending 或回调。T134 的主人 generation=0 初始没有 motion_revision，按 0 起算。无 generation 的历史 motion 保留既有更新行为；所有未知 slot 均不创建。
- 不接触 sim/DOM；动作和选择清理由主 agent 的 onEvent 消费者接线。其他 manager/技能事件流保持原行为。

## 验证

基线先运行 `node tests/js/test_live_connection.js`，原有回归通过。

新增测试后运行：

```sh
node tests/js/test_live_connection.js
for test_file in tests/js/test_*.js; do LRMM_CORE_ICON_ASSETS=web/core-icons node "$test_file" || exit; done
git diff --check -- web/live-connection.js tests/js/test_live_connection.js
```

结果：全部 21 个 JS suite 退出码 0；现有地图、导航轨迹、核心图标资源测试实际运行，没有跳过。diff whitespace 检查通过。

关键输出：

```text
Owner pet transport: sparse snapshot, stats, removal/reuse, atomic malformed rejection, epoch/generation/revision isolation, legacy and close passed
Browser session: unchanged-pet ACK exclusion, disconnect freeze, epoch isolation, entry clock, SSE hydration races and snapshot retry passed
```

新增覆盖：初始槽 3 的稀疏 active + pocket、深复制隔离、只变属性、移除/取消等待、删除后复用和同事件替换、坏 revision/地址/generation/数组/重复/悬空/取消集合的原子拒绝、旧及未来 epoch/旧 stream/未 ready、旧代/旧序号/未知 motion 槽、首次主人 revision、坏 snapshot 原子拒绝、legacy 和 close。原有 SSE hydration/retry、移动 pending、HTTP 拒绝测试保留。

验收候选 SHA256：

```text
bd75e2062e9604932dcc11d2625175188bca3fea04c7dfc4ae69bed6f847b261  web/live-connection.js
da09ba519f65da2148e038edb2a38e0b2acffacec1695d97cba3441351989049  tests/js/test_live_connection.js
```

记录时只读接口依赖 SHA256：

```text
92b824a3279b22fbd60385abcf0d17a9f851de881770ee164f89a1dec4be2925  gateway/owner_pet_session.py
b5d871c066ea176038de5b3d92c793e72a978c7805744ca859feaf07b11d1ba6  docs/CONTRACTS.md
```

## 未验证边界

只运行 Node/VM 本地测试；没有打开浏览器、请求网关、网络访问、登录、SQL、游戏指令或网关重启。没有读取凭据或旧 system.dat。本任务不证明实服 owner 包顺序、真实 SSE 生命周期、渲染选择清理、共同移动计划或 pet 管理交互已完成；这些由主 agent 整体验收。同步器对来自 JSON 的传输结构做校验，不重复实现完整 120 字节宠物协议解析。

## 主审修订：本地等待与服务器取消列表独立

主审指出浏览器 pending 可先于 POST 完成/server.pending 建立，也可能与服务器判断不同。因此按所有 actors_removed 取消对应本地等待，不依赖 pending_cancelled_slots 是否包含该槽；后者继续原子验证为 removed 子集。其他玩家/宠物 pending 保留。

新增回归调用真实 LiveConnection.move、用未完成的本地 post Promise 保持请求在途：pending 为 `[0,1,3]` 时，服务器移除槽 3 且取消列表为空，浏览器剩余等待正确为 `[0,1]`；随后槽 3 新 generation 复用以及 POST 完成后仍为 `[0,1]`，received/onUpdate 均为零。既有非空取消列表与 malformed 子集测试保留。

修订后重新运行 `node tests/js/test_live_connection.js` 和当时全部 22 个 JS suite（主 agent 已新增 owner_pet_presentation），均退出码 0；`git diff --check` 通过。上方候选 SHA256 已更新。仍仅待主验收，没有实服操作。
