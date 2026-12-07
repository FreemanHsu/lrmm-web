# T412 固定技能分配配置读取

root准备一次只读查询：S_Data.s_SkillProperty skillIndex1..31的maxLevel，以及s_SkillData对应skill_index/level/requireSP。字段依据T409原FRM/loader/原算法；复用T387已验console适配与凭据内存/输入流、固定source/三次offline守卫、不重试/正常退出机制。无任意SQL参数、不读玩家存档、不改服务/数据库。

固定UNION ALL含两数据分支及对应相同条件/limit的计数。property LIMIT32、data LIMIT311，精确31唯一property、最多310唯一(skill,level)，COALESCE(-1)使NULL拒绝；丢行/重复/饱和计数拒绝。实际原值全部保留，max1..9且阈值齐全/u16/非递减才提供supported_profiles，不支持的配置有明确原因，不能静默钳制或据表值冒充运行内存。

CLI沿T387，必须root独占、fresh offline/close/retry、已核PID/loaded、冻结source及新输出路径。默认import/help/digest不联网。输出只有固定配置/脱敏诊断；密码不进argv/stdout/报告。实际执行待root调度，本工具不证明48成功、等级/消费或持久化。

离线定向测试核合法完整31技能配置、原值保留与不可用原因、重复/丢行/NULL/计数、固定查询/混合模式拒绝及原适配器stdin边界。无需重复T387完整虚拟socket/console协议回归；共享REMOTE代码未改。

实际01成功：root/source c5fcf7d、loaded04ecb1d/PID89801，三次offline58/close57不变，console正常退出。31 property/140 threshold、31完整可用profile，无缺失/不可用。root复核所有来源SHA及报告，归档../evidence/t412-skill-allocation-configuration-01.json（SHA1ec6a5dff3b796ea64bf2611373c0dda4fcc912f273ed7d489d4f6a6857ecb00）。静态可信provider只据此表提供副本，运行46/47仍权威；不证明升级成功。5定向工具测试通过，复用未改REMOTE协议守卫。
