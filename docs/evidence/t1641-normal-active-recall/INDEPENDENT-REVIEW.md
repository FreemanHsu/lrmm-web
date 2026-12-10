# T1643 实际921 prepared收回独审

结论：`independent_921_prepared_recall_assets_motion_verified`。固定918→实际921完整前像、正常收回和末态全资产/运动重放通过；4个HTTP200，零move/零summon/零attack，一次recall回pocket1，正常offline922且租约已released。原report状态 `observed_requires_root_review` 保持不改。没有新登录/HTTP/浏览器/SQL/服务动作。

## 原件与来源

report SHA `fc2402b1b0c597fe18c7a4f372bd5561bb212cc6bd560dca5cf854e8e8548b7d`；raw SHA `c2d8039d08e5ed1694461b5490dde177cf335b99cd48a6d91331b4f061ea8451`；执行tar SHA `b6e0b44afe8e22d337b20c20dc7485c23180b12015e7530fe72cd3c16055eaed`。

619个唯一常规执行成员逐件SHA与report完全核同。实际使用的本地纯Python依赖逐件对实际tar核同。root只从tar读取并AST提取growth_hooks，未import或执行外壳。真实安全事件文件SHA及所有输入列于audit.json。

27行原RX保持不变，原46严格双捕获仅逻辑计数合并为26行。0x65/CE各1次receive计数无payload，明确不称全部RX载荷闭包。没有75/76/8F/7B/7C/B6/B8/BE，不能据此声称新战斗或成长。

## 独立完整重放

真实T1640固定918前像/原尾与T1638比较器重算fresh921，完整proof与保存映射逐值核同，active208预算0原样保留，没有重套915→918预算3→0特例。

使用原执行root growth_hooks和T1635真实GrowthAssets+MotionLedger prepared_active=True，按实际阶段逐一重放：fresh、local_idle前recall_eligibility、before_recall观测、before_recall、arm/dispatch两次prewrite、真实HTTP登记、recall结果、两次complete。七个root_growth_checks与原保存结果完整核同；HTTP登记结果也逐值核同。没有stub资产/运动、没有假召唤或旧attack登记。只登记本次recall。

原source active0/resource208/generation1，真实首空pocket1；唯一/api/pets/recall HTTP200与完整request_id/body/原source一致。区间原包依次：

- BC00，完整当前stats；
- `5300`；
- `8e0001000000000000000000000000`；
- 完整120B的新67口袋1记录。

原PetRecall、PetLifecycle和OwnerPetSession seed/retirement重放吻合真实完整receipt及SSE，确认source退出active0并进入pocket1，末latest只保留主人。公开记录新口袋208 budget3/generation8来自真实返回67，不伪造原active67或改写旧origin。

主人Lv20、XP65639、GP7978624、SP3、free74/budget4、HP73/73、MP15/15、cell23,178均保持。208 HP182/MP58/XP73469不变；全部六宠/120B来源及实际生命周期、库存18记录与duration、技能、44、quests、主人完整保护字段通过原资产/运动组件核验，未mask生命/XP/经济变化。

## 候选为空的精确范围

原candidate_geometry为当前single活动成员，epoch921/entry31、slot1/generation1，actor静止(action0/route[]/segment=None)，candidates=[]。独立保留的recall前快照仍可见三个活怪：4:45/resource2、4:25/resource1、4:37/resource2，HP均17。因此只称“该次现有C/T路径、metadata、距离等联合筛选得到空候选”；不能称地图没怪，也没有足够逐条失败诊断将空结果唯一归因于预算0或任一具体几何条件。没有调用attack，报告attack_count=0。

## 尾与关闭

末完整growth_before_close后真实原包尾为空。4POST为login/select/recall/logout。原认证记录921/retry2，之前920 manager关闭完整，manager_rejections1；选择slot2/1707120702/selection_id7。没有把该既有认证重试当作业务重发。

最终offline922、world=None/latest=[]/pending=None、ready/connected=false、zone_connections0/handoffs=[]，last_close921完整login/manager/zone。released记录与原report、active lease/runtime及完整执行源绑定通过。仅离线读证，未重新attest现场。

## 边界与产物

audit01及binding01首轮通过，无失败日志需要伪造。机器结果audit.json；逐阶段full-replay.json；释放绑定binding.json；来源与产物manifest.json。本轮只确认实际正常收回及观察到的完整客户端资产/运动，不声称SQL保存、生命回退债修复、地图清空或未来业务可达性。完成停止。
