# T907 · 宠20双层原表现模块

基线同T906/T907契约提交；仅新增web/pet-target-presentation.js、tests/js/test_pet_target_presentation.js并更新本任务。必读docs/CONTRACTS.md顶部T906/T907、docs/research/t904-pet20-presentation.md及source.json、web/low-fireball-presentation.js、area-damage-presentation.js、pet-target-ui.js与gateway/pet_target_skill.py public收据。不要改world-player/gameplay-ui/index/cache/其它共享文件，root统一接线。T906并行构建相同冻结包；不能依赖其未提交代码或改包接口。

实现PetTargetPresentation(pack,{now,audioFactory,baseUrl='pet-target/',soundEnabled=false,volume=1})。只可信live pet_target_operation confirmed1或resisted14+MP证据触发，0/拒绝/未决/HTTP/snapshot/prior_session零表现；不补ACK、不写HP/MP/游戏坐标/网络状态。按当前绑定冻结slot/generation/resource/level/宠actor及目标key/resource/entry_generation/actor。缺绑定消费事件不待未来补播，重复99/9A不得双播。单调logicTick每有效25ms推进一次，不render推进/墙钟补帧；换代/离线/换图清表现和音频，目标死亡保留有限粒子但不覆盖死亡姿态，源非idle/死亡取消其施法姿态与动作事件。

按原090+091同时创建、14加308，after-body原Y层内090→091→308，091隐藏至500ms、308零帧至800ms；完成82/74/58tick归0，下一owner阶段清理。原创建音97一次、269动作8步/400ms第12tick声音190，208动作12步/600ms第6/14/22tick声音148，不套主人750ms；音轨生命周期复用已验证策略。普通308独立RGB555透明稀疏像素，精确 floor(channel5*255/31)，不是marked叠加；marked沿Low.helpers.drawFrame。

公开接口见契约；目标posture1/action2暂仅报告limitation，不虚构目标物种动作音轨或覆盖其它权威攻击/死亡。root另接严格自有宠action3 override，不由模块修改actor.action。合成测试覆盖结果分支/时序/音频/去重/历史/换代/冲突与权威不变，旧Low模块无需改变。可用小合成frame替身但不能放宽生产validPack为测试造假；原像素/正常Chrome由root做。交付commit、测试结果、明确欠项后停止，无联网/Chrome/API/SQL/配置/凭据/共享缓存。
