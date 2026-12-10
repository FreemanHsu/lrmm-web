# T1660 · 下一普通成长来源有限结论

只读本地原证及当前源码；没有登录、网络、SQL、浏览器、进程/服务控制、原配置读取或游戏动作。只写本目录。当前 actual925 与历史原证均不修改。

## 结论与候选

**首选：既有正常无活动路线 003→006→023，重新取得当前 resource197 后，沿现三轮完整召回 checkpoint 成长。** 这是已有普通成长来源在当前 Lv20→22 前件上的有限延续，不包装成新 NPC 奖励或新战斗机制。未找到“当前依赖已满足、奖励原证已闭合”的新增经验任务。不得重领任务1/2，亦不重复383奖励。

唯一备用是继续当前003已证 resource1 普通成长；它不增加流程覆盖且收益低，不推荐仅为执行量重复。resource2 没有本轮奖励闭合证据，不据编号/名称推更优收益；resource494/Lv110 不列入候选。

## 当前真实前像与任务排除

`var/t1656-growth01/report.json` 的唯一 `growth_before_close`：epoch925，主人 Lv20 / XP65939 / next81751 / SP3 / GP8004624，六口袋无活动；quests 精确 `{'1':2,'2':2}`。本目录 evidence.json 留完整本次口袋行和六宠摘要，来源 SHA 在 source-sha256.json。

- 原 task1/210 已完成；原choice12三珠不消耗、AddMoney注释，不能当新经验奖励。task2/251 已完成；T598原脚本choice101消耗354/355/356、32消耗357并EndQuest，注释GP不等于实际奖励，也无据此声称XP。当前库存无这组珠/叶；不重新接/交已完成任务。
- task3/262 的旧“地图未接”已过时：006/014已经接入，但T1465核原及当时当前NPC262为type52/map0/x0/y0，无已证正常实体创建入口；358/359/360普通来源和当前任务前件也未闭合。不能制造NPC或把隐藏10已做当全部依赖满足。
- NPC300已验咨询、383已验领取均不重复。有限材料没有另一条可直接授权当前角色领取XP的正常任务；这是此次证据集合的阴性结论，不是声称125份Lua均无AddHeroExp。
- 第三轮只有当前4:264/resource494/Lv110/HP9620，C/T[21,199]；208在[23,178]，原几何不通过且未攻击。不是“只等异步怪到达即可”的结论。前两轮resource1各100XP，不把未攻击494算收益来源。

## 197 的准确收益、等级与风险

`docs/tasks/T611-leaf-collection-constraints.md` 固定原 `s_monster.MYD[10748:10800]` 197前12字段给start_base_level11，原 `s_mob.MYD[20048:20182]` 给023/layer4/resource197、move_type0/aggressive0/sight5。前者窗口SHA `5a95b18d8e10c5c4d2fd25ed7454e4a5194c3c32c93b672286ee2041b3129dff`，后者 `5418199a9d381c5ef1e8e7f153d9087ad2605e7e3c6fbbe02ab301bb839e8012`。这些字段不包含已核实际HP/完整XP公式，不推速度单位、等级差倍率或恒定收益。

直接读取 `docs/evidence/t1019-actual05/report.json.gz` 的两次真实 before/after：主人、208每次各增加 **2600XP**，两次共5200。当次可见197为Lv11，两个实际选择目标的原完整实体可见HP57/max57；同图另有197 max52，因此不能固定“所有197都是57HP”。本目录check.py直接重算两次实际XP差，非只转述root结果。T1019 actual02/06还曾触发宠半血停止，不能将更高收益推成无风险。

当前到21尚15812XP，到22尚36429XP。**仅条件算术**：若未来仍每次2600且无其它经验，分别需7、15次；若100，则到22需365次。这不是未来奖励或安全击杀数承诺。每次仍以当前完整B6/B8/46为准；原81751/102368阈值与当前next81751吻合，升级后的SP与下一阈值须实际核。

003 resource1/2比较限度：本轮有resource1实际100XP；历史低怪配置有resource1/2基础Lv1，但本次未重解二者完整exp_rate及服务端归属公式，也没有本轮resource2击杀双B6。因此不把resource2称更高经验；无需为此扩原表研究，197已有更强同角色真实证据。原197窗口、历史奖励、当前新实体是三种证据，不能互相冒充。

## 最小路线与代码复用

无活动宠路线直接复用 `tests/browser/test_map113_live.py`：

|出发|原出口范围|到达|
|---|---|---|
|003|GATES006/attr102，x69..78 y27..30|006，x50..62 y215..219|
|006|GATES014/attr101，x230..234 y182..193|023，x28..35 y168..177|

这两段属于既有T944真实模式前缀；不走014，也不重新任务接取。复用 `Flow.walk` / `PLAN` / `current` / `party_motion` / `raw_proof` 与既有边界认证，按新fresh每段原碰撞、非目标出口排除、健康、完整六宠/库存/计时核验。旧模式还有140段/1800秒及去014/恢复/返回动作，**不能原CLI整段运行**。root需显式只取003/006两段无活动前缀，独立路线预算可沿原003≤48、006≤40段收紧，有限时间另签；不偷塞进既有三次战斗600秒预算。最新925的完整前像及正常关闭由root绑定，新入图HPMP回退照旧停止，不自动豁免。

当前成长实现的明确003硬门，须有限封闭参数化为默认003、显式023，不能仅改root字符串：

- `tests/browser/fireball_growth_once.py::context/fresh_scope/run_growth_once`；保留旧默认、checkpoint与已学技能/SP保护。当前fresh_scope默认Lv20/SP3，下一批若已21/SP4必须root已核checkpoint/factory，不能作假fresh。
- `tests/browser/fireball_growth_assets.py` 的 `g.q.GATES={'003':None}`、constructor及 `_protected`（当前行199/260）；完整原46/44/六宠/经济/RX仍严格。原T1615 `slot2_exit_assets.entry/gate/RouteAssets` 只057→003，不能拿它假称已支持006/023；多门路线需复用已有map113边界与相同完整asset账本。
- `tests/browser/fireball_growth_motion.py::_core` 当前slot2/003六宠门（行144）及其Ledger调用传递；保持生产75/76/真实HTTP与generation/eligibility，不抹掉地图检查。
- 候选选择应显式限resource197，再复用既有 `growth_search_goals`、`GrowthRun.candidates/approach_enemy/pace/fight`、`growth_combat_paths` 的当前双native与原几何。历史 `[189,126]` 只可作已有pin的导航提示，不是新出生点、实体身份或攻击授权。当前目标必须新epoch/key/resource/entry_generation及当前正HP、健康、完整路径复核。

**不要原样重启旧GrowthRun：** 它的scope仍保留旧278/variant1和未满20目标，旧authenticated CLI/首次asset也不等当前925。只复用纯目标、路径、结算与原包核法；沿当前root OwnedSession、三轮checkpoint factories、每轮完整召回与全局600秒/≤3attack，不另造auth。每次owner/208正B6、唯一死亡归属/完整SSE闭合后才下一轮；无候选、损血/半血、未知结算、计时或资产异常即停止并正常收束。有限寻197需新增显式导航授权，不能在零move战斗预算里暗增move。

## 检查与边界

`check02.log`：actual925末态/已完成任务核同，两份历史197完整before→after双2600直接重算通过。`check01.log` 保留首次脚本误用label/name而原steps键为step的StopIteration；修正只读取键，原件不改。这不是现场回放或新的全资产独审。

新023当前实体、路线安全/当次B0或B1、当前奖励/生命与成长、SP4/5、下一真实技能8分配均未验证。全局活动宠生命回退债不关闭。任务到此停止，不扩NPC/地图/奖励研究，不产执行驱动。
