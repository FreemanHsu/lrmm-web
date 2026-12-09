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

## 有限实施交付 · 2026-12-10

基线 `8fdd5079`，独立分支 `codex/t1049-quickbar-member-item`。仅修改本合同、`web/quickbar-integration.js`、新增 `tests/js/test_quickbar_member_item.js`；没有改正常页或公共sender。T1048输入来源由构造回调原样传入，省略/指针仍预览；只有指定十项 `function-key` 读取当前唯一有效成员，移动0→主人、1..3→自有active0..2。all按实际actors长度判断，none/多选/失效只开背包并明确提示选择目标，不默认给主人。延迟/其它物品和技能保留原预览入口。

在gate/snapshot后续paint之前先保留短暂flight并冻结本次初始目标；选源、选宠、select、开背包、快捷栏paint和公共sender的最终check全部重核。冻结world及源/主人/宠对象、完整源八字段、owner name/type/entity和完整14属性、epoch/stream/entry、game generation、成员revision/actors、可信profile、宠slot/generation/resource和五属性；同值换源对象、换预览对象或成员revision ABA不复用旧意图。源解析仍取首个同ID，不跳过不合格首堆。

主人严格走 `gameplay.run(()=>gameplay.useStat(check))`，宠严格走原 `selectSource/ selectTarget/ select/ confirm(check)`。check不再调用通用gate以免把自身run busy或宠preview当外部冲突；完整共享门由公共sender负责。适配器不生成request_id、不调用传输、不修改资产或收据；同步返回仅表示请求发起，实际结果由业务UI显示，HTTP成功不是消费确认。

root独立sender审查发现旧主人HTTP返回至SSE之间的锁空窗，公共sender现约定提供 `gameplay.statItemBusy`：持精确请求身份直到匹配权威confirmed，pending/unknown空窗不可释放。适配器gate显式读取该getter；自身directFlight只防同步重入和Promise未settled期间的重复F，不猜测无request_id归属的收据。clear/destroy或world/epoch/stream/entry/game代次变化失效；旧Promise仅能清自己仍持有的flight，永不写note/收据/新flight。正常生命周期clear挂点、提前可见的F唯一成员/1件/满值说明及公共sender真实类链检查由root集成。

## 有限检查与原失败

新增测试最终 **178项** 通过，包含十药主人、三个宠槽、all实际单人/单宠、默认指针、显式F技能仅预览、零/多选/失效、首堆、延迟回退、重复profile、gate/选源/开面板/paint/run/最终派发时各类冻结变化、源对象与成员选择ABA、同步重入、快速F、HTTP pending/unknown且SSE为空时sender锁、终态先HTTP、clear/stream/destroy旧Promise隔离。仅stub公共sender；未把此结果当真实公共sender或正常页面验收。

有限旧回归 `test_quickbar_integration.js`、`test_pet_target_quickbar.js`、`test_pet_positive_quickbar.js` 均通过，`git diff --check`通过；没有重跑全部默认套件。日志保留本树 `var/t1049/`，交付后待root验收归档，未清理树或分支：

- `adapter-initial.log`：原首轮失败，gate paint前尚未冻结，可能采纳重绘后的目标。已将冻结前移并补各边界测试。
- `adapter-second.log`：修正后原失败为测试只排空三轮microtask，未等Promise.finally链结束；改用本地setImmediate排空，不增加业务定时/网络。
- `adapter-final.log`：173项通过的中间检查，尚未纳入新增sender锁场景。
- `adapter-final-with-sender-lock.log`：最终178项通过。
- `quickbar-regression.log`、`quickbar-regression-final.log`、`pet-target-regression.log`、`pet-positive-regression.log`：有限旧回归原日志。
- `workspace-write-denied.log`：隔离树初次普通sandbox写入失败；随后仅授权任务树文件写入经auto-review提升成功，未扩大业务权限。

没有实服/HTTP/凭据/SQL/浏览器/共享缓存或长期进程操作；没有子agent。首次实服仍限root主人代表，宠仅离线交付，实际双证/恢复/保存与Windows行为不新增已验结论。
