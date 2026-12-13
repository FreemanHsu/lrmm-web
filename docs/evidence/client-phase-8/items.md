# 八 A · 恢复之叶拆合与银铃手套存取

|1707 原服|客户端独立|自研服|
|---|---|---|
|本页引用原表和历史实服记录，新增拆合及存取待本轮网页和独立重登核验|357 数量拆合、旧版兼容、5917 普通单件仓库存取已通过合成回归|[S4](../../../server/ROADMAP.md#s4) 待联调|

## 物品依据

[经济目录 K03–06、K10–11、K25、K27](../../original-client/systems/economy.tsv) 对应 [H29、H31](../../../research/s0/h/coverage.tsv)。交叉核对 [S0-C 物品表](../../../research/s0/c/item.csv)第 353、2549 行与[原版物品目录](../../original-client/resources/items.tsv)第 358、2565 行。两物品都见于 [023 大头鹰掉落组 52](../../../research/s0/c/README.md)，配置中的率值不换算成实服概率。

|物品|原表 type / maxCnt / restrict_type|开放范围|保留限制|
|---|---|---|---|
|357 恢复之叶|0 / 999 / 6|自动并堆、整堆移空槽、本轮新增普通手动拆分和合并|原价 0，关闭出售。限制位 4 已置，关闭玩家交易。物品仓库未列入 357|
|5917 银铃手套|1 / 0 / 2|四职业 10 级起穿脱，装备槽 5。普通单件可出售、玩家交易，本轮新增普通单件存仓和取回|非堆叠。穿戴中先脱下，附加属性、时效或协同记录不走普通交易、出售或仓库存取|

- [T1797 原表对照](../t1797-daily-supply-route/cleanup-review.md)核过两行的时效值、时效类型及生成协同两字段均为零。357 上限 999 另见 [S0-C 审查](../../../research/s0/c/review.md)及 [T598](../../tasks/T598-next-quest-loop.md)。[T1794](../t1794-daily-loop/stage-acceptance.md) 已观察恢复之叶拾取并堆和整堆移动。本次未复查部署中的 357 配置，不能据拆合推定本轮仓库资格。
- [T1797 后续配置审查](../../tasks/T1797-daily-supply-route.md)补齐 5917 单件证据，覆盖早期候选报告中的缺口。对应 [shop_sale_price](../../../gateway/shop_sale_price.py) 的独立配置摘要为 `02f7604cfcf16e7e7ab406d254d01bf7ee7dd9723f058526174e7489c15d46d6`。原基础价 2750，[T1800](../t1800-world-loop/stage-acceptance.md)曾实售 1375 GP。本轮仍需新开商店取倍率，按实际背包及余额复核。手套的装备条件和外观依据见 [T1802](../t1802-world/gear.md)。
- [T469](../../tasks/T469-storage-item-eligibility.md) 的 IsStored 规则要求限制位 8 未置。5917 与已开放的 5904 同属 type 1、maxCnt 0、无时效、restrict_type 2 的单件。仓库服务复用当前地图的实际管理员，服务端决定空位和最终结果。只增加普通 5917，不扩充其余银铃装备。

## 操作与证据

1. [背包网关](../../../gateway/inventory_transfer_profiles.py)保留顶层 `inventory_transfer_capability` 的 ordinary-stack-transfer-v1 及原 13 项，另发布 `inventory_transfer_capability_v2`。后者是 ordinary-stack-transfer-v2，max_count 为 999，items 精确为 `[311,319,357,875,3704,3705,8101,8127,8143,8144,8205,8344,8345,9391]`。旧页面继续读 v1。新页面只凭有效的 v2 开放叶片数量操作，v2 缺失或不合法时回到有效 v1。两项均无效则仅保留原有 3704 数量操作。既有单件换位和历史收据不授予新权限。
2. 用 Shift 拖到空格预览拆分，拖到同款未满格预览合并，也可在背包整理中选两个槽位。普通拖到空格仍预览整堆移动。数量取消、无效或溢出时不发请求。拆分需在源格留至少一件。合并不能超过 999，源格可以清空。满堆时原服存在交换分支，客户端直接禁用该合并目标，不猜截断行为。[T832](../../tasks/T832-stack-family.md)与 [T837](../../tasks/T837-stack-review.md)说明原始 83 数量分支和既有锁。
3. `/api/inventory/transfer` 继续核 epoch、request_id、source_slot、target_slot、count、expected_source 与 expected_target。完整前像须一一匹配，数量为严格整数，普通记录的 option、option_level、duration、synergy、synergy_level 均为零。只在两个相关 85 都出现且后像精确匹配时确认，完整 68 不能替代缺失回执。任务 2 的叶片扣除仍定位到最低的匹配槽，已完成任务不能重交。
4. [仓库页面](../../../web/storage-ui.js)要求当前管理员的 item_ids 授权。现有四处仓库清单为 `[5904,5917,8115]`，仅 8115 有上限 999 的 stack_limits 项。先同步目录及全部物品详情，选择未穿戴的普通手套或仓库内单件手套。目的域已有同款、没有空位、附加字段非零、数量非 1 均阻止提交。
5. `/api/storage/item` 沿用 epoch、request_id、session_id、generation、revision、direction、source_slot、quantity 和 expected_source。未允许指定目标格。[双域模型](../../../gateway/storage_transfer.py)要求实际背包 85 与仓库 F8 05 两侧精确增量，单边到达继续等待，其他资产变化按冲突处理。详情、重进和刷新不能补回执。未决保留证据，禁止自动重发。
6. 以上均是本人资产和本人收据。68 和 85 没有可跨容器核对的稳定物品序号，应按物品、槽位、属性、数量及全量余额对账。S4 需由服务端校验实例、数量、容量和版本，原子写入并提供按操作号幂等的结果。七 D 的[玩家交易](../client-phase-7/trade.md)仍需在新版背包下另做实服复验。

## 仓库金币的确认边界

- **金额本身超限时禁止确认。** [T509 原版与网页约定](../../tasks/T509-storage-gold-contract.md)和 [T512 网页实现](../../tasks/T512-storage-gold-ui.md)限定网页金额为 1 至 4,200,000,000 GP 的十进制整数。输入 4,200,000,001、零、空值或小数均不能提交。「最大」填入来源的全部余额，来源为零则填零。编辑、最大和取消均不发请求。
- **金额合法但转入后超限，或来源余额不足时，红字提醒后仍可确认。** 例如仓库已有 4,200,000,000 GP 时输入存入 1 GP，网页保留原金额，点击确认会向原服提交一次。预览只提示风险，不改变余额，也不能据此记为服务器已拒绝。[金币模型](../../../gateway/storage_gold.py)优先核目标余额上限，存入超限对应结果 3，取回超限对应结果 4，其次才是来源不足的 9。成功须同时核对携带和仓库两侧的实际余额回执。
- [T514 验证流程](../../tasks/T514-storage-gold-live.md)与 [T516 实服复核](../../tasks/T516-gold-browser-actual-review.md)记录了存入 1 GP 和取回 4,200,000,000 GP 的两次真实拒绝，均未改变两侧余额。**历史拒绝不计入本轮实服验收。** 本轮看到预览提示后未提交的操作只计预览。结果 9 仅有离线依据，不能将结果 3 或 4 当作来源不足实测。

本轮离线复核通过 [金币 UI](../../../tests/js/test_storage_gold_ui.js)、[仓库 UI](../../../tests/js/test_storage_ui.js) 和 [12 项金币模型、编解码及状态测试](../../../tests/unit/test_storage_gold.py)，保留现有确认行为与原服拒绝判定。

## 离线复验与待验

[新增七项用例](../../../tests/unit/test_inventory_transfer_phase8.py)均使用隔离会话及合成记录。背包 1 格 999 片拆至 79 格 998 片、源剩 1，再合回 999。满格、998 加 2、500 加 500、属性漂移及错误类型均无发送。模拟仓库 3 格手套存入库 0，再取回背包 2，验证双向回执顺序、同款冲突及未授权物品。仓库现服开通状况、实际目标格和保存结果仍需独立观测。

```sh
python3 -B -m unittest discover -s tests/unit -p 'test_inventory_transfer_phase8.py' -v
node tests/js/test_inventory_transfer_ui.js
node tests/js/test_inventory_drag_ui.js
node tests/js/test_storage_ui.js
```

最终定向 207 项 Python 通过，含数量转移、物品历史、背包与仓库、玩家交易及对账。8 个 JS 脚本通过，含背包数量 51 组、拖放 20 组，另有整堆移动、仓库物品、金币、宠物和两组出售脚本。覆盖旧版能力、伪造清单、取消、同款满堆、数量溢出、切换版本的预览失效及待确认操作隔离。没有启动浏览器或真实会话。

实服应按手头已有普通物品的实际数量验证，逐笔记录前后格位、属性、金币、仓库总量及重登结果。缺少自然满堆时保留合成上限证据，不能写成实服拥有 999 片。

## 宠物仓库恢复测试的清单兼容

初次全量离线检查中，存入和取回的恢复测试共 21 项在仓库清单校验处失败。[宠物仓库核验工具](../../../tools/check_storage_pet_live.py)原先只接受历史两城和四城清单。现保留这两版，另接受四处管理员同时使用 `[5904,5917,8115]` 的完整版本。目标仍须是 057 的 84 号管理员，位置、近距离证明、金币上限、可存宠物和堆叠限制均不变。

[清单反例](../../../tests/unit/test_storage_pet_live.py)覆盖新旧混用、额外物品、顺序或类型不符、伪造手套堆叠、宠物或金币权限变化、地图错误、缺少管理员和位置失效。连同[存入恢复](../../../tests/unit/test_storage_pet_deposit_recovery_driver.py)和[取回恢复](../../../tests/unit/test_storage_pet_withdraw_recovery_driver.py)的边界用例，定向离线复验共 62 项通过。此次只修订核验工具与测试，未改变游戏操作流程。

```sh
PYTHONPATH=tests/unit:gateway python3 -B -m unittest test_storage_pet_live.PetDriverTests test_storage_pet_deposit_recovery_driver.BoundaryTests test_storage_pet_withdraw_recovery_driver.BoundaryTests
```
