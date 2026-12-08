# T819 · 5910 option1/level1 穿脱与属性有限确认

2026-12-09；主库只读基线 `5374f10c260b0e6878aac05eeef2e20a67a6f059`。root实服114期间独占操作权。本任务只写本文件与 `var/t819-review/`；没有生产修改、提交、worktree、网络/API/SQL/Chrome/凭据/进程/配置/缓存/游戏操作。

**结论：5910附加1/1已经能沿现有装备API、完整记录意图、权威BC及正常页面穿脱，无需新增profile、协议、状态字段或重复实现。尚未进行5910附加后真实穿脱/恢复验收。** 当前“普通profile”限定无时效、非堆叠及静态装备限制，不是要求option=0；CONTRACTS已明确option/synergy完整保留。201对type0的不可穿限制不适用于5910，但不能据此扩大201或其它装备的权限。

## 原限制及完整记录

复用已读CURRENT、CONTRACTS装备/T806、T035 protocol/delivery/research、T385、T387及T790/T804；不重新调查整表。5910精确静态及已核当前profile：type1/maxCnt0、等级5、require_type/value0、equip_type23、equip_part=[6,0,0]、block_part=[6,0]、duration/type0、restrict2、ech6三字段0。type0 mask201318434允许bit23。option1/level1没有修改这些资格，也无新的穿戴等级或材料要求。

原EquipItem检查源、空目标/blocked、类型、非零候选、角色mask、等级/属性、状态；`080bcbd7`起复制完整GAME_ITEM_DATA到装备，count=1。无option必须0的门禁。无时效脱下`080b34d0..080b359f`用完整原记录AddMyPocketItem并SendEquipOff；maxCnt0首空规则沿T035/T385。源count1、duration0、synergy0/level0、本轮option1/level1完整保留，只有容器slot改变。满包、占位、等级不足等仍按现有门禁，不做自动替换或连续脱穿。

当前生产链：

- `equipment_profiles.profile(5910)`已受T387精确配置供应；无需新增5910 variant或把ordinary改false。
- `EquipmentSession._equipment_selection`校验完整expected_item、count1/duration0及静态profile；没有option0门禁。共享锁/角色/pet/完整资产与实际写前重验继续使用。
- `EquipmentIntent`以完整八字段记录构造后像，保留option1/level1；只按容器更换slot，不丢弃附加或用裸item重新造记录。
- `_equipment_expected_role`及Standalone BC03既有分支完整覆盖14个stats、free_points、budget、hp/max_hp。实际player必须与所收BC精确相符，无本地属性运算。
- `EquipmentUI.validItem`接受完整u8附加；`inspect`可正常穿脱5910；预览已显示“附加1/1”，提交仍完整expected_item。无需新增按钮或API字段。

## wire与确认边界

|动作/包|本轮契约|
|---|---|
|穿上|`88 P 06`；实际顺序源85清空→BC03→自己8A(slot6,完整1/1 record12,appearance)|
|脱下|`89 06`；实际85首空新增完整1/1记录→BC03（可能夹合法宠BC）→自己8B(slot6,reason0)|
|85|源/目标背包权威证；装备侧另为8A/8B，不是86|
|86|原`XHERO::PickupFieldItem`的单字节拾取归属拒绝；不是装备成功或脱下回复，也不是本次强化拒绝。原`080bbe3d..080bbe7f`与现Standalone拾取归约相符|
|BC03|精确33B，`bc 03 + 14*u16 + free_points:u16 + budget:u8`；同值亦合法。新属性必须完整同步，不能凭预期差值确认|

现意图原顺序为85先于自己8A/8B，BC需在装备侧完成前已观察；缺BC、单证、错误actor、意外记录、68全量、reason2/超时按现有unknown/conflict恢复，不自动重发。没有必要为了本次1/1改变已证顺序或扩展确认语义。收据confirmed仅装备资产和角色同步；不自动证明之后全部宠物效果、持久化或旧未决操作。5910无新86需求。

## 属性纠正：不要将石头名称作为命中+1断言

**本版875/311所生成的option1/level1直接增加的是角色`stats[5]`（原GetAPOptVal语义），不是`stats[7]`命中。** 原资源名字“命中石”及说明不是实际服务器公式的替代依据；T790已要求穿戴属性由服务器投影，本记录将实际索引明确。

有限原字节交叉链：

1. `GetOptVal@08064aa0`跳表`0812a1cc[0] = 08064ac4`，测试option bit0；值为 `2*option_level-1`，本轮1/1直接值1。
2. `COptionConvert::Create@0806b307`将optType0映射为stats索引5；`GetSTSIndexByOptType@0806ae50`从该表读取。optType1映射7。
3. `XHERO::Refresh@080b233a..080b23c3`对非零option_level的已装备记录循环GetOptVal及GetSTSIndexByOptType，经LimitWord累加到`hero+0x52+2*index`；随后SendRefreshSTS原28字节stats块进入BC03。
4. 独立`GetHITOptVal@080640d0`测试bit1(option2)，值为level×2；本轮option1不设置bit1，所以直接HIT贡献0。不能用“命中+1/命中+2”验收1/1。

这只是选定1/1在原公式的直接贡献；完整Refresh还有其它合法效果/上限，不能把任意角色最终BC强制写成旧值+1。对无其它同时变化、无饱和值的新低级普通5910试穿，预期重点观察stats[5]；始终保存比较完整14项。Stats数组已足够表达，无新hit_bonus/enchant_bonus字段需要加入。网页原正常成长面板侧重基础属性，不得将未显示某派生数值误报为后端丢包；若未来要展示派生详情，可从既有权威stats单独做显示工作，不阻塞穿脱或重写经济协议。

## 最小后续验收输入

root结束当前实服租约后按队列执行；这里没有取得或操作5910。fresh自有type0角色≥5级、装备6空、背包普通5910完整单件五附加字段原为0，材料875或311按已授权实际获得；缺样本只阻塞此项。沿现C3得到确切option1/level1后，再从fresh背包实际槽P选择穿上，不能对已经1/1的物品重复强化。

1. 完整前像包含P/5910/count1/option1/level1/duration0/synergy0/level0；正常预览/取消零88，然后唯一确认88(P,6)。查实际85清P、自己8A完整记录、BC完整stats及对应收据。保留金币、非目标物品/装备/宠物/技能等经济前后核对；不编造“命中+1”。
2. 正常单次89(6)，服务器首空Q必须由当次前像推导（未必P）；85新增记录与原1/1相等、8B reason0、BC及confirmed。若其它源槽先空，最终位置可以Q，不把移位误判资产损坏。
3. 完成态恢复/正常重登复用共享验证能力，核完整记录1/1及预期容器、完整BC/66 stats，无88/89/C3重放；所选保存字段仍沿既有equipment save的item/count/opt/opt_level/synergy/时效/容器，不新建保存协议。缺拒绝、未决切点等单列欠项，不要求为了这一子范围全重跑历史随机分支。

严格最小生产改点为**零**。若新实测出现差异，按原包定位实际未知点；不能先加新字段、放宽profile、扩大option或重写普通穿脱来制造任务。其它option/等级、时效、201穿戴、全宠物效果和随机失败仍是独立范围。

## 本轮可复验材料及验证等级

- `python -B var/t819-review/probe.py`：固定原ELF/ASM SHA校验、九个原字节/汇编窗口及精确跳表断言；使用现纯意图的合成5910/1/1 `85→BC→8A` 与 `85→BC→8B`均assets_confirmed且stats_observed，脱下首空0保留全部字段；生产5910内部profile与type0 mask通过。
- `node var/t819-review/ui-probe.js`：实际EquipmentUI.inspect对1/1穿/脱均通过，Lv4仍报需要5级，网络调用0。
- 两命令实际exit0；没有真实session/API、在线包、Windows或SQL验证，没有为零生产改动重跑全套检查。
- ELF SHA `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`；ASM SHA `dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`。
- evidence.json SHA `c36a6a1d1683fa67fff0f528204069edfec04e32fa7703316228219190665465`；probe.py SHA `fdbba71a613a577477cc9cbf809bdc602fdcc536676998165d1c2c4fb7c593cd`。
- ui-probe.js SHA `7460554ed5e0378c5b0786d45012ca304815e3f7978fb004390afde64e1c65a3`；ui-evidence.json SHA `e5dccc6b30b0805ad2d30b13bedda65cb47dd7f29e3c33e8376d0a28f5c70725`。

以上四个var文件是本任务独有材料，root里程碑应归档再清理；本任务无分支/worktree，无需删除其它任务成果。已交付并停止，待root有限验收，静态/合成通过不改写真实穿脱验收状态。

## root纠正 · T821完整发送/接收/UI链
T819原内部stats5直接+1的字节结论保留；其将英文GetHITOptVal解释为玩家“命中”并否定原UI命中+1的说法不成立，不能继续引用。T821补核SendRefreshSTS实际用hero+ae/b0覆盖wire7/8，客户端BC03原28B接收及Y控件资源：原命中率显示wire5+wire3，回避率wire6+wire2，wire7/8参与攻击范围。因而option1/level1直接+1至5会参与原命中率；wire7不是“命中值”。待T821原证集成后以完整链/位宽为准，不能从函数名或单段内部字段猜玩家语义。无需更改穿脱权威资产协议。
