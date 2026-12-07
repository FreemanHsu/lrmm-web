# T421 · 正常NPC学习技能的严格49与权威消费意图

2026-12-07，基线43e1551。仅新增独立纯协议/意图、定向测试和本任务单；无公共接线修改，无实服、SQL、凭据、进程或cache操作。复用T418原窗口与T420配置证据，不重复原件研究。

`gateway/skill_learning.py`提供`learned_skill(packet)`及`SkillLearningIntent(request_id, skill, expected, profile, *, sequence)`。49必须完整9B，返回精确`{skill, level, allocated_sp}`，范围1..31、0..9、u16；末4B无初始化保证，直接丢弃，任何输出不保留。完整4A已有行可包含level0，不推断其阈值或可使用性。

前像精确`{gold, skill_points, skills:[完整4A行]}`；内部可信配置精确`{skill, prerequisite_group, learning_gold, learning_sp}`，仅支持前置组0。目标须未学、旧行唯一、类型与边界严格（bool不当整数）、余额足够；配置ID必须等于目标。前像及配置深拷贝，不产生网络payload或世界预测写回。配置只允许会话内部可信来源，不能将HTTP参数作为profile；本纯类无法证明调用方来源，生产适配器承担这一边界。

T420已核skill1为前置组0、3000GP、0SP；T418直接LearnSkill原窗口证明成功记录level0、allocated_sp=learningSP，随后权威46→BE→49，最后Lua A7。模型也支持可信非零费用合成输入以核算边界。实际0SP学习必须看到46的同值余额，不能以无变化推定收到。GP零费用同理。

公开结果精确`{kind:'learn_skill', request_id, skill, expected, status, observed}`；observed初始null，此后为`{gold:null|u32, skill_points:null|u16, skill:null|row}`。只有三包都在floor之后且与配置计算的最终结果完全一致才confirmed。可按任意包顺序收到；余额可先收到原值再收到目标值，但观察到消费后回滚冲突。同一证据重复幂等，49不同尾部无意义。合法47、4A立即conflict，不把全量快照或分配结果冒充学习确认；其他skill/level/allocated的49也冲突。47/4A仅改变冲突状态，不伪造observed.skill。相关序号严格递增，旧包忽略；无关opcode不动证据或floor，其语法由调用方处理。相关包全量解析后才提交状态，畸形raise时所有字段不变，原序号仍可使用。

状态仅pending/confirmed/conflict/unconfirmed；终态不被晚包改写。`finish()`默认unconfirmed，仅接受conflict/unconfirmed，不制造成功、拒绝、取消或退款。无专门可靠拒绝包，A7文本完全不作为结果依据；正常NPC身份、合法菜单revision、最终A6、同epoch/client/world的互斥与连续性、对应A7完成关联均由root会话层实现。取消仅在提交前由UI清草稿，提交后不可通过此类撤销或自动重发。

验证：`python3 -B -m unittest discover -s tests/unit -p test_skill_learning.py -v`通过17项，涵盖真实配置的0SP同值46、三包全部排列、非零消费、缺任一包、零GP同值、重复/尾丢弃、原余额→消费→回滚、其他技能/47/4A冲突、A7不猜结果、RX下界/上界、畸形原子性、精确字段/完整旧行/已学前件/非零前置组拒绝、数值边界和深拷贝。全部输入为离线合成，不宣称真实NPC学习、49实际样本、会话恢复、SP分配或持久保存已验收。

相邻技能回归`python3 -B -m unittest discover -s tests/unit -p 'test_skill*.py'`通过141项（含本轮17项），`git diff --check`通过。

交付后停写；root在正常NPC学习→I面板SP分配→恢复验证闭环中集成。未产生仅留在var的材料；里程碑清理仍由root核查集成等价、干净及无独有产物后统一执行。
