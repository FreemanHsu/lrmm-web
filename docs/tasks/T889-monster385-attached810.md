# T889 · 实际385的原附加810复用

目标：T888已确认385/mh523与422都在固定monster.sct列8引用810；将现有原ef810层接到385正常实体/自有宠物，保留422。复用已验原6帧/25ms/混色与生命周期，不重解新效果、不另造图层或玩法。共同基线为本任务提交。必读CURRENT、CONTRACTS森林附加条目、T888任务/research、原T843/T844相关记录、tools/forest_attached_effect.py/build_forest_attached_effect.py、web/forest-attached-effect.js及gameplay-ui.js接线和相关tests。

只确认必要具体差异：固定原表385同列810已充分，现原通用附加路径是否按该列而无仅422特例（复用既有原窗口；若有未知分支准确报告，不重做框架）。如果证据足够即实现配置映射[385,422]，不要在两处继续堆重复硬编码；保持现Forest类名兼容，profile可按清晰固定多资源含义升级并协调root。

修改归属仅tools/forest_attached_effect.py、tools/build_forest_attached_effect.py、web/forest-attached-effect.js、web/gameplay-ui.js的forest接线、现相关unit/JS测试、本task；不得改world-player/index/正常Chrome/其它技能/公共契约。root负责冻结最终profile/主缓存发布与正常Chrome，子任务资源只本树var/t889。默认无原资源检查、显式原资源隔离构建与原422回归；新增385同代/换代/死亡/自身宠物/NPC namespace隔离仅有限增量。完整INA声音或385攻击动作不属于本任务，不用临时效果掩盖它们。

禁止实服/API/SQL/Chrome/进程/凭据/配置/原目录写入/共享缓存。完成提交本地分支、测试/源与输出hash、profile接口及独有var/未验范围，更新本task后停止待root。
