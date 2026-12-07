# T581 root：按当前实体继续真实采集

基线9c9184e。T580已见resource252/level3/HP19或20在142178、127197、142198、153128，driver却把出生矩形当活动边界，排除当前可见目标，形成partial。修正只作用验收driver：候选取当前kind4/resource252/entry_generation/存活、距离≤12，战斗前独立native路径≤25且不跨gate；不再硬编码出生框。搜索只沿三个有限参考点153128、142178、157108，003 corridor扩大到x19..175/y99..205，原地图阻挡和出口禁行不变，80move/3fight/3pickup/一次恢复/半血门禁不变。

--resume-after-t580固定T580报告/root proof/offline174 SHA，核零attack/pickup、五move/一次resync/正常close173。新entry只接受003148156，全部原资产、任务1=1保持。旧168模式仅历史离线测试，实际不再调用。19专项含当前实际252框外可选择/其它资源和过远仍拒绝，不复跑生产全量（生产未改）。root唯一操作，另用T581 lease/新目录，失败不重发经济请求。
