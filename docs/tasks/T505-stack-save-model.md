# T505 普通堆叠存入后的所选保存核对模型

独立工作树 `t505/lrmm-web`，分支 `codex/t505-stack-save-model`，基线 `a4a3382`。只新增本记录、`tools/storage_stack_save_model.py`、`tests/unit/test_storage_stack_save_model.py`。纯离线有限交付，没有 transport、执行器、CLI、T503 report loader 或 pins；未进行网络、SQL、账号/凭据、实服、进程或缓存操作，也未修改共享文件。

## 计划比较范围与证据边界

预期用途是在 root 完成 T503 的唯一新 deposit2、独立恢复核验及正常 close 之后，核对固定角色 `1707120702`、slot2/type0 的所选保存字段：bag2 普通8115×8、共享 store0 普通8115×2、state5（T460 原规则对应60容量）、stored_gold4200000000、GP9000。两条普通物品记录的 option/option_level/duration/synergy/synergy_level 必须逐项为0，槽位和数量各自精确匹配，不能以总量10替代；不查询或伪造 wire 容量字段。

这些是拟定后态，**不是 T503 已执行或保存成功的声明**。此前实际 T499 已验的正常四次数量操作和关闭结果仍是 bag2×10、空共享库；本任务不改变该事实。root 后续根据真实 T503 报告接入执行器与执行前检查，本模型没有未知的跨任务报告接口依赖。

复用 T475 已有表、列、类型、固定身份/账号子查询、数值和时间戳解析，以及 T460/T490/T499 的普通堆叠与精确槽位约定，不重新调查服务端。模型不读取账号值、不输出账号键；共享库所有行均通过固定角色 `u_hero.id_idx` 子查询选择，没有把角色 serial 当账号，也没有给仓库附加 hero_order 私有过滤。

## 固定接口与严格解析

`QUERY_PLAN`/`QUERIES` 仍是同序11条固定 SELECT：tables、两组 schema、identity_before、counts_before、store、items、hero、bag、counts_after、identity_after。相对于 T475，仅 bag 及两次 counts 中的背包过滤改为 `item_idx=8115 OR (socket_type=0 AND socket_num=2)`，同时保留固定账号和 hero_order2。它可捕捉目标槽错误物品、其他槽或装备域的额外8115。仓库 items **不按8115过滤**，读取该共享库全部物品，LIMIT61溢出检测、接受上限60；背包 LIMIT3/接受上限2，额外目标行不会被悄悄丢弃。其它查询、数值标记及上界直接复用 T475。

`validate_tables`、`validate_metadata`、`identity`、`counts` 直接引用 T475 的纯函数，不重绑定旧模块全局变量。`compare(data)` 输入精确11个结果键，行是原始整数/NULL列表（不接受报告中已字符串化的 serial），先验证完整表/schema，再用窄的 `selected_records` 组合 T475 `rows/item/timestamp` 等字段解析器。它不调用旧 empty-warehouse compare，也不把旧基线 mismatch 改称通过。固定唯一身份与前后身份 serial、前后 counts、实际行数均须一致；字段 NULL/bool/string、缺列/多列、溢出、同域重复槽/serial 等抛 ValueError。合法但偏离预期的物品、额外行、币或 state 保留实值并返回 mismatch。数值槽位/serial 在本地排序，serial 输出为十进制字符串。

返回包含 `state`、`checks`、character/store/items/selected_inventory/counts、diagnostics 和 limits。`compared_fields_match` 只表示该有限模型中的所选字段匹配，不证明真实执行/正常 logout、保存队列屏障、事务原子性、崩溃耐久性、完整背包或仓库宠物。时间戳按原规则严格区分显式 NULL、真实0和转换失败，保留实读的 last_store_time/last_check_time；合法 nullable 时间戳可以匹配，但不进行精确时刻比较。非时间字段的 NULL 一律拒绝。

## 拆量 serial 的明确待证边界

root 补充指出：T475 的跨域 serial 去重只在空库实际核验过，不能据此认定原版拆量必然生成不同 serial。因此本模型仍严格拒绝**同域**重复 serial/槽位，但跨库存储和背包的同 serial 保留原值，不断言损坏、不改值，也不放行成无条件匹配。

跨域重叠记录在 `diagnostics.cross_domain_duplicate_serials`，并设置 `serial_overlap_requires_explanation=true`；所有数量/属性等 checks 匹配时，state 为 `requires_serial_review`；另有字段差异时仍为 `mismatch`。`limits.split_stack_serial_rule_verified` 始终为 false。root 后续执行器必须看整体 state，不能只 `all(checks.values())` 就验收；须由 root 根据实际观测决定解释与接受范围。没有为这一未知点展开区域反汇编，也没有预造实际 serial。

## 有限离线验证与交接

`PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests/unit -p 'test_storage_stack_save_model.py'`：15项通过。所有 fixture 明确为 synthetic，不算本次 SQL 证据。覆盖固定11SELECT与上界、正确预期、8+2守恒但错槽/分配拒配、每条物品附加/时效逐字段比较、额外库物品和跨域8115、全部60条实值保留、本地数值排序、NULL/bool/string/超宽/缺列/额外行、u64字符串、同域重复拒绝、跨域相同serial需解释、身份/计数漂移、币/state、时间戳边界、输入及旧模块全局不变。仅运行此模型针对性测试，不重复完整默认回归。

本任务不是玩家功能闭环完成；root 仍需真实 T503 结果与 normalclose 后接实际执行和验收。所有必要产物在上述三个跟踪文件，没有仅留在子树 var 或临时目录的独有材料。提交后停写，供 root 验收集成；里程碑清理由 root 统一核查任务停止、实际集成或完整补丁等价、无未保存独有成果并先归档，再删除满足条件的任务树/临时分支。本子任务不自行清理，也不改变 main 或对外推送方式。
