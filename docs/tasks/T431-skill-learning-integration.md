# T431 root · 正常技能学习闭环集成

基线94d1d98，下一冻结提交含CONTRACTS T431–433。root负责可信配置provider（复用T420固定只读报告）、Standalone/web公共接线、独立审查/回归、实际NPC菜单与学习→I面板SP分配及恢复/保存。T432仅新会话文件/测试/任务单；T433仅新UI模块/测试/任务单，各隔离worktree。两任务公共接口见CONTRACTS，不同时改公共文件。

当前真实前态T429 epoch72/normaloffline73：slot2/1707120702，057/(92,112)，lv6、GP12000/SP5、空skills，12物品/6未复活宠物。学习需实际resource267实体与完整原菜单，不能拿资源ID当实体索引。没有活跃实服执行者；PID7824/loaded777ad87当前offline。学习配置已证明skill1/group0/3000GP/0SP，已有SP阈值requireSP1=3，均仅由服务器决定实际结果。只实现此已证子范围不取消全部技能目标。

已知低风险UI缺陷：真实入图时world-player reset仍会把preview地图标为“离线演示点”（T429点击诊断可见），root与学习接线时修正真实连接状态文案；不改变路径/协议。原Windows完整视觉与动作时序仍待。

当前已集成T432原5ddf68b→a33a8ce、T433原7943392→14d1e23、T434原a709094→7d0db04；root可信配置809ddd4、正常NPC/UI共享锁3c88ca0，后端MRO/state/API/对话/包观察已接。根复验43项会话、19组UI、5项新NPC像素、10项既有NPC资产与7映射测试通过；原NP267输出与agent目录逐字一致，16档案文件已复制var/milestone-archives/t431/t434-npc-art。T435只读主web3c88ca0做正常Chrome，T436只编写实服驱动，无角色操作权。默认完整回归和独审待，旧网关仍loaded777ad87/offline73，尚无本轮学习或SP实际发送。

扩大检查：生产199783b的3520项Python/107.584秒通过；默认Node先遇equipment/scroll旧夹具漏新UI，再遇shell旧固定七面板假设，补真实新增owner并显式列八面板，保留全部原行为断言后默认Node/地图/轨迹完整通过，无资源跳过。原两失败日志保留，未放松生产门禁。T437冻结199783b独审/43项独立复跑无具体阻断。T435 Chrome159正常前端9组/390px/石碑图像通过，root核73源+72HTTP+五图，原两个harness假设失败及最终pass均逐字归档。实服学习/分配/恢复仍待，T436正在交付驱动。

T436主验：2026-12-07 source e5539d7/loaded6ac6e91，epoch74实际菜单/唯一学习/唯一3SP及两取消通过，epoch76独立重登全所选字段保存。T438独立报告核对通过；两原report和六图已归档，verify_first_skill_evidence.py首次和check-only复核通过。当前offline77，角色057/(92,112)、GP9000/SP2、skill1 level1 allocated3，其余所选资产不变。恢复故障注入/SQL/其他技能仍明确未验。原基线段落是历史前态，不能用于重复run。
