# T424 — 角色独立奖励基线与记录

2026-12-07；基线 `75ca00c77865c7f7314529804390f8eef1014182`，任务分支 `codex/t424-character-reward-model`。仅修改两个奖励模型，新增本文件及 `tests/unit/test_starter_reward_character.py`；旧测试未修改。遵守 CONTRACTS T424，复用 T422 的兼容边界、T248/T254 已验旧角色领取事实，不重新研究或操作旧奖励。

## 交付接口

- `character_baseline(snapshot)`：`lrmm-starter-character-baseline-v1`，相同 PROFILE 和原 slot/name/type identity_scope；完整130、空背包/装备/宠物/技能/任务、nickname0，保留严格合法的已有 GP/u32 与 SP/u16。没有等级条件。
- `_baseline` 按精确 schema 分派重算规范证据及 digest；`canonical_baseline` 未改。后态使用保存的 before GP/SP，旧基线本就要求两者0，故旧目标、字段顺序和规范摘要不变。其它奖励资产与随机宠物规则沿原比较器。
- `CharacterStarterRewardJournal(path, identity, *, create=False)`：身份是 host 提供的可信当前角色描述；新顶层 `lrmm-starter-reward-character-journal-v1` 含精确 identity，空本也绑定。`identity` 属性返回副本；`state()` 同时公开该 schema/identity。
- `create=False` 缺失拒绝；精确布尔 `create=True` 只在文件不存在时用原 AtomicJSONStore 的锁/CAS、file fsync、原子 replace、directory fsync 完成空本初始化，初始 revision0。已有本、损坏本、身份不符均拒绝，不覆盖或自动重建。并发创建输家 CAS 失败。
- `_validate_character(value, identity)` 为纯重算入口，可供 root 只读检查；默认 `_validate(value)` 及 `StarterRewardJournal` 仍只接旧 schema/旧 baseline。
- 任意 prepare 的完整 baseline 必须匹配绑定身份；postcondition 写入也提前拒绝异角 snapshot。纯 `compare_postcondition` 仍可返回明确 identity mismatch，以保留诊断用途；不能把异角比较结果伪装本角色持久证据。
- 小范围初始化/意图/身份检查 hooks 共用原状态机，prepared 重启不可再发送、may_have_sent 墓碑永久、来源封口、首次完整后态、存储故障锁定与 uncertain_mark 全部沿用。没有复制整个状态机。

## 验证

所有 journal 为系统临时目录的合成内容；没有读写真实 var/journal、凭据、SQL、18800、生产缓存或进程。没有新资产操作，没有新角色/namespace 登记。已归档 manifest 仅由旧测试按既有方式读取。

- 首次90项暴露共享 validator 的 request_id 局部变量与新增身份参数重名，已修为独立 selected_identity；未改旧测试期望。
- 最终定向 **92项通过，4.485秒**：`PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=tests/unit:gateway /Users/jun/Repos/lrmm-web/.venv/bin/python -m unittest test_starter_reward_character test_starter_reward_snapshot test_starter_reward_journal test_durable_json_store`。
- 奖励相关旧回归 **269项通过，51.112秒**：同环境 `-m unittest discover -s tests/unit -p 'test_starter_reward*.py'`。该轮启动时新文件为17项，随后加两项存储身份/跨版本反例并加强畸形 post snapshot 的 ValueError 路径；这些最终改动包含在上述92项。CLI拒绝参数和模拟 launch_chrome 失败输出是其既有负例，不是实服或实际领奖失败。
- 新文件共19项，含非零/最大余额保存、余额变化差异、严格类型及空资产/屏障、精确schema、旧完整规范输出SHA、旧validator/墓碑、空本身份与副本隔离、跨本同request、异角后态拒绝、损坏/换本不重建、重启prepared/marked及两stage、持久证据重标身份拒绝、并发创建CAS、旧实例CAS、mark写/file fsync/replace/directory fsync四阶段失败与初始化失败。

修改前从原代码固定、修改后逐字规范JSON SHA一致：baseline `ca33c7d45df655bd316c68fe45a5d0946b44e70c369c3129d8471044a65f3933`，destination comparison `8fd809e3f1b9e8bd862687c906d05b75f8e51cfd9d1dc690de52569334a8e63b`。对应内部digest分别 `4b97d15774e8f9656f821857743e70f644bc5553158daf502755e1b6e62130c4` / `33e65732d6a30fdc205890a70ad54ea5d0a16eeff04e0167f175e90698b11207`。

## 剩余交付边界

root 继续实现持久 namespace 注册、旧角色永远指向原本/只读墓碑、全局 epoch 水位、operation 捕获 journal/context、选角/换服/重登和 UI revision。模型不认证 account，不检测删角重建，不防可信 host 故意为同一身份另建新路径；这些由持久登记合同约束。初始化失败后不能把重新实例化当自动恢复流程；host 必须保留缺失/故障事实及初始化状态。正常可玩入口及新角色真实唯一领取/保存仍待 root，不把本次模型测试当玩法已交付。

任务提交后停写等待 root 集成；本树无 var 证据产物需要单独归档。每里程碑由 root 按合同确认集成/补丁等价、停用及完整工作树清洁后整理工作树/任务分支，保留未验/活跃成果；本任务不自行删除分支或改 main。
