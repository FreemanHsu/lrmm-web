# T1721 actual944 独立有限审计

结论：`independent_actual944_growth_settlement_recall_verified`。原报告 `observed_requires_root_review` 保持，实际完整执行一轮召唤、普通攻击、结算、召回；未发现本审计范围内资产遗漏。由于召回时宠物未满 HP，原 checkpoint 策略正常阻止下一轮，不是执行失败。

## 原源、前像和逐阶段证明

- 原执行 tar 的619个唯一普通文件逐成员 SHA 全部核同报告。5个历史 opaque tar 仅核外部完整 SHA，不重复嵌套解包或算作执行代码。使用的当前生产 reducer/桥与实际来源核同，未 import root wrapper/main。
- AST 只取原 `growth_hooks`，重算 T1717 严格942→944 `compare_fresh`，结果与原报告完全一致；原942六口袋末态及当前原66/67完整资产经真实桥核验，未改写原快照。
- 4份 fresh/可见性/规划/approach 资产证明、19份成长证明、6次 arm/dispatch 写前证明、3次真实 HTTP/body/reply 登记、1份完整 settlement 均精确重算相同。没有造当前请求或用事后证明补发业务。
- 6 HTTP 全200：login/select/summon/attack/recall/logout。当前944、选角17/slot2；本次认证无拒绝/超时。零显式 move、零学习/加点/施法/拾取/resync。

## 唯一当前目标与真实结果

当前攻击目标 `4:166`、resource197、entity generation5；actor0、generation7。原7B两击44/36，与死亡、双B6、BE及原SSE/完整资产结算核同：

| 字段 | 前 | 后 |
|---|---:|---:|
| 主人 XP | 67239 | 68539 |
| 208 XP | 75069 | 76369 |
| GP | 8375576 | 8746528 |
| 208 HP | 182 | 177 |
| 208 MP | 58 | 58 |

两个 XP 各+1300、GP+370952。主人完整14stats不变，Lv20/SP3不变。所有六宠原生命周期/current字段、库存与timer、技巧44、技能、任务等均由原完整 guard 重放保护。末态208在pocket1，六口袋、无活动宠，召回完整confirmed。

宠物 HP 原 BD 精确为173→175→177，保留普通战斗中的真实下降和后续自然回复；不是跨entry回退。原7C显示字段damage1/extra8独立保留，审计未用它推算9点HP差。原权威BD及完整生命周期才是数值依据。

共享 GrowthBudget 实际 moves0/attacks1/settled1、pendingNone、poisonedFalse、reachedFalse。最终HP177<max182，原 `checkpoint_not_full_health_or_mp` 条件真实成立，未初始化第二轮或再次发送。

## 尾、关闭与限制

86原捕获/85 logical（46同钟同体双捕获）；RX计数另有0x65、0xCE各1无payload，不能称全RX载荷闭包。末完整快照之后3条78均经生产远端怪物解析核同，只更新既有外部kind4；自有资产无后续写，未复建尾后完整world。

正常offline945、close944完整login/manager/zone；25.617212秒、源稳定。冻结审计时只有active lease原件，root现场释放另待记录，本审查未亲验现场。保存结论只覆盖已证942→944 fresh；当前944末态未来保存、全局生命债、Windows及全保存均未验。

## 复现与原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1721/audit.py`

`audit03.log`通过。首轮`audit01.log`仅是审计脚本误写BE预期十六进制（真实为`be20768500`）；原脚本`audit-before-be-literal-fix.py`保留。修后直接按原5B BE解码余额8746528，`audit02.log`及最终03均通过。没有改任何原执行报告/包/公共源码。

`audit.json`为机器结论，`replayed.json`为实际桥/逐阶段/settlement/HTTP登记结果；`manifest.json`保存来源及产物SHA。本批只写var/t1721，无Git或任何现场动作。
