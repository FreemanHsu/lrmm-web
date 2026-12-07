# T347 — 四图低级普通怪配置最小查询

2026-12-07，离线准备；本任务没有联网、console、凭据读取、游戏动作、服务进程操作或共享缓存改动。root 单一执行实际查询。仅新增工具、专属测试和本文件，root 审查提交。

root 后续发现奖励背包 8115×10 在当前原目录为“宠物复活卷轴”（type4），因此当前优先确认并接通该正常物品入口，推进复活→召唤。本固定配置查询**暂未实查，当前不立即执行**；保留以支持后续 NPC 正价复活前置，不继续扩展筹资研究。

## 范围与判断

为 T344 普通击杀取得 GP 路径只补一个具体未知：已接 057/111/112/130 配置是否有 `start_base_level<=3` 的普通怪物出生行。T033 只筛 `core_rate>0`，不能排除 `core_rate=0` 的低级怪，不复跑或扩解旧结论。本次不研究新地图、全怪表、金币/伤害公式、掉落率，不重启已完成玩法验证。

固定单条 UNION ALL SELECT 仅访问 `S_Data.s_zone/s_mob/s_monster`：四图 `idx/mob_able`；候选 `s_mob.idx/monster_type`、`s_monster.start_base_level`，全部六组 `zone_idx/birth_zone_layernum/appear_rate`。不选择名字、用户、资产或秘密字段。候选保留零 appear/layer，不推断其含义或擅自排除；输出仅列匹配四图的组，保留 group 编号。level0 也按请求的 `<=3` 记录，不能称其有效可打目标。

最多 64 个候选，查询第65行作为上限哨兵；饱和拒绝结论，不静默截断。四图必须各一行，额外有界 COUNT 必须与候选行数一致，避免已有 numeric parser 丢弃行后误报无候选。NULL 变成 -1 并拒绝。所有数值、列宽、marker、重复和范围均校验；没有用户 SQL/地图参数。各 SELECT 分支不是原子快照保证。

## 复用与执行边界

直接复用 T310 实际采用的 `check_starter_reward_save.REMOTE`，不改共享 helper：自有 shell 单次登录、192字节确认分片、凭据 stdin/内存、DB密码确认关闭回显后传输、固定 mysql 查询、正常退出。旧 `run_console` 的 allowlist 是别的任务，故本工具增加薄 wrapper 只注入本固定 QUERY；不开放 query 参数、不复制远端协议。已有 shell 拒绝且不退出它；查询正常返回（包括 SQL 错误）先正常 logout。超时/未知提示只关闭自有 transport，不能盲 exit、重试或自动恢复，root 检查后续状态。

复用 T338 `offline_state/expected_offline`，要求 `world=null`、offline/not connected/not ready、明确当前 epoch/retry、close=epoch-1 且三角色 complete close；取凭据前、console前、console后均新 GET。失败仍清空凭据并再次核离线；transport丢失的登录/退出为 unknown，不能把共享旧 diagnostic 的 false 当作未发生。只记录数值配置、固定诊断枚举与源码哈希，不归档原 console、SSH stderr、异常文本或凭据。

root 执行前自行新核当前自有网关/独占操作权与 loaded 源；PID/commit 参数是明确 attestation，不伪装进程核验。任务下达时 offline34/retry0/close33 只是历史基线，工具没有硬编码它。`--print-source-digest`/help 可离线运行。实际入口必须同时提供 `--execute-fixed-query --exclusive-root-lease`、`--gateway-pid`、`--source-commit`、`--loaded-source-commit`、`--source-digest`、`--expected-offline-epoch`、`--expected-close-epoch`、`--expected-retry`、`--setup-doc` 和新 `var/*.json` 的 `--output`。不自动发现凭据路径、不覆盖报告、不访问旧资产/receipt/journal。

## 验证与限制

专属测试使用已有 fake socket/time 与合成数字行；覆盖六组映射、零候选完整性、漏行/重复/NULL/越界/上限、固定只读 SQL 与 CLI拒绝任意SQL、stdin不泄密、已有shell拒绝、SQL错误正常退出、超时/设置失败关闭自有 transport、当前epoch/retry/close门禁、错误后凭据清空和离线复核。测试命令：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests/unit -p test_lowlevel_spawn_configuration.py`。

离线执行结果：6 tests / 0.147s，OK。未运行实际查询，不把合成测试行作为配置事实。

本文件交付是**查询准备，不是当前配置结论**。实际查询后也仅证明所选数据库配置，不证明当前 ZoneServer 已加载、实体位置/存活、lv1/HP16可安全击杀、正 GP、1024 GP 足额、收费成功或恢复持久性。`runtime_spawns_verified/combat_safety_verified/funds_obtained` 始终 false；真正战斗和资金闭环由 root 在正常玩法授权内另行判断。

root离线主审：固定三部分UNION ALL SELECT与192字节既有REMOTE复用已读，6tests/0.146秒复跑通过。未执行新SQL，未核当前数据库空值/非目标zone哨兵域；若将来固定解析域不符必须保留失败，不能把缺行当无候选。当前优先核8115原用途。

## T359后root启用前修复

召唤收回已真实完成，root准备使用本固定只读查询为下一普通战斗/GP闭环选择现有地图目标。首次离线`--print-source-digest`拒绝，定位到source_fingerprints误写gateway/starter_reward_save_model.py，实际在tools/；原6项全mock未触及真实路径。改正确目录并新增真实文件摘要测试后，暴露`--print-source-digest --expected-retry 0`被truthiness误接受，改按None/False身份判断混合参数。最终7tests/0.147秒通过，实际digest成功；均发生在任何SQL/凭据读取前，不属于实服失败。
