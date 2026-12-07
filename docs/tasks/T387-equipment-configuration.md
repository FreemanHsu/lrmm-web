# T387 · 三件普通装备与 type0 当前配置固定查询

2026-12-07；分派基线1e8b8fa。仅新增本文件、`tools/check_equipment_configuration.py`及`tests/unit/test_equipment_configuration.py`，主库文件独占，无worktree，无提交，不改生产或共享helper。子agent仅离线实现和测试；未访问网络、18800、SQL、凭据、进程或实服。root持唯一实际操作权。

## 固定查询与精确预期

单条固定只读UNION ALL只访问`S_Data.s_item WHERE idx IN (5910,6162,9004)`以及`S_Data.s_hero WHERE type=0`。无任意SQL、物品或角色type参数。物品仅18列：`idx,type,maxCnt,require_level,require_type,require_value,equip_type,equip_part0,equip_part1,equip_part2,block_part0,block_part1,duration,duration_type,restrict_type,ech_type6,ech_typenum6,ech_x6`；hero仅`type,equip_able`。

列名本轮只读原镜像`/Users/jun/Documents/lrmm/server-test/run/root-read.raw`的静态FRM核实：`s_item.frm` SHA256 `33e625c187bc0cdd9537e185167d1ab72190500f4d0c1c1ef7cdd7fa2b89e06b`，沿RawExt固定静态成员；`s_hero.frm` SHA256 `2c81810fd640807de1083cef12ac4911796b9c85fbe1bbded162fd83e83f8322`，沿Ext3Snapshot只读该成员，零基列0/type、29/equip_able。没有查询schema或新transport。

预期复用T385，并定点复核原MYD三行（偏移/行SHA同T385，不重新调查协议）：

|字段|5910|6162|9004|
|---|---:|---:|---:|
|require_level|5|102|140|
|type / maxCnt|1 / 0|1 / 0|1 / 0|
|require_type / require_value|0 / 0|0 / 0|0 / 0|
|equip_type|23|23|23|
|equip_part0,1,2|6,0,0|6,0,0|6,0,0|
|block_part0,1|6,0|6,0|6,0|
|duration / duration_type|0 / 0|0 / 0|0 / 0|
|restrict_type|2|2|2|
|ech_type6 / ech_typenum6 / ech_x6|0 / 0 / 0|0 / 0 / 0|0 / 0 / 0|

type0预期`equip_able=201318434 (0x0bffe022)`。9004其它效果列与实例option/synergy不在本次查询内；ech6全0绝不等同9004全部附加为0。

每行固定19个严格整数/u32，不接受bool、浮点、字符串、负值、NULL或超过u32；不截断为原内存窄字段。每列COALESCE(NULL,-1)，NULL导致拒绝。items LIMIT4、hero LIMIT2，各额外一行发现重复；另有相同条件及相同LIMIT的有界COUNT，必须精确3/1，避免旧numeric filter丢掉异常行而误通过。有效返回必须恰五行（3物品+1hero+1counts）、marker和padding精确、身份全集唯一；缺、多、重复、无值都拒绝。各分支不承诺原子快照。

报告`configuration`保留实际`items`（按idx排序）及`hero`，附`matches_static_expectation`和逐字段`differences={record,field,expected,actual}`。合法u32差异仍为`configuration_observed`，并明确matches=false；不改值、不伪造passed，也不把观察成功当准许穿戴。异常范围/结构为failed并保留退出诊断。实际差异由root审查后决定实现profile。

## 执行与冻结边界

沿T378的适配器、CLI和三次离线/source守卫原样结构；直接复用`check_starter_reward_save.REMOTE`及其受控console、192字节确认分片、密码关回显输入、诊断白名单和退出规则。固定一次登录/一次查询，无重试。已有shell拒绝且不退出别人的shell；未知提示/超时不盲发exit。凭据仅既有loader内存和SSH stdin，不进argv、stdout、报告或错误。finally清空凭据并新核offline。

离线`--help`或唯一`--print-source-digest`不读凭据、不联网。实际执行所需参数全部如下；只有root在fresh GET后才能填当下状态运行：

```text
--exclusive-root-lease --execute-fixed-query
--gateway-pid <当前自有PID>
--source-commit <40位主库SHA> --loaded-source-commit <40位loaded SHA>
--source-digest <本工具离线64位摘要>
--expected-offline-epoch <fresh值> --expected-close-epoch <fresh值> --expected-retry <fresh值>
--setup-doc <明确既有文档路径> --output <全新var/*.json路径>
```

分派历史为PID72437、loaded c5500996fa3e8d2dbda6eb8b9df4f61cd5fe55ad、offline48/retry0/close47完整、zone0；这些不是本工具当前实测。PID/source/loaded仅root attestation，不伪称进程核验。取凭据前、console前及结束后均核离线计数/三连接complete/world=null/not connected/not ready和来源摘要。

source_fingerprints固定本三文件及既有`check_starter_reward_save.py`、`check_created_character_save.py`、`check_inventory_save.py`、`check_creation_slot.py`、`run_revive_math_probe.py`、`starter_reward_save_model.py`。输出独占新建、不覆盖旧报告；root应在集成及本任务单最终修改后重新读取摘要。

报告永久保留`runtime_loaded_verified/live_service_verified/equipment_transaction_verified/packet_success_verified/persistence_verified=false`。仅当前数据库静态配置观察，不证明运行中内存版本、任何88/89成功包、角色资格、属性效果、存档或重登。

## 离线验证与交付

专属测试沿已有fake socket/time覆盖实际差异保留、独立合成预期、每字段u32端点/异常、NULL/缺漏/重复/多行/计数/marker/padding、固定只读SQL、任意SQL/物品参数和混合digest拒绝、来源冻结、凭据清空、stdin/timeout脱敏、已有shell拒绝及正常/SQL错误退出。合成测试不执行真实console、SQL或HTTP。

执行`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_equipment_configuration.py`：最终11 tests / 0.151s，OK。首轮9项通过后补充异常回复及后两次守卫漂移覆盖，最终无失败。真实离线`--help`退出0；仅`--execute-fixed-query`缺配置、`--print-source-digest --expected-retry 0`混合模式均退出1且只输出固定preflight_failed；摘要入口由专属测试及最终CLI核过64位格式。这些是离线CLI检查，不是实服运行次数。

已交付并停写，由root审查、集成及唯一实际执行。没有生产改动，未执行全套生产回归或真实查询。无独立分支/worktree可清理。
