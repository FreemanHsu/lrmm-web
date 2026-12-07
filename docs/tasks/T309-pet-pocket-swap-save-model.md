# T309 — 交换后选定 SQL 字段纯比较模型

2026-12-07，root 分派主库基线 `d0eade0`，复用设计先报 root 并获同意。交付仅新增 `tools/pet_pocket_swap_save_model.py`、`tests/unit/test_pet_pocket_swap_save_model.py` 和本文。未修改旧模型、生产、公共文档或归档，未运行 Git、网络、SQL、console、浏览器或进程管理，未读取配置、凭据、运行 journal 或共享缓存。执行的 Python 仅为 `-B` 离线单元测试。

## 接口与复用

```python
compare_swap_save(
    current_public,
    prior_sql_report_bytes=actual_t300_exact_bytes,
    swap_report_bytes=actual_t304_exact_bytes,
    table_rows=current_table_rows,
    metadata=current_metadata,
    rows=current_numeric_rows,
    counts_before=current_counts_before,
    counts_after=current_counts_after,
)
```

直接复用 `starter_reward_save_model` 原固定五表、查询、列、容量、markers 及 tables/metadata/counts/rows validators，保留 grouped metadata splitter；没有 SQL 执行器或 CLI。复用 `pet_pocket_save_model` 已有纯 `_report/_public/_stable/_equal/_differences/_indexed/_mapped` 等小 helper，不改旧文件、不调用旧 `compare_save` 或 `normalize_snapshot`，不虚构当前私有 owner/barrier/奖励 snapshot。

调用方负责读取原始证据、取得新 SQL 与当前被动重登公开投影。模型不证明数据来源、时效、账户归属、正常关闭、加载源码或动作轨迹；这些仍需后续外部 driver 独立核验。调用方仍须先过当次表/schema 门禁，再执行原数据查询；本模型不能从内存输入证明查询顺序。

## 固定历史及允许差异

|实际归档|SHA256|
|---|---|
|T300 交换前 selected SQL|`8bbbd6f625520222f0fabacf47f3e5b631d5015fdb53de569ce02a6ae7562302`|
|T304 唯一19↔3交换|`6fdb8336bbe6da8dd87629c325b28dfc5412800f03f6eb80a645517f45fa2cf1`|

仅从实际 T300 `comparison.stored` 重建历史规范化 numeric rows，并重跑原 schema/counts/rows 验证及原 public 映射。重建的固定 markers/name-match 只表达归档成功读取器的前提，不是恢复原始 console 输出，更不是新 SQL 观察。原 T300 current public 与 T304 before public 只归一 `epoch`、`player.entity_id`、`pets.*.generation`，其余完全相同。

T304 before/after 同为 epoch19，source19/resource208 与 target3/resource341 的两个完整120B分别核118个非地址字节全部一致；新 source generation 大于所有旧代且小于新 target generation。余四宠和所有非宠公开字段同会话完全不变，角色位置仍为107/108。

预期新 SQL 仅允许以下两处变化：

|SQL内部serial|字段|T300值|预期值|
|---|---|---|---|
|`7716366045677772801`|hench_order|19|3|
|`7716366045677772804`|hench_order|3|19|

第二个 serial 从实际 T300 槽3/resource341 行提取。SQL serial 仅用于 SQL 行定位，不推导永久 wire 身份。全部其它 selected 字段、各行、归属和数量保持；五表仍为1/12/6/0/0。角色坐标保持历史107/108，不能从发生漂移的 current public 抄回 expected 值。

当前公开输入必须具备六只真实完整120B及准确派生字段、raw hash、packet来源、完成标记和不同合法 generation，epoch 严格大于19。只归一上述三个会话字段后，整个 public 必须等于实际 T304 after 才能匹配；不归一时效、名字、未知字节或坐标。比较全部 selected SQL 字段后，再用原映射核当前 public 与 SQL。

非法历史字节、SQL结构/schema/count/type/归属、完整packet或顶层公开结构等门禁抛 `ValueError`；其它有效数值或嵌套公开字段漂移返回 `mismatch` 和精确路径。没有异常吞掉或局部成功。数值输入必须为精确 Python int；serial/exp 输出保持十进制字符串，不接受 bool/float/string 后强转。

## 离线验证

测试明确标为 **OFFLINE SYNTHETIC SQL / SYNTHETIC later-session**。public 的实际记录来自 T304 after，只将三个会话字段调整为测试值（epoch21等）；SQL由实际 T300 规范化历史行交换两个 order 构造。它们不是 T308 实际重登，也不是新的 SQL/保存证据。没有伪造私有 snapshot。

```text
python3 -B -m unittest discover -s tests/unit -p test_pet_pocket_swap_save_model.py -v
Ran 20 tests in 8.327s — OK
```

首轮19项全部通过（8.215秒）；增加独立历史语义门禁测试和简化测试写法后最终20项通过。未跑全套回归，未新增日志目录。

覆盖：

- 真实归档 SHA、预期恰两字段变化、所有 decimal serial/exp 精度与输出边界。
- 所有367个 SQL 数值单元逐一变化（含 SELECT/name-match markers）；六只120B的720个字节逐一变化，使用自洽重新解析记录验证整条比较。
- 未交换、单侧更新导致重复地址、缺一侧且一致调低counts、双方serial互换、同resource另一宠serial错配、只改resource或交换字段却保留serial。
- 当前旧epoch、交换前状态、缺完成标记、错误generation、缺/多/截断packet、派生来源和冗余hash矛盾；其它资产及嵌套未知字段。
- 坐标与当前SQL同时漂移仍拒绝成功；未知列/表、错误schema类型/观察位宽、bool/float/string/NULL/越界、重复serial/地址、归属/count/transport差异、非空任务/技能。
- 当前时效变化仍mismatch且解释保持unresolved；输入未修改、输出不别名、无序SQL行一致。
- 历史bytes任意替换拒绝；仅测试中重钉改造归档SHA，验证其后历史public/SQL/count/双方118B/代际/epoch语义仍拒绝，生产常量不变。
- 纯调用期间文件、网络、subprocess及旧私有snapshot路径均置失败哨兵；查询和validators保持原对象同一性。

## 结论边界

所有返回结果恒为 `persistence='partial_field_observation'`。历史来源明确 `prior_sql_is_new_observation=False`、`permanent_pet_identity_inferred=False`。时效单位/流逝、pet name/base stats/race/max level的public映射、未选SQL字段、永久wire身份、保存队列原子性和崩溃耐久性全部保留未知。没有实际交换后 SQL 或被动重登结论。完成后停止写入，等待 root 独立验收与集成。

Root读完整136行模型与纯helper接口，复跑20项/8.338秒通过，var/t309-root-unit-01.log。接受固定两SQL内部记录槽交换的有限比较模型，T311独立审查另行记录；尚无新SQL观察。
