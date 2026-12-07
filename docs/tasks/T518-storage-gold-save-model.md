# T518 所选金币存档纯离线比较模型

2026-12-08；基线 `4651d5b8eef5dd05bb6b817a12376328e035419d`，任务树 `/Users/jun/.codex/worktrees/t518/lrmm-web`，分支 `codex/t518-storage-gold-save-model`。仅新增本记录、`tools/storage_gold_save_model.py` 与 `tests/unit/test_storage_gold_save_model.py`，无公共生产代码修改。

## 计划与实际证据边界

已读 CURRENT、CONTRACTS 末尾、T507 诊断及原 failed 报告、T507 独立 offline review、T514 正常工具记录及真实 report/root verification。复用既有身份和帧校验，不重新研究区域、原资料或重复 SQL。T507 原失败报告保持 failed；修正后的离线核对只对应此前 bag2×8/store0×2、GP9000/库金4200000000，不作为取回后存档证明。

任务下达时最新实际状态来自 T514：角色 slot2/name1707120702/type0、GP9000、库金4200000000、bag2 普通8115×10、空物品库60/state5，完整正常下线后 offline131。T517 尚未实施；root 计划唯一新 withdraw100，BE 单证中断恢复后核 GP9100/库金4199999900，最终正常下线。**本模型只比较这一明确计划的所选状态，不证明 T517 已执行、恢复、正常退出或存档。** T514 曾正常取100再存100，终态已回到旧余额，也不能冒充 T517 新结果。

实际 console 执行器由 root 在 T517 真实证据冻结后另行安排。本模型不导入执行器，不读取文件或凭据，不创建网络、账号、SQL 连接或进程对象，没有 CLI、任意查询参数、重试或运行目录访问。依赖均为基线已有提交；未生成任何伪造 actual report。

## 固定比较契约

`QUERY_PLAN/QUERIES` 直接复用 T505/T507 的同一个 11 SELECT 元组，没有 SQL 改写。固定角色身份先后必须唯一、正 u64 serial、一致的 slot2/type0；账户仅由固定 SQL 内部 `id_idx` 子查询解析且不输出。共享仓库不按角色或物品 ID 缩小；背包固定选择8115或普通bag2，包含异常落点与所选装备记录。

`compare(data)` 输入恰为十一组完整原整数行映射，不接受 JSON 报告帧、字符串 serial 或任意额外字段。复用 `validate_tables/validate_metadata/identity/counts/selected_records`：完整四表及所需 metadata、行宽/上限、前后身份/计数、数据与计数一致、地址唯一、字段类型及数值边界均强校验；异常抛 `ValueError`。结果帧完成状态、报告行数、查询指纹与传输 provenance 必须由未来执行器另外验证，不能用本模型的匹配结果替代。

匹配要求为 state5、stored_gold4199999900、角色 GP9100、全共享 `items=[]`，所选背包恰一条 socket_type0/slot2/item8115/count10，option/option_level/duration/synergy/synergy_level 全0，以及余额总和4200009000。有效但不符的余额、状态或物品保留完整记录并返回 `mismatch`；旧9000/42亿即使总量守恒也不匹配，旧bag8/store2同样不匹配。

记录解析器采用 T507 已修正的 T113/T120 普通物品规则：item serial 为 u64，可为0或重复，容器地址仍唯一。角色 serial 与物品 serial 均以十进制字符串输出，不钉死历史值；跨域重复保留 diagnostics，不当身份或损坏证明。store last_store_time 和所有实际返回的 item last_check_time 保留 NULL/秒数观察，不要求等于旧时间。计划空库不制造不存在的仓库 serial 或 timestamp。

结果固定 `persistence=partial_field_observation`，显式标记计划状态以及未验证执行/正常退出。不能证明宠物 SQL、所有背包、保存队列屏障、事务原子性、崩溃耐久或通用拆堆 serial 算法。

## 验证与交付

执行：

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway python3 -m unittest test_storage_gold_save_model test_storage_stack_save_model
git diff --check
```

30 项通过（T518 新增14项、复用 T505/T507 16项），diff 检查通过。覆盖计划正确值、旧余额/旧拆堆拒绝匹配、金额总和、全部属性、60条其它仓库记录不隐藏、额外所选背包记录、serial0/重复/u64上界、重复地址、角色唯一身份与计数漂移、缺组/报告帧/缺行/错宽、NULL/bool/字符串/负数/溢出及 metadata 异常。仅针对性纯离线检查，未重跑默认全套、未访问网络/API/SQL/账号/进程/cache/原资料。

必要成果全部在上述三个跟踪文件，无仅留子树 var 的材料。提交后停写待 root 验收；本里程碑 root 先核实际集成或完整补丁等价、子任务停止、无未保存独有成果并归档必要证据，再清理此工作树及临时分支。保留活跃、待验、用户/main/主集成分支；本任务不执行清理、重写历史或对外推送。

## Root审查与集成

2026-12-08，b9043c9→0193053；root逐段核对纯输入、固定11查询/所选字段及测试，独立14新+16既有=30专项通过。仅接受纯比较模型；尚未T517实服、没有新SQL或保存声明。树保留至恢复保存子里程碑验收。
