# T1237 固定所选保存纯匹配器

交付 `selected_save_matcher.py`：固定 QUERY / COLUMNS / ALLOWED_QUERIES，纯 `matching_rows(rows, expected)` 及 `serial_observations(rows, expected)`。模块无 import、顶层调用、main、文件读取、凭据或传输。没有改 tools、driver、共享代码；没有执行 SQL、HTTP 或游戏操作。

## root 调用接口

`expected` 精确三键：`final_gold` 为真整数 GP；`material` 为已审实际源 1018 的完整八字段记录或末件已消失时的 None；`target` 为已审实际装备槽 6 的 9004 完整八字段记录。八字段为 slot/item/count/option/option_level/duration/synergy/synergy_level。

root 已确认由实际 815 `root_failed_current` 提取当前期望：GP 4164079835，袋 14 普通 1018×93，装备 2:6 的 9004×1、option8/level10、duration0、synergy194/level25。`expected-from-reviewed-815.json` 仅记录这些已审网络末态，不包含虚构 SQL serial 或实际查询结论。原 report.status 仍 failed；root audit 是另行完整原包有限验收，不改写原失败。

调用者在其完整 root 源/原包/报告/独审/租约/offline 前件核完后，沿既有 `owned_console_query.run_fixed_query(credentials, QUERY, allowed_queries=ALLOWED_QUERIES)` 唯一执行固定查询，再把真实数值行传给 matcher。模块不负责也不声称完成这些前件或 console 退出。不得把 expected 或报告数据拼入 SQL。

## 匹配边界

固定 T1232 原串逐字一致，UTF-8 1197 bytes，SHA256 `2a425d8d3609db2d34d01bf45a34e273e3a93d56eb34576da3dd141b2c9b8708`。单 SELECT、固定 owner1/order0/type0/name arlen1707，只选该角色所有 socket 中的 1018/9004，LIMIT3 溢出哨兵；接受行数严格为期望的 1 或 2，第三行总拒。

每行必须 list 且恰19个真整数，bool/float/字符串/NULL 全拒。逐行完整检查 owner/order/type/GP、唯一 hero、所有 socket 的 selected_rows、1018 总行数/总量、当前 socket_rows==1；按真实 socket 地址映射、不按 SQL 行顺序猜身份。9004 必须唯一装备2:6；1018 只能实际源袋0:slot。所有七个非地址物品字段精确匹配，并先验证 expected 字段齐全与原 wire 整数域、普通1018/9004合同。任何缺行、重复、额外 socket/物品、总数冲突、未知字段或不符均 False。入参不修改。

serial 接受 0..18446744073709551615 的真整数，包括超过 JS 安全整数的大数，既不预猜0/正数，也不要求两物品串号不同。`serial_observations` 仅在 rows 已匹配时输出按 socket 排序的实际串号十进制字符串，标记 `newly_observed_no_wire_preimage`；末件消失不制造串号。调用者必须保证 JSON/console 原数字未经浮点精度损失；本模块明确拒绝浮点 serial。

## 有限验证

运行 `python3 -B var/t1237/test_matcher.py`，首轮 10 项全部通过，日志 `tests-01.log` 原样保留；没有原失败可归档。嵌套反例逐列覆盖19列 bool/float/字符串/None、每个非serial列改变、expected全部八字段类型/缺失/超域、末件、动态79槽、重复/第三行、socket冲突、GP/hero/总量不符、完整 uint64 与 decimal 输出。实际期望从已审815原件提取并绑定 report/audit/raw SHA；**所有 SQL 返回行均为 synthetic，未曾查询数据库**。

`purity.json`记录静态顶层无动作检查，`input-sha256.json`记录只读输入，`SHA256SUMS`覆盖交付。仅比较所选两个物品与GP；不声称全库保存、serial历史连续性、抗崩溃持久化、属性收益或全局宠物生命债已解决。完成后停止。
