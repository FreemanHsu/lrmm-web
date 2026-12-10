# T1161 · 固定876当前配置核查模式

基线 `64defce1`，独立树 `t1161/lrmm-web`。按[T1158](T1158-refined-attack-shared-contract.md)只扩展既有 `tools/check_enchant_configuration.py`、新增有限单测和本文；独占证据在`var/t1161`。本批没有执行真实main、读取setup-doc/凭据、网络、SQL、浏览器、服务或游戏操作；root须另持操作权并fresh确认offline后才可实际核查。

## 行为与固定来源

新增布尔开关`--material876`。不带开关仍为原875/201/5910查询，原49数值字段、54列输出、末五`1,1,3,1,0`、默认六条source路径和report键不变。默认QUERY SHA256仍为`87245c6e1db72caf5f617a3b31bd64cff6b7212fd3ebe875331bb5401e00f407`；只因工具自身代码更新，其文件hash自然改变。

`configuration(*,material876=False)`保持默认纯常量，显式True时才读取固定归档`docs/evidence/t1157-refined-attack-source/source-evidence03.json`，读取bytes立即核SHA256 `9e46a694145d36d3887c8a5b9e7590633692cf1ace17b574c9a1f997f53929a7`，然后解析完整原201/876/5910三行，49个数值字段顺序须与原FIELDS一致；原effect876全行的数字列严格为876/3/1/1。缺失或改动原证直接拒绝，不回退875、不替代当前配置。

新SELECT仅将原模板中的固定effect条件875改876、物品集合改`(201,876,5910)`，没有接受任意物品ID、SQL或查询参数的接口。仍仅访问`S_Data.s_item`及`S_Data.s_ItemEffectiveData`，49个`COALESCE(i.field,-1)`、每项item_count、effect876_count/type/sub_type/value，共54列；`ORDER BY i.idx LIMIT 4`保留。末五期望全部为`1,1,3,1,1`。未查询name、账号、存档、库存、NPC商品或概率表。

分类以idx归并，不依赖数据库文本排序；每行必须完整54个真int，三唯一ID和每个原值精确相同。重复/缺行/第四行溢出、NULL哨兵-1、bool/float/string、重复或缺少item/effect、错误效果值均拒绝。返回行不做数值强制转换。沿用唯一`owned_console_query.run_fixed_query`、现credentials loader、单query allowlist和console_logout严格True，源hash前后漂移也不能complete；异常只输出类型，不记录异常消息或凭据。

新模式的source闭包保留默认六条（新模式import仍读取旧875归档，不能漏掉），再追加T1157 source03、checks01、T1157文档、T1158合同、新单测和本任务。`var/t1161/query876.sql`、`expected876.json`可直接审阅固定模板和完整期望；不是实际SQL执行结果。

## 离线验证与交付

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_refined_attack_configuration.py' -v`

`var/t1161/unit-01.log`：9项首轮通过，无失败被隐藏或覆盖。涵盖固定3×54期望与checks01完整一致、只读SQL作用域/54投影/LIMIT4、六种行排序、缺/重/额外行、每个字段真类型/完整原值、default875兼容、optional源缺失/改动与lazy import、显式flag、单次所选query allowlist、logout真类型、源漂移和异常脱敏。

所有main调用仅发生在单测的纯内存环境：parse_args、load_credentials、run_fixed_query、subprocess和输出对象均mock，setup路径不读取，未连接console或数据库。默认修改前常量保存在`default-before.json`；交付时`default-compatibility.json`复核原QUERY/字段/完整期望一致。只核静态模板，不把它称为当前服务器配置核同。

已读T1158全文、T1157原完整数字行/effect/来源与checks01/说明、CURRENT/CONTRACTS有效项、FEATURES双队列/E12；适用`/Users/jun/.codex/AGENTS.md`为空。原170候选匹配失败仍在T1157归档，本批未重做原表研究或改写旧证据。

有限提交后停止待根审。root后续实际必须选择显式876模式和fresh direct-var输出，核当前三行真实结果、console logout及source稳定；本任务不授权加载新能力、取得目标、施用、收益或保存结论。
