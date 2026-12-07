# T299 — 普通口袋移动后的有限纯 SQL 核对模型

2026-12-07，root 分派基线 `ea3cd0e`。仅新增 `tools/pet_pocket_save_model.py`、`tests/unit/test_pet_pocket_save_model.py` 和本文；没有修改原 model/helper、生产、公共文档、历史证据或 Git。未读取凭据、实时 journal、当前配置；未使用网络、18800、SQL、console、游戏/服务进程、浏览器或共享缓存。没有 SQL 执行器或 CLI。工作中 root 独立完成 T296 被动重登；本任务只读取其归档公共证据。

本模型只观察固定 uid1/slot1/type0/name1707120701/hero serial7716319698333339649，在 T292 唯一口袋0→19之后一次普通被动重登的公开字段与新的固定五表 SQL 选定列。输出恒为 `persistence='partial_field_observation'`，不证明事务、保存队列屏障、崩溃耐久性或宠物永久线上身份。

## 纯接口与执行边界

```python
compare_pocket_save(
    current_public,
    old_sql_report_bytes=old_t250_04_exact_bytes,
    move_report_bytes=t292_01_exact_bytes,
    table_rows=current_table_query_npc_columns,
    metadata=current_metadata_groups,
    rows=current_numeric_data_rows,
    counts_before=current_before_counts,
    counts_after=current_after_counts,
)
```

调用方负责读取证据文件。模型只接受内存中的原字节并钉住两个历史 SHA，不读路径、不检查时钟、不拼造 owner/barriers、不调用 `normalize_snapshot` 或旧 `compare_save`，不从旧永久奖励记录冒充当前快照。T296 当前记录没有需要供旧接口使用的奖励 snapshot；本接口直接接受实际公开 projection。

查询与验证只复用 T247 的 `TABLE_QUERY/METADATA_QUERIES/METADATA_GROUP_QUERY/COUNT_QUERY/DATA_QUERIES`、`validate_tables/validate_metadata/validate_counts/validate_rows/split_metadata_group` 以及原固定 columns/capacities/markers。没有新增 SQL、列、动态 owner、槽位或表参数。后续独立 driver 须在发 data SELECT 前完成本次表类型及 metadata 门禁，再读前 count、原五表数据和读后 count；本模型只验证已提供的内存结果，不能保证调用顺序。仍为五张表 `u_hero/u_item/u_hench_1/u_hero_quest/u_HeroSkill`。

坏 metadata、缺表/缺列、重复、NULL/截断导致计数不符、错误 owner/slot/name/type、非法地址、bool/float/string、位宽错误等沿原 validator 拒绝。所有新 SQL 数值输入必须为精确 Python int，serial/exp 输出仍为十进制字符串；不把 JS 浮点值转回整数当作证据。选定值或部分嵌套公开形状漂移返回 `mismatch` 和字段路径；历史身份、SQL结构和完整pet packet等门禁失败则ValueError；不会静默略过字段而发布 match。

## 历史源钉与内部序号

|来源|本轮实际重算 SHA256|用途|
|---|---|---|
|`docs/evidence/t250-starter-reward-save-04.json`|`5b2ab1911e4619aec3187aaee767fb0ce79f5b10fbe0178c2e1d3135bd25745e`|旧真实 SQL 六宠、十二物品及全部选定列前态；绝非新 SQL|
|`docs/evidence/t292-pet-pocket-move-live-01/report.json`|`bb4ca5094e6c14df0637dfda150de0b17ddbb60b59846000f1a5072410edbe96`|唯一0→19的完整 before/after 公共记录、实际120B及118非地址字节桥接|
|`docs/evidence/t296-pet-pocket-reentry-live-01/report.json`|`72566263efefbfec14510b15c83992c75f156fc3c82aebbdc2a93d0ba886bd5e`|测试中的真实被动重登 `reentry_public`；不是 SQL，公共函数不钉此第三报告|

T250 存储结果中原 `(position=1,hench_order=0)` 唯一宠物的实际内部 serial 为 **7716366045677772801**。模型从钉住的旧原报告再次找到该行并核此值；以 SQL serial 对比后续 SQL 的相同记录，不能凭 resource208、在线 hash 或新 generation 改认另一只同种宠物。其余五宠分别保留各自旧内部 serial。物品按 `(socket_type,socket_num)` 地址比较，仍允许旧堆叠 serial0/重复，但每个地址的实际序号与旧值必须一致。

旧报告保存的是 T247 规范化 `comparison.stored`。模型仅为重跑旧类型/计数校验，将这个**已钉住历史结果**的十进制 serial/exp 恢复为 Python int，按原 marker/columns 重排为旧数值行；不把这些重排数据作为当前 SQL 输入。`historical_sources.old_sql_is_new_observation=False` 始终保留。报告 SHA 只是历史文档身份，不授予操作权，也不是身份认证或新鲜度证明。

## 全部选定列与公开字段比较

1. T250 旧 SQL 所有选定列均保留预期，包括过去没有 public 直接映射的 base stats、max_baselevel、race_val、宠物/装备 duration、item serial 和所有 owner 字段。**仅原 slot0 的上述内部宠物 serial 的 hench_order 允许0→19；hero now_zone_x/y 允许旧93/111→当前被动公开107/108**。其余任何选定列改变均不匹配。SQL 行返回顺序可变化；按内部 serial 或物品地址比较。
2. T292 before/after 首先重新解析六只完整120B为真实 packet 形状，逐字段核 origin/hash、全部投影字段、packet/revision0/stats_current、地址、variant1/equipment_slots0、唯一正 generation。再核唯一移动宠物的118非地址字节完全相同、目标 generation 递增，其他五宠和所有其他公共字段完全相同。
3. 当前公开值必须六宠位于1/2/3/4/5/19，三 complete 标记精确为 true，epoch 大于历史15；逐只从当次实际120B重新解析所有字段。与 T292 after 全字段严格比较时，仅删除 `epoch`、`player.entity_id`、`pets.*.generation`。**不删除 cell、HP/MP、任何 duration、origin 或其他字段**；把当前 cell 与 SQL 同时改为其他位置仍是 mismatch。epoch 较大只排除明显复用旧 entry，不能自行证明来源或新鲜度。
4. 另用 T247 已证映射核当前 public↔SQL：hero nickname/map/cell/gold/skill_point；物品 item/count/option/option_level/duration/synergy/synergy_level；宠物 resource/sex/state/mixnum/level/exp/hp/mp/growthtype/enchant_grade/equipment_slots/三个装备 item_idx 和原 duration。任务和技能只接受原公开空表与 SQL 零行。没有把 public 显示 stats0..3 冒充 SQL base str/dex/aim/luck。
5. 8326 仍在背包，实际旧原值10800必须保持；T252的受限原路径说明没有自然减时豁免。所有物品 SQL duration 原值都与旧值严格比较。宠物完整120B和 SQL duration 分别守恒；public record92/96与SQL原值独立归档为 `interpretation='unresolved'`，不将两种 wire 值或单位强行等同、不按耗时解释差值。三个装备原 duration 直接映射，但其时效语义仍未外推。

公开多余字段或资产改变、其他五宠变化、序号互换、旧槽回退、少宠多宠、新任务技能、未闭合时效变化等均不可能得到 match。对结构仍合法的差异保留实际 `stored` 和具体差异；调用方不得只摘 match 布尔或省略 `unknown`。

## 外部 driver 责任和未验证范围

尚未实现/执行新 driver，尚无 T292 移动后的真实 SQL。root 后续独立冻结来源、读取并验证实际被动重登报告，证明固定角色归属、无额外移动/83/消费、原奖励 operation 未变、最后完整 public 正常退出、全部 login/manager/zone close、offline/epoch/retry 与新鲜度。每次只读查询前后必须核当前离线/来源及证据稳定、console read_only 和正常退出；不能重跑 T292、补造 snapshot、重新领取或修库。T296 归档当前 epoch17/正常offline18/close17 是历史上下文，模型不拿其固定值替代执行时门禁。

即使选定列完全相符，仍未证明未选列（含 name 原编码、derived stats、last_check_time/NOW）、SQL base stats/race/max level 的 public 变换、宠物 duration 单位/两个wire值关系、其他物品时效规则、永久线上 serial↔wire 身份、事务/保存队列完成或崩溃持久性。本次严格守恒是有限固定样本的拒绝边界，合法但超出证据的改变也会拒绝，需后续另做研究而非自动放宽。

## 离线测试

`python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_save_model.py -v`：14项通过（首轮3.005秒）。包含348个 SQL 选定值逐一变异、118个非地址字节逐一变异并重算自洽 packet、真实 T296 public＋**合成新 SQL**、仅三字段归一、任意新坐标与SQL同步变化仍拒绝、同resource宠物serial互换、时效差异、非空任务技能、schema/count/NULL/64位类型门禁、来源SHA漂移、别名/副本隔离、禁止文件/网络/进程/旧snapshot函数调用。无专用fixture复制历史证据；直接只读已有归档，未读取认证资料。

所有所谓“新 SQL 行”均在测试内从旧归档显式合成槽位/坐标差异，不是实服测量。真实T296 public仅证明模型能处理已归档实际形状，不代替后续新 SQL 或操作轨迹验证。交付后停写，后续独立driver和实服只读执行由root/新任务负责。

Root读完整纯模型，14项独立复跑3.007秒通过。T301发现部分inventory嵌套形状漂移以mismatch拒绝而非ValueError，root仅修正文档和函数说明，不改运行行为；不能把错误分类差异描述为漏验或match。
