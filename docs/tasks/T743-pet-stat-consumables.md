# T743 · 自有出战宠普通即时药品机制

状态：离线纯profile/意图及有限原证已交付，待root验收集成；未接API/UI/实服。实际基线7ea8ef0（生产代码与3dc4aaa相同）；隔离codex/t743-pet-stat-consumables，树/Users/jun/.codex/worktrees/t743/lrmm-web。
目标：有限确认T683十项零delay单一HP/MP药品是否允许给自有活跃宠使用，并立即交付有原证的纯profile/意图；不能推断十项都允许。不是全道具研究。
必读README、ARCHITECTURE、CURRENT、CONTRACTS相关消耗/宠物段、T683/T688、gateway/consumable_profiles.py、consumables.py、pet_heal相关权威身份、tools/research_hp_item.py/research_ordinary_consumables.py。已有主人84 slot03/85源减1/BD属性双证与不可补ACK已验，复用。
待确认：原客户端宠物目标入口/ID、服务器宠物归属/活跃/死亡/flags门禁、84正文、BD宠属性与85先后、满值和拒绝。原EXE/ASM/SCT/静态物品表只读白名单；严禁读取system.dat、账号表、凭据或广扫资料。
输出：docs/research/pet-stat-consumables.md、tools/research_pet_stat_consumables.py、gateway/pet_stat_consumables.py（确认后纯profile/意图）、tests/unit/test_pet_stat_consumables.py、本任务记录。只改上述文件。公共API/session/UI由root协调；不得改现有公共文件或缓存。
接口先向root提交简明提议，纯模型保留源完整记录和宠槽/资源/代际，结果必须实际85加对应宠BD，不复制主人或猜映射。无静默重发/恢复补ACK。若原证否定整类，交付确切依据和最小可用替代，不拖入无限研究。
禁止任何网络/API/SQL/Chrome/进程/登录/配置/共享缓存/旧项目修改。测试仅离线原证与synthetic模型，标注非实服。完成提交+测试+证据哈希+未验范围；停止树使用，独有var位置列明；只能待root验收。

## 本次交付

原证确认十项均可进入自有出战宠0..2分支；这是逐项SCT目标列1、已核固定require_type0/bit4/7为0、整个单一type1效果集合与宠分支共同结论，不由主人支持直接推断。原服务器只比较显式死亡status1，无HP>0门禁；纯模型有限允许status0含HP0，满值仍消耗一件。完整锚、接口、原哈希及欠项见 `docs/research/pet-stat-consumables.md`。

root已先确认独立接口方案；`gateway/pet_stat_consumables.py`冻结完整源及target活跃槽/generation/resource、共享RX barrier、实际85与对应宠BD双证、恢复67/68/BC不补ACK、终态锁定。每个observe显式opcode，当前主人身份/完整归属/写guard/共享经济锁/生命周期失效与API/UI仍由root接线。模型不发送协议也不更改世界。

原证工具复用已归档T683十行，不重扫静态数据库；原EXE/ASM/SCT SHA核验通过。16项新增纯模型和13项旧主人Stat针对回归通过，全部synthetic，未跑全默认或进行实服操作。

独有产物仅本树 `var/t743/`：source JSON (58858B, SHA eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e)、pet-stat-unit.log、character-stat-regression.log；三者完整哈希在研究文档。root验收后须先归档再安全清理任务树/分支。本任务交接后停止使用本树，无后台任务或共享缓存改动。实际宠物消耗、拒绝、恢复/保存及原Windows交互均未验，不标完整功能。

root审查22e17f4→f733915集成；重跑16新模型+13旧主人模型通过。root重跑原证工具输出SHA完全等于交付eedd532eada0a5b4714494495aa67c612411ae865fcf9f27266d23cece5f067e，源码窗口和十项有限范围复用归档，原证入evidence/t743-original-pet-items。纯组件有限验收，实际使用仍待T745/T746会话与正常界面。
