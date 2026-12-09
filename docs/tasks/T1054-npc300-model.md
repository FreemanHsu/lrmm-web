# T1054 · NPC300咨询与任务165纯结果模型（待root验收）

2026-12-10。独立工作树 `/Users/jun/.codex/worktrees/t1054/lrmm-web`，分支 `codex/t1054-npc300-guidance-model`，起点 `f7194d2c`。按完整 T1054/T1055 合同实现，先重读 T1053、T817、归档 quest54.lua/json/native-excerpts 与现有 quest_action/quest_handoff/quest_state/npc/pet_revive_scroll 库；实际工作树祖先及 gateway/tests/docs 未找到适用 AGENTS.md。未派子agent。

只新增 `gateway/npc300_guidance.py`、`tests/unit/test_npc300_guidance.py` 与此记录。日志只在 `var/t1054-checks/`；不改公共会话、dispatcher、HTTP/SSE、UI、缓存或manifest。没有实服、网络、SSH、凭据、进程管理、角色操作、Lua执行或原文件写入。本交付为离线纯模型待验收，不代表普通入口或实服任务已交付。

## 原始证据复核

原归档三件 SHA256 与 T1053/T817 一致：

- quest54.lua：`7fed2cb0489a892a40750abb753dbc08caec9cab853f7c8520cb470b70bb5da7`。
- quest54.json：`2942bb9234057eccf872e1747030b6981f471451b9e6be955df2a6955257c679`。
- native-excerpts.txt：`2475b820a7239d4673ee4caaa6491f4e9477486caf78b7982f65cc282b53f11a`。

用既有 Lua51Reader 静态读取原二进制，核顶层 `NPC_QUEST_300` 绑定、child0 偏移 `0xa3`/行1..54/90指令与 helper；逐条核 JSON 的 opcode/A/B/C 与 constants。精确三回复文字编码也在原二进制中逐字存在。PC35..42 为 EndQuest165/167；PC43..55 固定22或12菜单；PC79..86 为 StartQuest165 与无选项正文。原 CQuest EndQuest `08072bf0..2bfd` 仅已有state1，`08072c13`改2；StartQuest `08072c8a..95` 先检查等200，`08072cd0..4`拒绝已有1，非1与缺失路径改/建1并发42。原刷新编码仍为42/u16/u8。未发现合同与原证冲突。

## 冻结接口与结果

`GuidanceIntent(request_id, action, expected, *, npc, sequence)`；action只接受 `check_passage`/`ask_guidance`，独立 `request(npc, action)` 只编码A6 choice2/32，绝不开放22。requestID为现有80字符受控格式，npc为原实体索引0..63，序列为安全整数。完整 expected 严格只有 quests/gold/inventory，沿 quest_action._expected 语义但不依赖该私有函数；背包复用现有严格 _inventory 校验。完整性、连续性及角色归属由root证明。ask_guidance在完整日志>=200时给明确 `web limit` 错误；>=是网页保守限制，不冒称原native规则（原为等200）。其余u8未知状态原样保留。

public()深拷贝字段严格按合同：kind/request_id/action/npc/resource/choice/expected/status/may_have_sent/initial_sequence/write_sequence/observed/branch/result/persistence_verified。resource固定300，persistence_verified固定false。observed为空或 `{quests: {"165": 1等本次42映射}, dialog: npc_dialog原安全解析结果或None}`，不是完整世界表。

|动作/实际分支|必须观察|status / result|
|---|---|---|
|2无物|精确12菜单且无42|reply_observed / no_pass|
|2有物，前态165/167无1|精确22菜单|reply_observed / passage_approved|
|2有物，有前态1|每项对应42→2和精确22菜单|confirmed / quests_completed|
|32，165缺失|42/165/1和精确单正文|confirmed / started|
|32，165存在非1|42/165/1和精确单正文|confirmed / restarted|
|32，165已1|只有精确单正文；意外42冲突|reply_observed / already_active|

未完、冲突、未确认的result为None；branch只在精确A7后为no_pass/pass/guidance。result仅描述公开任务/回复，不声称奖励、隐藏时间/次数或保存。22虽保留于原安全解析结果的options，绝不是执行授权。

`mark_write_started(sequence=...)` 同步返回True仅一次，root必须在真实send前完成最后guard和持久may-have-sent记录后调用。write标记不是发送成功；重复调用/终态返回False。prewrite观察只能推进RX水位，不能收证；实际write序列不能后退。所有接受的新包推进水位，旧序列先于解析隔离，错误NPC/无关包不收证。新相关畸形/非法编码原子raise，root应立即finish unconfirmed并恢复。

42/A7全部先后顺序支持；相同42重复按现 QuestActionIntent 的绝对更新行为幂等覆盖，不计次数，不代替另一项42或A7。重复相同pending A7亦不增加证据。任何不匹配42（包含非目标任务、无需改变的目标）冲突；已有42后再无物A7冲突。未知文字/选项/顺序/数量/字节不吻合均冲突。有效43只能封为unconfirmed，不能补旧证；F3不作证。

`expected_quests(action, expected, branch)` 是可选的完整合法最终表副本：None/no_pass保留原表；pass只把165/167的原1改2；guidance只把165改1。它不收证，不按inventory选分支，不投影world；中间只有一个42时，root应按已观察映射核单包真实变化，不能提前采用整个最终表放行另一个未证变化。

## root接线责任

root仍独占真实1→2→12→32菜单revision与唯一选项、当前map113/可见resource300/距离/实体代次、五坐标归属、完整资产/43前像、锁与ID同义去重、实际write前守卫。每个observe之前（尤其能终结的一包）必须检查应用后的完整gold/inventory及任务表，只允许当前本次42的精确目标变化，资产或其它漂移先finish conflict。

finish默认unconfirmed，仅允许unconfirmed/conflict；全部终态稳定。稳定意味着模型不吞迟包去补成功，**不代表root可以解除保护**。root必须保留终态保护表并继续检测迟到42/资产/任务矛盾，尤其无物、已在进行与空变更批准的早终态；异常恢复，不重发、不补偿。模型没有网络、发送、超时调度、自动重试、权限或世界状态接口。

## 离线验证与产物

命令（在本工作树）：

```sh
PYTHONDONTWRITEBYTECODE=1 /Users/jun/Repos/lrmm-web/.venv/bin/python -B -m unittest discover -s tests/unit -p test_npc300_guidance.py -v > var/t1054-checks/unit-first.log 2>&1
```

19项unittest通过，含25种165/167独立前态组合的全部42/A7排列、11通行物各自不本地猜分支、缺失及全部u8状态的启动/重启、已有1、199/200/201日志、单证、恢复43不补证、重复、未知文/脱离原选项、错误NPC/旧包/畸形原子性、完整前像、深拷贝、actual-write一次和稳定终态。全部为明确标注离线构造向量，不向产品添加mock成功。

第一次sandbox仅创建独占日志目录受限，测试尚未启动；失败原文在 `var/t1054-checks/setup-first-failure.log`。随后同范围require_escalated获准，首轮测试即通过；没有删除/覆盖任何失败日志或var产物。原二进制/JSON/native pins也纳入这19项测试。交付后保留树及全部var供root独立验收与归档。
