# T441 · 45效果增量与本人状态归约

基线 `2b6b2f0`，分支 `codex/t441-evasion-effects`。本交付只增加 `gateway/skill_effects.py`、独立单元测试、本说明及必要原程序窗口证据；未修改生产入口或公共网页。没有登录、发包、实服、SQL、配置、credentials、journal、进程或主cache操作。此交付不等于回避术可玩验收，root负责正常入口、实际MP/99/45及恢复。

## 原版证据及边界

证据在 `docs/evidence/t441-skill-effects.json`。已对原 client PE、server ELF及原反汇编的整个文件SHA复验一致，然后从原二进制按VA提取7段机器码；归档包括源SHA、VA/终止VA、定义字节、片段SHA、对应解码指令和合成协议矢量。证据不依赖 `/tmp` 文本或仅存在于worktree `var` 的材料。源指纹沿T045：client `666c377770910e7fcef136017ecb10ac226ab1e19943bccd403dcaf6d4c5950a`；server `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`。

- `45 kind:u8 entity:u16LE action:u8 count:u8 (skill:u8 effect:u8)*count`，完整长度 `6+2n`。server `08079c40–08079cf9`写 kind3/action0/count1。`ComSkillEffectTime` `080b2cc8–080b2e1d`扫描16个活动槽，到期写action1和多对skill/effect；客户端 `0040d4c0`对应读取。
- client `0040d594–0040d5e7`以本人entity分支、effect乘0x1c定位槽。action0启动：同effect槽的skill被覆盖。`0040d649–0040d666`结束：按effect槽清除，不比较槽内原skill。effect0在45本人分支被忽略。重复结束原UI计数可能下溢，纯状态只保留幂等的已结束槽，不复刻计数器问题。
- 原client对本人任意非0 action都走结束；确证server只有0和1。因此decoder保留所有action，reducer对当前本人未知action抛ValueError，不猜作结束。外人或旧epoch的合法结构事件不影响本人。
- 45原始count是u8，当前两个生产路径并不能证明所有45全局count上限；保留0..255，严格按完整长度验证。skill/effect保留全u8，kind保留全u8，entity保留完整u16。16个存储槽不等于effect枚举小于16；不复用4A技能上限猜测45字段范围。未知字段的结构合法不代表可施放或具有已知表现。
- 开始/结束/入图效果对均无剩余时间、请求ID或连接epoch。无本地时钟或到期处理。动作计时、MP变化和施放ACK不由本模块计算。

## 恢复来源：66完整尾表

server `XHERO::MakeMyInfoPacket@080b4240`在 `080b4277–080b43dd`生成以下布局：

`66 + tick:u32 + entity:u16 + record:106B + appearance:u16 + guild_id:u16 + guild_name:NUL字符串 + guild_rank:u8 + effect_count:u8 + (skill:u8,effect:u8)*count`。

`080b4333–080b4395`扫描16个槽，active字段 `+0x1895c` 非零时写 stored skill `+0x1895d` 和 stored effect `+0x18969`；不是直接把扫描下标当effect。写全量count及临时对表到包末，故此版本 **66效果尾表count<=16，且count0可确认该时点无活动效果**。完整性来自这段全量扫描，不来自等待几个45或超时。client `0040c353–0040c44c`及guild reader `0040ab80–0040ab9d`对应读取；66按包内顺序写槽，重复effect后者覆盖，且没有45的effect0跳过分支。

未证明入图所有路径都会重发45，也无需以该假设恢复。这里只确认原66尾表生成和读取；没有新实服断线样本。缺66尾表或丢包后的状态仍未知。

生产建议接入点：`gateway/entry.py`的 `map_entry` 在读取guild.rank后，现行一行将尾表读成 `effects=[{'kind':...,'slot':...}]`。该两字段实际应命名skill/effect。此刻 `r.pos` 才是本helper的count起点；不能固定绝对偏移，因为guild.name变长。可对 `body[r.pos:]` 调 `skill_effect_snapshot`，并使整个66严格读完。root在同一完整66成功后，以该包entity和新epoch先reset再apply snapshot；不得从请求/旧world拿另一个entity，不能将任意事件列表冒称完整尾表。

## 公开契约

```python
skill_effects(packet: bytes) -> {
    'kind': int, 'entity': int, 'action': int,
    'effects': [{'skill': int, 'effect': int}, ...],
}
skill_effect_snapshot(tail: bytes) -> [{'skill': int, 'effect': int}, ...]
reset_skill_effect_state(epoch: int, entity: int) -> SelfSkillEffects
reduce_skill_effects(state, event, *, epoch: int) -> SelfSkillEffects
apply_skill_effect_snapshot(state, tail: bytes, *, epoch: int, entity: int) -> SelfSkillEffects
```

两个decoder只接受bytes/bytearray；全部结构验证完成后才返回，没有部分列表。45保留重复和原始顺序。66 helper输入必须从count到包末，严格 `1+2n`；count最多16，保留重复和全u8字段。

`SelfSkillEffects`为冻结数据类，字段 `epoch, entity, active, known_absent, complete`。`active`为按effect排序的 `(effect, skill)` 元组，`known_absent`为本epoch明确收到结束的槽。`public()`返回独立字典，含 `epoch/kind=3/entity/complete/effects/known_absent`。未暴露身份或指针。

reset结果 `complete=False, active=(), known_absent=()` 表示未知。45开始只证明相应槽活动；结束只证明相应槽已结束，全部active消失仍不使complete为True。完整66匹配epoch/entity后原子replace所有槽、清空局部absent观察并 `complete=True`；之后45增量维持完整性。旧epoch、非本人kind/entity和旧snapshot不改当前状态。输入或返回公开字典的后续修改均不影响已有状态。

调用方必须在每个断线/换图/换owner边界更新epoch并reset，即使裸entity复用。纯reducer无法识别被错误标记为当前epoch的旧包；同epoch action1即使携带旧skill仍按原版删除该effect槽，不能通过猜测skill不匹配而修改协议语义。未知当前action或畸形输入抛错时旧状态保持不变，生产调用方必须标记失效或重连恢复，不能将错误后的旧complete继续当新可靠全量。不能让66恢复表补足某次技能意图欠缺的99/45确认，更不能重发98。

## 验证及未交付部分

`python3 -B -m unittest discover -s tests/unit -p test_skill_effects.py -v`：17项通过。覆盖45首末边界/全u8字段/完整长度/全部截断/尾随/类型错误、45重复及count255、66 count16/17、effect0分支、同槽替换及不同skill结束、重复结束、owner和旧epoch隔离、未知action、最终坏行原子性、不可变和公开副本、66替换/空表/重复/错误上下文、归档机器码SHA和合成解码。测试仅离线，不声称原程序已运行。

尚未验证skill1真实MP、99/45顺序、自然到期、掉线后完整66及原版动作/特效/音效；全局skill/effect目录界也未重新盘点。原版规则与真实性要求不降低，已有T045/T440证据复用，不扩大研究到全技能。里程碑验收及集成后由root统一按持久规则检查分支/worktree可清理条件；本分支提交后停止写入，必要证据均已入库，无需保留临时var。
