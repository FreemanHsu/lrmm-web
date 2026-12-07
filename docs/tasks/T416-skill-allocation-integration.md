# T416 技能点分配正式接线（root）

基线80521a2，集成T411 44add28、T413 80521a2、T414 d1173dc，可信配置T412 a711385。root独占公共生产文件，子agent仅离线新文件，真实操作权仍root。

已接正常I面板单项预览/确认/关闭取消未发草稿、全局互斥UI、快照/当前SSE/清空/重绘；共享门禁仅检查其他UI自身busy，避免把自己的预览递归锁死。服务端SkillAllocationSession进入生命周期链，/api/skills/allocate严格输入；配置仅内部provider。47原包严格解析且不捕获未初始化尾4，当前已发送意图才部分替换原完整skills，46绝对余额与47双证一致确认。未拥有/49失效恢复；畸形已拥有47保留上次rows供诊断但completeFalse/余额未知，冲突恢复，绝不把部分解析写入权威状态。

定向62 Python（实际生产dispatcher）+20组UI+SSE运输隔离已过；默认回归进行中。尚无实际48发送/成功、Chrome完整接线、拒绝/断线/保存实服验收，不称完整技能升级已完成。

root生产独审：T414实际dispatcher9场景通过，未拥有/未write_started/畸形/重复47/矛盾双证/共享锁/旧连接，无raw47capture。默认Python3368/102.582秒通过；Node先因两个旧测试只初始化旧paint成员而失败（无生产报错），补真实SkillAllocationUI成员并增加其互斥断言后两个24/19组通过；从growth_ui到末尾所有Node/地图轨迹继续通过，无资源跳过。完整首轮失败日志保留var/t416-default-regression.log，修正结果var/t416-equipment-js.log、t416-scroll-js.log、t416-remaining-js.log。未重复已通过Python。

T417真实离线Chrome发现390px长选项label最小宽度导致520px横溢，已约束该section label flex/min-width和select/input宽度，待复验。T415实服发现成长错误继承装备空间位置门禁：T399原件BB只当前hero/index，不依赖位置；独立_growth_ready保留原当前上下文/完整资产/活着/共享忙碌，删除非本机制的静止位置要求，不改变空间证明；新增两回归和28成长+36技能session通过。真实成功BB仍待。
