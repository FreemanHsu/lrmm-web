# T767 · low-fireball-assets

目标：以T766已确认的两个原表现族扩展技能8的1–4级；不只去掉5级门禁、不改变权威技能规则。共同root分派冻结提交。必读CURRENT/CONTRACTS末节、research/t766-fireball-level-presentation.md、evidence/t766-fireball-level-source.json（按需查对应字段，勿全量刷进上下文）、T735与现fireball/stun对应实现。

独立worktree，仅允许tools/build_low_fireball_assets.py、tests/unit/test_low_fireball_assets.py、tests/assets/test_low_fireball_assets.py及自己任务。root拥有公共入口/index/world-player/build_preview/.gitignore/共享缓存；不可改其它生产或代理文件。输入输出严格CONTRACTS末尾pack/生命周期API；发生必要契约变更先向root反馈，不私自扩API。禁止游戏/网关/SQL/Chrome/进程/配置/原目录写入/共享缓存构建；无配置/cache不算代码失败。仅自己var/t767-build存输出，必要资源可只读现配置资源路径且不打印秘密；无递归代理。

资源层：原15源pin/SCT两对相等/原33帧160270像素/5actions/3WAV全量核；复用marked parser而不更改高等级限界，防输出路径/损坏资源/未完成包，确定性构建。播放层：两族trigger串联、450ms蓄势、原飞行轴与投影同格、ping-pong/末步归零、移动目标/死亡/离开/同ID换代/暂停/旧epoch和重复receipt，绘制不推进/不触发声音，RGB565溢出/keep30，用户音量与释放；仅必要有意义离线测试。两层并行，纯Node测试可用明确synthetic小pack，完整原包由root集成后实际验证，不能把合成当原素材。

交付本地提交、变更说明、相关测试、必要产物清单/hash和未验证范围。仅进入待验收，root独立审后正常Chrome。低级实际施放/目标action4完整clip/Windows保留欠项，不GM/重置成长或假伤害。任务有限，完成后停止，root里程碑清理。
