# T933 · 已学角色23施毒术的有限机制契约

精确共同提交f90394d7，独立树t933、分支codex/t933-owner-poison-contract。初派“9lv3毒术”错误：T928 actual02完整已学列表没有9/10，实际是23施毒术lv3、24火毒术lv3；原9虚弱术/10束缚术。root已确认本任务更正为23，保留纠错证据，不需新增学习/升级。现角色8火球/4昏迷、11群昏迷、12/13群体等正常UI与权威MP/结果/效果模块已存在。只确认下一种持续伤害机制，不重查所有技能或完整伤害公式，不以宠19/主人8成功代表它。

必读README/CURRENT/CONTRACTS、T722/T749/T773任务、tools既有技能源probe、gateway/fireball_*、monster_skill*/skill_effect*、tests/browser/test_fireball_live.py，T928 actual02只读角色skills必要字段。结合1707原SkillData/Property、原客户端请求/结果/图标入口、原服务端23受理/效果起止和周期结果有限窗口，核目标mask、距离、MP/CD、条件/拒绝/随机值、98/99或其它响应、45/BD及周期状态的真实关系。只对阻碍实施的具体未知深挖；不推测99未解释尾/旧HP为伤害。

交付docs/research/t933-owner-poison-contract.md、可追踪tools/research_owner_poison.py与对应窄unit/所需非认证固定fixture、自身task。产物明确：23lv3精确profile、请求/权威结果/生命周期与UI反馈、可复用模块及必须新增的小接口、原源pin/部署待核字段列表/有限单次实服验收步骤。24火毒只记录有证据的异同，不扩另一长期系统。不能宣布已实现或实服。

只读原资料/自有隔离var，不改公共代码/cache/config/网关/共享状态。不登录/游戏/API/SQL/Chrome/网络/进程/原客户端运行；部署与角色操作由root。独立树只改规定文件、完成提交后停止，root据交付立即实施，不等全面技能盘点。

## 有限交付 · 2026-12-09

23lv3原值80MP/8格/12000ms/CD8000/effect8/stat0；普通mask全0、PKmask`t0001110`只允许关系3..5。怪物关系6、本人/自宠0..2均不允许；不能把98怪物入口换23。root将真实前件纳入多人队列：第二自有会话、原PK区域/关系、可信非公开目标身份和生命周期。无前件不试发，不扩大研究，不阻塞T931原543接入。

已查单体99/9A/MP、目标本人45开始/结束、原effect存储、1500ms绝对HP更新路径；caster99+MP只确认处理，目标实际覆盖/周期必须另看目标连接，不解释99尾、不按本地倒计时扣HP。24只归档同mask、effect9、10500ms和已有周期差别。9/10静态行与名字保留线索，9普通mask允许怪物、当前未学；学习入口另由新任务处理。

提交范围恰5文件：本任务、研究报告、`tools/research_owner_poison.py`、`tests/unit/test_owner_poison_contract.py`、`tests/fixtures/owner_poison_contract.json`。fixture136504B，SHA256 `89d532153f6cc330fa69ef0be3bbfe1dba5b20be4b41bff0a1ccc51b223ec01f`，25窄窗/四对Data与Property/三SCT/三份最小历史skills投影，无真实认证信息。所有必要材料进Git，`var/t933`为空，没有需另归档的独有var产物。

核验：7项窄unit通过；默认archive核验通过；完整原件模式核四原件及四表SHA后逐VA复现，与fixture逐字相等；git diff --check通过。未跑无关全套，未修改公共实现或执行实服。工具第一次生成因T894表pin集合还含其它表而保守失败，改为明确四表子集后通过，属脚本集合假设错误，无产品变化。隔离树写入经工具自动批准，未触碰主cache或原资料。完成提交后停止，root统一集成验收与里程碑清理。
