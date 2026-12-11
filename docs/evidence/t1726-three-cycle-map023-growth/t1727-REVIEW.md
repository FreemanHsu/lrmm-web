# T1727 actual946 三轮成长独立有限审计

结论：`independent_actual946_three_cycle_growth_recall_verified`。原报告保持 `observed_requires_root_review`，没有原运行失败；三轮召唤、当前目标攻击、结算、召回全部完成，两个 checkpoint 精确承接。未修改任何原报告、原包、产品模型或 root 候选。

## 原源与逐阶段核验

- 原 archive 的616个唯一普通文件逐成员SHA核同报告；6个 opaque 历史 tar仅核外部SHA，不解包嵌套历史、不算成当前执行代码。实际使用的生产 reducer/桥核同冻结源。
- 原 root 仅 AST 提取 `growth_hooks`，不 import wrapper/main/auth。T1723 固定944前像 `compare_fresh` 与报告精确相同：新946原口袋67及首次完整快照HP均为 **177**，没有用后续BD回复掩盖保存前像。原944 root审核/独审/释放来源由固定pins链验证。
- 4份root资产/规划证明、53份growth证明、18次arm/dispatch写前、9次真实HTTP登记、3份完整settlement、2个checkpoint全部按原实际时序精确重算相同。原完整raw/SSE、生命周期、运动与全资产门均执行，没有mask宠物生命或经济字段。
- 每轮独立motion/assets实例，class来源保持同一；request_floor为2/5/8。共享budget攻击及结算累计1→2→3，pendingNone、poisonedFalse、moves0、reachedFalse。原六口袋与完整prefix/SSE/召回链跨checkpoint保持，wounded023_growth显式继承。

## 实际数量与生命观察

12 HTTP全200：login/select，三轮summon/attack/recall，最后logout。无显式move、resync、拾取、施法、学习或加点。actor0对应每轮真实代次7/10/13；当前目标均resource197，分别4:178/gen6、4:173/gen2、4:177/gen26。

| 轮次 | 原7B命中 | 主人/宠各XP增量 | GP增量 | 原HP观察（含等值BC） |
|---|---|---:|---:|---|
| 0 | 54、40 | 1300 | 370952 | 177→179→177→179→181→182 |
| 1 | 42、42 | 1300 | 510059 | 182→180→182 |
| 2 | 44、44 | 1300 | 370952 | 182→180→182 |

原6E死亡、6条B6、3条BE及SSE/结算批次匹配。主人XP68539→72439；208 XP76369→80269；GP8746528→9998491，总增加1251963。主人14stats保持、Lv20/SP3未变；末208回pocket1，HP182/MP58，六口袋、无活动宠。

各轮完整原生命记录与旧健康守卫均核过，最低HP分别177/180/180，始终大于max182一半。HP用原BC/BD/current lifecycle核验，7C显示damage/extra单独保存，未拿显示伤害推算HP。真实同entry受击下降和自然回复不称保存回退，更不消除历史生命债。三轮数额为当前样本，不外推必然奖励或效率。

## 捕获、尾与关闭

600原捕获、599 logical（原46重复捕获按既有规则去重）。业务send64/69各1，send8D/7A/8C各3；opcodeNone心跳3次单列，沿原heartbeat进度门有界。RX计数仍有0x65、0xCE各1未捕获payload，不称全部RX载荷闭包。

最后完整快照后有6条远端包：78、6A、6D、78、6A、6C，分别按生产远端实体解析重放。均为外部kind4可见性/运动，不改变自有资产；无尾后完整world快照，因此不声称完整世界重建。

原认证946/selection18/slot2，无manager拒绝或认证超时；正常offline947/close946完整login、manager、zone。总120.183372秒，小于600秒预算。root released947记录与原report/raw/root-audit/sourcearchive SHA已绑定；这是离线核根记录，不称本审查亲验现场。

保存结论只覆盖944→946严格fresh；最新946末态以后是否保存仍待新证，全局vital rollback、Windows及完整数据库保存均未据此解决。

## 复现与审计原失败

`PYTHONDONTWRITEBYTECODE=1 python3 var/t1727/audit.py`

`audit03.log`通过。首轮`audit01.log`在全部交易证明重放后，由沿用旧总send断言未分列3次None心跳而失败；原`audit-before-heartbeat-accounting.py`及日志保留。修正仅审计计数分类，`audit02.log`和最终03均通过，未删业务或放宽业务预算。

`audit.json`提供机器结论与原生命/战斗/尾证；`replayed.json`保存实际bridge、53证明、settlement、HTTP登记及checkpoint。`manifest.json`为全部本目录产物及输入SHA。仅写var/t1727，无公共/Git/现场操作；交付冻结停止。
