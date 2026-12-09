# T886 · 技能13逐目标原表现

目标：按CONTRACTS/T883实现AreaDamagePresentation，所有真实行独立目标链、中心立即地面层、生命周期正确；不把13伪装8。修改范围仅web/area-damage-presentation.js、web/low-fireball-presentation.js（纯helpers导出，保留旧行为/门禁）、tests/js/area-damage-presentation.test.js、必要低火球回归测试、本task。不得改world-player/index/scripts/公共契约；root负责正常接线。

输入lowPack现严格资源+新areaPack冻结schema（T885并行，先用小合成合法结构测试，不需等待资源产物）。API与binding完全沿CONTRACTS。复用纯movement/draw/pack验证，不运行伪造8 observe；多链caster蓄势/声音不合并、方向最后有效行。中心动作首批明确部分支持，禁止强制idle或中心action4；非中心419已核动作复用。

完成标准：两级、多行不覆盖、名单外不补中心、未绑定/空名单消费不补播、同代死亡仍粒子、换代/epoch/map/离线清理、同旧tick不推进/跳号不追补、draw无推进、中心55完成/下一有效阶段清理、step18元数据不造音219、独立声音生命周期及关闭不追补。跑新专项与旧low-fireball专项；不需正常Chrome/经济重测。root审代码后顺序集成。

共同代码基线：本任务单/CONTRACTS同一提交（分派时给完整hash）。必读README、CURRENT、CONTRACTS顶部T885/T886及docs/research/t883-area-damage-visual-delta.md、归档source.json；复用T766/T770/T869既有证据，不扩大静态研究。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。禁止登录、网络、写原资料/公共缓存/其他agent文件；缺配置非回归。只本worktree离线检查，产物var/t编号，凭据不读不输出。完成交付本地提交、测试/源hash、必要原产物位置与未验证范围，更新自己任务单；然后停止，待root验收。完整系统不因此完成。

## 有限实现交付（2026-12-09）

基线 `a1f48c24d9cff0eb270a86f08fe2ad1c0ad334e1`；隔离树 `t886/lrmm-web`、分支 `codex/t886-area-damage-presentation`。实现已完成并离线专项通过，待 root 审核、接线和原资源/正常页验收；不代表技能13完整系统完成。

- 新 `AreaDamagePresentation(lowPack,areaPack,options)` 严格校验T883的22源pin、证据hash、两级旧槽引用及ef296完整13帧/56步结构、step18事件219。旧模块仅新增冻结的纯helpers导出，skill8入口/等级/1023目标限制原样保持；新模块没有伪造8操作或转换等级。
- 实际kind4/result1/同代绑定行按服务器顺序各建独立槽链、蓄势和声音，副目标允许到8191；caster方向取最后有效行。中心只在实际绑定成功行立即建独立 `instance.ground`，不因目标链先完成而消失；`instance.effects` 仅原低火球链。中心219字段/事件保留但无加载/播放。目标本体后的绘制由root正常Y排序遍历逐目标调用；数组绘制顺序按目标当前Y稳定排序。
- 真25ms阶段单调检查，同/旧号不推进、跳号仅推进一次；draw无推进或后继创建。中心55阶段完成归0，下一有效阶段清理。非中心已核419 action4仍12步/24阶段，中心整条链禁止新增action4并显式记录部分支持；同代死亡保留粒子，死亡/攻击优先中断目标姿态。
- context对象/epoch/generation及world.map变化、离线reset、实际actor/caster替换/移除/换代清理。合法新回执包括空/未绑定名单均消费ID并清掉上一操作的链/音频，后到对象不补播；重复ID无副作用。声音逐槽独立、关声不追补、播放中自然结束、挂起播放超期/失效释放。draw返回实际绘制bool。

验证命令均在本树离线运行：

- `node tests/js/area-damage-presentation.test.js`：15组通过，含两级独立链、中心绑定/静默219/完成、逻辑时钟、死亡/代际/场景、音频生命周期、空名单与去重上限。
- `node tests/js/low-fireball-presentation.test.js`：24组通过，旧严格入口、整数运动/混色/419动作等回归保持。
- `node --check web/area-damage-presentation.js`：通过。

两专项使用**原元数据+合成稀疏像素**，没有原像素、正常Chrome、实服、Windows或经济验收声明；未访问API/SQL/Chrome/进程/配置/凭据/原资料/公共缓存。中心完整state2/动作事件、14抵挡、远端及其他资源action4、原Windows音频与同tick清理相位仍欠；root负责正常接线与后续限定验收。

独有、必须先归档再清树的产物：`var/t886/area-damage-test.log`、`var/t886/low-fireball-test.log`、`var/t886/result.json`。result包含基线、测试范围及源码/日志SHA256。关键源：area模块 `3db79b9e02e5206ec22f6d1476560568fa498bc71c83150969e0b78606c524ca`；低火球模块 `3949999c013474112ce1b6798707e4dd27ed8a1057d8c6b52c3d1f6f44becd8f`；新专项 `ba0f318b0d164ecdbe068a6c3493f8f308d600727c4918fb431f0a77c4cc0602`；复用T883归档源hash `62f8f04740ab3d79c33f11cca93a672ba7f33702728de0d4e0ef662560e66839`。

交付后停止，不自行清树、不写公共记录、不做外部操作；由root验收集成并归档上述var后按里程碑规则清理。
