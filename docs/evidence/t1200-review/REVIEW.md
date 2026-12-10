# T1200 · 877 采购前长离线前像比较

结论：复用已有 T489 `interval_budget` / `compare_inventory` 做跨长离线库存计时核验，再在**对照副本**还原已逐项证明的九 timer，交现 `tree_handoff_flow.asset_observation` 核其它资产。不要修改公共 helper 的 600/1800 秒限制，不把历史末次 UI poll 当 timer 起点，不允许未知资产归一。新取得 flow 的 600 秒/24 move 与该登录前历史比较相互独立。

本任务只读公共源码/历史原件；仅写 `var/t1200/`。没有登录、HTTP、SQL、浏览器、服务或凭据访问。实际 wrapper 文件是 `var/t1176_root_runner02.py`，不存在任务口述的 `t1176_wrapper02.py`；已核其 reviewed_loading / prepared fresh 两块。当前 T1196 的新 flow/helper 尚由其它执行者实施，本报告不假装其已集成。

## 真实历史基线应分成资产末态与计时采样

固定 `var/t1176-prepared02/report.json`、`packets.ndjson`、`root-audit.json` 的 SHA 和精确 `root_failed_current`，另固定 T1181/T1188 原验收链及正常 offline805→加载 offline806 的 root 归属链。原报告继续 `failed / Protected asset list changed`；没有 refined_before_close，不能改名或造成功末态。

本轮重跑 `refined_entry_proof`，804 完整 entry proof 与原报告 `refined_recovery_raw` 全等。804 唯一原 68 的 received_ms 为 **2298856382.160291**；refined_recovered 快照为 **2298856883.857375**；root_failed_current 为 **2298858625.213958**。后者比真实68采样晚 **2.243054 秒**，库存仍全等，不能把该时间差从未来 timer 预算扣掉。

另独立重放末尾恰两包：当前 owner22 的 45 action1 skill29/slot14，随后完整33B BC03。14stats/free_points 全等，budget **7→5**；仅 player.effects、skill_effects 和 player/latest budget 更新即精确重建**整个 world 与 latest**。该旧例外已闭合，所以新基线应直接使用真实最终无 effect/budget5 的末态，不应再用带旧效果的 recovered 状态做未来资产基线，也无需在下一 flow 普遍删除 effects 或忽略 BC。

旧资产继续固定：GP4169082335、槽1/8593×93、槽15/876×9、槽19/201 option2/level1，各完整八字段；八只口袋宠、装备、技能/点数/任务/经验/44技术和原始宠物记录全部保护。不是只比较这三件物品。

## 最小 root 实现建议

1. **绑定来源和离线连续性。** 比较前核固定原报告/原包/root-audit SHA、精确末态、原805正常close804、已授权部署806的 offline 链；新 slot0/arlen1707/057、八口袋/noactive、完整原66/八67/68/43/44/4A/46入图、无未决操作。当前 entity/epoch/entry 必须来自新原包，不从历史复制。新业务仍须无普通201/无877、至少两空格、完整新能力与动态首空检查。
2. **直接复用现有时间函数。** `tests/browser/test_storage_expansion_recovery.py:interval_budget` 接受已审核的 UTC 在线窗口列表，无600/1800上限。旧 prepared02 整个 observed_start_utc→observed_end_utc 是包含804采样/尾/正常关闭的保守在线上界；新窗口由 root 在任何 login 前采集 UTC+monotonic，fresh 时再采，按现 `duration_budget` 的同轮≤1秒漂移门核对。窗口之间的整个离线间隔计入 wall，**不计入 online**；若中间另有该角色上线，必须附完整已审核在线窗口，否则停止。不要直接调用硬编码 T483/T489 两旧报告的 `historical_clock` 分支，复用纯 `interval_budget` 即可。
3. **九 timer 分类核验。** `compare_inventory(old_inventory,new_inventory,fresh_entry=True,budget=...)` 已 pin `t489-timed-profile-source.json` 的原配置，完整域/槽/除duration外每字段精确。六 pocket type2 为940/1411/1412/1050/4225/1051，用 wall_seconds；三 equipment type1 为9315/9001/9485，用 online_seconds。整数u32、仅正值下降、按观察窗口向上取整+每区间1秒；增长/归零/删除/未知字段均拒。口袋type1 3746/4515/3709必须严格不变，所有宠装备时效不豁免。此函数的已观察区间方法比给九项统一巨大的墙钟额度更精确。
4. **全资产第二道门。** 保存原始前后快照、完整 timer changes/budget/引用。只在深拷贝中新值已由上一门核过的九 timer 还原为旧值；不要归一其它字段。两个对照副本使用相同的局部比较时钟（如0）后调用 `tree.asset_observation(old_copy,old_copy,new_copy)`，使它只核剩余资产，避免其1800是有限在线执行窗口而误用于历史离线。原始 clocks 必须保存在旁证且由步骤2独立核；不能直接把原始数据改零或改全局MAX_SECONDS。跨新entry继续仅原 `matches_transfer_record` 允许120B中的96..99；同entry全raw，所有decoded/地址/hash仍严格。
5. **补投影外的显式门。** `stable_assets` 故意省略 owner budget/cell/entity；tree不能代替这些核对。新 fresh 原66 budget 与 world.player/latest0 必须同值，并与历史已核 budget5比较；无新权威机制证明的变化即停。玩家effects与新完整skill_effects.effects均应为空，不准从旧例外扩豁免；epoch/entity/known_absent 是会话归属/历史诊断，按新entry自身完整原证核，不能机械把旧 known_absent 列表拷到新entry。旧末位置与新原66位置也应另核；不能靠tree忽略map/cell就接受任意迁移。八宠无active、原raw未分类变化及全局生命保存债均仍阻断或单列未决。
6. **新一轮计时重新起点。** 通过映射后，fresh实际新68采样与完整fresh快照成为本轮timer原点；保存来源received_ms与快照bridge_ms的差，不使用之后商店poll/arm/dispatch作起点。新流的600秒、每商人12/全24 move、业务次数沿T1196原门；上述长离线方法仅root fresh前像边界一次使用。

gateway `bridge.now` 为系统 monotonic_ns，不是 UTC；仅重启gateway不必然归零，但不能无证假定跨系统重启仍同钟。本建议使用持久 UTC在线窗口及**当前轮**UTC/monotonic交叉校验；不直接拿旧bridge_ms减新bridge_ms来覆盖任意离线时长。旧报告整个窗口是上界，不声称知道服务器精确 time(NULL) 或 SQL last_check_time。

## 正常移动与 budget 的原包边界

`OwnedSession.approach` 已绑定 epoch、唯一请求、target、position_valid，`test_map113.Flow.walk` 还有请求generation/精确send114+1及原75读窗；可复用 `packet_rows` → `snapshot_rx_prefix` → `refined_interval` 和 `protocol.decode_update` 核每次实际75：当前epoch/正确时窗、原cell/target/deadline与latest一致，request/generation由已冻结发送及host归属证明。正常同图移动不允许B0/66/业务包混入，未知包或资产变化仍停。

**75的9B没有budget字段。** `decode_update(75)` 明确 budget=None；standalone.authoritative_update从现world.player预算继承。因此不能将“有75/导航到达”当budget变化的原证。当前owner budget只可由完整新66或对应完整33B BC03实际值证明；owner effects变化还要独立45及reducer核。既有 `haste_bc` / `haste_authority` 展示精确BC读法，但原haste业务授权与MP消费不能泛化进877。877无技能授权，默认budget5/无effects固定，任意新变化停止，由root独立原证审计。

## 本轮有限验证与不能证明的项

`check.py`：真实804 entry proof全等；真实尾45/BC重建world/latest全等；实际entry→tail库存不变。随后只用该真实末态派生**明确合成**7200秒离线夹具：复用T489时间/库存函数通过；原tree1800门仍拒；GP、旧876、旧201、8593、effects、budget、宠stats、未知timer、timer增长/归零/超界、装备企图使用离线gap扣时均拒。16项有限检查通过，原输入未变。`check-first.py`/check-01.log保留先前较粗的elapsed可行性检查；最终必须采用上面type1/type2区分及已有时间函数，不以第一版的统一elapsed当装备离线授权。

尚没有下一次实际fresh；合成夹具不证明807或任意新epoch的资产、计时、位置、预算和配置。未新核服务器时钟漂移、当前九timer配置、离线期间其它角色使用；这些由root固定已有配置/归属链及本轮观察，不足即停止。没有将旧SQL所选41列扩大为全角色耐久证明；宠物全局HPMP/历史保存债仍未解决。原failed与历史材料未改。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t1200/check.py`（纯本地import/计算）。源/输入/产物SHA见 `SHA256.json`。

## root 请求的可执行草案

`var/t1200/long_offline_assets.py::compare_fresh(last, entry, fresh, *, anchor_68_received_ms, historical_intervals, current_start, current_fresh)` 已提供。`last` 固定804真实root_failed_current；`entry`固定804真实refined_recovered；raw68采样由root原证传入；historical_intervals仅根审在线UTC包络；current两点是实际采集的UTC/monotonic。函数不采时、不联网、不发送、不改输入或公共helper；唯一只读IO来自复用 compare_inventory 的固定SHA配置文件。root仍负责先核原件引用、完整entry原包、身份和离线连续性，函数返回不代表业务授权。

草案严格核旧entry与末态库存全等，防把其它timer来源冒充804原68；单独保护角色/057/八口袋/owner与latest预算/空效果和原位置。新网关entry_generation可以重启为1，只要求自身正整数及原entry绑定，不错误要求大于旧网关；实际epoch必须前向。新skill_effects的epoch/entity/complete按自身entry，known_absent允许新会话正常重置，不继承旧历史诊断。

`check-draft.py` 用真实末态派生明确合成的新entry（不是实际807）：长离线通过、generation重置及known_absent重置通过，type2归零、type1借离线扣时、UTC/monotonic漂移、预算、GP、位置六反例均拒；原快照未变。检查结果 `draft-result.json`，日志 `draft-01.log`。

**type2长离线过期：隔离，绝不自动放宽。** 实际fresh若任一原timer归零、消失或触发其它资产/技能/effects变化，本草案直接拒绝；正常自有关闭并保存完整fresh entry/raw/差异，零采购。后续只能由root另行精确原包/机制审计形成新的已审核前像，不能在本轮将缺槽当正常到期、删除旧行、补零或自动继续买。当前合成正例所有timer仍正，未声称真实下次不会过期。
