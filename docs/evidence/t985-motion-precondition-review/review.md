# T985 有限只读审查

基线 `bad77dfc1111fab4768ac2a4e82973d9006d131f`。已读 T978 任务、两次 driver/report/root-review 和实际调用链；逐级检查相关路径，未发现适用 AGENTS.md。全部输出仅本目录；无网络、登录、SQL、配置、服务进程操作、Chrome、共享缓存访问或主库修改，无施放29。

## 01：已证明的前提与证据边界

**不能把“无候选”解释为四周无路或产品缺陷。** `fresh_entry` 与 `failed_current` 是 `OwnedSession.state()` 通过 `/api/state` 读取的服务器状态（`live_owned_session.py:88`），不是候选求值时的浏览器状态。01 在 `run.py:25` 直接读 `worldPreview`，未像正常 walk/SHORT_MOTION_GOAL 那样先核浏览器 ready、pending 与演员静止；后面的 checked_walk 尚未执行。缺这一同步门是临时 driver 的可确认问题，但“异步同步尚未完成导致本次失败”仍只是待证假设。

原判定实际需要：

- `world-player.js:542`：live.slots 与 sim 成员逐槽唯一匹配；非 null ownerRevision 时，宠物 roster 与 motion 的 generation 必须同时匹配 sim。不是只要 pets.length===3。
- `navigation.js:86`：owner slot0；槽0..3唯一；generation 合法，宠物 generation>0、variant∈{0,1}；A* 找路，再以 native 验证 owner 路径与每个跟随宠物目标（历史队列决定，variant1保持原位且不提交）。01 要求 status=ok、path.length=2、target 精确等于四个指定相邻目标。预算7或宠物预算0不参与此函数的候选判定。
- `test_fireball_live.py:17`：每个提交 actor 必须有同 generation 的 sim/motion；从当前本地 cell 与报告 cell 分别 native 可达，路径节点数≤17/≤49；两条路径**包含起点**的全部格 metadata<100。只看 owner 目的地通行不够。
- 正常发送前还需同 epoch/map 的已同步浏览器、无 pending、全部演员无 action/route/segment，以及当前已安装的 collision/nav。`map-collision.js:21` 解码的 current 是 `{projection,flags,metadata}`；schema 正常要求 `complete:false`，不能擅自以 complete=true 或 initial_list_observed=true 作为补救。

## 已存快照的离线复现

`probe.cjs` 原样提取实际 planMove 与 INTERIOR_PARTY，加载真实 Navigation/MapCollision 纯模块，按 world-player 初始化规则从 stationary latest 重建演员。四份快照（01 epoch616 rev0/rev2；02 epoch618 rev2/rev2）均得：`[41,180]、[40,181]、[39,180]、[40,179]` 全部通过；首候选 `[41,180]`，owner 路径 `[40,180]→[41,180]`，三宠目标均 `[40,180]`，这些路径 metadata 均0。关键源码与两次报告已录指纹全部相符；test_pet_target_live.py 未列入两次报告指纹，单独记录现文件指纹。

这是“保存的服务器状态在同步重建后存在候选”的证据，**不是原浏览器失败瞬间复现**。重建采用初始化重复三次的 history、stationary actors、空 pending；并用保存的 collision projection 建立解码所需资源头，未独立重验静态资源身份或浏览器当时是否安装该网格。不要把重建出的候选当成第三次实服运行许可。

精确缺少：候选求值同一时刻的 live.ready/epoch/generation/pending/slots/ownerRevision/ownerPets/motion；sim 所有成员的 serverSlot/generation/cell/history/route/segment/action；liveWorld map/collision 与实际 nav flags、collisionRevision、collisionActive；四候选完整 plan/status/target/path/actors，以及 INTERIOR_PARTY 每槽 generation 与本地/报告路径和首个不合格 metadata。现有 fresh_entry→failed_current 之间不能补出这些值或事件应用顺序，因此不能判定究竟 invalid-party、blocked/party-blocked、目标/路径长度不符或 interior=false。

## 02：明确的临时脚本错误

`run.py:25` 的 `w.live.collision?.current?.epoch===e` 恒不匹配实际 Store 结构；修正表达式是 `w.live.collision?.current?.projection?.epoch===e`。probe 对四快照均验证错字段为 undefined/false、正确字段匹配。20秒 timeout 是 harness 错误，不是产品 collision 模型缺陷。这个字段修正只消除必然 timeout，不能独自证明 01 的根因或候选已安全。

最小后续脚本建议仅为：在四邻候选求值前使用正常 ready/no-pending/静止条件，加同 epoch/map/current projection 与完整队伍身份核对；在**同一个只读 evaluate**中返回上述逐候选诊断。仍保留零候选停止，不补发/重施/自动扩大候选范围。本审查不提供或执行新实服 driver。

`SHORT_MOTION_GOAL`（test_owner_weaken_live.py:528）可借鉴 readiness 与逐候选限定，但其16偏移、1–2段长度、当前静止活怪身份及 OwnerMotionEnvelope 属于移动中技能9场景，不是急行术普通一步移动的必要前提。probe 的16偏移结果仅标记 geometry-only，没有冒充完整 SHORT_MOTION_GOAL 成功；四邻已经全通过，扩大搜索没有解释力。

## 复现与结论

运行：`node /private/tmp/t985-exclusive/probe.cjs /Users/jun/Repos/lrmm-web > /private/tmp/t985-exclusive/probe-result.json`。Node 版本及逐路径结果见输出；输入 SHA-256 见 input-fingerprints.json，交付物指纹见 manifest.json。

两次仍均零 `/api/move`、零施放/经济请求，不能算实际29移动验收。确认02 harness错误；01只确认缺浏览器同步/诊断前提，实际失败分支证据不足；未证实需修改产品。有限任务完成并停止。
