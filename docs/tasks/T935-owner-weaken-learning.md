# T935 · NPC267学习角色9虚弱术

共同基线为root建树时精确HEAD。目标：复用现有NPC267通用学习，确认9完整原菜单/价格/组别/SP条件并交付候选与窄测试，使root当前配置核同后即可接正常学习入口。已确认历史539无9/10；9是虚弱术，允许怪物。用户已授权所有虚拟测试资产，root仍独占实服/SQL与公共集成。

必读README、CURRENT、CONTRACTS、T734、T756/T757、T700学习研究、T933研究（9线索），gateway/skill_learning_family.py及profiles/session/UI、现有family单测。原资料只读，只核9菜单与LearnSkill必要字段；不能因压缩MYD未解无限深挖。若原字段未解，清楚保留来源限制并提供当前4列唯一查询预期；不可伪造可信部署证据。

拥有gateway/skill_learning_family.py、tests/unit/test_skill_learning_family.py、本任务、docs/research/t935-owner-weaken-learning.md，必要新增单一非认证fixture或窄probe；其它公共文件root持有。只增9候选/path，既有1/2/3/4/7/8语义不变，候选不是授权；不改trusted profiles，不接SQL/API/Chrome/运行网关/缓存/真实账号，不替root落公共队列。接口保持LearningProfile/session_parameters与五段连续菜单契约。不得复制特定NPC新协议驱动。

验证原菜单路径/未学条件、候选精确值、已有全部family与会话窄回归；结果中清楚分原源/部署未核/离线。产出本地提交、证据路径、有限未知和唯一var清单，停止待root审查。发现9不能按既有通用学习规则时及时报告具体条件，不编造可学习成功。

## 有限范围纠正与交付 · 2026-12-09

原证否定最初NPC267假设：267没有9，原9为group2/70000GP/SP0。已即时回报root；root授权有限查原脚本索引后定位同一quest33的NPC256高级入口(1,3,22)/确认202/取消203，原map57/(85,118)。root进一步授权新增 `gateway/advanced_skill_learning_family.py`、对应窄unit和单一非认证fixture；原family/session/provider/UI全部保持不改。当前任务实际标题应理解为“NPC256高级学习虚弱术9候选”，不回写历史派发假设。

原group2任一已学满级1lv7/2lv7/5lv7/7lv5即可。T933三份历史列表均匹配四项，但不是当前授权。原LearnSkill与现收据/恢复可复用，服务绑定/前置group语义须由root公共接线；不将group降零。候选冻结接口 `service(9)`→resource256/map057/path(1,3,22)/confirm_choice202/cancel_choice203；`prerequisite_ready(skills, *, complete)`严格完整当前技能列表判定。四列/四前置行分类器严格来源外置，候选不开放trusted权限。

原Lua还存在GP不足分支索引req202疑点，见研究；不擅改原规则，保留实际异常验收。root通知T937当前9配置与四前置已核同并正常退出，但子任务fixture只记录原源与离线、不冒充独立部署认证。

产物：新高级候选、新专项、`tests/fixtures/advanced_skill_learning_family.json`、`docs/research/t935-owner-weaken-learning.md`、本任务，共五文件。原Lua全文、原表五行/NPC256、原ELF两既有窗口和125脚本索引manifest已有限复核；无全量反汇编。新增5项及既有学习family/会话105项全部通过，diff检查通过。没有实服、SQL、API、Chrome、进程、配置、主库或cache改动。无独有var文件；必要证据均Git归档，完成本地提交后停止待root验收。
