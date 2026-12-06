# T218 — 任务与称号的权威只读状态

2026-12-07；root 分派共同基线 `d4b2277`，未执行 Git 核对。本任务只改 `gateway/quest_state.py`、`gateway/quest_session.py`、`gateway/entry.py`，新增两专属 unit 文件及本报告。依据 T217 原字节报告实施，已读 CURRENT、CONTRACTS 及当前 entry/standalone/live-connection/gameplay-ui/world-player 状态路径。standalone 和前端接线由 root 另行集成，本报告中的测试不冒充接线或实服通过。

## 已实现字段和解析

- `parse_quest_snapshot(body)`：43，严格 `3 + 3*count`，正文不超过 5598B，唯一 u16 ID 转十进制 JSON 字符串 key，值保留全部 u8 域。空表 `{}` 合法；任意重复 ID 整包拒绝，即使同值。这是网页映射的防歧义策略，不声称原客户端拒绝重复。
- `parse_quest_update(body)`：42 严格4B，返回 `{quest:int,state:int}`，绝对 upsert，未知 ID/state 不丢弃、不缩域。
- `parse_nickname_update(body)`：57 严格3B，返回完整 u16 当前称号值，不表示称号所有权列表或奖励 ACK。
- 三 codec 仅收 bytes/bytearray，检查 opcode、截断和尾随；无网络、配置或 gateway owner 导入。
- `entry.map_entry` 在原完整66解析之后返回 `player.nickname=record[104:106]` 的 u16LE，即正文 `[111:113]`。外观、公会、effects 原解析不变，尾部损坏仍失败。

## 适配器和原子性

`QuestSession` 使用 `(epoch,client,world,zone,entry_generation)` 私有归属及现有 `skill_rx_seq`。所有操作同步无 await；解析完全成功后才一次安装任务表及完整标记，推进 `quest_last_sequence`，最后发事件。解析失败不改变 world、事件、已成功序号或 seen；适配器本身不触碰 seen。事件任务表与 world 使用独立深拷贝，42 也用新 map 替换，既有表引用不会被下一包改写。

每次完整66后的 `reset_quest_entry()` 将 `world.quests={}`、`world.quests_snapshot_complete=False`，记录66当前序号。43替换整个表并置 true；42绝对 upsert，只保留原完整标记。57只更新 `world.player.nickname`。一般 ready 不推导任务完整；未来复合操作必须独立检查这个 complete。

SSE 统一为 `quests_state {quests,complete}`（42、43、reset、有效context失效均全量投影）和 `nickname {nickname}`（reset基线及57）。epoch由既有 owner.emit 加入。没有奖励 toast、request_id、业务成功或持久化声明。

## root 接线 hooks 与顺序

1. StandaloneBridge 继承 QuestSession；构造时在基础 owner 字段和 `init_skill_session()` 后调用 `init_quest_session()`。
2. 所有 `set_phase(non-online)` 开始时，以及 run_session 重建、logout、begin_transition 的 epoch/client/world/zone/generation 更换**之前**调用 `invalidate_quest_context()`。它先撤私有归属；仅旧归属仍完整匹配当前 owner 时置 complete=false 并发该代全量事件。已换代后再失效不会修改或发事件污染新 world。重复调用无副作用。
3. 完整66成功解析并安装 world、player 后调用 `reset_quest_entry()`。必须已有有效 client.zone、严格整数 epoch/entry_generation/skill_rx_seq 和完整 u16 nickname。新66本身是恢复边界，不以可能滞后的phase字符串拒绝其建立context；与既有OwnerPetSession和gold恢复契约一致。真实client仍在初入66前发entering。
4. 对42/43/57，先让已有 callback owner guard 拒绝旧 client，再推进共享接收序号，在 `seen.add(op)`、capture 和完整屏障之前调用 `observe_quest(body)`。False直接 return；True才允许记 seen 或捕获已验证正文；ValueError向上传递且不记 seen。不要在下游再次调用观察，否则同序号会被拒绝。
5. `observe_quest` 先检查上下文及序号，再解析。序号不新于上次成功值返回False，非法类型或负数抛ValueError。初入ready=false仍收合法43；不新增43请求，不把44当任务，不改 REQUIRED。
6. 前端由root接 strict-epoch/stream 与 GameplayUI reducer；ready前reset事件可以忽略，完整snapshot会提供基线。42/43应同时更新quests和complete；57只投影当前称号数值，尚无名称目录或完整任务UI。

非online phase hook撤归属后，即便phase回online也不能恢复旧context，只有新66 reset可恢复。适配器依赖完整66建立的五坐标context与失效锁存，不单独根据phase字符串推断entry有效性；所有non-online通知（包括同名通知）必须主动撤归属。已撤归属后，新完整66可以在phase字符串尚未变化时建立新entry。同一连接且无线代标记、到达时已属于新context的迟到服务器包无法凭42/43/57正文识别原来源；保留该边界，不声称这些包能关联奖励事务。

## 离线验证

实际执行：

```text
python3 -B -m unittest discover -s tests/unit -p 'test_quest_state.py'
10 tests PASS
python3 -B -m unittest discover -s tests/unit -p 'test_quest_session.py'
14 tests PASS
python3 -B -m unittest discover -s tests/unit -p 'test_entry.py'
7 tests PASS
```

新测试覆盖全部256个state字节、ID0/65535及未知ID、nickname0/65535、唯一但未排序43、重复同值/异值拒绝、全部截断、尾随/count不匹配、5598B正向与5599/5601B拒绝、严格输入类型及引用独立。66使用历史完整fixture核精确偏移，再**合成修改**record104/105测试0/1/0x1234/65535和其余所有字段不变，所有66截断及尾随仍拒绝。

适配器使用 fake owner：66初始化、43前42部分状态、ready不代表任务完整、43替换/空表、绝对及重复42/57、无效包原子性、每个context坐标单独变更、旧序号、失效锁存、新66称号覆盖及任务重置、同名phase失效后新66重建、事件引用独立。fake dispatcher只在 observe返回True后计seen；这是待集成调用契约的测试，不是实际Standalone接线证据。

未执行HTTP、SQL、console、Chrome、Git、进程操作、实服或奖励请求；不读取秘密配置，不改缓存/旧证据/NPC choices。没有后台重试、新HTTP API、请求43命令或全局ready变更。真实42/57增量、目的43、重登持久化、复活点及383复合奖励仍未验。

## 本任务实现指纹

以下为本报告生成前直接读取任务文件计算的 SHA256，便于root审查；未以Git伪称提交完成。

|文件|SHA256|
|---|---|
|gateway/quest_state.py|56b7879ed17222fe3e87caa91fc8871c95a800194c94b21cff06a01e8226c866|
|gateway/quest_session.py|cab2380d3b983f06247ac3678f439cbe9f466d367dacb436fc0ed3f489113404|
|gateway/entry.py|d08b47b6bf8c88c7318abfb2b592688dd05478cdc4cc1ecf7fe27839c75ae270|
|tests/unit/test_quest_state.py|e76e0cec207780876508ccb4fce49c85c89f7dbd70098a0b9f66d86cbf231b56|
|tests/unit/test_quest_session.py|d14ecb5d4fd35a66e96db25ea390021e4cfb9a3cd687816ffa245cbe6e16d33f|
