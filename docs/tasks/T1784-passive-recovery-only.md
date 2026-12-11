# T1784 · 六口袋低生命宠物的无战斗回复

当前993普通208 Lv22/91HP29MP不满足普通成长的半血/fullMP前置。复用fireball_growth_once、GrowthAssets、MotionLedger新增显式recovery_only：仅023、六口袋、普通208 Lv20..22、活宠与合法当前14stats，独立于prepared/recall_only/wounded/checkpoint。正常summon后最多240秒只读原BD，满值或到时均只走正常recall，不扫描目标、不攻击、不结算，不创建成长checkpoint。原普通成长150秒及准入布尔表达式保持，AST与已有原证回归已核。

资产门保留全量原包/RX/SSE/运动/HTTP证明，并从初始口袋stats重放全部自然HPMP；任何下降/越界、owned伤害或死亡、B6/B8/46/BE都拒绝，后来回复不能抹去。等值BC仅在已确认summon/recall原区间、完整生命周期原证内各一次；全部14stats/synergy须相等。生存/回复范围只允许普通召唤与召回，不修改游戏规则或掩盖旧986健康停止债。

相关34项、旧checkpoint/map/wounded/motion等38项通过，最终变更后19项复验通过（组间有重叠，不相加作独立数）。新5组测试含最新993低生命范围、真实旧召唤前缀、全满仍零攻击、240秒超时正常召回、伤害/死亡/恢复历史拒绝。T1785真正root回调+生产生命周期的完整合成回复/召回及损伤停止两组通过；原组合01初始种子标记误用于召唤，改fixture调用生产initial=False后02通过；原失败保留。公开测试01误用方法名_phase，改为实际_stage后通过。所有新回复仍离线，实服另验。

实服候选T1785复用已接受993六口袋CompletedGrowthReference(flow=recall_only)，总360秒、初次summon须30秒内、recall须300秒内、被动观察最多240秒；只有root有操作权，零学习/分配/攻击/移动/技能/经济/恢复。需fresh核运行源/无人使用及offline994后才执行；未决结果不重发。
