# T041 装备被动权威更新集成审查

2026-12-06；只读设计审查，待主 agent 验收。HEAD `76104b7`，共享工作树含未提交 T037 codec 及其它并行改动，不能称为干净提交基线。本任务只写本文，未提交、未改公共代码，未联网、登录、操纵角色、访问运行进程或控制台、运行服务、生成资源缓存。读取 CURRENT/CONTRACTS、T035/T037、网关与前端源码，并离线读取既有非认证 fixture。下列行号对应审查时工作树，集成前以函数名及末尾指纹复核。

结论：下一步只应接入 **8A/8B 被动状态接收、完整角色 BC 同步、自己的外观重选和离线回放**。不新增穿脱 API/按钮，不调用 codec 的 88/89 请求函数。当前 11 件重要装备一件也不得主动穿脱；普通穿脱、真实时效移除、第三方玩家完整外观与 Windows 对照均未验。T037 的严格 codec 可复用，但尚不等于状态或操作闭环。

## 已有状态流与准确修改位置

| 位置（审查时行号） | 现状与下一步接口 |
| --- | --- |
| `gateway/equipment.py:35–68 equipment_event` | 已严格解析 18B 8A / 7B 8B，返回 `{opcode,actor,slot,item,appearance,reason}`。actor 是裸 u16；item 包含 slot 和全部 record12 字段；8B item=None，reason 原样保留。不添加业务成功含义。 |
| `gateway/standalone.py:7–18`、`:95–158 on_packet` | import `equipment_event`；在资产分支加入 8A/8B。先完整解析，再识别 actor，最后同步替换/删除装备槽及 appearance；禁止先写部分状态再解析。`:97` 的非认证 capture 白名单可加入 8A/8B，继续只采获准正文，不为采样主动操作。 |
| `standalone.py:106–110`、`:146–151` | 新66创建本代空 inventory；68全量覆盖 pocket/equipment，仍负责原有 pet 完整屏障。8A/8B 不能令 pets_snapshot_complete 或 ready 为真，不能伪造68，也不能用一次增量填充“完整装备”标记。 |
| `standalone.py:218–223` | BC03现已写服务器 player.stats/hp/max_hp/budget，刷新 latest[0].budget，但丢弃 byte30..31 free_points；对网页仅发 speed 和两条 vitals。补严格 BC03 解码及完整 `player_stats` 事件，保留原有 HP 观察器与 speed 消费者，不把 BC 当装备 ACK。 |
| `web/live-connection.js:58–72 event` | 新 `equipment_delta` / `player_stats` 必须进事件白名单；遵守 generation、stream revision、lastId 与 epoch。资产事件只有 ready 且 epoch 严格匹配当前世界才下发。当前只在此处拒绝较旧 epoch，不能把未来 epoch 的 delta 应用到旧 world。 |
| `web/gameplay-ui.js:30–56 event` | 增加纯投影：own 更新 `w.inventory.equipment[String(slot)]` 与 `w.player.appearance`；known foreign 更新对应 entity 的局部装备记录与 appearance；`player_stats` 完整替换 stats/free_points/hp/max_hp/budget。保持 `:157` signature 重绘15格只读装备，`:167` 仍是 div，不增加可穿脱交互。 |
| `web/world-player.js:42–58 hydrateLive`、`:71–84 liveEvent` | hydrate仍从完整 snapshot取当前组合；liveEvent在 GameplayUI同步完成之后对 own 8A/8B重新选择 avatar及effect。远端 appearance 增量不得调用 `upsertRemote` 重建运动模拟器。状态字更新须在相同有效性保护内。 |
| `web/avatar.js:5–17 clear/select` | 增加 renderer 自身的 selection revision；每次 clear/select使旧异步选择失效。提交图片与 reason 必须同时通过 revision、当前key以及调用方 session/stream有效性验证。继续按 type/weapon item/armor item/color 精确选缓存，未知组合清旧图并占位。 |
| `gateway/entry.py:61–83 entity_entry`、`standalone.py:119–124` | 远端6A/6B/6C不是完整装备模型；后续应显式标注“仅观察到的槽”，不能把缺槽当空槽。新可见实体替换旧实例，不能跨离开/重现继承增量；完整远端外观解析与渲染另立有限任务。 |

建议下一实现固定以下新事件契约（设计建议，当前尚未存在）：

```text
equipment_delta = {
  type, id, epoch, received_ms,
  opcode, actor, slot, item, appearance, reason,
  scope: "own" | "visible_player", entity_key: null | "3:<actor>"
}
player_stats = {
  type, id, epoch, actor_kind: 3, stats: [14*u16],
  free_points: u16, budget: u8, hp, max_hp
}
```

`id/epoch` 继续由 Bridge/StandaloneBridge.emit统一生成；数据对象用深拷贝，避免后续世界变更污染已入队事件。scope由网关身份检查产生，前端仍核对 own actor==player.entity_id 或 foreign key==`3:<actor>` 且实体存在；不信任名字、item相同或slot相同。没有未知actor事件应用目标；可以仅发非认证诊断 `equipment_ignored`，原因 `no_world/unknown_actor`，不输出成功文案。reason不改名为status，也不套既有 inventory_operation 格式。

## 身份、顺序、时效与操作结果

1. **自己**：比较原始actor与66的 `world.player.entity_id`（`entry.py:39–47`）。8A完整替换指定装备记录，8B删除指定装备槽，二者都写同包appearance。只改 equipment，绝不主动修改 pocket、count、属性或发85。8B删除已空槽可以幂等；同包appearance即使和旧值相等也必须被接受。
2. **已知别人**：只有 `world.entities['3:'+str(actor)]` 且kind==3才可写他人的局部装备/appearance。8A不是packed kind/id，禁止 `actor>>13`、`&8191`、`&1023`；例如0xe123不能冒认0x123。别人同槽变化绝不影响自己的背包、装备、effect或意图。已知kind4/5同ID也不匹配。远端局部表建议命名 `equipment_observed`，没有15槽全量保证；8B可在此表删除并保留最近原始事件/未知完整性说明。
3. **unknown actor**：丢弃状态应用，不创建缺少cell/type/color的幽灵实体，不缓存等待未来同ID“补到”，不把别人装备放入自己的 inventory。6D移除后迟到8A仍忽略；后来6A重现是新可见实例，不继承已移除实例的局部装备。当前 `entity_entry` 的人物身份布局和外观字段未完整复验，匹配失败应报告忽略而非猜测纠正。
4. **BC/85/8A/8B顺序**：T035所读服务端普通穿上调用是85→BC→8A；脱下是AddMyPocketItem/85后SendEquipOff内部刷新属性/宠物再8B。这是静态同步调用证据，未取得真实穿脱包。客户端必须逐包独立投影，不等待BC才显示装备，不等待85才删除过期装备。回放要覆盖BC先后、同值BC及双方资产只到一侧；8A/8B携带appearance应和该装备修改在同一 reducer 操作中提交。68是当前全量覆盖，不能让旧的异步增量重新覆盖新快照。
5. **已穿装备过期且不回背包**：T035 `080b35a0..080b3670` / T037说明8B reason2可由时效检查走直接SendEquipOff，不经背包新增。收到此帧必须立刻删该槽、更新appearance、重选图像，允许没有85；不在本地“退回”物品、不补空槽、不将其认作普通脱下成功。不能由duration自行倒计时删除装备，也不能从静态分支推断服务器一定在何时主动发包；reason2的实际触发时机、被动到期广播与持久化结果仍待合法后续验证。未知reason同样执行权威删除并保留原值，不猜拒绝含义。
6. **单事件不是操作成功**：本阶段完全没有装备intent，无“穿上成功/脱下成功”提示、无等待85的超时器、无自动发88/89或重登录循环。只描述“服务器装备槽已更新/移除”。以后主动穿脱必须另实现共用资产锁、唯一request_id及明确白名单，对自己正确槽的装备变化和对应背包后置条件做双证；BC只是属性同步，appearance只是外观权威值，68只是状态重建。reason0也不是事务ACK，reason2不能满足普通脱下确认，静默不等于某个确定拒绝理由。

## 外观、缓存及生命周期边界

自己的绘图组合由 `avatar.js:9` 的 `type:equipment[1].item:equipment[3].item:color`决定；8A/8B没有color或type，不能修改这两项。appearance是独立原始u16，由同包服务器值整体替换。已有T010/T012范围通过 `effects.select(appearance)` 精确索引资源；T035/appearance-mapping只支持既有映射证据，不允许拆位推导武器、铠甲、强化、套装、VIP或坐骑。`player.effects`数组与appearance不同，也不从装备增量重建。

当前 `world-player.js:78` 仅对inventory全量重选avatar，不重选effects；8A/8B若只复用inventory事件，装备格可能更新但光效仍旧。建议单一 `refreshOwnAppearance` 路径给hydrate、全量inventory和own equipment_delta共用：立即按当前appearance选择effect，再按当前装备key选图；最终status同时显示avatar.reason/effects.reason。非武器/铠甲槽也可改变appearance，因此不能仅在slot1/3触发effect选择。appearance=0必须清effect；未知效果精确占位，不沿用es017。

现有avatar.select只验证传入 `valid()`，本身没有请求序号：同一epoch/world里A图片慢、B图片快时，A仍可能覆盖B；clear也不会自动取消A。既有 `tests/js/test_avatar.js`只覆盖调用方显式valid=false的跨世界迟到，未覆盖此同代竞态。应递增revision，让失效请求的onload/onerror都不能写current/image/reason；缓存仍可留静态图片，但缓存命中不能跳过有效性检查。不要为了失效旧选择重建所有资源缓存。

`liveEvent`当前是同步调用，LiveConnection并不会等待avatar.select的Promise。调用方保护应包含当前world、epoch、LiveConnection.generation和SSE stream revision；可将 `event(..., valid)` 的有效性闭包传至绘图层，或通过受保护的visual generation使每次phase/新snapshot/新选择失效。只检查ready+epoch不足以隔离同epoch SSE重连。必须在写状态文字的then/catch里再次验证，不能仅在图片提交时验证。

旧epoch有两层：`standalone.py:70–71`挡旧client回调，`:89–109`在切图/新66清world；`client.py:97–110`串行接包及换zone，没有新增延迟装备队列。本阶段保持立即处理；新异步工作显式捕获epoch/client/world三者。原始8A/8B自身没有epoch，不能宣称可从包内识别同socket旧世界包，也不能仅靠时间t猜世代。前端已有generation/stream revision和旧epoch拒绝，需为新资产事件补严格当前epoch匹配；未来epoch先等snapshot/phase建立世界，不抢先写旧world。

远端现由 `GameplayUI.drawEntity(:184–192)`按resource查怪物/NPC资源并占位，未使用AvatarRenderer。被动记录远端equipment/appearance不等于远端人物已经正确绘制；禁止复用本人装备/颜色生成别人。还须注意 `upsertRemote(:64–69)`每次entity事件重建Simulation，纯装备更新应只patch渲染模型，不能改变cell、route、deadline或重置移动动画。

## 已有 parser 边界风险与 fixture 能证明什么

- T037 8A/8B采用精确长度、槽0..14及Reader.finish，可直接保留。item_record只保留原值，不验证item业务范围、count==1或时效规则；本阶段不应擅自将全零8A当8B，也不应根据业务猜测丢弃合法结构。槽0结构有效不代表可操作；11..14照收原值但不声称特殊造型已实现。
- `entry.py:61–83`远端entity只做最小长度检查，不finish；人物name用15/21偏移后的Reader.string，不保存剩余字段，不提供type/color/完整装备/appearance。当前测试主要覆盖NPC/怪物（`test_entry.py`），不是完整第三方人物布局证据。不能靠8A补丁顺便把这些未读字节命名；另行定位双端结构后补严格parser和真人物fixture。
- `standalone.py:119–124`每次6A/6B/6C直接替换实体dict：局部equipment_observed会被覆盖。必须定义“重新可见/全量entry替换即清局部观察”的保守语义，或另经证据区分同实例刷新；不能盲目merge跨6D或ID复用。78只update现有dict，可保留局部观察。
- 当前BC分支只接受len33且kind3，否则静默落过；缺失free_points、网页stats/budget陈旧是源码可见问题，不应混成装备codec缺陷。下阶段对已支持BC03的截断/额外尾部明确失败关闭，未知actor_kind保持未支持且不误写自己；不要未经研究套用角色33B布局到宠物BC。BD不是完整BC替代品。
- on_packet直接索引b[0]，GameClient会跳过空正文（`client.py:99`）；独立回放入口须明确定义拒绝空包，不拿IndexError当覆盖所有合法边界。8A/8B在world不存在时应忽略或明确诊断，不能建world。解析异常沿run_session现有ValueError/ProtocolError关闭恢复路径，不吞异常继续维护半写资产。

本次离线读取结果（无新增实服证据）：gameplay-fixture 12包含68一次、11条装备，唯一6C为kind4；entry-packets 17包含66、6个67、68和5个kind5的6A；transition-entry-fixture.entry_packets 12个十六进制字符串，含66/67/68及初始段；core-pickup-fixture 3个data记录为70/67/87。这四份抽查没有8A/8B/BC，也没有可用于完整人物外观验证的kind3可见记录。transition文件的entry_packets是字符串数组，不能用只抽dict.data的通用脚本误报“没有入图包”。历史11件持有记录不能冒充穿脱样本。

## 有限下一实施任务与验收

建议主agent顺序集成一个小任务：①网关被动8A/8B own/known-foreign更新及BC03完整状态事件；②SSE白名单和GameplayUI纯投影；③自己的avatar/effect重选及选择revision；④离线回放/JS验证。远端完整parser/人物绘制、正常穿脱intent、白名单真实低值样本、实服时效观察均另开任务；本次不提供任何主动操作许可。

有意义的测试应直接断言状态与副作用，至少覆盖：

| 层 | 必须验证的场景与断言 |
| --- | --- |
| 网关离线集成 | 从历史66/68构建世界后注入明确标为synthetic的8A/8B；完整字段更新、other slots/pocket不变；reason2无85也清装备及appearance；reason未知保留；同值/重复事件幂等。不发送任何88/89，不产生inventory_operation confirmed。 |
| 身份与生命周期 | own/known kind3/unknown/同ID怪物、高位actor0xe123不得别名；6D后迟到/再次6A复用不能继承旧槽；旧client回调、world=None、新epoch及snapshot覆盖后旧事件无效果。 |
| 顺序与属性 | 85→BC→8A、8A→85→BC、8B无85、同值BC、单侧丢失均只更新实际收到字段；BC14项/free_points/budget/hp/max_hp及latest速度一致；不根据数值增减归因。 |
| 边界失败 | 每个8A/8B截断、尾部、slot15、BC03截断/尾部；失败前后世界无半写状态；0/14结构槽照收但无可执行控件。codec已有16测试是基础，不能替代on_packet集成。 |
| SSE/UI | 新事件可通过白名单；snapshot last_event_id去重、旧epoch、未来epoch、旧stream revision不污染当前世界；equipment只读15格更新、pocket不伪造新增、没有“穿脱成功”文案。BC完整数组在网页及时更新。 |
| 图像竞态 | 同epoch A慢/B快、A支持/B未知、clear后迟到、同epoch SSE重连、失败请求晚于新成功；最终current/image/reason只属于最新选择。测试缓存命中与未命中两路；appearance0/未知effect清旧光效；slot非1/3也能刷新effect。 |
| 渲染集成 | synthetic own事件真正经过LiveConnection→GameplayUI→world-player，不能只单测renderer；保持164×160及anchor元数据；foreign事件不重置remoteActors路径、不更改自己的图。离线浏览器截图只标离线，不称实服。 |

本审查未运行测试套件；仅执行文件读取、哈希、fixture opcode/实体种类与历史68解析核对。T037交付所载16测试通过是其作者结果，本报告不冒称重跑。新增实现需由主agent按以上场景实际验证，真实正常穿脱继续标待验。

## 审查指纹

```text
gateway/equipment.py 94773ebfa6b1ee84fcb240fd71c7acd2f596bb0cc80a139569932ce53c31df96
gateway/standalone.py 04d65dedf91863cfa59f072728d6f9901b729552693be80ef2c5d73a4dae8616
gateway/entry.py a23bbea812b0f528c6090fa79b66349795ecd2a20b25fd79dffb3a3a92d7ff49
gateway/gameplay.py 35bb4291ac4787cbcac597645d9c6774b8f0654426875a04b05236395acc15fe
web/gameplay-ui.js d01e74d1b2f4873df06805d7074bd9e37e43e1b98c19b421c0dedcd1ea8a6259
web/live-connection.js 7520ef6b1e804bbc546902e1d66e954426b88c3ac0711e361ed1e50d6b4329a6
web/world-player.js 57e1a1f6b97db68066d2eed1e26b60d73988d491b3c0aa3e65a1357d7b460d6a
web/avatar.js a1317d52d563f3bb70c1e5cf91910ffb9bb70a0e4e472e88af14670ba3d78658
web/effects.js 779d841095a502f4a56b5ebd38e5cfb3482c7eaec6abf02e9b9528da4b6c8771
docs/research/equipment-basic.md 4943046ed13e1be524973e2c4020c2af6148bf6328970c9772439f36d0666b7b
tests/fixtures/gameplay-fixture.json 94d789eb788b79cbea5ba6de00cd8f3bc27fb8b8255f5babdd0403bb85c2217f
tests/fixtures/entry-packets.json b6231da1921141e97d115f110cf9e413300187c1eb11e3691fdaaebd148da63a
tests/fixtures/transition-entry-fixture.json 9b192ebc74e1170fdf9e6636de2db47b38c0617c94200c9655f16c80904ac919
```
