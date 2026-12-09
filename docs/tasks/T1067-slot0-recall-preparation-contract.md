# T1067 · 强自有角色正常召回准备组件

共同基线本合同提交。只新增tests/browser/npc300_recall_preparation.py、tests/unit/test_npc300_recall_preparation.py、docs/tasks/T1067-slot0-recall-preparation.md与独占var；不改gateway/共享UI/既有公共helpers/T1066文件。先读CURRENT、T1063全文及所引PetRecall/正常UI/既有preparation_lifecycle与原67/8E机制，AGENTS按目录适用。root唯一实服，禁止HTTP/SSH/凭据/进程/登录/切图/重启/缓存。

提供同步prepare_slot0_pocket_roster(page,owned,report,*,raw_path,entry_offset)返回完成后最新快照；import inert，无CLI自动运行/新登录/退出/resync/移动。相同root已认证OwnedSession/page/report；fresh slot0 arlen1707/type0/Lv200、完整八宠/普通安全003（其它起图停止）、全资产/源67，沿正常宠物UI每个当前active槽0..2最多一次普通召回。已在口袋不补召回；至少一空袋，首空由现产品决定，API不得指定目的槽。源必须当前完整expected_source，同身份/entry/generation/owner生命周期、静止无战斗/互斥未决；源variant/装备槽按原PetRecall受支持条件，不能只挑旧0:0或旧resource。

复用PetRecall纯模型及已有原preparation_lifecycle/frame解析，不复制管理状态机/登录/导航。每笔正常预览取消零POST再唯一确认，原8C/53/8E/完整67与实际BC/BD按源门重放，确认前不下一只；任何未知/冲突/伤害/死亡/未分类资产停且不重试。保留全部8宠、源变化前后、非源7只、完整物品/金币/技能/SP/任务/经验与装备timer；只允许已核九库存timer、当前active543三3709 timer窄例外、实际原BC/BD生命变化分别报告，不把HPMP变化全归正常、不修饰保存债务。原口袋raw保持，召回后的目的raw以实际8E/67建立新基线。

每次写前需root回调recall_preparation_boundary(stage,before,after)为True，stage使用fresh/confirm_before/confirmed，root核操作权/上下文；无回调发送前停。仅当前0..2每槽一次budget，三笔完全确认或原本零active才返回，root正常退出另建fresh路线；不能清零计数、裁原capture或将额外67冒充初次入图。输出明确末态8口袋记录、每笔完整收据/原包、资产分类及persistence_verified=false，不执行下一路线。

有限正向0/1/3只active、首空变化/全袋/旧源/缺53/8E/67/非源变化/未决不重试/取消零发/timer分类与口袋例外拒绝；原失败保留，产物完整sizeSHA与可复现命令。新树无私有配置不算回归；不要为本任务建第二套驱动。提交独立分支，root审后顺序集成，未验收不清理。
