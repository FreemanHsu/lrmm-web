# T703 root原NPC学习族集成

目标是通过既有NPC267原菜单、费用预览/取消/确认、49/46/BE及A7权威结果，学习其他已经接入施放机制的角色技能；保持原共享锁、完整资产前像和异常恢复。T700仅纯原证/配置模块，T702仅会话/专项，root负责当前配置、可信provider、普通只读菜单政策、UI、构建/实服。共同bd72849，无agent实服权限。

84c1905固定只读四行SELECT已完成并正常console退出，当前1/2/3/7均prerequisite_group0/learning_sp0，learning_gold分别3000/5000/4000/4000；报告t703-learning-config-01，lease released。结果仍需与T700原证分类逐项核对，尚未开放新学习能力。不是进程内存或真实学习成功。

root UI参数化当前候选/收据的skill与名称；只允许1/2/3/7，完整expected只排除本次待学技能，不再因已学回避阻止其它技能。保持原HTTP形状、未知锁存/一次刷新不重发、晚HTTP/SSE和旧会话隔离。21 DOM组及transport通过，新增已学回避→另三技能预览/取消零POST/一次确认/错49不完成等边界。旧“skill2未知”用例改为仍未开放的skill4，保留跨skill回执拒绝；这是能力范围扩展，非放宽结果匹配。真实浏览器与实服仍待集成。

T702内部可信_skill_learning_paths默认只旧PATH，root将绑定T700被当前provider允许的精确路径。完整连续前向原菜单绑定context/entity/revision后唯一决定skill；客户端skill仅匹配，不能凭text、回退菜单或最终201推断。原Lua83/88返回上级分类不一致已记录，回退/跨分支清链重开，不修服务端。
