# T886 · 技能13逐目标原表现

目标：按CONTRACTS/T883实现AreaDamagePresentation，所有真实行独立目标链、中心立即地面层、生命周期正确；不把13伪装8。修改范围仅web/area-damage-presentation.js、web/low-fireball-presentation.js（纯helpers导出，保留旧行为/门禁）、tests/js/area-damage-presentation.test.js、必要低火球回归测试、本task。不得改world-player/index/scripts/公共契约；root负责正常接线。

输入lowPack现严格资源+新areaPack冻结schema（T885并行，先用小合成合法结构测试，不需等待资源产物）。API与binding完全沿CONTRACTS。复用纯movement/draw/pack验证，不运行伪造8 observe；多链caster蓄势/声音不合并、方向最后有效行。中心动作首批明确部分支持，禁止强制idle或中心action4；非中心419已核动作复用。

完成标准：两级、多行不覆盖、名单外不补中心、未绑定/空名单消费不补播、同代死亡仍粒子、换代/epoch/map/离线清理、同旧tick不推进/跳号不追补、draw无推进、中心55完成/下一有效阶段清理、step18元数据不造音219、独立声音生命周期及关闭不追补。跑新专项与旧low-fireball专项；不需正常Chrome/经济重测。root审代码后顺序集成。

共同代码基线：本任务单/CONTRACTS同一提交（分派时给完整hash）。必读README、CURRENT、CONTRACTS顶部T885/T886及docs/research/t883-area-damage-visual-delta.md、归档source.json；复用T766/T770/T869既有证据，不扩大静态研究。root唯一实服/API/SQL/Chrome/进程/配置/共享缓存操作者。禁止登录、网络、写原资料/公共缓存/其他agent文件；缺配置非回归。只本worktree离线检查，产物var/t编号，凭据不读不输出。完成交付本地提交、测试/源hash、必要原产物位置与未验证范围，更新自己任务单；然后停止，待root验收。完整系统不因此完成。
