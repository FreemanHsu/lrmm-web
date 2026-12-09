# T918 · 同目标族扩到当前自有出战宠7级

目标：在既有15/21/20框架内补两精确profile，使现成高等级自有出战宠具备玩家正常入口，不为了38级宠的召唤前置练级。基线由root派发。必读CONTRACTS T917勘误、T912/T917、research/t894和t908（variant旧建议已明确勘误）、pet_target_skill/session、pet-target-ui、对应family tests。

已确认：历史T881 arlen1707 Lv200，活动slot1/resource2035/Lv200/state0，slot2/resource2034/Lv200/state0。原monster.sct五列race分别7/6，同已证race→15/21及floor(currentLevel/15)+1 cap7。原s_SkillData.MYD offset1200原16B为[255,15,7,50,8,0,24,5000,5500]；offset1872为[255,21,7,50,8,0,24,0,5000]。这些不是当前部署/新实服事实，root独占核当前配置与fresh实际角色。公共profile字段/API/receipt不变；ID own-pet15-level7-v1/own-pet21-level7-v1，mp_cost50，max_distance8，cooldown_ms分别5500/5000，宠level200、variant0。327/341已复活0的3级仍保留，269/208旧20保持。非任意资源/等级开放；所有未知关闭。

短期agent独占 gateway/pet_target_skill.py（必要已参数化session仅精确实现必要处并报告root）、web/pet-target-ui.js、tests/unit/test_pet_debuff_family.py（可新增当前活动family文件）、tests/js/test_pet_debuff_ui.js（可新文件）、本任务交付段及 docs/evidence/t918-current-active-family/固定原证。不能改standalone/world-player/quickbar/公共docs/driver/共享缓存/配置。若quickbar仍固定level请报告root；接口不新增原始身份。正常UI当前名称/50MP/精确冷却必须来自冻结profile；3级和7级不混淆，15/21均不得借20表现。

至少验证每新profile严格current level/state0/cost/cd与旧3级兼容，3/7配置混用拒绝、同宠MP50双证顺序/自然回复/冷却按profile取、15结束独立且迟MP不重开、不同slot共享互斥保留；复用现有测试，不重复整套。原配置/资源prefix用既有解析器和固定SHA确认，提交有限机器可读原证与代码。禁止网络/API/SQL/SSH/Chrome/游戏/进程/旧资料写入，root唯一外部权；禁止人为提升角色/宠等级或假数据冒实服。提交测试结果/未验边界/独有var后停止待root验收。

## T918 子任务交付（待 root 集成/实服验收）

基于 `98c9c2f9`，仅在本任务限定文件内交付。`gateway/pet_target_skill.py` 精确增加2035/currentLv200/state0→15lv7及2034/currentLv200/state0→21lv7；公开profile/API/receipt字段不变，50MP/8格、5500/5000ms由冻结profile提供。旧327/341 Lv38存活0的3级和269/208 Lv16的20保留，其他资源/当前等级/variant不开放。既有session已按profile取MP、variant和冷却，无需改session或公共接线。

`web/pet-target-ui.js` 正常选宠、预览、取消、一次确认、结果与独立15观察支持7级，显示精确名称/50MP/5.5或5秒等待。快捷栏通过既有available/skillLabel读取当前profile，原下拉/拖放/F键无需公共改动；旧3级预览不能跨换代成为7级请求。未改20表现模块，其skill20/lv2及269/208 Lv16严格门禁保持，15/21不借播20。

有限原证在 `docs/evidence/t918-current-active-family/`：probe.py复用既有RawExt/SkillData/Property/SCT解析，按既有固定SHA重新只读原源；两资源MYD前12字段与monster.sct第5列独立确认race7/6，复用原race/当前等级推导窗口，200→cap7。Data原16B与Property完整原块归档；15lv7原duration5000/cd5500，21lv7原duration0/cd5000。原源重读与source.json逐字相等，默认探针PASS。这些仅证明原文件，不证明当前部署/运行内存/实服资格；current_configuration_verified/live_verified均false。

验证：项目既有 `.venv/bin/python -B` 对 `test_pet_target_*.py`、`test_pet_debuff_*.py`、新增 `test_pet_current_active_family.py` 合计88项，87通过、1跳过（既有原客户端资产全包构建需显式LRMM_PET_TARGET_CLIENT，本任务不重建共享缓存）。系统python初跑旧资产测试因缺Pillow失败，改用既有项目环境后通过，未安装依赖。新7项覆盖严格level/state/cost/cd、3/7配置混用、同宠50MP双证顺序/自然回复/write guard、15结束后迟MP不重开、不同slot未决互斥和独立5000/5500ms边界、重入不补ACK。旧纯模型/会话回归保持。

JS：`test_pet_debuff_ui.js` 12组（新增4组）、`test_pet_target_ui.js` 21组、quickbar 8组、drag 7组、presentation 14项全部通过；均为合成世界/模拟传输，不是Chrome或实服。`git diff --check`通过。固定汇总见本任务证据validation.json。

未验：当前DB由root核；fresh实服、实际随机结果/抵挡/拒绝、断线缺证及收回重登资产核对由root唯一执行，不能将离线用例标成实服通过；15/21完整原音画、效果收益及多人覆盖仍属既有欠项。无网络/API/SQL/SSH/Chrome/游戏/进程管理/配置/共享缓存操作；无独有var或待归档临时产物。提交后停止，等待root验收与里程碑安全清理。
