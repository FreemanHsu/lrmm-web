# T907 · 宠20双层原表现模块

基线同T906/T907契约提交；仅新增web/pet-target-presentation.js、tests/js/test_pet_target_presentation.js并更新本任务。必读docs/CONTRACTS.md顶部T906/T907、docs/research/t904-pet20-presentation.md及source.json、web/low-fireball-presentation.js、area-damage-presentation.js、pet-target-ui.js与gateway/pet_target_skill.py public收据。不要改world-player/gameplay-ui/index/cache/其它共享文件，root统一接线。T906并行构建相同冻结包；不能依赖其未提交代码或改包接口。

实现PetTargetPresentation(pack,{now,audioFactory,baseUrl='pet-target/',soundEnabled=false,volume=1})。只可信live pet_target_operation confirmed1或resisted14+MP证据触发，0/拒绝/未决/HTTP/snapshot/prior_session零表现；不补ACK、不写HP/MP/游戏坐标/网络状态。按当前绑定冻结slot/generation/resource/level/宠actor及目标key/resource/entry_generation/actor。缺绑定消费事件不待未来补播，重复99/9A不得双播。单调logicTick每有效25ms推进一次，不render推进/墙钟补帧；换代/离线/换图清表现和音频，目标死亡保留有限粒子但不覆盖死亡姿态，源非idle/死亡取消其施法姿态与动作事件。

按原090+091同时创建、14加308，after-body原Y层内090→091→308，091隐藏至500ms、308零帧至850ms（原稿800ms计数勘误，见交付记录）；完成82/74/58tick归0，下一owner阶段清理。原创建音97一次、269动作8步/400ms第12tick声音190，208动作12步/600ms第6/14/22tick声音148，不套主人750ms；音轨生命周期复用已验证策略。普通308独立RGB555透明稀疏像素，精确 floor(channel5*255/31)，不是marked叠加；marked沿Low.helpers.drawFrame。

公开接口见契约；目标posture1/action2暂仅报告limitation，不虚构目标物种动作音轨或覆盖其它权威攻击/死亡。root另接严格自有宠action3 override，不由模块修改actor.action。合成测试覆盖结果分支/时序/音频/去重/历史/换代/冲突与权威不变，旧Low模块无需改变。可用小合成frame替身但不能放宽生产validPack为测试造假；原像素/正常Chrome由root做。交付commit、测试结果、明确欠项后停止，无联网/Chrome/API/SQL/配置/凭据/共享缓存。

## 2026-12-09 实现交付（待 root 接线验收）

独立基线 a2521f9d；新增 `web/pet-target-presentation.js`、`tests/js/test_pet_target_presentation.js`。模块严格校验20项原源pin、三效果字段/INA序列/原帧anchor尺寸/稀疏像素格式、两宠完整8方向action3元数据与三声音字段。marked沿Low.helpers.drawFrame；308单独RGB555低15位、floor(channel5*255/31)绘制，稀疏外像素不写。合成替身仅替换每原帧的少量像素，未放宽生产包验收或宣称原像素已验。

只当前live confirmed1/resisted14+MP/result双证创建；缺当前绑定消耗request而不补播，同context最多256个ID，达到上限不再创建，新context释放；同context reset保留去重。所有实例冻结宠slot/generation/resource/level与目标key/resource/entry_generation、双方actor引用/地图尺寸。retain/step使用数组，observe与draw/casterPose使用单binding。每单调logicTick只推进一次，渲染或墙钟不补帧。多宠独立，源nonidle/死亡永久取消该实例姿态及动作音；同代目标死亡保留有限粒子且不覆盖action5。权威对象/属性/位置不写。

**原证纠错：** 本任务和T904报告原写“308 frame0 16步、32tick/800ms可见”与归档source.json实际INA不符。严格读取 `effects.ef308.ina.actions[0].steps` 得索引0..16都是frame0（17步），索引17才frame1，所以首可见34tick/850ms；frame8是索引24..29共6步。模块及测试遵循原source完整序列，完成仍58tick。初次测试按800ms断言失败（13/14通过）；确认原INA后纠正测试假设，未修改原steps、未放宽validPack，已同步root纠正共享叙述。

最终有限验证：`node --test tests/js/test_pet_target_presentation.js`，14/14通过。覆盖严格包/篡改、0/1/14与拒绝未决/历史、090/091同时建立、091 20tick显露、308 34tick显露及普通颜色透明、82/74/58tick归零和下一阶段移除、269 16tick/第12tick音190、208 24tick/第6/14/22tick音148、缺绑定消费/迟代/引用替换/重复/256上限、多宠及同宠新动作冲突、目标死亡、声音默认关闭/音量/mute/自然结束/迟起/Promise拒绝/销毁、权威不变。有限合成测试没有实服、API、SQL、Chrome、原Windows音画或共享缓存操作。

交付限制：目标posture1/action2及物种音轨未实现；Windows实际同tick排序/设备混音、208原图集可见、真实1/14和经济恢复欠项未宣称通过；原像素与正常Chrome由root接线验证。`limitations`为只读冻结字符串数组。临时 `/tmp/t907-body.js`、`/tmp/test_pet_target_presentation.js`、`/tmp/t907-delivery.md`都是已入跟踪内容的拷贝，无独有var或必须保留的未跟踪产物。提交后停止等待root验收；未改共享文件。

2026-12-09 root有限验收：见evidence/t907-pet20-visual/result.json。对应原证、快捷栏、原资源或表现子范围已集成并核实际代码/正常Chrome；不代表真实1/14或Windows完成。执行者已停止，必要var归档后进入本里程碑安全清理。
