# T743 · 自有出战宠普通即时药品机制

状态：已分派，待验收。共同代码基线3dc4aaa；隔离codex/t743-pet-stat-consumables，树/Users/jun/.codex/worktrees/t743/lrmm-web。
目标：有限确认T683十项零delay单一HP/MP药品是否允许给自有活跃宠使用，并立即交付有原证的纯profile/意图；不能推断十项都允许。不是全道具研究。
必读README、ARCHITECTURE、CURRENT、CONTRACTS相关消耗/宠物段、T683/T688、gateway/consumable_profiles.py、consumables.py、pet_heal相关权威身份、tools/research_hp_item.py/research_ordinary_consumables.py。已有主人84 slot03/85源减1/BD属性双证与不可补ACK已验，复用。
待确认：原客户端宠物目标入口/ID、服务器宠物归属/活跃/死亡/flags门禁、84正文、BD宠属性与85先后、满值和拒绝。原EXE/ASM/SCT/静态物品表只读白名单；严禁读取system.dat、账号表、凭据或广扫资料。
输出：docs/research/pet-stat-consumables.md、tools/research_pet_stat_consumables.py、gateway/pet_stat_consumables.py（确认后纯profile/意图）、tests/unit/test_pet_stat_consumables.py、本任务记录。只改上述文件。公共API/session/UI由root协调；不得改现有公共文件或缓存。
接口先向root提交简明提议，纯模型保留源完整记录和宠槽/资源/代际，结果必须实际85加对应宠BD，不复制主人或猜映射。无静默重发/恢复补ACK。若原证否定整类，交付确切依据和最小可用替代，不拖入无限研究。
禁止任何网络/API/SQL/Chrome/进程/登录/配置/共享缓存/旧项目修改。测试仅离线原证与synthetic模型，标注非实服。完成提交+测试+证据哈希+未验范围；停止树使用，独有var位置列明；只能待root验收。
