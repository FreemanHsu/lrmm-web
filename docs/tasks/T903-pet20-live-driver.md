# T903 · 首宠技20一次真实观察驱动（仅离线实现）

root拥有实服/API/SQL/Chrome/进程/共享缓存单一权。agent只新tests/browser/test_pet_target_live.py、新tests/unit/test_pet_target_live_driver.py及本记录，禁止执行真实驱动/Chrome/联网/凭据/配置。共同基线为本任务提交，依赖公共CONTRACTS顶端T899，T901/T902模块尚在独立实现，不依赖root未提交代码。必读live_owned_session.py、test_fireball_live.py(walk/PLAN/INTERIOR_PARTY)、test_hero_revival_live.py已验057→003入口、test_return_scroll_live.py、test_pet_stat_item_live.py（按实际定位T857驱动）和原T894机制。

目标复用共享OwnedSession/步行/恢复，严格一次20，不循环刷成功。专用slot2/name1707120702，最新已验状态057[89,110]/Lv15/HP59MP15/无装备/六口袋宠；口袋6的208Lv16HP131/131MP50/50是候选，必须fresh确认，不拿历史值发请求。先无活动宠经已验普通057东出口[180,84]步行入003（原路径验证见hero_revival_live，不跑死亡流程）；全资产保护，禁止攻击/拾取/购买。003只选当前可见kind4活怪，必要至多两个短普通survey或有限接近，复用现walking计划，不硬造实体/目标坐标。目标先在主人静止位置8格内，才从口袋6召唤到空活动0；fresh8F/BC确认，重新选择宠cell8格内静止真实怪，只有一次预览/取消/确认20。无法满足条件只正常退出记录阻塞，不继续全图探索/召回反复/主动战斗。

首次测试角色与宠物都不参加普通攻击。目标四字段取fresh实体entry_generation→generation；caster取fresh0:0四字段，capabilities完全匹配；MPfresh≥10。POST精确CONTRACTS，top operation按rid终态。原99解析/该宠BD相邻10MP/可选9A(effect value删去)独立记录，0随机失败、14抵挡、1成功按实际分类，不把未决/真实拒绝伪通过，不重发或再施放。唯一98以当前epoch send delta及一HTTP核，raw仅RX。不要因技能效果未知从value造HP/伤害/持续时间。

终态confirmed/failed/resisted/rejected后有条件只收回原宠一次到空口袋位置（原口袋6若空，以正常召回表单实际服务选择核对），后续一次resync、正常下线、重登、最终正常退出；收回用完整原有API/UI与8E/67双证，不重新实现生命周期。无主动普通攻击/掉落拾取。非目标完整物品/GP/任务/技能/宠身份记录核对，主人与宠HPMP可发生真实自然回复/敌方攻击，不假设原始stats不变；必须完整记录具体差异/原包，由root判定，不吞掉资产变化。未决结果允许安全正常下线，不用新登录补ACK；收回若门禁阻塞不擅自绕过。

--execute/--gateway-pid/--output显式，固定fresh var/t903-pet20-actualNN。正常失败保留报告/原包；最多一98，无脚本自重试；sourcehash/日志/退出复用共享工具。报告labels fresh_entry,before_summon,summon_result,before_cast,cast_result,before_recall,recall_result,recovered,relogged,final_assets；顶层cast_receipt/selected_source/initial_assets与actual_outcome，status observed_<outcome>_requires_root_review。测试仅有意义纯选择/编码/结果匹配/额外98拒绝/非目标保护/未决不继续cast，避免大量镜像测试。实现只达到root可审查，不称实服通过，提交后停止。

## 离线交付 · 2026-12-09

新增 `tests/browser/test_pet_target_live.py` 与 `tests/unit/test_pet_target_live_driver.py`。复用 OwnedSession、既有 walk/PLAN/INTERIOR_PARTY、原057[180,84]→003路线和正常宠召唤/收回表单；只接受fresh口袋6/208lv16→活动0。003最多两次短survey或一次有限接近，召唤前主人8格、施放前宠8格均需当前静止真怪；无法满足即停止，finally正常退出，不自行增加施放前resync或全图探索。

一次正常20预览/取消/确认严格发送既定四字段caster/target与expected；取消零POST/零计数，已有98或未决禁止再cast，结果按top pet_target_operation与rid核对。独立保留RX99五字段、相邻宠10MP、可选9A和战斗包，99/9A value均清零脱敏，98不写原包。已确认/失败/抵挡/拒绝后只正常收回原宠一次，目标槽按服务器首空槽核对，实际8E/67双证；随后一次resync、正常退出、重登、最终正常退出。未决只正常退出，不用重登录补ACK。

报告包含所需快照label、cast_receipt/selected_source/initial_assets/actual_outcome、完整稳定资产差异与保护字段差异、HPMP独立观测、原包、sourcehash与退出证明；自然回复/敌方攻击不等于非目标资产豁免。恢复回退只记录，不声称持久保存已验。实际未决/约束阻塞/HTTP异常/超时均保留原报告，不自动重发。

验证：7项纯离线单测通过（fresh身份/静止范围/精确意图与编码、99与相邻MP分类、额外98与旧未决、RX脱敏、完整非目标保护、生命周期双证），`--help`、`py_compile`、`git diff --check`通过。未启动浏览器、未执行API/SQL/实服、未接触凭据、未联网；不称真实通过。独有var无；仅本任务三文件。后续由root审查集成并执行一次有限真实观察；缺目标、门禁/自然攻击干扰等可合法阻塞，不自动改规则继续。
