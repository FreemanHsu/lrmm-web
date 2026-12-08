# T738 · 原火球双特效资源与精确像素包

独立worktree基线，必读T735（attach2纠错、两时钟、原像素u16溢出）、T064/T068、tools/selfheal_effect.py/build_selfheal_assets.py与effect.py。目标新增独立固定fireball8-ef021-ef020 RGB565 profile，完整decode11帧/两INA、保留anchors/隐藏flags、sparse像素、keep30/color0400 u16截断；保留旧es017/ef140严格decoder，不全局放宽、不截图近似。root源hash与18窗口已核evidence/t734-t735-root-source-check.json。

只改新tools/fireball_effect.py、tools/build_fireball_assets.py、新tests/unit/test_fireball_effect.py及tests/assets/test_fireball_assets.py和本task。如复用现有模块需只导入不修改，扩范围先消息root。生成仅自有worktree var/t738-assets，必须CLI --output-dir显式隔离；禁止主库web/cache/manifest和原项目写入。输出建议pack {schema_version:1,profile,source_sha256,tick_ms:25,effects:[{resource,attach:2,pass,ticks_per_step,steps:[{frame,visible}],frames:[{x,y,width,height,pixels}]}],sound:{file,sha256,...}}，browser JS window.LRMM_FIREBALL_ASSETS及原0094.wav，manifest输入/输出hash。须向root先报告最终schema。不在本任务实现renderer/动作/接线，不修改.gitignore主白名单，主会按生成缓存机制处理。

严格核所有固定source SHA、INA direction0/action0、完整原frames/flags及PCM94，unknown profile/畸形/截断拒绝且不产生半包；像素单测白底0400/keep30→07df、黑底→0800及各通道边界；必要原资源assets test仅针对独立输出，原cache不改。可读原client资源，不网络/API/SQL/Chrome/进程/原程序/实服，不spawn。交付commit、单元/资源结果、生成独有var目录和hash清单、边界，停止等待root验收归档/清理。Windows视觉与目标动作/额外0010声音明确未验，不假称全部战斗表现。
