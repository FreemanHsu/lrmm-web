# T1070 · 来源宠召回 MP 上限夹值（只读研究）

结论：744这笔普通召回的源BC把MP/maxMP从295/295改为211/211，与原1707的**撤除主人出战效果→重算上限→发送BC前夹写当前MP**明确机制相符。不是由网页修改HPMP，不是无收据推断，也不把跨入图保存债务宣称解决。原actual01保持failed；本次只读原件、原ELF/反汇编与客户端item.sct，未连接网络/DB、读运行内存、改代码/主库/缓存或操作进程。

## 原件与独立重放

- main `var/t1068-preparation01/report.json` SHA256 `4b73e80bc340911aa827550bdd3fe750955a3ea88c0de2c2998f15a0f76c988d`。
- main `packets.ndjson` SHA256 `c4b8316ae58460028d4b38d3eba89c815d6ff465db2c208b5b0fe7adc41355c7`。
- 唯一正常8C请求绑定744/source0 generation1/resource543；来源完整expected_source与发送前完整快照相同。依现preparation_lifecycle及PetRecall逐包独立重放：BC0→53/0→8E/0/0→完整67/pocket0，纯模型confirmed，全部八宠最终原projection精确匹配。源14stats仅index11、13变化；HP13086及其余12项不变，非源七宠完整对象精确不变；三3709 duration35049→35046，与原8E/67一致。原报告因准备组件不允许MP下降而failed，未改其结果。
- `source-review.json`保存两完整快照、冻结请求、五条发送后原RX（含普通78）、四条原生命周期逐步结果、完整目的raw/hash、14个原机器码/反汇编窗口与大小/SHA。

## 决定性原地址与字段

`B=XBATTLE_HENCH=Hero+0x214+slot*0x554`，`H=B+4`。BC的stats自B+0x62=H+0x5e序列化，因此stats[4]=H+0x66，当前MP=H+0x74=B+0x78，maxMP=H+0x78=B+0x7c。必须区分B/H基址。

|原窗口|已核机制|
|---|---|
|`080abc08`、`080abc46`、`080abc58`|Make_BattleHenchToCore先BattleOffHench，再复制完整H/0x4ac到口袋，再RemoveMyBattleHench产生53；之后8E/完整67。|
|`080ab620–080ab74d`|准备41项GetEffectDefaultValue数组；080ab700清源synergy标记，080ab70d调用XBATTLE.Refresh，080ab730调用RefreshEffectOfHench传入默认数组，080ab748调用SendRefreshSTS。|
|`08099885–080998a9`|XBATTLE.Refresh明确调用XHENCH_INFO.Refresh(false,false)。|
|`08098eb9/08098ecf`|清的是H+0x76/+0x78两上限，不是当前HP/MP。|
|`08099642–08099666`|`maxMP = LimitWord(accumulated_maxMP, u16(stats[4]+10))`；基础空装备情形accumulator为0。不是所有宠普遍“无条件stat4+10”：装备可累加flat值，后续效果仍可能乘百分比。|
|`080958f0–080959a3`|将默认主人效果数组复制到H+0x384，重新合并自身效果H+0x332及主人效果，结果在H+0x3d6。effect27对应H+0x40c。|
|`0806b0c0`、表`0812aff4`|effect27的default跳至0806b0d6，返回100。|
|`0806b040`、表`0812af50`|effect27合并跳至0806b060，百分比用`own + hero - 100`（有非负/短整数边界）。|
|`080a2c3f–080a2c71`|上限乘合并后的effect27/100，以x87向零截断并夹到65535；常量08127bc0字节0000c842为float100。|
|`08092ba9–08092bb7`|`if MP > maxMP: MP=maxMP`，**修改对象原值后**构建BC；紧前同样独立夹HP。|

对于本源：stats[4]=201，基础211；主人equipment7/8各9002。原客户端 `item.sct` 的9002说明明确“宠物MP20%增加”，按原百分比合并为140%，`trunc(211×140/100)=295`。撤除主人效果为100%，新max211，BC发送前MP=`min(295,211)=211`，与实际精确相符。source synergy原本0，本次不需要归因为撤掉source自身机械种族协同。

原item.sct中的3709说明仅“装备时经验值提升10%”；它不是本次40%MP来源。三3709的时效仍按原8E/67单独观察，不能以本MP解释忽略装备变化。9005说明是宠物HP增加17%，但本次maxHP65535/HP13086均不变，没有因此放开HP下降。

## 三实际源和根提议的窄门

744剩余source1/resource2035、source2/resource2034均variant0、三个开放装备槽、equipment全0，synergy1。源基础重算通用函数仍相同；撤协同后stats[4]可能改变，所以必须看**新BC的stats[4]**，不能从当前564预设新maxMP，也不能保证其HP不下降或随后成功。

根提议可作为保守的有限适配：只在当前正在召回的同epoch/同代源的**BC**、完整已审profile（543/3×3709，或2035/2034/3×0）且仍处于53之前，允许MP下降仅当：

```
newMP == min(immediately_previous_MP, newMaxMP)
newMaxMP < immediately_previous_maxMP
newMaxMP == newBC.stats[4] + 10
0 <= newBC.stats[4] <= 65525
HP不下降；所有值有界；完整PetRecall/53/8E/67不变
```

这是对已核原机制的保守子集，不是所有装备/效果的通用公式。紧邻BC的old来自纯生命周期前像，不能用可能过早的fresh生命值。非source、BD、跨entry、HP下降、MP任意下降或max不匹配仍拒绝；来源BC若有其它合法重算字段，仍由完整原模型和全资产规则约束。仅作研究建议，本T1070没有实施。

## 证据强度与保留限制

本次原ELF与ASM完整SHA分别为 `5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`、`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`，实际读取main的 `var/research-sources/`，与T270/T874原pins一致。历史临时ASM路径已不存在，没有假称该路径仍可读。原item.sct SHA `57e56750964343f71968dc6ad648c1bef306490dbfcc686a1aaea0ce9896d323`，只解码指定3709/9002/9005行。

没有重查当前server s_item参数、运行调用栈或内存；客户端说明和实际295/211与原代码吻合，不等于运行时逐条指令跟踪。root另持有运行绑定。本次说明的已确认召回转换，与T874/T1052重登入图阶段发生的活动宠MP回退是不同证据边界；`persistence_verified=false`。后续只能新fresh处理实际尚active的1/2，不恢复或重演0，不将actual01改成通过。

可复现：`python3 -B var/t1070-recall-source-review/review.py`。实际完成5源SHA、14机器码窗口、744纯模型confirmed、原status failed及所有输入读前读后SHA不变；输出仅本目录。首次错误路径/宽搜索无结论处已通过上述固定路径与精确窗口核实。
