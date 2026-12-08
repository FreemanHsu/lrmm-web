# T619：宠物战斗成长同步与成长后召回

root在8ce3899后集成线上准备期间发现具体阻断：B6/B8宠物分支只发unsupported，且召回把origin35..61与新67硬等，真实成长会被误拒。使用已知原源四SHA，`tools/research_pet_growth.py`只读重现，`evidence/t619-pet-growth-source.json`归档有限机器窗和反汇编。无新实服、SQL或合成经验。

B6完整10B：slot0..2、u64当前经验。B8完整50B：slot、level u16、未初始化保留2B、base u64、next u64、14u16 stats。server8092a10..8092b88，client409105/4091e9消费宠物槽。B8头4..5未见任何赋值，客户端也不使用，绝不能叫自由点。67的record37/45/53分别来自H+34/+44/+3c，对应XP/base/next；XBATTLE_HENCH的H子对象偏移+4，所以B6从battle+38取XP。原67客户端目标+148/+150/+158，与B6/B8的896f20/28/30相同。

PetView初始公开三个十进制u64字符串，B6/B8只派生view/revision/provenance，不重写origin/raw/hash、不伪造67。B8更新level/thresholds/完整stats及HP，保留currentXP/synergy/budget。原自然升级Refresh后把HP/MP设max再SendLevelUpData（8099ba3..bbb/bf9..c09）；网页用实际stats，原Windows接B8时额外把MP显示设max，此处保留差异，不在客户端无依据治疗。

PetLifecycle.apply接受当前active或53后retired的私有成长槽（沿既有BC/BD归属），过期epoch/sequence不作用；错误包不部分修改。Standalone派发同一OwnerPetSession和owner_pets完整事件，不更新主人、不增加宠代次/移动。owner_pets添加opcode/sequence/received_ms，便于区分每次真实派生；原有监听兼容。非认证抓包白名单补53/8E/8F/A4供根审，不加入认证。

召回仍严格53→8E→新67；当前view逐项核level/XP/base/next，原始稳定区间2..29、31..34、90..91不变；旧35..60属于已核成长字段，改由当前view验证，不能一律忽略。预算/时效差异沿原T270有限规则，无新增豁免。pending中意外成长依现有连续性保守恢复，不当ACK。

正常宠物详情显示等级与累计/本级/下级经验，出战召回选择显示等级与真实经验；无经验公式/本地加经验/假升级。旧历史driver校验允许旧row未包含新三字段，仅通过原120B补本地比较像，新实际字段仍严格相等；不改历史归档。

当前6专项通过，含真实生产dispatcher、owner_pets/原origin保持、主人隔离、旧entry锁存、严格长度、u64、未知槽原子失败、成长后召回成功和错XP拒绝。其它回归/独立审查/实际宠物成长和保存待root，整体仍未完成。

## 根审与schema兼容修正
596dc22下完整默认5046项/171.040s未通过（25fail/338error），后续Node阶段未运行；原日志保留var/t619-default-regression.log。根因集中在旧报告的严格字段集合与原快照/历史比较器，不能标成通过。T620独立复核原源及109个受保护字节变异，确认成长核心与召回未发现错误成功路径，并复现两个兼容缺口。

root后续补starter snapshot对旧完整schema保留原canonical与digest；新完整三经验字段严格u64、允许derived成长（packet仍全字段等于raw），不接受缺一字段/未知provenance。旧存档比较像仅在完整record校验后补三字段，不改原档。旧商店comparison哈希为兼容保留旧字段形状，同时另核raw37..60经验全域；storage比较先核原raw严格范围后再消除命名字段重复，未增加任何raw豁免。旧baseline测试改为明确构造旧schema输入，原hash期望不改。168项定位回归7.365s通过；新增7项含新旧schema与错误值/部分schema反例。完整默认尚需复跑，真实准备仍未执行。
