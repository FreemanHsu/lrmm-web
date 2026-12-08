# T772 · 低级火球419受击动作接线

root实施，基线a8442cb，依据T770已root复跑96步原像素及固定PE结论。输入旧low presentation、gameplay.sprite和world-player；输出仅本次命中创建的419 action4完整12步/24真实阶段。绑定新增targetAction4Steps=12及targetAction；root仅当完整8方向12步50ms且资源419才授权，初批目标当前展示idle0才能启用；攻击/移动/死亡/换代立即撤销且不补播。该保守范围不能当原移动状态全等。保持高5/宠治疗action2入口与网络权威行为。

命中槽创建后先step0，下一实际logicTick才推进；满24阶段结束，独立于粒子350/750ms寿命。Windows创建同tick原相位、现450ms攻击启发和非419资源保留限制。相关Node边界及正常Chrome原画接线即可，不重复实服经济链。证据归档并更新CURRENT/FEATURES。

## 根验收

T770只读probe root独立重跑：25448B，hash ccad40c8237884f1f7de33820876dd52f348cd8b6899ab105c98b88d40c404be，归档evidence/t770-target-action-source.json。完整原33帧新增25组Node通过，含24tick末步、短粒子结束后姿态存活、非idle/未知clip拒绝、攻击/死亡/换代取消且不恢复。首次旧限制枚举断言仍写全action4缺失，按新增419有限行为同步名称后通过，未改机制消错。

正常Chrome t769-low-fireball-browser-t772 37检查/11.095s，实际生产sprite drawImage精确419/action4图集纹理经包装观测，每个等级均命中才出现；原粒子音轨与暂停/历史清理保留。高5共享sprite回归11检查/3.601s通过。所有源hash稳定，浏览器/server关闭，无新实服连接或资产变化。root查看level3-impact截图。无全默认/经济/实服重跑，不冒称Windows相位或非419完整动作。
