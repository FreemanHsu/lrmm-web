# T238 — 首次奖励权威快照适配器

2026-12-07；root 分派代码基线 `fe59c34`，本任务未执行 Git。共享 checkout 仅新增 `gateway/starter_reward_snapshot_adapter.py`、`tests/unit/test_starter_reward_snapshot_adapter.py` 和本文。已读 README、CURRENT、CONTRACTS、T221/T233/T237，定向检查 Standalone 的66/68/43、gold/skills上下文以及 OwnerPetSession、PetLifecycle、QuestSession。T233 的24项既有测试再次通过，真实首次奖励仍未领取。

## 接口与来源

`StarterRewardSnapshotAdapter.current_starter_snapshot()` 返回精确 T233 输入，不添加 normalized/digest 等输出字段。合法部分入图可返回，由 `normalize_snapshot` 判为 incomplete；`current_starter_baseline()` 将该输入直接交给 `canonical_baseline`，缺少任何屏障不得成为 baseline。当前对象身份失效、投影矛盾或缺少必要上下文直接 `ValueError`。

|屏障或字段|实际来源与校验|
|---|---|
|entry66|reset 接受原66，以现有 `map_entry` 重解析并核 installed map、player白名单及entity_id；绑定 epoch/client/world/zone/entry_generation 五坐标及本轮 PetSnapshot 对象|
|gold|66实际金币，之后严格BE `gold_update` 与当时世界值相等；同时核现有三元 gold_context 与独立五坐标上下文。当前值必须等于最后成功观察的绝对值|
|inventory68 / pets|成功68经 `inventory_entry` 重解析，与当时 inventory 精确一致，且实际 `PetSnapshot.complete`、world标记均true；没有68独立观察即缺失，空dict或seen不补证|
|skills|分别成功观察4A与46，重用实际codec核当前列表/点数；两包都成功、本轮flag完整且未skill_change_resync，才完整。正常有效entry当前值仍须与最后观察一致|
|quests43|成功43完整解析，与实际 QuestSession 投影及接收序号一致；要求完整五坐标 quest_context、world完整标记。42不能建立43屏障|
|owner|实际 `PetLifecycle.snapshot()` 的epoch、revision及 `_rows(records)` 与world严格一致；active/pocket由真实records列地址，retired_count取真实retired记录数。完整性仍要求实际68|
|identity|仅 `client.character` 的已选slot/name/type，交T233核player一致；不读SQL serial、uid、账号或票据|

没有使用 ready、seen、字典非空或 SkillSession 的施放intent context推导完整性。现有gold_context仅三坐标、skills没有独立入图context，因此root已确认采用独立hooks，不能只把旧状态包装成proof。

world仅抽取T233精确白名单；player只保留name/type/cell/gold/nickname；其他白名单容器完整保留、不静默过滤畸形字段。T233验证有界数据及schema后深拷贝返回。宠物直接保留实际OwnerPetSession原始120B origin及公开投影，不编造记录、不重序列化派生67。合法85、42、57及owner增量不撤销本轮先前全量证据；它们仍由现有权威reducer维护当前值。retired或stats_current不足保留原态并由T233判incomplete。

## root 待接线的位置和错误策略

本任务没有修改 Standalone，以下均为待集成调用契约：

1. Bridge初始化调用 `init_starter_snapshot_adapter()`。
2. 真实66成功安装world和gold_context、完成OwnerPetSession/QuestSession的reset之后，调用 `reset_starter_snapshot_entry(body)`。传本次66原body，不传JSON证据。reset要求实际fresh incomplete reducers，不能拿已经完成的旧world重建入图证明。
3. 成功分派68/4A/46/43/BE后调用 `observe_starter_snapshot_packet(body)`，必须在任何await前，尤其在当前尾部69发送及地图加载就绪分支之前。68必须已经解析inventory且完成PetSnapshot；43必须已经成功通过QuestSession并更新其sequence。其他opcode返回False；解析失败、旧序号、投影不一致均不推进proof。
4. 每个非online phase及transition/logout/run_session替换或清理旧context之前，调用 `invalidate_starter_snapshot_context()`。新entry重新reset，不继承屏障。

独立context无法认证调用者传来的packet来自网络；**实际dispatcher过滤旧client callback、仅成功reducer后调用和失效锁存仍是root集成义务**。本模块hooks不能暴露给HTTP或接受任意JSON。读接口同步执行，没有await或回调窗口。

root确认错误策略：新适配器的 `ValueError` 只锁存本entry奖励快照不可用，调用invalidate并发有限diagnostic；保留既有权威world投影、普通入图及正常退出。不得回滚reducer，不得因为奖励观察失败中断正常交接，也不得继续使用旧proof。快照合法但incomplete只影响奖励完整前态/后态判定。这一策略尚未由本任务接入或验收。

## 实际离线验证

执行 `python3 -B -m unittest discover -s tests/unit -p 'test_starter_reward_snapshot*.py' -q`：**43项通过（T233原24项 + T238新19项）**。早期仅T238的16项亦通过，后续增加3项并按上述43项重跑通过。

新测试用合成66/67/68/43/4A/46/BE等字节，经实际map/inventory/skill codecs、OwnerPetSession初始化与观察、PetLifecycle、QuestSession reducer构造最小host；不直接填最终proof。覆盖全部五坐标换代及整数别名、缺68/缺43/缺4A/缺46、ready/seen/flags不能补独立证据、实际owner不符/retired/A4、原文和深拷贝、非法技能、goldcontext错配、漏BE/技能hook、更改投影、畸形包及过期序号原子拒绝、正常增量保留完整屏障。

这些是合成离线单元测试，不是Standalone已接线、真实奖励领取、浏览器、运行配置或存档验证。没有发送、API/UI、journal、SQL、console、联网、进程操作、凭据、运行日志或缓存读写；未修改公共文件和其他agent文件。choice2仍未开放。本任务完成后停止写入，待root独立验收与集成。
