# 历史映射研究与自研版升级边界

v0.9 采用空白新世界。1707 旧档仅保留，不导入以下投影。自研 v0.3 结构逐版升级参见[真实 PostgreSQL 验证](../internal/store/v03_upgrade_test.go)，以原 001–006 摘要和等价测试数据为起点。备份恢复仅使用[候选版隔离流程](../internal/archives/README.md)。

## 旧档映射研究

在仓库根运行 `python3 -B server/migration/test_projection.py -v`。只有 Python 标准库，读取 [合成输入](synthetic.json)，用临时 SQLite 写入、关闭、重开、核对姓名、身份、位置和资产，再验证相同输入复跑与冲突拒绝。三组测试含 21 个异常子例。该练习只处理固定字段投影和一个已审查的落点，不接收真实档案，不证明生产导入、真实登录或 PostgreSQL 恢复。数值边界特意同时出现在同一虚构角色上，不代表合法养成进度。

[逐表去向](mapping.tsv) 涵盖 72 个业务逻辑表和系统库通配。箭头均指待验证的关联，原 MyISAM 无外键保障。候选新模型使用独立内部 ID，另记来源世界、旧类型、旧序列号、旧账号与槽、导入批次和输入摘要。业务唯一键跨批保持稳定。以下为导入建议与阻断规则。

|历史字段与证据|新模型和门禁|
|---|---|
|Member.Player 的 PRIMARY 是 id_idx+RegDate，PlayerID 有唯一索引。u_hero 的 PRIMARY 是 id_idx+hero_order，name 为普通索引。gms 文件 0x79420 按二进制查名，0x79450 按账号槽查角。[创建研究](../../docs/research/character-creation.md)给出槽 0..2|account_link 将唯一核对过的旧账号映射到新身份，禁用旧凭据，另行建立认证。若同 id_idx 多条、角色槽冲突、姓名规范化碰撞或封禁状态不清，账号暂不可登录。character 不用槽号做永久身份，删除再建也不继承旧资产|
|u_hero.serial、exp 为 u64，gold 为 u32。zs1 0xe1ea8 和 0xe2830 读写 now_zone_idx、now_zone_x/y、init_pos_layer、revive_zone_idx、baselevel、gold、exp 等。gms 0x795f4 创建列表不含 gold|serial 和经验用 NUMERIC(20,0) 加 0..18446744073709551615 限制，经 JSON 用十进制字符串，角色及宠物 serial 要求正数。余额用 BIGINT 约束原 u32，独立核对 u_store.store_gold 与公会金，不由模板推算。保留原经验和等级，不套新曲线重新发奖。坐标与入口层、复活区分列，按版本核验通行；当前样本只认 057 [91,110]，无效点冻结待核|
|u_hench_{id_idx%10} 按角色加载，position 0 出战 0..2、1 口袋 0..19，加载排除 2。[持久身份](../../docs/research/core-save-and-rates.md) 与 [仓库分片](../../docs/tasks/T529-storage-pet-save-scope.md)；u_store_hench_{id_idx%10} 只按账号，hench_order 0..59|pet 按 serial 连续追踪，物种 monster_type、名称、位置均不能替代身份。出战、口袋、账号仓库、公会仓库独立命名空间。查错片、超界、重槽、跨容器重号及孤儿，position 2 单列冻结，不自动转仓库。不把仓库 speed_spell 强并 speed_skill，max_baselevel 在随身为 u16、仓库为 u8，race_val 方向相反为 u16/u32，不截断|
|[背包和装备 SQL 修正](../../docs/tasks/T005-inventory-move.md)、[核验程序](../../tools/check_equipment_save.py)、[仓库边界](../../docs/tasks/T460-storage-server-contract.md)。u_item.socket_type 0 为背包 0..79，2 为装备 0..14，u_store_item 仅账号和 socket_num 0..59|item 保留 serial、item_idx、count、opt、opt_level、synergy、synergy_level、duration、last_check_time。[原版可堆叠物创建可置 serial 为 0，拆分复制 serial](../../docs/research/inventory-split-merge.md)。按归属、容器、槽和来源版本分配独立堆 ID，保留旧序号，不得去重吃掉另一堆。合成例用已知 3704 堆，验证零值与非零复制值。非堆叠物按实例与定义双核，缺行为空槽，非空要求正数并校验上限、装备部位和单件数量。仓库物理范围不等于可用容量。宠装 item_idx_N、item_serial_N、item_duration_N 逐槽保留，item0..2 另存，含义或归属不明冻结并比对穿脱前后全列，严禁生成第二份。计时见 [T718](../../docs/tasks/T718-duration-recovery-review.md)，未知基点不归零|
|zs1 0xe1188/0xe26e4 为 u_QuestLog，0xe121c/0xe2788 为 u_hero_quest。两表都仅有角色普通索引。[历史 F04](../../docs/FEATURES.md) 与 [任务 1 对照](../../docs/tasks/T596-quest-completion-save.md)|quest_progress 分别存 quest_index、quest_state、start_time、end_time、end_count；quest_switch 存 switch_number、success_count、success_time。角色加任务号或开关号逐项排重。缺行、NULL、0 分开。样本只放行任务 1 状态 2、结束数 1、开关 7/8/1000 各 1，不含补发，其他任务按各自脚本核对，禁止从开关推导新奖励|
|Web_Account.GameTail 与 GameTail_Event、gamedata.u_BillItem_0..9。zs1 0xe16e4 检查 RESPEND，0xe25d4 格式串中 nKey 与 ServerID 间疑缺连接词。_0 的 nKey 有符号且 TakeType 非空，其余相反|billing_hold 按来源、账号、ServerID、nKey、子类型逐项核单。zs1 080613cc 与 0806a08d 起的加载及插入分片为 IdIdx 模 10，SQL 片段无法证明运行结果或外部系统也采用该规则。未获发放记录、所有分片与仓库一致证据前，冻结相应权益与关联资产，不由日志或标志补发|

## 正式演练前的阻断条件

1. 只从一致停写副本建立只读清单，逐个物理表核版本、行数、主键及重复，所有列先建去向。未知列、冲突和孤儿留在受限隔离区，报告只出原因、计数和不可逆引用。系统权限、密码、身份资料及原日志不进入新服。严格按列验证原始字节、解码、往返及重名。旧角色名声明 utf8，宠名可为 latin1；多编码歧义、替换字符、时间零值和时区不明均不猜测。
2. 按所有者及其共享仓库、公会等相关实体闭包核对。每类应满足源行数等于映射、明确排除、隔离三项之和。逐一比较序列号集合、槽位、相同属性分组数量、钱包、经验、任务及装备明细。非堆叠资产跨类别同号在样本中从严冻结，待证明命名空间独立再分开。任何无法解释的差异阻止相关角色及依赖实体开放。
3. 先核输入摘要与版本，重复相同批次返回既有结果，内容变化需新审查。以事务写入 ID 对照、资产、余额及审计，不触发新角色初始化、任务奖励或定时发放。只读重开核对，再做独立恢复、重登和并发验证。正式切换前仍有未解释差异则禁止开放写入。S1 仅用新建合成身份，真实迁移与恢复属 S8。
