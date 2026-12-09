# T918 · 同目标族扩到当前自有出战宠7级

目标：在既有15/21/20框架内补两精确profile，使现成高等级自有出战宠具备玩家正常入口，不为了38级宠的召唤前置练级。基线由root派发。必读CONTRACTS T917勘误、T912/T917、research/t894和t908（variant旧建议已明确勘误）、pet_target_skill/session、pet-target-ui、对应family tests。

已确认：历史T881 arlen1707 Lv200，活动slot1/resource2035/Lv200/state0，slot2/resource2034/Lv200/state0。原monster.sct五列race分别7/6，同已证race→15/21及floor(currentLevel/15)+1 cap7。原s_SkillData.MYD offset1200原16B为[255,15,7,50,8,0,24,5000,5500]；offset1872为[255,21,7,50,8,0,24,0,5000]。这些不是当前部署/新实服事实，root独占核当前配置与fresh实际角色。公共profile字段/API/receipt不变；ID own-pet15-level7-v1/own-pet21-level7-v1，mp_cost50，max_distance8，cooldown_ms分别5500/5000，宠level200、variant0。327/341已复活0的3级仍保留，269/208旧20保持。非任意资源/等级开放；所有未知关闭。

短期agent独占 gateway/pet_target_skill.py（必要已参数化session仅精确实现必要处并报告root）、web/pet-target-ui.js、tests/unit/test_pet_debuff_family.py（可新增当前活动family文件）、tests/js/test_pet_debuff_ui.js（可新文件）、本任务交付段及 docs/evidence/t918-current-active-family/固定原证。不能改standalone/world-player/quickbar/公共docs/driver/共享缓存/配置。若quickbar仍固定level请报告root；接口不新增原始身份。正常UI当前名称/50MP/精确冷却必须来自冻结profile；3级和7级不混淆，15/21均不得借20表现。

至少验证每新profile严格current level/state0/cost/cd与旧3级兼容，3/7配置混用拒绝、同宠MP50双证顺序/自然回复/冷却按profile取、15结束独立且迟MP不重开、不同slot共享互斥保留；复用现有测试，不重复整套。原配置/资源prefix用既有解析器和固定SHA确认，提交有限机器可读原证与代码。禁止网络/API/SQL/SSH/Chrome/游戏/进程/旧资料写入，root唯一外部权；禁止人为提升角色/宠等级或假数据冒实服。提交测试结果/未验边界/独有var后停止待root验收。
