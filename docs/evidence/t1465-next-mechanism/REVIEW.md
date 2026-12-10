# T1465 · 下一新增交互的有限筛选

结论：本轮没有确认一个“现在即可登录执行”的全闭合新业务；不将候选冒称已满足实服前件。**首选下一有限机制是主人强击术 2 → 自己一只既有出战宠**，先闭合一个目标效果/结果契约，再实现正常目标入口。**备用为原 057 地图 BGM**，可先推进纯本地原资源绑定，零游戏业务。两者都不需要第二账号、重放已消费材料或另造登录驱动。

## 首选：主人给既有宠物施加强击术

这是新增施放者/目标组合，而非再施放已验的主人自用 2，也不是重做宠物 18→主人/另一宠物。普通前件来自角色正常已学技能及现有自有宠；无购物、换装、主动受伤、再次召唤或新学习/分点要求。

已证：

- `docs/evidence/t1418-remaining-two-actual01/report.json.gz` 的完整 epoch866 原前像确有主人 skill2/lv7/allocated60；CURRENT 记录 slot0 MP915、543/2035/2034 三活动宠。它是历史前像，不是当前发送许可。
- `docs/tasks/T709-target-skill-contract.md` 已追原客户端 0041cc33–0041ccf2、服务端 UseSkill 及 GetBattleRelation。主人3→同 owner 的宠0..2关系值2；原98仍从私有当前身份封装，同 owner ID 与宠槽组成目标。
- `docs/tasks/T692-skill-family.md` / `gateway/skill_family_profiles.py`：2/lv7 原配置 MP60、duration4500ms、CD4500ms、effect2；normal/PK mask 均 `t1110000`，关系2对应位为1。这些是原静态机制，仍须沿现可信配置和 fresh 能力核定。
- `docs/evidence/t908-pet-mechanism/source.json` 的原 GetBattleRelation 窗口 08079d90..08079e02 支持上述关系；非自身路径仍要目标存活、同图、位置/距离≤8、资源资格及服务器地图/射线判定。不能照 self 跳过这些门。

**唯一优先待闭合的机制缺口：宠物目标的持续效果可观察语义。** T692只交付 self；T923引用的 0807c88a 窗口明确只有 hero 目标得 start45。现 `PetPositiveSelfCast/OtherCast` 的 `_owner_effects=False`，MP+99只给 `result_observed`，从不宣称宠物当前效果。此前初步建议中“pet18已有目标45生命周期”不成立，本报告明确纠正，不能照搬主人 MP/99/45 三证。

下一步只核已有 ApplySkillEffectiveTime 原窗口中 **effect2 / pet 目标** 的存储与返回值，以及结束/新67是否存在公开效果字段。若原协议本就不向本连接公开效果，应像现 pet18-other 一样仅确认“实际消耗/服务器结果已观察”，不能制造45、结束ACK、倒计时清槽或恢复效果保证。无需重研全部技能或全部宠物。

最小实现边界：沿 `skill_cast.py` 的私有身份和99 parser、`pet_heal_session.py` 的主人→宠物身份/位置/generation守卫、`skill_effect_session.py` 的共享锁、`pet_positive_skill.py` 的明确有限结果语义，新增封闭 skill2→ownpet 模式。正常 I 面板给实际活动宠目标及60MP预览/取消；不开放任意skill/actor/raw。复用 `test_self_effect_family_live.py` 的根认证/完整资产/取消刷新/恢复框架，但原 `existing_proofs` 的 target_kind3与45要求不能照搬，需窄目标分支。不要为此新建整套 driver。

root 实际前件：fresh slot0/map057、当前 skill2精确7级、MP≥60、同一只存活活动宠完整身份/generation/位置、无已有待决/战斗/运动、完整八宠/库存/九timer/技能/任务/GP。优先现有543但不能以历史槽0授权发送。实际只一次，0移动/0采购/0召唤/0分点，预览取消零POST，匹配当前 owner 的 MP相邻扣费+99及真实可见后续，正常退出；未知不重发。180秒是候选执行预算，不是原技能规则。全局活动宠HP/MP跨entry债务仍单列，不能以此实验关闭。

## 备用：原057地图背景音乐

`docs/research/feature-audit.md` 已记录原 `C/data/bgm` 资源存在。当前 `web/world-player.js:28–31` 的声音开关/音量只绑定技能表现对象；现 `tools/build_world.py` 与 world-map builder未给BGM接口。故可确认“当前没有正常地图BGM链”，不能把目录存在直接当某地图配曲已核。

最小尚缺项是 **原 map057 → 确切音轨/循环与切换消费锚**。只核 map原字段及原加载消费者的有限窗口，不按文件名、地图名或相邻编号配曲。闭合后可用固定源SHA构建一个音乐manifest/资源文件，正常页面复用现声音开关与音量、用户手势解锁、地图换代停止旧音轨、同map恢复不叠播、离线停止；无API业务/SQL/账号条件。浏览器离线听觉/播放事件验证可由root安排，本任务未执行。若不能确认映射，就保留该一个缺口，不自动挑背景音乐。

## 已完成/仍阻塞的条目纠偏

- F04-3 的“006尚待接入”和“switch10未交接”已经过时：006/014路线及T1045交接均有后来证据。但 NPC262 的正常出生仍未解除：T631/T632固定唯一配置 type52/map0/x0/y0；Create/Reload按出生map相等才生成，未证057动态入口。地图完成不意味着NPC入口存在，任务3不可据旧对白坐标直接执行。
- T944/T943/9、807/808、876–881、1018/1027、单7首次等排除，不再取样；311/319随机缺分支不以重抽充当新机制。
- 8114材料仍无已证普通来源（T1209），不能以8115替代或因原price0推可买。
- 主人23/24虽在866已学，但T999原 normal targetClass=`t0000000`；不能把PK mask当普通怪物许可。仅隔离该路径，不扩大PK研究。
- slot2当前SP3不足把已学3/4/8升至首级（分别4/30/5），不建议用额外成长制造样本，也不重学已学技能。
- 本轮未发现已闭合普通双HP/MP药可直接推荐；T683明确普通单属性范围，3706原目录是type4“进化的雾”，不得按连续编号猜药水。

## 输出与边界

`check.py` 仅从现归档提取真实866技能、核关系mask与现pet45限制，`check01.log` 通过；不是新实服或产品测试。`evidence.json` 固定本轮读取的相关源码/报告SHA。只写本目录，未改产品/公共文档、未读凭据、未做网络/SQL/浏览器/VM/服务/游戏操作。没有提交或新驱动。本次有限筛选结束。
