# T1049 · F键唯一成员普通用药适配

共同基线与T1048相同。独立codex分支/worktree，gpt-6-astra/high。无实服、HTTP、凭据、进程、共享缓存权限；无子agent。必读CURRENT/CONTRACTS当前索引/FEATURES双队列/T1047/T708、T743原宠药研究、member-selection-ui、quickbar-integration、GameplayUI用药与PetStatItemUI。

文件归属仅web/quickbar-integration.js、新增tests/js/test_quickbar_member_item.js、本任务文档；不能改既有其它测试、主库、共享API。root拥有GameplayUI/PetStatItemUI公共方法及正常页集成。T1048传onActivate(binding,source)，pointer默认预览，function-key才可直用。

首批十项zero-delay：3704/3705/8101/8127/8143/8144/8205/8344/8345/9391。沿现firstItem与ordinary/可信profile；不跳过不合格首堆。技能/宠技能和延迟物品继续原选择路径。仅当前memberSelectionUI.snapshot().actors恰一项且完整当前身份有效才直用；all实际仅一成员可用，none/零/多选必须提示并只给明确预览，不默认给主人。移动slot0→主人用药3；slot1..3→当前自有active0..2，精确generation/resource/five stats。

冻结源完整八字段、world对象、owner name/type/entity、epoch/stream/entry、member revision/actors及profile/宠target/five stats；任何选源/开面板/paint后及最终派发回调重核。不得把source/actor/generation/request写入偏好。当前source、选择ABA、旧会话、未知结果、共享忙锁严格拒绝，无乐观资产、无重发。

公共sender合同（root实现，子任务可用stub）：
- GameplayUI.useStat(beforeDispatch=null)：既有完整门禁与请求；可选同步零副作用检查函数，严格true才发送。最终prewrite前调用；发生上下文/源变化或false零POST。调用前选源并验证；通过gameplay.run(()=>gameplay.useStat(check))复用既有忙锁。不能自行fetch/post。
- PetStatItemUI.confirm(beforeDispatch=null)：同样可选同步检查，原源/target选择与select()冻结preview，再调用confirm(check)。最后check后重核preview/current，共享gate；不在check之后再paint再发包。拒绝不创造未决经济操作，已发送仍保持原收据/恢复逻辑。使用selectSource(slot,expected)、selectTarget(activeSlot)、select()既有方法，不模拟DOM确认。

适配器必须持一个短暂directFlight，避免同步重入/重复F并发；生命周期clear/destroy/换代不得旧Promise更新新note或清新flight。激活同步返回{ok,message}，异步结果由现业务UI显示；不把HTTP200当药效确认。F前提示目标/1件/满值消耗，实际确认仍只有85/BD双证。宠路径仅离线交付，首次实服root仅主人。

有限离线检查：唯一主人/宠映射、零/多选/失效、首堆、白名单/延迟回退、成员/源/epoch/stream/generation/revision ABA、同步paint后变化、快速连按/旧Promise、终态先HTTP。复用旧quickbar套件，由root补真实公共sender与正常页面集成检查。原日志保留，交commit后待root验收，不集成、不清理。
