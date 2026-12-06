# T056 固定自疗当前数据核查
主agent独占只读SQL控制台租约，游戏当前offline，八宠/30物品不动。只运行固定SELECT S_Data.s_SkillData WHERE skill_index6/level5，字段在T045 FRM已确认；随后只读运行ZoneServer和磁盘EXE hash。不改表、不修改概率、不施放、不登录游戏。工具check_selfheal_context.py读取凭据仅内存，不输出原控制台或身份；每次完成退出控制台。当前数据库值不等于进程内存配置，真实MP差额仍需下一阶段正常样本。

2026-12-07完成：固定SELECT结果[6,5,70,8,0,70,0,4000]；运行4894/4895及zs1磁盘ELF SHA均5746dc0f…cf58bb，与T045/T053相同。两次控制台读取均退出login提示，租约释放。证据t056-selfheal-context.json；未读进程内存，实际70MP扣减仍待正常施放确认。
