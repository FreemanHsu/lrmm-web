# T922 · 原15/21四family独立表现模块

目标实现web/pet-family-presentation.js和有限JS生命周期测试，root接正常world/index与发布包。基线由root派发。必读research/t920原合同、CONTRACTS T921/922、原pet-target-presentation/area-stun后继代码与T907模式。T921并行builder，不依赖其未提交产物；测试严格合成包/样本，实际原包由root集成验证。

独占 web/pet-family-presentation.js（新）、tests/js/test_pet_family_presentation.js（新）、本task交付段。禁止改world-player/index/gameplay/缓存/其它模块/原资料，禁止网络/API/SQL/SSH/Chrome/游戏/进程。不能写HPMP/坐标/攻击/状态，不能发请求。

按公共合同落实四family×0/1/14、15完成才后继且14禁后继、21六附加候选首次随机一次、隐藏40tick/普通308空步、原创建音和actor3事件、去重/换代/死亡/音轨清理。原21两次声音98不是两次网络包。未知目标action2保持limitations，不覆盖权威攻击/死亡；15视觉不替代45状态。沿现逻辑阶段25ms，不按render时钟猜帧。

有界去重/实例/音频，来源消失不得后继，旧snapshot不播放；callback/UI绑定接口严格，不从全局世界寻址。测试合成可注入随机0/1/2，未知/旧级/3↔7混用关闭；使用原映射常量，不能用20效果占位。交付commit、有限测试结果与未验边界，独有var列清，停止待root集成。

## 2026-12-09 独立实现交付（待 root 发布包及正常页接线）

基线 `d8f702cc`，分支 `codex/t922-pet-family-presentation`。仅新增 `web/pet-family-presentation.js`、`tests/js/test_pet_family_presentation.js` 和本任务交付段。实现固定 `PetFamilyPresentation` API；依赖既有 `LowFireballPresentation.helpers` 的坐标、方向及 marked 绘制函数，不依赖宠20模块、T921未提交代码或共享缓存。

`validPack` 精确校验T920证据hash、53项原源pin、13资源完整INA步骤/visibility/动作/anchor/尺寸及稀疏像素格式、四family槽位映射、四宠完整八方向action3与四WAV元数据。slot.successor_trigger 仅15 base为2，其余为null；原函数无匹配的trigger+1尝试不构造运行层。包与权威对象不修改。测试仅以少量合成稀疏像素替代原图，不放宽生产包验收；不是原像素验收。

只当前调用方可信live pet_target操作，且confirmed1/resisted14、MP/result双证和精确resource/currentLv/skillLv匹配时消费。排除旧级、3↔7混用、未知物种、HTTP/history/snapshot/prior；0/拒绝/未决零表现。variant0资格仍由调用方可信收据建立，模块不从显示对象创造资格。绑定冻结双方身份和actor引用、地图尺寸，同context重置仍去重；缺绑定、随机值无效/异常均消费ID后不补播。每context最多256个ID/实例，音轨额外上限768；达到限制关闭新增表现，明确列于只读limitations。

15成功base在34/50个实际25ms阶段完成归step0，当前双方仍同代存在才建立ef161/171和请求93，后继当tick为step0且不提前推进；原base下一阶段删除。后继156tick完成，总190/206tick；14仅base+308，不改共享槽active、不建后继。45与目标死亡不取消有限粒子/后继，不把视觉时长当技能状态。源动作冲突/死亡取消该实例源pose及动作音；不会覆写动作或死亡。

21首次有效消费严格调用pickVariant一次，只允许0/1/2；基础和对应本级随机附加同时创建，各请求一次声音98，附加第40tick才可见。两个98是音频调用，未发送任何网络操作。308普通RGB555独立稀疏绘制，保留17个空步，第34tick可见；marked原算法沿既有helper。四宠action3长度20/24/34/40tick，只有327在第14tick离开step6请求189；无20动作/声音占位。创建声音迟载期限逐层计算，后继93从后继创建时计，不受base期限误清；结束/静音/离线/换图/换代/Promise迟到均清理。

有限验证：`node --check web/pet-family-presentation.js`通过；`node --test tests/js/test_pet_family_presentation.js` **17/17通过**。覆盖四family×0/1/14、严格包篡改关闭、15串联与拒绝/移除禁后继、21六候选且只抽一次、40tick隐藏/308空帧及颜色、各层完成与下一阶段清理、四宠pose与原声音、缺绑定消费/重复/256上限、同代引用与地图失效、多宠及动作冲突、音量/静音/自然结束/迟起/Promise错误，以及冻结权威对象/完整包不变。render与墙钟不推进；跳跃logicTick只执行一次实际阶段，不补过去阶段。没有新增网络/API/SQL/SSH/Chrome/游戏或进程操作，也没有重跑经济恢复。

未验边界：T921实际原像素包与此validPack联验、root正常页面/音量/绘制接线、目标物种action2及音轨、Windows同tick相位/两次98混音、Windows CRT全局随机逐次一致性、真实0/1/14及经济恢复。静态/合成通过不升级上述状态。原source.json已有原源核验，未重新读原客户端资产。

无独有var、缓存或未跟踪必要产物。`/tmp/t922-build-module.py`为本模块一次性生成草稿，所有生成的常量已随新模块跟踪且其输入T920 source.json已提交；`/tmp/test_pet_family_presentation.js`为已跟踪测试的相同副本。无仅存子树var的必要证据。提交后停止，由root统一验收集成与里程碑安全清理。
