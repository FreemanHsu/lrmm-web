# T675 · 新合成宠物HP0召唤条件修复

实际T668新269、T670完整入图与T671选定SQL均为variant0、HP0/116，现有三层HP>0有限profile导致正常新宠无法召唤。有限只读agent查证，root独立重验四原文件及八机器码窗口，证据evidence/t675-new-pet-summon-source.json。复现：`python3 -B tools/research_synthesis_pet_summon.py`；可显式给四原路径，不需配置/网络/实服。归档含代码字节及反汇编窗口，历史server副本路径仍保留，不依赖其永存才能阅读结论。

原客户端004839ff双击、0048b0ee拖放只拒state1，0046cff0发送器无HP门禁；服务端Make_CoreToBatleHench080b3c70/080b3ca5只拒源state1，其他源/目标/主人/地图/等级/时效规则照旧。MixCore新局部H=ebp-0xa08，080cb958写H+2a=0，Refresh后080cbaa7/080cbab0写H+72/+74=0，随后AddMyPocketHench；HP0不等于死亡。

出战ComState08093500只把B+2e==1视为死亡分支；普通分支时差>0xbb7、B+4eb==0、HP<max，无HP>0门禁。08093626..08093647将服务端回复量加当前HP，经SetAsyncSTS(index10)发BD；Refresh080998f7取得GetTimeHealHP并写B+500。这不证明当前269实际回复量、首回复时刻或口袋自动回复；不得本地补血。NPC/8115复活仍只接受state1，保持既有原规则。

root仅修改gateway/pet_summon.py、pet_summon_session.py、web/pet-ui.js的宠物源HP为严格合法u16含0，仍variant0、capacity0..3、完整源代/expected、空目标、ready/主人HP>0/共享锁/当前session与socket写guard。修正失败文案为普通状态，不按HP0判死。确认仍实际8F+完整BC，无8F-only确认、无乐观HP/容器修改或重发。

专项用真实269原67建立源；随后8F/BC明确synthetic且BC仍HP0，检查唯一发送/双证/原HP保留/非目标不变。JS检查正常选中/明确确认及非法u16/显式state1；原主人死亡/来源漂移/复用请求/旧事件互斥检查保留。初次74专项两个新增夹具误用固定3duration8F，现有变长guard正确拒绝；改为capacity1对应7B8F，未修改生产解析或放宽guard。第二次74项0.860s通过（var/t675-summon-tests-02.log），PetUI专项及15组共享互斥JS通过。全默认与真实新269召唤/BD/移动/收回/恢复尚待，不把原67+合成8F/BC冒充真实操作。

T675独立复核当前diff与归档通过，未重跑已通过专项。完整默认01在T671同名模块发现阶段失败；unit独立命名修复后02跑5488项/209.004s，仅旧revive测试仍要求恢复后的HP>0。依据原版state门禁，保留A4之前state1拒绝/容量4拒绝，增加A4后HP确为原maxHP（含0）且未本地填正数的断言，再允许state0合法容量建立意图。生产无需追加改动；专项通过，失败日志/原因见evidence/t675-regression-attempts.json，完整默认03待运行。

完整默认03在9260888干净树通过：5505Python/210.182s、全部JS和缓存地图检查，exit0，无资源跳过。01/02失败原样保留；evidence/t675-regression-03.json。后续仅追加75/76非认证journal及T676有限driver，分别5/18专项通过；不重复宣称未重跑全量覆盖后续增量。新宠实际召唤/BD/运动仍待T676。
