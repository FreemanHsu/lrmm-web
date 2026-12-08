# T811 · 311 随机附加属性有限实服驱动

2026-12-09。root分派基线d14fbc6；root并行接NPC77资源及T808零价补丁86fc0a8。代理仅改现有 `tests/browser/test_equipment_enchant_live.py` 和本任务记录，无新驱动/工作树/提交，无API、游戏、SQL、Chrome、进程、配置缓存、网络或凭据访问。root审阅冻结后独占实服执行。

已读CURRENT、CONTRACTS顶部、T804机制与零价原证、T806集成、T800任务与既有驱动、共享`live_owned_session`及相关生产协议/UI。沿原`Flow`、`OwnedSession`、完整资产提取、单次精确POST、源指纹、导航、原包保存和正常退出；默认不带`--material311`仍为T800 875流程，取款与旧报价边界只属于默认模式。公共完成态恢复代码抽为`recover()`，没有新增重发路径。

## 有限执行顺序

1. 正常选自有slot2 `1707120702`，以当次fresh057完整快照建立资产及携带金币前像。既有201槽12必须精确为普通记录加option1/level1，受每步完整资产相等核对保护，不可当新目标。311必须原先不存在，至少七空槽容纳最多六件新201和一堆311；其他现存201允许共存，不被挑作目标。六口袋宠、无装备、所有技能/任务/44/合成技巧及全部稳定解码资产沿原核对，主人MP只允许有界自然恢复。
2. 先到NPC33取本次9C，唯一201/kind2、tax100、单价必须精确2500；差价立即停。核当次携带GP至少15000，不足报阻塞，绝不自动开银行/取款。历史GP783712只作背景，不用来填余额。
3. 到NPC77 `[155,50]`只是导航提示，必须实际唯一实体/完整权威路径在服务范围。正常商店取本次9C，唯一311/kind2、tax100、单价0、有效精确能力才可继续；原“还没开门”文案和静态sale均不证明营业。真实9C全文由原解析器核对快照目录，按本次offset/epoch归档。
4. 重开NPC77目录核完整行/价/税相同，一次正常购买311×6。现有ordinary堆叠上限999和单行quantity允许这一语义，不能因零价跳过数量、空间或收据。预览取消零POST/零游戏命令，再确认单9D；必须新增311×6实际85及同值BE、同UUID confirmed收据，完整其他资产和GP不变。
5. 最多六次独立试验。每次完整前像核对，正常重开NPC33核原报价/完整行仍同，单买新201×1，精确85+扣2500的BE后才接新目标。从正常背包选择当前311完整余量与此次新201，预览明确随机失败可永久销毁且仍消耗材料，取消零POST，再以全新UUID确认唯一C3。
6. 每次只有实际材料85、对应C4分支、实际目标85三证齐全且完整资产匹配才继续：1目标option1/level1；2目标完整原样但材料减1；3仅201消失且材料减1，允许C4前目标空85及重复清空。分支2可进入下一独立新201试验；不复用旧目标或request_id。分支0/未决/冲突/缺证/异常余额/源漂移立即停，不重发、不补偿。
7. 三种分支已取得则提前结束，否则第六次后结束。剩余311保留，未销毁的新201也保留。报告分别记录observed/missing分支及停止理由，`fully_accepted=False`，不把缺样说成完整随机验收。每步完整state、账本、预览/结果截图、UUID收据和原包均保留。
8. 全部已完成操作确认后只恢复一次，核新会话仅64/69；正常退出、同角色重登再核64/69和完整资产，然后正常logout。不开银行；每阶段仅核fresh携带GP=初值−已确认201购买累计。4196989900只作为T800已核历史仓库引用，明确`freshly_observed=False`，不声称新实测总财富或新银行核验；root必要时一次选定SQL核保存。

## 次数与停止边界

|请求|最大次数|
|---|---:|
|login/select/logout|各2（异常仅正常清理当前自有连接）|
|shop/open、close|各9：两次初目录、一次311购买目录、六次201购买目录|
|move|108：每段最多12，沿既有真实导航|
|shop/buy|7：一次311×6及最多六次201×1|
|inventory/enchant|6，三分支齐全可提前停止|
|resync|1，仅完成态|
|storage/*|0|

沿原全流程900秒边界，所有写仍由OwnedSession一次性arm与UUID唯一性检查；每次确认前完整源和资产核对，源文件变化拒绝后续动作。未知结果只能停止并正常退出。NPC77未达/无当前有效目录且尚无购买时，保存完整资产不变核与`stopped_before_material_acquisition_requires_root_review`分类，不将服务不可用自动称产品缺陷；最终实际原因及原包由root审。

## 参数、检查和交付

root离线检查：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_equipment_enchant_live.py --self-check
PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_equipment_enchant_live.py --self-check --material311
```

第二条同时保留旧875纯检查，新增当次精确价/税/唯一行反例、9C解码、311×6零价BE不能单证确认、三随机分支/材料减量/失败原样85/提前删除85/缺目标85/缺C4检查。合成内存包只用于显式self-check，不进入实服或证明随机结果。

root审后实服命令（独占网关/租约由root登记，输出目录必须未存在）：

```sh
PYTHONDONTWRITEBYTECODE=1 python3 tests/browser/test_equipment_enchant_live.py --execute --material311 --gateway-pid <root-owned-pid> --output var/t811-random-enchant-actual01
```

源SHA覆盖现有生产/驱动/helper与T804两份归档证据、本记录；整段原包另保存SHA256。观察完成标记为`observed_random_confirmed_requires_root_asset_review`，不替代root资产/截图/原包/所选保存审查；真实拒绝、罕见切点、5910、319、其它配方及Windows保持欠项。

代理验证边界：仅静态核对与AST，不执行self-check、浏览器或实服。AST语法、Flow/RandomFlow存在及唯一公共recover结构通过；`git diff --check`通过。静态核查已修正成功反馈断言为实际UI中的“添加目标附加属性”，未修改生产文案；result3原两次空目标85允许并保留，新增纯检查反例待root运行。代理已交付并停止，无提交，无必要var产物或临时工作树待清理。

root actual01执行结果（源dcbab4d）：真实NPC77 9C报价0，正常311×6一次取得；五次新201购买各2500，原C4结果依次1/2/2/2/3，三类样本齐全提前结束。剩311槽13×1，旧201槽12保持，新增槽14强化1/1、15/16/17普通，18已销毁；GP771212，057/[110,81]。424动作→425完成态恢复→426退出→427重登→428正常退出；未开银行/取款，当前独审和所选SQL待。root目检实际失败保留/销毁全页面：明确材料消耗和装备结果，正常商店/背包可操作；无Windows对照。原包及35截图/完整报告归档t811-random-enchant-actual01，不能以随机样本估计概率。
