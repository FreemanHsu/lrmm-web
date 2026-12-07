# T533 宠物所选存档模型离线独立复核

结论：**T532 的单提交 `b36e0d8c66a923715a2f2d4cfe590e2d6675cfeb` 可集成为纯模型；未发现阻断问题。** 本结论不授权或证明真实 SQL、正常 console 退出、实服保存或跨样本 serial 连续性。后续 root 接线须满足本文所列既有接口条件。

## 实际基线与范围

- 开始复核时主库 `/Users/jun/Repos/lrmm-web` HEAD 为 `2c0ccbe62e60bd1ed9cb1141977921f5aa248560`。
- 待验工作树 `/Users/jun/.codex/worktrees/t532/lrmm-web` HEAD 为上述 `b36e0d8`，父提交 `610b1064fad192ac68f14775e96640f834bdf4fe`。该单提交只新增 model/unit/task 三文件；复核时其工作树干净。
- 已读主库 `docs/CONTRACTS.md` 的 T519/T522、T523/T524 与 T530 边界，`docs/tasks/T529-storage-pet-save-scope.md`、`docs/evidence/t529-storage-pet-save-schema.json`，以及 T532 三文件、既有 `storage_save_model.py` 和 `check_storage_save.py`。两棵树的这两个既有存档模块无差异；另与主库实际 `storage.py`/`storage_state.py` 的目录输出形状核对。
- T532 分支早于当前主库的 T530/T531 进展，因此整棵树与主库的 diff 包含不属于 T532 的差异。集成范围是上述三文件单提交，不能以整棵任务树覆盖当前主库。
- root 委派说明当前无实服、最新 offline139；本复核没有读取运行状态或独立证明该状态。未访问网络、SQL、浏览器、游戏、服务进程、配置或凭据；未运行远端代码；所有 Python 命令使用 `-B`。唯一新增文件为本文，未修改 T532 文件或 Git 状态，未提交。

## 九段 SELECT 范围与前置门禁

顺序为 `tables → role_schema → pet_schema → identity_before → counts_before → pocket → stored → counts_after → identity_after`，恰九段固定 SELECT。metadata 只涉及三张指定表及所选字段，不扫描其它账号或分片。

复用既有固定 `TARGET/ACCOUNT/OWNER`：角色名 1707120702、槽 2、type0；账号只在子查询内使用，不输出 id_idx。身份查询只读 u_hero，以至多两行检测非唯一目标，要求合法非零 u32 账号、唯一非零 u64 角色 serial，并增加 `MIN(MOD(id_idx,10)=1)`。纯模型 `identity` 严格要求九个整数，再复用旧八字段门禁；前后角色 serial 必须一致。

调用方必须先验 base table/metadata、再验 `identity_before`，才允许 index4 起的固定 `_1` 表读取。最终 `compare` 再验身份不能替代执行前门禁。本次内存 stream 反例确认：错误分片在第四段结果即 STOP，不确认该结果、不派发 counts/pocket/stored。

口袋 WHERE 为账号加 `hero_order=2`，不筛 position；选择 `serial,position,hench_order,monster_type`，排序 position/hench_order/serial、LIMIT24，最多接受23行。共享仓库 WHERE 只有账号，不带 hero_order/position；选择 `serial,hench_order,monster_type`，排序 hench_order/serial、LIMIT61，最多接受60行。与 T529 静态已核归属一致；静态 FRM/ELF 证据不被当作当前数据库 DDL。

## serial、地址、计数与比较边界

- 严格 list/int 行拒绝 NULL、bool、字符串、缺列及额外段；metadata 必须完整、tag/ordinal 唯一、整数类型合法，serial 必须 unsigned bigint。实际宠物数字另受观测到的列位宽/符号范围约束。
- 宠物 serial 为非零 u64，口袋和共享库合并去重；角色和宠物 serial 输出十进制字符串。没有把 raw120/raw_hash 充当永久 serial，也没有固定旧槽1或预设六只宠物。
- 口袋地址仅 storage0/slot0..2、storage1/slot0..19；库地址统一 storage2/slot0..59，同域地址唯一。目录物理槽不错误限制为小于当前购买容量。
- 前后两个计数严格相同，且等于各自完整数据行数；多一行哨兵和超限直接拒绝。此核对不能识别同计数的并发替换，因此输出明确不声称原子快照或队列屏障。
- 比较仅为全部当前口袋/出战宠及共享库宠的地址与 resource。合法不匹配返回 mismatch；非法或不完整输入抛 ValueError。完整 public 标记、固定 name/type、key/address、完整已购目录、摘要/name 原字节投影均有门禁。
- 现有目录的六键、完整宠物摘要字段与 gb18030/非法编码投影相容；完整目录中的 items/gold 只作结构校验，不声称已与 SQL 比较。选定角色槽、账号/owner、epoch、fresh public/catalog 的真实性仍由调用方核实，普通字典不能证明来源。
- T530 只放宽可信普通宠目的封包的 96..99 四字节；本模型没有修改或重用该放宽去校验源 raw、SQL serial 或永久身份。既有 conflict/旧运行结果不受此次离线比较改判。

## 接口兼容与非阻断接线条件

`storage_save_model` 的常量及 `require/rows/uint/identity` 无修改，旧模型八项专项通过。新 metadata 返回按 `(table,column)` 索引的字典，适合本模型校验；不是旧模型的展示列表格式。

既有 `check_storage_save.run_console(..., query_plan=..., stream_factory=...)` 和 `checked_final(..., query_plan=...)` 支持九段长度、每段两次确认与正常 final。`REMOTE_RUNNER` 的固定计划占位可替换为 T532 计划，严格数字帧支持 u64 十进制输出，完整代码仅作 AST/compile 检查，没有执行。

必须显式完成下列接线，不能直接把旧 CLI 当作宠物存档驱动；这是 T532 已声明的调用方工作，不阻断纯模型集成：

1. 同时传九段 `query_plan` 与使用相同九段远端模板的 `stream_factory`。仅传 plan 会保留 `ConsoleStream` 默认旧十一段 REMOTE。
2. 新观察回调应用宠物表 tags、九列身份、两行计数及新字段宽度，逐段持久化观察并在 identity/count 门禁失败后停止。旧 `observation` 不识别 pet_schema/pocket/stored，旧身份宽度为8，不能原样复用。
3. 复用底层 console，不直接复用硬编码旧基线的 `inspect_save`/CLI、旧 metadata 展示或旧 `compare(data)` 调用。新的 `compare(data, public, storage_state)` 需要真实、同属本轮的完整基线。
4. 只有完整帧、最新实际正常 close/offline、完整正常 console 退出及 root 所选角色/所有权约束均通过，未来报告才可将 provisional SQL 观察标为已完成。不能 pin 尚未验收的未来样本，也不能用最终取回状态证明中间入库持久化。

## 实际离线验证

在 T532 工作树执行 `python3 -B -m unittest discover -s tests/unit -p test_storage_pet_save_model.py`：**10/10 通过**。

另以一次 `python3 -B` stdin 脚本执行（无新增测试文件、无临时文件）：

- 既有 `test_storage_save.ModelTests`：**8/8 通过**；未运行含报告文件写入的完整 driver 测试组。
- 用现有 REMOTE_PREFIX/REMOTE_RUNNER/NEW_ROWS 构造九段代码，仅 AST 提取 PLAN 校对并 compile：通过，未 exec 远端代码。
- 纯内存 MemoryStream 注入现有 run_console：九段完整帧、18次 CONTINUE、completed9、正常 final：通过。
- 同一内存流把 identity_before 分片置0：第4段观察后 STOP、没有 counts 及后续表读，记录 completed4/正常停止 final：通过。
- 补充 bool 分片、NULL 宠物 serial 均拒绝；`ff` 非法 gb18030 名字配 `name=None/name_text_valid=False` 原字节投影可保留：通过。

上述均为合成数字行/内存帧，不是实际 console、SQL 或服务操作。T532 专项已覆盖空集、六口袋、五口袋加库0、完整23/60地址边界、差异/重复/超限/metadata/public/catalog异常；复核没有重新启动已完成的实服或恢复验证。

## 未验证范围与交接

未验证部署 schema、数据库权限/实际返回、真实 close/offline、存档队列、当前账号锁、任何 SQL 样本或跨容器跨样本 serial 连续性；未验证成长/装备/时效全字段、其它资产 SQL、原子快照或崩溃耐久。两次独立真实 SQL 样本才有资格讨论跨容器 serial 保持，wire 不能补足该证据。

没有需要修复后才能集成的发现。root 可验收并集成 T532 单提交，本文由 root 统一提交；实际驱动接线与执行仍由 root 按当前授权边界负责。T533 报告后停止，不延伸研究或启动实服。
