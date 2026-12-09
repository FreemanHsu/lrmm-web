# T890 · 现有311/5910到正常穿脱的有限共享驱动

目标：沿现test_equipment_enchant_live.py + OwnedSession添加互斥显式--wear5910模式，不另造登录/抓包/快照/清理工具，不改生产协议/UI。复用T819/T821已证5910 option1/level1可穿、33B BC及原命中显示公式；这不是新协议调查。当前历史T857角色slot2/1707120702/Lv15、057、六宠全口袋、无装备；5910槽11普通×1、311槽13×1、GP771112只是历史线索，真实输入全取fresh，禁止历史槽/余额代入发送。

一次有界流程：fresh完整同自有角色，选择唯一普通5910与普通311；如果5910已1/1则跳过强化而不重复消费。普通5910仅消费现有311一件，预览/取消零C3→一次确认，原85材料/目标+C4确认。result1则按完整1/1记录正常穿到空槽6，先取消零88，再唯一88，原85/33B BC/8A；唯一89脱下，原首空背包85/33B BC/8B reason0，完整1/1回袋。result2（rank0无销毁行）记录真实失败及消费，不追概率、不购买/再强化，也不宣称完成强化穿脱。矛盾/未决一律不重发，报告并按共享安全收尾。

每个经济动作检查exact一条opcode计数、新鲜expected_item与完整资产变换，金币不变、其它背包/装备/宠记录/44/技能/任务保持，计时物品自然减时可有界；所有14项属性以实际BC为准，基础/附加差异归档独立root审，不从名称编造命中或任意接受全部stats。角色生命/MP自然变动只显式允许。成功后恢复仅64/69、正常退出/同角色重登核完整记录、容器及非目标资产，正常退出；失败已确认亦恢复/正常退出，是否重登按最小已证流程，不再消耗。保持600秒/一C3/一88/一89硬预算，任何外来实体交互均禁止。

归属仅tests/browser/test_equipment_enchant_live.py、tests/unit/test_enchanted_equipment_live_driver.py、本task；可复用导入现有纯helper，不改公共OwnedSession或生产文件。必读CURRENT、CONTRACTS装备/enchant、T819/T821、T804/T806、T857-root-acceptance，现driver/EquipmentUI正常selector/API。禁止执行live/Chrome/网络/游戏/API/SQL/进程/配置/凭据/主缓存；仅离线self-check与纯driver检查，必要离线模拟命令门禁。用主库Python离线无配置依赖。

完成提交/测试/关键raw断言和未验边界，独有var放本树var/t890，停止待root。root独占代码审查、正常页离线验证、实服租约与一次实际操作、必要选定只读存档核对。总资产已长期授权，无需另问游戏虚拟物品批准。

## 隔离实现交付 · 2026-12-09

已在 `codex/t890-enchanted-equipment-flow` 基线12b535d7实现共享driver互斥 `--wear5910`；仅本driver、新纯专项及本记录修改，生产/公共OwnedSession零改动。所有登录、正常页面、原包读取、单次POST门禁、快照、恢复/重登/退出继续复用。无实服、Chrome、网络/API/SQL、凭据、配置、进程控制或共享缓存操作。

fresh唯一5910允许普通0/0或既有1/1，完整八字段/单件/无时效/无协同；普通分支要求fresh唯一311单件，任何槽都由新快照定位（包括旧driver曾保护的槽12），不使用T857槽位/GP。首次消费前已核5910当前能力和空装备。已有1/1不消费311；普通只调用一次既有随机流程，原C4 result1继续、result2材料清空且目标完整保持后立即收尾，其他分支停止不重发。正常5910预览要求“失败时装备保持原样，材料仍消耗”；旧201/319销毁文案断言保留原语义。

正常EquipmentUI选择、预览/取消零POST/零命令、一次88入空6、一次89回当次首空；发送携带全部expected_item，装备收据读取顶层equipment_operation并核epoch/actor/槽/完整item/四项observed。每步exact发送计数，原85→33B BC03→自己8A/8B reason0，拒绝缺证、错epoch、错actor、错误顺序、额外/重复85、68/66/宠物生命周期切换、错误完整附加或脱下原因。14stats/free_points/budget/appearance来自实际原包；基础stats0..4和free_points保持，后续BD仅允许有界HP/MP自然增加，不预测“命中+1”。脱下后非生命属性及appearance必须回到原前像。

完整金币、非目标背包/装备、宠记录/属性/装备、44、技能/点数、任务和合成技巧精确核对；仅主人HP/MP自然增加及现有未到期物品的有界自然减时例外。不会把整个实际资产快照直接接受为期望。实际BC全部原行、14项差异与每步全资产差异留根审；stats同步通过不代表属性贡献/持久化已完整验收。600秒和C3/88/89各一次在发送前占用，未决不释放预算。

结果1或已1/1完成一次穿脱，结果2不穿脱；两者均复用完成态resync（仅64/69）→正常logout→同角色relogin（仅64/69）→全资产核对→正常logout。HTTP完整序列精确限定，无购买、银行、移动或外来实体操作。错误沿共享finally快照/正常收尾，不重试经济动作。

### 根审报告字段

- `mode="wear5910"`、`initial_assets`、`fresh_target/fresh_material`、`enchant_skipped`、`enchant_branch`（null/1/2）、`wear_completed`、`fully_accepted=false`；`wear_completed`仅表示两次实际穿脱已取得证据，恢复/重登成功还需最终status/steps核对。
- `steps`含fresh_entry、initial_assets、before_random_1/random_1_result/random_1_confirmed（消费才有）、before_equip/equip_result/equip_confirmed与unequip对应步骤（成功才有）、recovered、relogged、final_assets完整状态；`asset_differences`保留各阶段与初始的完整差异。
- `receipts`键random_1_result/equip_result/unequip_result；`raw_proofs.random_1`保留85/C4；`raw_proofs.equip/unequip`保留原85、所有ownerBC、ownerBD、装备事件、raw重放角色、all14_differences与root_stat_review_required。
- 共享`packets.ndjson`、`raw_sha256`、`terminal_state`、`completed_logouts`、`ended_offline`、源码hash与HTTP动作预算保留。输出前缀`var/t890-enchanted-equipment-actual*`仅root明确execute/PID时可创建。

### 已执行离线验证及界限

主库Python仅执行纯检查：

```
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_equipment_enchant_live.py --self-check --wear5910
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_equipment_enchant_live.py --self-check --material311
/Users/jun/Repos/lrmm-web/.venv/bin/python -B tests/browser/test_equipment_enchant_live.py --self-check --material319
git diff --check
```

全部exit0。T890新增16项覆盖互斥/执行门禁、fresh唯一选择、已1/1跳过、rank0真实三证纯模型、失败保留文案、成功/跳过/失败三条有限调度（模拟）、完整BC/8A/8B与缺损反例、首空/全字段、全资产污染、HP/MP/计时边界、预算预占及顶层装备收据；旧T800/T811/T828 self-check继续通过。模拟只在纯测试，未进入live transport。没有为零生产改动重跑全套经济验证。

仍未真实执行本模式，未声称新5910强化、正常穿脱、BC属性贡献、重登保存、Windows、拒绝/单证切点或随机概率验收。root负责正常页离线审查、唯一租约实服操作、独立原包/全资产/所选保存核对。没有本树独有var产物；临时编辑片段均可由已提交源码重建。提交后停止，不自行执行下一步。
