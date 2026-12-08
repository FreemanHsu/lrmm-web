# T690 · 普通即时HP/MP家族的购买生成候选

状态：**十项静态购买生成候选已交付，未启用生产provider，新增九项购买full22当前服核验待root**。共同基线 `b5ece4b9ffdb9b7972349be571581815e4f842c0`，隔离分支 `codex/t690-ordinary-purchase-family`。只离线读固定原表/原ZoneServer及仓库证据；无实服、API、SQL执行、Chrome、凭据、进程、共享缓存或原目录修改。

本任务服务下一玩家闭环：现有地图正常商人入口→当次目录购买普通MP药→现有use-stat→恢复与保存核对。T550/T552已有商人90目录slot15/resource3705/base5000的历史证据直接复用，不再调查如何开店；实际购买仍必须fresh9C，历史slot/价不能直接变成请求。原3704购买/使用和806生成可靠证据保留，不重新验收。

## 完整有限候选

从T683已核十项范围读取原 `s_item.MYD` 固定50列摘录，再一次提取T542的完整22购买字段。十项全部 `type2/maxCnt999`，下列17字段均为**已读的0**：`require_level/type/value`、`equip_type`、`equip_part0/1/2`、`block_part0/1`、`duration/duration_type`、`make_synergy_type/level`、`roll_spell_idx/level`、`rarity/barter_price`。没有把缺失字段补成0。

|ID|原表price|restrict_type|s_item.MYD字节偏移|
|---|---:|---:|---:|
|3704|10000|262|202643|
|3705|10000|262|202779|
|8101|2000|262|418791|
|8127|0|1|422170|
|8143|0|0|424115|
|8144|0|0|424243|
|8205|0|1|431754|
|8344|200|14|450702|
|8345|2000|14|450835|
|9391|20000|10|596639|

十项可共用 `ordinary-zero-v1` 的生成规则。price/restrict保留原值，不能据restrict非零禁止购买；也不能将type2物品配置与目录kind2混同。四项原价0仍是生成候选，当前零售价门禁保留；不保证任何一项出现在商店、当前可买或当前售价。只核这十项，不扫描更多物品。

## 原生成分支与精确来源

复用T091/T542/T548原结论，归档五个与本族有关的机器码窗口及对应反汇编：

- `080c9afe–080c9b2c`：数量1..有效maxCnt，当前目录kind2进入普通购买；maxCnt0按1，本族999。
- `080c9b89–080c9be3`：普通目录调用BuyItem，两个option参数0。
- `080c8552–080c85c9`：新40B物品结构先清零、设置ID、调用 `GAME_ITEM_DATA::MakeNew`；maxCnt非0跳到堆叠数量分支。
- `080c8711–080c871e`：使用本次请求数量，跳过非堆叠option赋值，原清零option保持0。
- `08064dd0–08064eb5`：本族maxCnt非0在 `08064e0f–20` 将serial两word清零；duration_type0避开1/2分钟换算及3/4时效初始化；`08064e38–4e`从配置拷贝两synergy字段，原值均0。非堆叠serial分配、非零时效/协同等不同规则不能偷换成普通零记录。

原表资格、roll、rarity、barter的非零情况均留下不同规则待审原因；本报告不声称它们各自都是随机开关。type60及其它未经审核类型、不同堆叠/装备/要求/时效/生成字段全部排除本候选家族。已有AddMyPocketItem首个能容整笔的同ID堆/首空及85+BE双证由现有模型负责，不重复研究。普通85没有serial，不能据其证明持久化。

唯一窄归档：`docs/evidence/t690-ordinary-purchase-family.json`，SHA256 `945df8f92093508e0ea42d0e0136bb47e3f8720b645117b217d329a7df95206b`。含十行完整原字节/偏移/rowSHA、50列原schema、每项完整22配置、五窗机器码/反汇编和所有输入SHA；不含账号或现服内容。

- ZoneServer：`5746dc0f1a82ea4fc180eb6bc4f95866d9f1741526810cfda0055c8cddcf58bb`
- 原反汇编：`dbe1821a4583aade4e683a6f4bb54a0e67f5abb2d42d6472a5305c8b7d524dea`
- s_item.frm：`33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b`
- s_item.MYD：`73b384eb90c1704b747d7a8d2f3e155f5d43a29cf3f274a0121b43930cd9d348`

工具 `python3 -B tools/research_ordinary_purchase_family.py` 先核以上四输入SHA，再按T683固定偏移读取，仅访问两个白名单静态表。默认原镜像路径及只读reader复用research_hp_item；不会读取账户表或运行配置。输出stdout可与已提交JSON逐字节比较。MYD表示限定原哈希版本的一字节长度串，不是通用MyISAM解析器。没有重新遍历T683的517项或重验效果全集。

## 可导入输出与root一次配置补齐

`gateway/ordinary_purchase_family.py` 的 `profiles()` 返回字符串ID为键的深拷贝，含完整configuration22、generation、expected_new_fields、有效/原maxCount、配置元数据、来源版本/偏移/evidenceSHA。每项默认 `review_status=static_candidate_only`、`current_server_verified_here=False`。3704既有生产审批不被撤销，此false只表示本模块未执行当前服核验。模块不被现有生产provider/API/UI引用，不接受HTTP自定义profile。

`CONFIGURATION_FIELDS` 的顺序为：

```text
idx,type,price,maxCnt,require_level,require_type,require_value,equip_type,
equip_part0,equip_part1,equip_part2,block_part0,block_part1,duration,
duration_type,restrict_type,make_synergy_type,make_synergy_level,
roll_spell_idx,roll_spell_level,rarity,barter_price
```

`tools/research_ordinary_purchase_family.py` 提供两个纯接口，复用root现有console/凭据与退出守卫，**不新增联网执行器**：

- `current_configuration_query()`：一条固定SELECT，各列 `COALESCE(field,-1)`，仅 `S_Data.s_item WHERE idx IN (3704,3705,8101,8127,8143,8144,8205,8344,8345,9391) ORDER BY idx LIMIT 11`。不接收表/列/ID输入，NULL保留−1。
- `compare_current_configuration(rows)`：接十行×22个严格整数，顺序任意；缺/重复/外来ID和非整数/错列形状直接拒绝。返回matches、configuration_by_item、differences及generation_rejections_by_item。保留实际差异，包括−1和越界；不默认修正，不声称正常console退出或当前内存已加载。`generation_rejections`仅作纯静态候选范围说明，不授予生产资格。

T683当前9字段+完整effect只证明本次使用机制配置；对于新增九项仍缺购买的13字段：`price,equip_part0/1/2,block_part0/1,duration,make_synergy_type/level,roll_spell_idx/level,rarity,barter_price`。3704已有T548完整22当前观察，可复用作交叉参照。root一次整族有界只读补齐，正常退出及来源复核后，按差异项分别处理；匹配也只代表当前DB观察，不自动等于进程内存、目录可售或成交验收。

## 验证、欠项和清理

专项命令 `python3 -B -m unittest discover -s tests/unit -p test_ordinary_purchase_family.py -v`：7项通过。覆盖全十项与原完整行22字段一致、来源/机器码哈希、深副本、不同生成规则拒绝、固定查询与缺/重/NULL/类型差异；所有候选可供现有OrdinaryPurchase模型接收。代表3705采用合成85+BE正常双证、本地余额拒绝、同值BE保持pending直至unconfirmed。零价仍本地拒绝。合成正价目录只是模型兼容测试，不能证明任何真实目录存在；拒绝是本地校验，不是实服拒绝。

当前未执行真实购买、MP使用、随机结果、拒绝、断线、重登或SQL保存核对。root下一实际闭环按当次真实目录购买3705→use-stat源85/主人MP BD→必要恢复/保存，并守护非目标资产。不同规则、非100税、零价和多行仍为原验收欠项，不让本离线候选替代实测。

没有仅留在var的必要产物；原行、机器码和可重跑工具全部已提交，**var归档需求为无**。任务完成后停工，无子进程/实服/缓存待处理。root验收集成后按每里程碑规则清理本工作树/临时分支；共享CURRENT/FEATURES及生产启用由root统一处理。

## root当前配置与接入
39f6295→8b98144集成。root复用check_ordinary_consumables_data.py的purchase-family模式，仅一条固定full22 SELECT核十项，全部字段与原表一致、console正常退出，lease released；evidence/t690-current-config-01.json含指纹及原结果。原806/3704生产profile保留，其余九项通过独立当前配置证据加入生产provider，正常目录UI按fresh9C/报价/税/容量判可买，零价门禁保留。候选纯函数仍标静态，不能独立授予资格。root provider7/候选7/购买session8以及shopUI48组通过，均不冒充真实购买。完整默认106b6d0先前5608+JS通过，不包含本次候选接入；本次按有限增量验相关检查。下一步代表MP一次正常购买→使用→恢复，真实双账号依然单独等外部输入。
