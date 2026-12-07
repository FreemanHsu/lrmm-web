# T349 — 单只8115复活卷轴纯确认模型

2026-12-07，主库基线 `b93f9b879cbfc692a2706d7724e4bc612d806efb`。本任务独占新增 `gateway/pet_revive_scroll.py`、`tests/unit/test_pet_revive_scroll.py` 与本文，root负责提交与接线；已交付待主验。无配置/共享缓存/现有公共代码修改，无网络、实服、console、凭据或物品消费。

复用T348最小原规则、T336严格前像/接收序列/生命周期重演和T287真实67历史fixture，按完整可玩功能推进，不扩大NPC/金币研究。只新增纯模型，尚无发送入口或真实使用结果。

## 最终接口

```python
revive_scroll_request(item_slot, pocket_slot) -> bytes
PetReviveScrollIntent(
    request_id, item_slot, pocket_slot, lifecycle, *,
    expected_item, expected_source, inventory, gold, sequence)
intent.payload  # immutable bytes; access neither sends nor grants approval
intent.public()  # isolated, frozen metadata
intent.observe(
    body, before, after, epoch, sequence, *,
    inventory_before, inventory_after, gold_before, gold_after)
intent.finish_unconfirmed()
```

- `lifecycle/before/after` 必须实际 `PetLifecycle`。完整 `expected_source={generation,projection}` 与当前storage1槽匹配，variant1、stats_current、equipment_slots0..3；拒绝retired上下文。满HP合法，无HP增长推断；不构造新67。
- `expected_item` 是与当前源槽精确相同的完整普通8115记录，count1..999，duration/option/option_level/synergy/synergy_level全0。`inventory` 是当前完整公开 `{pocket,equipment}`，严格槽键、全部物品字段与wire整数范围。
- 必需 `gold` 为初始权威u32，`sequence` 不小于生命周期最近接收序号；epoch取自生命周期。所有数值拒绝bool/float/string，request_id按既有1..80字符安全格式。
- 编码固定 `C3 01 pocket_slot item_slot`；源2/目标1为未发送向量 `c3010102`。无NPC、数量、收费或任意物品ID参数。
- `public()` 精确字段：`kind='pet_revive_scroll',request_id,epoch,item_slot,pocket_slot,source_generation,item_count_before,gold_before`。不公开完整源/背包或原包，不含秘密；不随观察修改。

## 确认和异常闭环

`observe`支持实际85/68、已归属本人8A/8B、BE，以及 `PetLifecycle.apply` 所支持的主人生命周期包。适配器负责主人归属、完整快照屏障、当前连接/entry、共享资产锁与请求防重；不能把public 6E直接传入本模型，因其归属状态接口是独立的 `observe_state`，如出现这类无法重演的实际事件应由适配器保守结束并恢复。不得用虚构包或未观察的快照轮询替代真实收包。

实际包先按已有解析器重演，要求与真实before/after完全相符；85/68/装备/BE不能夹带生命周期修改，非背包包不能夹带背包修改。完整前像必须连续，金币每次before等于初始/前次观察且after等于before。生命周期源generation/完整来源变化、隐藏状态间隙、其他物品/装备变动、任何金币变化均冲突。

只有同epoch新序号的目标A4先合法应用，再收到源85精确减一才 `confirmed`。A4从现有 `PetView.revived` 派生，保持origin与generation；源count>1须mode1完整记录、仅count少1，count1须精确 `85 slot 00` 清槽。T348已证mode2不是该消耗路径，即使清槽后像相同也判冲突。反序85不能借后续A4补成成功。满HP、等值BE、等值源85均不替代所缺证据。

68只作为恢复边界：原资产不变则 `unconfirmed`；与冻结资产不同则 `conflict`，绝不补成85消费回执。这是root要求的实际A4→85窄确认范围，不采用T348建议中的可选全量确认扩展。静默/F3提示没有事务归属，不推拒绝或未消费。部分结果、断线/发送不明/超时调用 `finish_unconfirmed()`，终态锁存；后续真实资产仍由适配器独立同步。没有退款、回退、重试或自动召唤。

旧epoch/相同或旧序号在包解析前忽略；相同body新序号按真正新事件处理。新重复A4受生命周期variant0规则拒绝；同一次事件重投影不会累计。畸形新包或伪造转移抛ValueError，模型不累计任何证据，适配器需结束并恢复，不在异常后重发。

## 必要验证

环境：主库`.venv/bin/python`，纯离线unit。T287 fixture SHA256 `b265c024de3b66c9ea844c9e6926876bbaf90fc04ccb71a48566e8ae368a60b9`，来源是历史收到的完整67；所有C3/A4/85/BE及物品/装备前像均明确合成，非真实卷轴响应。

- `python -m unittest discover -s tests/unit -p test_pet_revive_scroll.py -v`：13项通过。覆盖满HP、A4→85、count1/999、mode2拒绝、严格完整前像与槽位、来源替换/移除、反序、错误减量、其他资产和金币连续性、部分/超时终态、旧epoch/序号、重复A4、畸形包原子拒绝和68不充当确认。
- `python -m unittest discover -s tests/unit -p 'test_pet_revive*.py'`：250项通过，包含上述13项及既有复活相关模型/适配/工具测试。测试中命令行错误/launch_chrome失败JSON属于既有故障路径测试输出，不是本任务真实浏览器验收。
- `python -m unittest discover -s tests/unit -p 'test_pet_lifecycle.py'`：21项通过。
- `git diff --check` 无错误。模型源码SHA256 `1539c32b0b0841410f40c029061f868b37449bda600a08811515bbd9e707e5d9`；测试源码SHA256 `75b198357700a2c72bf4d735a8e58ac06a38f0be28aed2e80f7d47d4ff67fd81`。

尚未验证：原客户端实际点选方式、真实C3发送/消费/失败、A4→85线上顺序、断线恢复、重登/SQL保存、网页正常入口与召唤衔接。需要root继续按当前授权边界主验；本纯模型交付不代表授权消费奖励资产。
