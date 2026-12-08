# T758 · 火球/昏迷正常学习入口实现

有限任务：将已确认NPC267两条前向路径、部署group0/GP30000及6000/SP0接入现学习共享会话/正常界面。交付完整玩家入口，不能只返回候选配置。基线以本任务分派时root提交为准（含T755已验生产、T756原菜单、T757当前两行数值证据），在codex/t758-target-learning-entry独立树执行，root接Chrome/实服/配置/总文档。

必读CURRENT/CONTRACTS、T756研究及原Lua/窄窗、T757证据，T700/T703学习family与T704实服报告索引；代码gateway/skill_learning_family.py/profiles.py/session.py、npc_policy.py、web/skill-learning-ui.js及对应测试。原菜单4为1,53,74,85,121，8为1,53,73,89,121；201仍只走学习API，不能变普通通行。T757当前部署精确两行[4,0,30000,0]/[8,0,6000,0]，报告SHA4562774c949c9f510968df08e6156688350248862a36c30897c17d56cec6fd0c。原MYD命名学习字段尚未解；用原通用函数/菜单+当前部署确认规则，禁止宣称原静态表已逐字段相等。旧1/2/3/7已经实证/配置，保持原路径/费用。

输入输出/接口：复用现profile/paths/provider、连续真实对话chain、SkillLearningIntent、HTTP/API/46-BE-49-A7齐证、共享锁与恢复，不新建session或driver。可以扩现候选目录并明确docstring为原菜单+部署字段依据，保持strict classifying与许可名单，不能通过original_profile的任意候选自动启用未知能力。UI whitelist/name只新增4/8，保留0级回执、别的已学技能不影响新技能、取消无请求。返回提交/专项验证/未验边界，root审查后仍仅待实服验收。

独占修改范围：gateway/skill_learning_family.py、skill_learning_profiles.py、npc_policy.py、web/skill-learning-ui.js、其相关tests/unit与tests/js以及本任务记录。默认scripts、CURRENT/FEATURES/CONTRACTS、root世界页面、其他session文件、真实driver、配置和共享缓存不许改；若现通用session实际需修先报root。不得联网/API/SQL/Chrome/实服/SSH/原资料写入，不读输出凭据。新树无生成缓存与配置正常，不复制共享目录。

检查：新增两路径共享前缀/错误分类和返回失效；本次4/8学习的49准确归属、旧/错skill拒绝、费用与0级SP、配置缺失/漂移关、UI原有已学1/2仍可预览新项、取消零POST/旧epoch和未决结果隔离。跑相关既有学习协议/会话/UI回归即可，不重跑全部6000测试，不为低风险显示追加经济试验。不得仅改期望消除失败。新增普通菜单允许73/85/89，201必须拒。完成后冻结提交并停止worktree，列独有var和日志。root负责正常Chrome、一次有意义合法学习及相关恢复资产核对；低级施放SP/MP自然成长另外排队，不能GM/伪填98低级。

## 离线实现交付 · 2026-12-09

独立树`codex/t758-target-learning-entry`，共同冻结基线`1cab2928d5c0dde180db2722594ca55f505dae5a`。仅改约定family/provider/policy/UI、对应unit/JS及本记录。复用原共享会话与HTTP/API，不改session、driver、CURRENT/FEATURES/CONTRACTS、配置或缓存；没有网络/SQL/Chrome/实服/账号操作。

NPC267新增两条完整前向链：4为1/53/74/85/121，8为1/53/73/89/121。候选显式记录部署group0/SP0及GP30000/6000，docstring分别说明T700旧四项原证与T756原菜单/T757当前部署字段，原4/8 MYD命名学习字段尚未解，不宣称逐字段原静态相等。provider保留T703 hash，另绑定T757报告SHA；使用独立不可变许可配置行再作strict分类，不随original_profile目录自动开放未来候选。旧1/2/3/7路径/费用不变，缺失许可或字段漂移关闭profile及path。

policy仅增加普通只读73/85/89，201仍必须专用学习API。UI仅扩4/8 whitelist/name，正常NPC201预览/取消/确认沿已有接线，0级/SP0按本次技能校验；已学1/2不阻止4/8。连续真实菜单chain、共享资产锁、写前重验、46/BE/49+A7齐证、同ID不重发和恢复隔离全复用。

专项结果：

- `python3 -B -m unittest discover -s tests/unit -p 'test_skill_learning*.py'`：105项通过（1.769s）。包括原Lua完整SHA/375机器字及4/8原名/分类/选择/价钱绑定、严格字段/计数/漂移、可信provider许可、生产API与fake传输、两新路径/shared prefix/错误分类/原返回页失效、普通201拒绝、旧epoch/错客户端skill、精确费用和未变SP仍须46、旧/错skill49、配置撤销与写锁、partial恢复封存/零重发。
- `test_dialogs.py` 17项、`test_starter_npc_policy.py` 3项、`test_skills.py` 15项分别通过。
- `node tests/js/test_skill_learning_ui.js`：22组通过；`node tests/js/test_skill_learning_transport.js`通过。包含已学1/2预览4/8、两新实际费用/0级提示、取消零POST、错目标/非0级回执拒绝、旧epoch与未决目标隔离；保留既有迟到HTTP/SSE及流换代回归。
- `git diff --check`通过。未跑全默认6000项或浏览器，不将fake传输/DOM成功记为实服。

测试假设修正保留说明：首轮104项中两条新增用例错把“已学skill1重复49”预期为学习归约器conflict；检查现`StandaloneBridge.on_packet/resync_skill_state`确认它在上游先清技能快照/重同步并封存unconfirmed。后续新增断言又误把尚无任何证据的observed=null当成含skill键对象，105项中两条因此报TypeError。最终按既有明确代码核正测试，并额外断言reconnecting、snapshot失效、pending撤销、迟到目标49忽略、同ID返回原收据和总共一个A6；无生产修改、无放宽为任意终态。未知技能测试由已开放4改用仍未开放5，能力边界检查保留。

待root：审查集成、正常Chrome入口及一次有意义的合法0级学习、实际四证和完整资产/恢复核对。真实4/8学习/拒绝/未决切点、低级自然成长与施放、本环境之外配置、Windows原表现均未由本任务验收。学习0级不等于已可低级施放；不伪填98等级，不改GM/原规则。

无独有var、日志文件、缓存或驻留进程；全部成果和必要记录在本提交内，测试输出只在工具结果。提交后停止worktree写入，待root验收集成后按里程碑安全清理。
