# T700 · NPC267 同族技能学习前件

基线 `bd72849`，分支 `codex/t700-skill-learning-family`。离线有限交付，待 root 验收。只新增纯模块、专项、可复验原证和本记录；未改公共 session/UI/provider/policy，未联网、登录、SQL、Chrome、原目录、配置或共享缓存。本子任务不开放新学习权限，也不声明新增真实学习已经通过。

## 可接入的正常路径

原 `quest33_练习技能.lua` 顶层将 child0（offset182、375指令）绑定 `NPC_QUEST_267`。同一石碑通过正常菜单选择下列目标，最后均是原 `201 是`。表中路径仅含付费确认之前的五次选择。

|skill|原名|完整前向路径|原脚本展示 GP / 原 MYD GP|当前配置必须匹配的 group / SP|
|---|---|---|---|---|
|1|回避术|1 → 53 → 72 → 82 → 121|3000 / 3000|0 / 0|
|2|强击术|1 → 53 → 74 → 83 → 121|5000 / 5000|0 / 0|
|3|反击术|1 → 53 → 72 → 84 → 121|4000 / 4000|0 / 0|
|7|遮蔽术|1 → 53 → 72 → 88 → 121|4000 / 4000|0 / 0|

精确原脚本证据：PC2–7/8–13/14–19/38–43分别创建四个表项；各项 `id/name/price` 与原表一致。PC121–135列种类72防御/73攻击/74魔法；PC167–181防御列82/84/88，PC201–225魔法列83强击。**强击走魔法菜单，不能按技能名称猜分类。** PC253–254把实际req写入nowskill；PC287–307显示所选表项价钱与201/202；PC312–317调用 `LearnSkill(cnum,skillinfo[nowskill].id)`，没有四技能各自的附加门槛函数。

原脚本还存在分类不一致：PC233–252按选择号范围设置返回页，82/83/84返回72、85–88返回73、89–96返回74。因此83与88的“返回上级”不能用于恢复实际初选分类。此交付只允许完整前向链；回退、换分类、跳页均失效并重新打开。不是修正服务器脚本，也不宣称原版禁止回退。

## 费用、前置与原件范围

复用 T418 的 `loadSkillProperty` 与 `LearnSkill`，不新增公式或重做函数研究。归档包含原ELF指纹及完整 `080b91a0–080b93c0` 和 loader `08083f27–08083f7f` 两窗口。loader 原列10/11/12分别写入 `+2d/+30/+34`；LearnSkill仅在group非零时遍历已有技能的升级组及满级，再核 GP/SP。学习成功仍创建 **level0 / allocated_sp=learningSP**，扣 SP→46、扣 GP→BE、新技能→49，随后对应A7；实际学习与可施放是两步，需正常 I 面板分配SP。

FRM原13列名及17B descriptors归档并复验，`skillIndex/rquireUpdateType/learningGold/learningSP` 分别 unsigned tinyint/tinyint/int/smallint。四个 MYD 完整44B块偏移0/44/88/264，与T692同源；头/压缩标志固定 `03 00 27 01 92 02`，三段字符串长度9/8/8一致，39:43是四字节GP，3000/5000/4000/4000与Lua展示值交叉一致。费用不从Lua展示文本解析。

**这里使用精确相同布局模板，不宣称实现任意 MyISAM 动态记录解码器。** group0/SP0沿相同压缩模板提出期望，skill1由已核T420四列报告锚定；本复验工具不把这些零位类比冒充新增技能当前配置。root必须核四列后才能给可信provider。root已消息告知T703四行当前值匹配且正常退出；该查询不在本子任务执行范围，root集成时独立核其原报告、唯一性并调用分类器。本工具始终报告 `current_configuration_verified=false`。

原NPC身份复用T418：resource267/type51/map57/(89,118)，这是配置位置，实际交互须本epoch当前可见kind5实体、motion proof、16格距离及原revision，A6索引不得用资源267代替。所有原件完整指纹、四property原块、FRM窗口、9个Lua窗口及constants都在 `docs/evidence/t700-skill-learning-family.json`；默认复验只读Git，full-source读取原ELF、静态磁盘镜像与Lua。Lua临时路径若迁移可用 `--script-file` 显式指定，完整SHA必须相同，不执行字节码。

## 纯模块与公共接线

`gateway/skill_learning_family.py`：

- `original_profile(skill)` → frozen `LearningProfile(skill,name,path,learning_gold,learning_sp,prerequisite_group)`，仅1/2/3/7；只是候选，不是权限。`.configuration()`给原DB四列期望，`.session_parameters()`给现有 `SkillLearningIntent` 四字段。返回字典是新副本。
- `classify_configuration(row, row_count=...)`只接受唯一完整严格int四列且值全部相等；缺失、额外字段、bool/float、未知ID、非零group/SP、费用漂移全部关闭。计数由可信有界查询产生，不凭HTTP或本地构造行证明来源。
- `matching_paths(prefix)` → 与严格int tuple前缀兼容的profile tuple；`profile_for_path(path)`只接受完整五步。它们不保存状态、不识别NPC归属、不补历史。最终201和202不属于可推进前向路径。

root公共接线改点（本任务不修改这些文件）：

1. 可信provider只在当前四列核验成功后提供上述session参数，并提供相同获准路径；原函数不读取HTTP profile。原NPC policy增加正常只读74/83/84/88，最终201仍只由学习意图处理。未列其它技能选择不因此开放。
2. session以真实每次pending→received及NPC/entity/context/revision连续关系累积前缀；完整路径解析skill，不根据A7文字、返回页或HTTP指定skill决定目标。候选、快照、写锁guard均重核同一profile；客户端对象的skill须与候选一致。
3. 现有HTTP字段完全不变；把 `SkillLearningIntent(...,1,...)` 和profile1、固定PATH替换为当前已绑定目标。既有三经济证据46/BE/49加对应A7、共享资产锁、写前全前像、RXfloor、失效封存、恢复不重发全部保留。零SP也须实际46；错误skill的49即conflict。
4. UI的candidate/operation/expected已学排除由skill1改为本批四个获准skill；显示名取原目录/当前目标，`observed.skill.skill`必须等于本次skill。取消预览不发201，已发不撤销。学习0级后仍须I面板正常SP分配，不自动施放或扣点。

下一次最小固定当前查询是 `skillIndex,rquireUpdateType,learningGold,learningSP`，仅 `IN(1,2,3,7)`、按ID排序、`LIMIT5`，严格四行各一次；NULL须显式哨兵并拒绝。总行数5可识别任意重复截断，不需要全31技能/技能data重扫；现有T697已核施放配置不能代替学习费用四列。

## 验证和交付状态

`python3 -B -m unittest discover -s tests/unit -p test_skill_learning_family.py -v`：6项通过，包含四路径及分叉/跳页/回退、每列类型和漂移/唯一性、冻结与副本、四目标实际既有纯意图的46/BE/49归约和错误目标冲突、原证绑定。`python3 -B tools/research_skill_learning_family.py --full-source`：4候选、2机器码窗口、9Lua窗口及原件/表/FRM/NPC身份全部匹配。未跑全默认或浏览器，不将离线通过当实服学习、恢复或保存成功。

工具首轮仅因研究脚本自身LOADK索引99/101与参考报告元字段形状断言错误而失败，随后按原解码修正；无游戏或产品改动。未产生独有 `var/`，全部必要证据在Git内。交付后停止写入，等待root验收集成；本任务不改CURRENT/FEATURES、不做里程碑清理。整体功能仍需真实其它目标学习→I分配→服务器施放/恢复的相应有限验收，拒绝及异常仍在验收欠项队列。
