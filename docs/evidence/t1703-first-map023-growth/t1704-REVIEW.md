# T1704 actual939 有限独立审查

结论：`independent_actual939_growth_settlement_and_unsent_recall_verified`。实际召唤、一次普通攻击、结算及末完整自有资产/运动已独立重放；原报告仍 failed，召回未发送，活动208保留。不是整个成长周期通过。

## 实际重放

从原execution来源提取growth_hooks函数，未导入root入口；用真实公开GrowthAssets/MotionLedger/GrowthBudget和原安全事件，按时间顺序重放17条growth proof、4条成功arm/dispatch proof、完整HTTP登记及唯一settlement，全部与原报告严格相同。初始4条Route023Assets proof和fixed937→939完整mapping也核同。进一步以原末candidate运行recall_eligibility，完整资产与motion通过；此为后续离线审计，未把它追加为原run成功步骤。

五HTTP200为login/select(slot2,epoch939,selection15)/summon208口袋1→active0/attack/logout；零显式move、零recall、零resync。唯一attack body绑定4:170/resource197/entry_generation1、actor0/generation7。两原7B分别damage42、48，target原6E死亡位于第二7B之前；原规则允许该非原子顺序，按实际时间保留。双B6主人65939→67239、宠73769→75069（各+1300），唯一BE余额8004624→8375576（+370952），共享预算attacks=settled=1/pending=None/not poisoned。

原全部owner/五非目标宠原120B/目标宠真实生命周期与stats、inventory/timer/技能/44/任务均由完整guard/原SSE双向账本重放。末有五口袋与active208，HP180/MP58，未归位。不能据此次普通成长关闭历史生命债、证明保存或新的召回已发生。

## 未发召回的精确边界

`growth_cycle_0_before_recall_candidate_unvalidated` 的完整目标HP178；其后原 `bd000ab400` 在2374823795.953083将HP恢复至180，末候选确为180。用原178 expected_source对真实末180执行prewrite，复现同一 `Current full pet prewrite selection differs`。生产门要求完整当前PetView相等，因此拒绝陈旧前像正确；驱动把较早before对象带到正常click arm是失败原因。

失败recall arm GET完整对象没有单独保存：断言发生在business_prewrite_checks追加前。不能把末candidate称为arm原件或假称实际arm全对象重放。4条已保存写前检查仅属summon/attack；原无recall HTTP、无8C/53/8E/回袋67，不补造成功。后续只能用下一真实fresh前像决定正常召回，不能重放已完成攻击。

## 来源、尾与关闭

615执行tar成员逐SHA核同，当前实际重放源字节核同；旧tar仅opaque外部SHA绑定，不当执行代码。77原raw；原46重复捕获仅由既有logical_rows规则合并，65/CE各1仍只有计数未捕获payload，范围见audit.json。末一条 `78a58002b69db69dc8e11b20` 是已知kind4远端运动，生产remote_visibility重放通过，无自有资产后续变化；没有尾后完整world快照。

原认证唯一939，正常close939包含login/manager/zone，offline940；20.843秒。active lease/runtime/source与原报告精确绑定。报告冻结时root-audit/released记录尚未落盘，本审不声称已释放或亲验现场；root另核release。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python var/t1704/audit.py`。audit01先完成核心hooks重放（exit0、无输出）；audit02补齐末态/原包/关闭后exit0。没有本轮审计失败被覆盖。replayed.json保留完整重算，audit.json与manifest.json提供源及产物指纹。没有网络、浏览器、SQL、游戏或公共/Git写入，未改实际原件。
