# T532 宠物所选存档纯模型

本任务仅新增 `tools/storage_pet_save_model.py`、对应 unit 和本文档。没有网络、SQL 执行、Chrome、registry、凭据或缓存操作；未新增 transport/driver，未修改旧模型常量。依据 T529 及 `docs/evidence/t529-storage-pet-save-schema.json` 的已核表归属和字段，复用 `storage_save_model` 的 TARGET/ACCOUNT/OWNER、严格 rows/uint/require 及固定角色 identity 校验。

## 固定查询与执行前提

九个 `QUERY_PLAN` 段：tables → role_schema → pet_schema → identity_before → counts_before → pocket → stored → counts_after → identity_after。表仅限 gamedata.u_hero、u_hench_1、u_store_hench_1；角色筛选固定 1707120702/slot2/type0。身份子查询解析账号，不输出账号 ID。口袋 WHERE 账号 + hero_order=2；共享库 WHERE 仅账号。不筛 position，因此异常位置不会被过滤掉。

调用者必须先验证三张真实 base table 和必要元数据，再用 `identity(identity_before)` 独立通过唯一角色、非零 u64 角色 serial、账号合法性和 `MOD(id_idx,10)=1` 门禁，才执行固定 `_1` 表的 counts/pocket/stored。模型比较时再次核前后身份及分片。门禁失败就停止，不尝试其它分片。元数据使用现成五个数字字段协议，但本模块维护自己的三表 tags；不能把九段一次无门禁发出后用最终 compare 代替前置门禁。

必要 schema 包含角色 name/serial/id_idx/hero_order/hero_type、口袋 id_idx/hero_order/serial/position/hench_order/monster_type、库 id_idx/serial/hench_order/monster_type。整数列须为整数类型，serial 须 unsigned bigint，name 须 char/varchar；DDL nullable 标志只记录，不容许实际 NULL 行。宠物实际数字还要符合所观测整数 schema 的位宽/符号范围。

口袋查询 serial,position,hench_order,monster_type，LIMIT24，最多接受23行；库 serial,hench_order,monster_type，LIMIT61，最多接受60行。前后计数必须相同且与完整行数一致。口袋地址仅0/<3、1/<20，库槽<60；同容器地址唯一，全部宠物 serial 为非零唯一 u64，跨口袋/仓库也不能重复。输出 serial 一律十进制字符串。

## 比较 API

`compare(data, public, storage_state)`：

- `data` 是九个段名映射到原始完整数字二维列表，不接受报告信封或任意 SQL/目标。
- `public` 是已有实测 public 投影，顶层 player/pets/pets_snapshot_complete；不是 gateway 的 world 外壳。模型自查固定 name/type、完整宠物标记、字典 key 与 storage/slot 一致及资源边界。允许实际全部0..23只角色宠物，不硬编码六宠或未来的存入/取回结果。
- `storage_state` 是实际 storage_session.state，含 complete/catalog。模型要求 complete=true、无 invalid_reason、owned目录，完整容量/金币/items/pets结构及每只库宠完整目录摘要。物理槽按原目录0..59校验，不假定槽号必须低于容量；不推断摘要含完整成长或 raw120。

返回 `selected_fields_match`、细分 checks、标准 `pocket`/`stored` 行（serial/storage/slot/resource）、角色 serial、前后核同的 counts 和明确 limitations。合法但不相同的资源/布局保留为 mismatch；缺失、错误类型、NULL、越界、重复或不稳定计数直接 ValueError。输入不被改写。

调用者仍负责最新实际完整 public owner、所选角色槽、epoch/目录归属、来源及正常 close/offline、strict数字帧和 console 正常退出；普通 dict 不能证明这些事实。最少包含上述必要字段的合成测试输入不构成实际 public 证据。

## 验证与未验边界

10个专项覆盖空集、六口袋空库、五口袋加库0、满23/60物理布局、资源/地址差异、身份/分片错误、serial/地址重复、NULL/错类型、schema错误及位宽、行超限/缺段/部分行/计数变化和 public/catalog必要结构。运行 `python3 -m unittest discover -s tests/unit -p test_storage_pet_save_model.py`。相关现成存档模型专项共同回归，结果见交付消息。

没有 pin 尚不存在的 T531 成功报告或 epoch。serial 为首次 SQL 观测，不能与 wire120、raw_hash 或旧槽1样本绑定；未声称跨样本不变或中间存入状态已经保存。本任务仅核实际全部宠物布局/资源及 SQL serial/归属计数，不核全部成长、装备、时效或其它资产 SQL；不证明原子快照、save queue barrier 或崩溃耐久。root 审查集成后才可组合现成 run_console 与严格数字帧执行真实查询。
