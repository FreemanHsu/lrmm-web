# T1240 · 9003 / 1027 下一依赖有限核对

**9003 是有原机制依据的下一候选，当前还不能直接发送。** 815 历史唯一普通无时效9003处于共鸣24阶，原1027可将合法1..24阶固定加1；当前网关9003穿脱provider和1027能力均未闭合。无需也不得把已25阶9004降阶。此次只读原静态成员、既有源和已验815报告，零网络/SQL/凭据/服务/实际游戏操作；只写var/t1240。

## 原9003与历史完整资产

`evidence.json`保存原s_item唯一50字段行（49数值+名称）、准确MYD offset/长度/原字节/行SHA、客户端完整行、原源和逐窗SHA；没有借9004行或虚构offset。只读取已允许的s_item.frm/MYD两个静态成员，整体SHA与既有1707基线一致，没有读取账号/存档表。

|字段|9003原值|
|---|---|
|名称|驱逐舰头盔；原客户端与服务端名称相同|
|type/maxCnt|1 / 0，非堆叠装备|
|require_level/type/value|140 / 0 / 0|
|equip_type|14；不是9004的23|
|equip_part0/1/2|2 / 0 / 0|
|block_part0/1|2 / 0|
|duration/duration_type|0 / 0|
|restrict_type|2，普通不交换；无restrict5特殊覆盖|
|ech_type6/ech_typenum6/ech_x6|0 / 0 / 0|
|type0 equip_able|201318434 = 0x0bffe022；bit14为1|

原ech0为7/20/125、kind10，其余ech与speed列为0；这不是“零附加装备”。原客户端价格300000000，服务端price500000000，客户端说明列亦不替代服务器实际属性。价格不属于本次穿脱/1027准入所需字段；不增采购，不据文字硬算加成。完整49字段已保留便于区分原事实。

实际815 `synergy_recovered`，原report SHA `1cc49355b9f2d6320d62a530879e3297c619e76439f5a634e94812fb79348874`：

```json
{"slot":2,"item":9003,"count":1,"option":8,"option_level":10,"duration":0,"synergy":194,"synergy_level":24}
```

在完整pocket+equipment中9003恰一条；主人arlen1707/type0/Lv200。同一快照袋13为普通1027×87，option/option_level/duration/synergy/synergy_level全0。历史首空袋21只是本地构造示例，未来必须动态fresh重算。`option_level=10`与`synergy_level=24`分离；所谓普通仅指duration0/count1及可信配置路径，不表示实例option为0。报告原failed不改，815已由T1235独立验收自然BD恢复边界；本任务不重新认证或宣称新鲜在线状态。

## 原普通穿脱与1027资格

重核T385的8个原二进制窗口，以及T1233的12个原窗口（4份完整源SHA也一致），准确范围见evidence.json。普通88由服务器080e0380→080bca90，候选槽由装备配置决定；mask/等级/require条件在080bcb4e..080bcb8d。原客户端004818c0..004818f3扫描三个普通候选首空。9003只有槽2，140级/type0匹配；目前占用的是它自己，必须先正常脱下后才能正常穿回，不能自动交换。

89仅装备槽，无目标袋字段；服务器080b3548..080b3593先AddMyPocketItem首空成功再脱下。普通次序保持85→BC03→自己的8B；穿回85→BC03→自己的8A。附加/共鸣及宠物刷新边界仍沿T385，不能因换槽2删掉保护或凭三包断言所有宠物效果完成。

1027沿T1233：材料type4/equip7/restrict326含bit6，C3 `00 targetPocket sourcePocket`；目标必须在背包且配置type1、三个equip_part均0或≤10。9003的[2,0,0]符合。原升级函数不再对目标要求装备等级、hero mask或aux全0；这些仍属于脱下/穿回及产品受限准入。目标当前共鸣L1..24，1027正参数10000跳过随机分支并+1/result0；L0→5，L≥25→6。9003的option8/10和synergy194并不违反该原函数条件。

正常输出为C4 00 02 target→源85减1→目标85仅synergy_level+1。先改目标再删材料的非原子边界与1018相同，必须完整三证；result2对1027是矛盾，partial/unknown不重发、不穿回续做、不以恢复补ACK。没有1027实际成功/当前配置实测结论。

## 现实现复用及最少当前配置

`gateway/equipment_intent.py:39`明确普通槽1..10；`equipment.py`codec和8A/8B解析也携真实槽，不固定6。check.py用815完整库存构造真实EquipmentIntent：槽2脱下payload8902、合成移位后穿回payload881502，完整八字段保留；只验证纯构造，不冒充成功原包或session已授权。

`tests/browser/test_equipment_enchant_live.py:694`的wear_raw在703/738两处固定slot6，源于旧5910/9004项链流程，不是协议限制。现Synergy流程与资产helper也固定9004/槽6。因此不能只把material1018改1027便直接运行，也不能只改wear_raw一处。下一批应在既有流程显式选择独立1027/9003配置，窄化扩展wear_raw真实槽参数或内部确定槽并复用同一EquipmentIntent/包重放；旧默认6及1018保持。共享锁、取消/确认、完整原包、恢复、退出沿旧框架，不造第二套驱动。

当前gateway/equipment_profiles.py只提供5910/6162/9004，equipment_session.py的ITEMS也只这三件；仅加profile函数不会公布能力。Session已按provider候选槽/blocked/等级/mask检查并在锁内重核，可复用正常/API。1027现模型/UI能力也要独立profile按T1233扩展，不能借1018随机开关或绕过session。

最少查询合同建议见`configuration-fields.json`（仅设计，无SQL执行）：

1. 1027沿T1216/T1221惯例核完整49数值+s_item唯一count=1+effect_count=0，共51值。T1233已归档完整原期望。原1018核同不覆盖1027。
2. 9003仅核既有equipment provider所需18列+唯一item_count=1，不需要为了本次资格扩大到价格/全effect公式/其它装备。精确18列和原预期均列入JSON。ech6三项仍必须核，不能以ech0非零自行拒或擅自放宽。
3. type0的type/equip_able可复用T387已验provider证据，但这不是本次fresh配置核同。若root把下一次查询声明为完整“当前穿回准入”，建议同一固定查询追加type0两列+唯一hero_count=1；值仍0/201318434，成本一固定行，不读其它type。无需再查9004/9002/9005。

结构按固定身份marker或明确分支解析，真int/u32、NULL(-1)/bool/浮点/字符串/负值/重复/缺/额外行一律拒；每个唯一分支LIMIT2并有同条件有界count，effect按1027固定身份核总数。排序只能按idx/type，不能靠返回顺序认身份，不接受报告插SQL值。若整合成单条固定UNION，可统一padding；沿原受控owned_console_query执行，禁止任意item参数。名称取原双源作为展示，无需为中文名称增加当前SQL字段。

root当前单SELECT保存与本任务无关，不应被这个设计插入或重试。未来先独立配置核同/源码冻结，后fresh完整资产与八宠/九timer/owner预算effects及位置保护；再决定正常脱9003→唯一1027→完整结果→必要正常穿回→硬刷新/一次完成后恢复/正常退出/所选保存。精确实际字段以fresh为准；仍不声称Windows、SQL保存、活跃宠效果债或新成功样本已验。

检查命令 `python3 -B var/t1240/check.py`：首轮通过，日志check-01.log；无失败日志可保存。source及产物SHA见sha256.json。有限依赖核对完成，停止。
