# T974 · 显式 prepared 移动后9/10有限实服驱动（仅离线验证）

本任务只扩展 `tests/browser/test_owner_weaken_live.py`，新增 `tests/unit/test_owner_motion_live_driver.py`。依据 T970、T969 与 `docs/evidence/t960-move-cast/report.md`、`source.json`：普通移动完成不证明服务器已站定，远 C 在9格而 T 已近仍拒绝。未修改公共产品、资产守卫、导航组件；未运行实服、浏览器、SQL、账号或进程管理操作，未提交 git。

## 显式模式

现有 `--prepared-cast --skill 9|10` 增加 `--moving-prepared`；不能与 `--stationary-only` 或 `--stop-after allocation` 合用。仍需原 `--execute`、root-owned gateway PID、原技能对应 fresh output 前缀。原默认9和旧静止路径不变。prepared 模式禁止回城卷轴、学习与分配SP；新增移动模式的业务预算只接受普通 move 与所选技能的唯一 cast。

fresh 登录、完整资产审查和静止 owner 基线仍沿原流程。只使用本轮当前可见实体：有必要时至多调用一次既有 `approach_visible_monster`（保留 `limit=4`），随后无论 fresh 目标是否已近，都由当前 local 位置和当前静止实体选择一个1–2格小段，通过既有 `checked_walk` / `worldPreview.command` 普通移动执行（`limit=2`）。小段最多16个相对偏移、最多16个按ID排序的当前静止实体，复用现有 `planMove` 和 `INTERIOR_PARTY`，用共享 JS 纯几何筛规划候选；不含历史目标坐标，不造新导航，不 survey。规划阶段本地位置仅用于选路，不提供施法资格。

所有原单段、资产和写预算检查保留；另加整个 moving flow 普通move总数不超过140、从 fresh flow 建立起1800秒上限，在下一段写入前和施法前检查。更小的现有 `walk` 有限段数保持不变，不因总cap扩大。当前候选不存在、移动未达、资格未确认或任何审查失败均停止，不自动补走、恢复洗位置或补发技能。

## 施法前证据

- 本轮有实际成功 HTTP200 的普通move请求，最后一个请求的当前epoch/owner generation/target与实际最新wire一致；owner motion revision及命令代次高于fresh基线。
- 当前唯一owner保持 `position_valid`、generation0，实际wire `C != T`；`world.owner_motion_eligibility` 必须为当前epoch的confirmed move，revision/target与当前wire严格相符。
- 当前active碰撞投影须匹配epoch、entry、map、revision/hash，严格base64解码完整256×256 flags和u16 metadata。调用同一个 Python `owner_motion_envelope`，检查剩余运动的完整保守范围；没有用规划路线或仅两个端点替代全程界。投影原 `complete:false` 语义不变。
- 普通页面当前 `moveProgress()` 必须为 `reached`；再次比对页面实际owner、当前命令、完整collision projection与当前目标前像，并调用正常UI宿主的 `ownerMotionEnvelope`。该宿主继续负责本地普通移动生命周期、stream/world/nav/碰撞和当前命令绑定。

新模式在首次选怪、取消预览后、confirm前均重选当前权威目标；取消仍校验零HTTP业务请求/零Zone写。取消后的目标变更可正常重新选择当前身份，但不存在补发路径。任何资格或最终正常预览变化都会零98停止。HTTP请求形状仍只有 `epoch/expected/target/request_id`，绝不上传自算proof。

唯一所选9或10施放仍复用原 `Flow.once`，异常也保留attempted，禁止重试。原98写数预算、实际匹配99与唯一相邻40MP双证、完整资产审查及恢复/重登零业务重放检查不变。移动阶段没有 pre-cast resync；施法完成后的原恢复/重登仍可能因宠物vital等原资产审查停止，这不是本任务豁免项。

## 有限离线验证

新增15项测试覆盖显式模式、旧默认静止拒绝、9/10严格路由、当前proof/碰撞缺失和错代、远C近T、完整方形离路线出口、移动/死亡目标、未实际移动、失败HTTP、UI未reached、命令与目标漂移、禁止经济/另一技能、预算、近目标仍强制移动、单次接近与小段、无候选停止、取消后重选、未知只尝试一次、confirm前漂移零98、原99/MP与恢复调用。

其中 Node 仅运行合成对象和共享纯JS helper，不打开浏览器：当前UI匹配9个有限case；小段候选5个case含16候选耗尽与当前实体错代拒绝。原34项驱动、14项原资产守卫、Python纯几何6项和JS30个共用向量均通过；`--help`保持离线，`git diff --check`通过。具体输出保存在 `var/t974/`。没有实服验收结论。

边界：当前实体/碰撞或普通动作代次可能在检查间变化，正常UI与后端仍独立最终重验；本驱动仅在正常当前资格严格成立时发一次。重复历史移动目标不能重获资格，可能导致保守停止。无可用短段、旧wire C仍远、未confirmed、页面刷新丢失普通reached、或本轮小段未实际写出均停止；不保证每次fresh地图都能找到可用目标，也不声称全面arrival修复。

新测试、本文档、共享几何/命令/正常UI源已纳入现有source fingerprint依赖，保持原source drift失败路径。缺少worktree配置或cache属于环境限制，不能据此判定产品回归。

root actual08/epoch603完成两段普通移动及2份raw75，但附近目标均在移动，静止目标超范围，零98正常offline604。原失败与八份保护资产复核归档`t974-moving-actual01`，不算施放通过。root后续仅增加一次最多30秒只读等待当前静止小段候选，逐poll仍完整资产/预算；没有第二次接近、恢复洗位置或发送重试。17个新驱动测试包括等待成功/超时零写，旧34与资产14/几何6保持。
