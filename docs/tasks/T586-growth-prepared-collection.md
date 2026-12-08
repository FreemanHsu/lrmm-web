# T586 正常成长后继续任务采集

基线67e25b6；root独占driver/tests及实服，短期t586_growth_review只读复核完成，无网络/改动/树。当前角色offline180/003最后75[142,138]→[142,137]/Lv8/HP8/25/free34/GP56295/3704槽12×2。T585固定SHA及完整事件重建确认前像；旧UUID不重放。

正常角色UI按10力量+10准确逐点选择/确认，最多20次，唯一UUID、原expected、单BB03、33字节BC投影、free减1与对应SSE收据；完整其它资产继续重放。实际属性不预测，也不声称某种公式或伤害收益。低HP存活可成长；全完成后视实际HP正常使用最多1瓶3704，2→1。随后原有限80移动含stop/3次20秒战斗/3三珠拾取/1恢复，半血停止规则保持。

独立审查8点已核：BC预算更新latest；成长收据位于state顶层；恢复保留旧epoch+prior_session且清当前history；timeout/conflict自动恢复须补已派发成长的精确归属清理，不重发。driver已接以上；现有完整assets重建不放宽。实际加点/拾取/成长HUD同会话仍待本次观察。

第二次独立diff审查发现并修正：BC确认后自然BD可改变当前HP，收据须匹配原BC observed，当前资产按后续vitals重放；自动恢复retry先增、epoch后增，增加最多8秒只读等待，仍需原close/角色/地图/zone完整证明才关闭，绝不重发。新增对应专项；固定前像及原始失败报告未改写。

HUD Node通过。新增自然回血测试首次26项中1失败：合成fixture把收据stats和玩家stats引用同一数组，修改玩家时同时改写旧收据；改为独立快照，不改变生产/driver断言。失败结果已保留于任务记录，重跑结果另记。此前25项通过。尚无真实游戏操作。

修正合成快照引用后26专项全部通过（3.137s），未修改生产断言。启动过但未登录的自有网关47122已在offline180/0zone后关闭，冻结修正提交后再启动。

## 实际01（931ca2a）
fresh180→181新66确认003[142,137]/Lv8/HP8/25/free34/GP56295。正常20次BB/BC逐点confirmed，free34→14，实际力量17/准确15/maxHP38。随后唯一3704 UUID 1e04b72b-7235-48f6-9024-af087bf49bcd，槽12×2→1/HP15→38。正常一次move/一次攻击252/4:260，实际伤害0/0/11/8并死亡；自然B8升8→9/free19/maxHP41，B6经验2500/base2100/next3028，BE56295→114290。真实四70：4375、5904、356各1，核心252variant1。

报告failed：driver对kind1核心先取item字段抛KeyError；root用原实际混合drops复现，非生产拾取失败。未发81、未恢复、未拾取。正常cleanup关闭attempt181→offline182/retry0，其它资产完整重建无变化。最后75[143,120]→[141,117]位置污染，保存待新66。root核214源/155Git及174非认证包，20原BC与每份收据、唯一85、B8/B6/BE、伤害和四掉落全部核对；见review_growth_prepared_collection.py与evidence/t586-root-verification.json。网关47209下线后SIGTERM/wrapper30266 exit143/五端口free/lease released。

root目视03-combat-1.png：同会话HUD/角色面板已同步Lv9，HP41/41、free19、GP114290；T583当前等级HUD修复实服验收通过。原报告failed状态保持；成长、补血、击杀和随机珠样本有独立证据，不冒充采集成功。下一次只继续采集，不再分配20点，不重用已耗药水UUID。
