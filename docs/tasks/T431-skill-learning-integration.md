# T431 root · 正常技能学习闭环集成

基线94d1d98，下一冻结提交含CONTRACTS T431–433。root负责可信配置provider（复用T420固定只读报告）、Standalone/web公共接线、独立审查/回归、实际NPC菜单与学习→I面板SP分配及恢复/保存。T432仅新会话文件/测试/任务单；T433仅新UI模块/测试/任务单，各隔离worktree。两任务公共接口见CONTRACTS，不同时改公共文件。

当前真实前态T429 epoch72/normaloffline73：slot2/1707120702，057/(92,112)，lv6、GP12000/SP5、空skills，12物品/6未复活宠物。学习需实际resource267实体与完整原菜单，不能拿资源ID当实体索引。没有活跃实服执行者；PID7824/loaded777ad87当前offline。学习配置已证明skill1/group0/3000GP/0SP，已有SP阈值requireSP1=3，均仅由服务器决定实际结果。只实现此已证子范围不取消全部技能目标。

已知低风险UI缺陷：真实入图时world-player reset仍会把preview地图标为“离线演示点”（T429点击诊断可见），root与学习接线时修正真实连接状态文案；不改变路径/协议。原Windows完整视觉与动作时序仍待。
