# T562 — 任务1领取/提交有限纯模型

2026-12-08；基线 `7a2f48d`，工作树 `/Users/jun/.codex/worktrees/t562/lrmm-web`、分支 `codex/t562-quest-action-model`。仅新增 `gateway/quest_action.py`、`tests/unit/test_quest_action.py` 与本文。无 session、standalone、NPC策略、网页、总状态或来源证据改动；无网络、浏览器、游戏、SQL、凭据、registry、缓存或进程操作。

## 有限交付

`QuestActionIntent(request_id, action, expected, *, npc, sequence)` 固定任务1、action仅 `accept/submit`，npc为当前0..63地图索引，不是资源210。expected严格包含完整 `quests/gold/inventory`；inventory为现有完整pocket/equipment结构。accept要求无任务1，submit要求任务1=1；缺三珠不禁止submit，以原服务器拒绝分支裁决。expected复制冻结，不改world、不扣三珠、不加3000GP。

公共接口仅 `public()`、`observe(body, *, sequence)`、`finish(status='unconfirmed')`；不提供payload、发送、重试或补偿。公开对象为：

```text
{kind:'quest_action', request_id, action, quest:1, npc, expected,
 status:'pending|confirmed|rejected|unconfirmed|conflict',
 observed:null|{quest:null|{quest,state}, dialog:null|<原npc_dialog解析对象>}}
```

42/1/1（领取）或42/1/2（提交）与同NPC精确原A7单项id0成功正文均在实际写屏障后到达才confirmed，两个顺序均可。原A7需严格结构、有效编码、正文与原profile字节一致；没有模糊匹配、文案奖励计算或隐藏switch状态推断。保留日志/对话两份独立观察，只称可见结果双证，不称隐藏switch原子性、当前部署认证或持久化成功。

submit原七种有序非空缺物品列表，在未有本意图任何部分结果且调用方已核前态一致时rejected；先有42完成或成功A7，再出现缺物品为conflict。没有用本地背包推断 `GetItemCount(...,0)` 的未证完整搜索范围。错NPC、错quest/相反状态42、未知或其它菜单A7均conflict。有效43全量使未决收据unconfirmed，不能补旧ACK；已有局部观察保留。相关包序号严格递增，旧序号忽略；畸形相关包抛ValueError，不修改证据或序号；终态稳定，包括rejected之后迟到42。finish仅可封unconfirmed/conflict。

## 调用方必须履行的接入契约

root明确裁决不增加 `observe_world` 或双序号接口。模型仅冻结和验证expected结构；其消息结果依赖适配器以下先行检查：

- 在实际写锁内绑定当前角色/连接/世界/zone/entry五坐标、NPC资源210/057与可见索引、当前菜单revision/selector、完整43与资产前像、独占请求锁、去重及实际RX屏障。
- **每次调用observe前**，先核同包实际归约后的完整gold/inventory及非目标quests连续性。金币、三珠与全部其它物品不变；目标quest只允许该原42的前/后态。任何偏移必须先 `finish('conflict')`，再转交消息，不能先confirmed后核资产。其它资产域、owner连续性也由适配器核验。
- 未决、畸形、断线或矛盾时保留原收据并受控恢复，不自动重发6/12、不退款/补物。新43只证明新entry当前状态，不能回填旧确认。
- 终态稳定只约束原收据；适配器仍必须继续处理当前权威世界变化，尤其缺物品rejected后迟到42需记录异常并恢复，不能因为原收据终态而静默吞掉变化。

测试中以调用方 `finish('conflict')` 模拟确认前资产漂移，仅验证收据不再被后续成功A7确认；没有声称模型自检全部资产。正常菜单接线、HTTP/UI、唯一归属、资产连续性和恢复实施均不在本子任务内。

## 来源与验证

有限运行profile从T558归档原Lua行61/72提取成功正文，行9–11/16–37/64提取七种缺物品正文。运行时只读模块常量，不读取研究JSON或原镜像。固定原Lua SHA256 `cc5d7892074664bcfe834dc081a84894959e83a3522a9dd5da724a47167ff9b6`；T558证据JSON SHA256 `0e18e1a112cc703b5163a4ae801a04393806ef6a8ab5614d5945b94512a30d15`。复用现有 `npc_dialog`、42/43解析和完整inventory形状验证，不复制经济操作驱动框架。

```sh
python3 -B -m unittest discover -s tests/unit -p test_quest_action.py -v
```

17项通过（0.006秒）。测试直接核T558 JSON及归档Lua原bytes hash，用原文派生synthetic A7/42/43向量：两动作双顺序、七拒绝正文、部分结果矛盾、错NPC/quest/未知状态与文字、旧序号、畸形原子性、43恢复不补ACK、严格完整expected、终态稳定和副本隔离。相关42/43底层codec不另行重复全量测试。现有生产模块未修改，未运行默认全项目或任何实服测试。

尚未验证当前部署、任务领取/提交实服、真实三珠随机掉落、资产连续性接入、隐藏switch后续菜单、断线恢复或保存；本交付不等于整个任务可玩完成。

## 收束与里程碑清理

完成明确有限模块/专项后提交停工，等待root验收和接线。无独有var产物；原文证据及测试均在版本控制。里程碑清理时由root核本任务已停工、补丁等价或集成记录、无未保存成果，再删除任务树/临时分支；不影响活跃任务、main或主集成分支，不对外推送。
