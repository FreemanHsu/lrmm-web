# T970 · root公共移动后4/9/10范围资格

基线33ea78cd，root隔离树codex/t970-move-cast-integration。T969纯几何dcac1313→f98f6de9已在此树待集成，主库不变以供T968只读自然结束观察。无子agent实服权限。

只扩4/9/10本人到静止当前怪物分支，不修改服务器规则、不造arrival。原T960证明可以从最新实际C/T的完整剩余native运动范围推导8格内充分条件；远C近T仍拒绝。T969固定纯几何只允许非静止C/T，长段保守方形全内图且attrs<100。旧静止分支保留。

root实现统一owner motion意图代次：普通72、stop、attack及任何底层motion发送在等待锁前作废旧资格。当前入图记录所有曾issued及seen目标，重复目标不授予新移动范围资格，避免A/B/A旧75重新认证；唯一新目标必须在真正write gate之后观察到匹配当前75，且send返回成功。未决/不同queued目标、未知/攻击污染、旧epoch/client/world/zone/entry均不能授权。资格携带当前motion_revision、单调命令代次，当前collision token在98最终write gate重验；不通过只零写或沿现有未知发送恢复。

新资格只供98选择/最终写门；已写98的MP/99收据仍按既有当前会话、角色与目标代次规则，不让随后被拒绝的新移动意图抹去已发施法结果。公共只读投影不让HTTP自带proof授信。

正常UI仍要求当前普通移动流程确认为local reached，且当前剩余范围/命令资格满足8格；不显示“服务器已站定”，不改latest.cell。选择/确认之间owner revision、命令代次、碰撞或目标前像变化撤销预览。刷新不能恢复历史local reached。既有MP/99、去重、0/14、完整资产门和当前怪物静止/存活/身份守卫保持。

验证：生产Connection锁、queued72/stop/attack、重复目标ABA、错代/碰撞/动态出口、远C近T、完整剩余范围允许一次98、旧静止4/9/10回归；正常页面合成导航reached而wireC/T不等的有限流程。真实验收需root后续fresh单账号操作权，不借旧移动或其它技能记录。

T971只读审查指出底层无ticket发送不能记录未知issued目标；已改为unknown entry latch直到fresh66 reset，不能由后续普通move洗白。正常已签ticket路径不受影响。T972补真实Connection锁与drain有限测试，T973正常Chrome合成流程待主验。
