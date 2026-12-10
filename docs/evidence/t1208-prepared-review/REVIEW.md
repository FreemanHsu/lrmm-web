# T1208 · 首次 877 prepared 独立有限验收

结论：首次877施用、正常硬刷新及一次完整恢复的有限原包验收通过；无新增阻断，不应重放C3。原报告保持 `observed_refined_prepared_requires_root_review`，本轮未改实际源/报告/原包。真实809唯一C3，810完成恢复，正常退出至811且lease released。

## 三份实际结果与模型

原请求冻结材料槽21普通877×1与目标槽20普通201×1，两个完整八字段前像及epoch/request_id全等。协议编码为 `c3 00 14 15`（目标20先、材料21后），本结论同时受真实send195计数恰1约束，不把局部编码当额外抓获的TX明文。

实际809区间经济原包恰三条：

1. `851500`：材料槽21删除。生产EquipmentEnchant推进后仍pending。
2. `c4010014`：kind0/result1，目标20。模型仍pending，不能单凭C4确认完整资产。
3. `851401c90001000401000000000000`：槽20 item201/count1/option4/level1/duration0/synergy0/level0。至此模型confirmed。

直接用生产 `inventory_delta`、`enchant_result` 与 `EquipmentEnchant` 重放真实三包，完整pocket与实际after相同，完整public与原receipt及world.inventory_operation逐字段全等。另独立运行 `refined_enchant_proof`，与report、root_transaction_raw和root-audit中的完整证明全等。轨迹和实际原包见audit.json，无手造成功收据。

材料21清槽；新目标20为4/1；旧槽19的2012/1保持，槽15/876×9、槽1/8593×93亦完整八字段不变。GP从fresh到所有观测点及最终始终4164079835。

## 入图、恢复与全资产

57条原记录，仅epoch809/810、接收时钟单调。两次原66/八67/68/43/44/4A/46完整entry，经现真实解析/生命周期证明复验，与原report/root-audit全等。46仅既有同刻同内容双捕获，不冒称两次独立状态变化。

29个完整在线观测点（steps、root arm/dispatch、driver observation）全部重跑实际877 prepared资产helper，只在原三证完整后归一唯一enchant。全库存/装备/八口袋宠decoded及120B/hash、任务/技能/SP/经验/44技术等保护通过；全部budget5、空effects、GP不变。完整最终helper结果与root-audit.prepared_assets全等。

809→810恢复刷新六pocket timer各−9、三equipped timer各−7，累计观测8.336721秒+原5秒误差界，正值/单调/已知九项/其它字段均核；没有未知时效、宠raw变化或生命变化被豁免。八宠raw变化列表与vitals变化列表均空。仍不声称修复历史全局宠生命保存债。

从已独审807采购映射到809fresh：固定采购report/audit/raw SHA及runtime引用，重新调用纯CROSS.from_acquisition；完整结果与report/root-audit全等，201槽20和877槽21完整记录映射回真实采购。六wall timer各−263≤271秒、三online timer各−19≤31秒，离线未借给在线时效。末位置按采购实际原66/零移动基线映射，没有假造75。

## 零重放与完整关闭

恰5POST：login/select/enchant/resync/logout，全200。取消后send只有100/105，零C3；确认后、硬刷新后及两份相同before_resync快照均只有100/105/C3各一次，收据全等。810恢复只100/105，没有重发C3；新inventory_operation为null，history保持真实原内容，不用新68反填旧ACK。

捕获的post_resync认证边界accepted810/retry1/extra_used=false，原809完整close(login/manager/zone)，810 manager result1，与recovery_observations末态证明及实际新entry transport一致。这里只独立核本地捕获证明和原zone入图，不重新访问认证服务或扫描主运行日志。

没有75/B0/BC/45/BE/9C，没有购买、移动、回城或本次效果结束尾段；最后完整在线快照后原包文件无晚RX。末态与root offline-after的mode/phase/epoch/retry/world/pending/transport/ready/connected/latest全等：offline811、ready/connected false、world/pending null，last_close810 complete且login/manager/zone三角色。released lease与原report/raw SHA、offline811对应。

## 执行源与验证边界

585项执行源在检查前后逐文件SHA全部与原report相同；runtime.driver_source_sha256全表同一。执行commit `28ecff0c981c397ac4132b4a4a227859d44fcdee`，加载后端 `eb73db8cdd3ec887ef3e56100fa850a1e08ec798`，两者分别按runtime语义核对；deployment、runtime、active lease、wrapper SHA及原offline808前件核同。

复现：`PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -B var/t1208/audit.py`，输出 `independent_first877_prepared_verified`。脚本未导入root wrapper/运行attest，无HTTP、SQL、浏览器、登录、服务/进程操作，只读取已有实际文件并计算。

首轮检查错误地要求resync后的整份pocket与809施用后逐值相等，误拒已知timer更新；`audit.failed01.py`和`audit-01.log`保留。第二轮仅将此错误断言替换为目标/材料精确核对，所有其它字段仍由原完整计时资产helper核查，未改或放宽产品/公共helper，`audit-02.log`通过。

本轮证明该次材料消耗、201 option4/level1、正常刷新/恢复及当前资产保持；不证明实际回避率、战斗收益、随机/失败分支、SQL所选保存或全角色耐久性。root正在推进的后续只读保存另验，不反写本结论。源/输入及产物SHA见SHA256.json。
