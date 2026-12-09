# T902 · 首个自有宠技20正常技能面板

目标：正常I技能面板选当前自有活动宠269/208lv16、怪物目标→预览/取消/一次确认20lv2，权威结果和每宠CD显示。基线为root发布本任务提交，已有T900纯模型/T894原证/T899当前部署；公共协议见CONTRACTS顶端T899。必读web/return-scroll-ui.js、fireball-ui.js、pet-heal-ui.js（按实际文件名）以及T899/T900。仅新web/pet-target-ui.js、新tests/js/test_pet_target_ui.js与本记录。root独占index/world-player/live/技能面板/公共门禁；不得改公共文件。

构造PetTargetUI(view)，view{$,live,getTarget,petTargetGate}; getTarget给当前怪target{kind:4,id,generation,resource}或null；gate返回''或原因，缺失failclosed。API精确冻结如下。方法sync(snapshot,generation),event(event,generation),clear(),cancel(),paint(),busy；selectCaster(slot)只选候选，不发送；select()冻结当前caster/目标/profile/位置和完整MP，confirm()一次UUID；DOM pet-target-caster(select),select/confirm/cancel(button),preview/status(text)。root会在正常I面板提供这些元素及按钮、面板关闭cancel。JS全局/CommonJS导出。

从topstate pet_target_capabilities={casters:[{caster,profile,cooldown_until}]}及world.pets的0:slot/最新motion(slot+1)确认当前身份和MP，UI不猜种族/技能/等级；严格限可信profile，所有字段和代际一致；主人及该宠/目标静止、距宠≤8、无combat，complete/ready/epoch/stream/sharing均门禁。HTTP只{epoch,request_id,caster,target,expected:{skill:20,level:2,mp_cost:10}}；不传包/owner/自选skill。root请求前门禁允许本UI自身，不允许其它目标预览。显示server结果confirmed/failed/resisted/rejected/unconfirmed与raw_result但不读value、不假伤害/削弱持续时间；MP服从世界事件，不本地扣；CD用该候选cooldown_until对live.bridgeNow，不用主人CD。预览重选/移动/换宠/连接变失效；迟HTTP/SSE过滤，不补历史ACK、不自动重发。

pet_target_state事件={capabilities,operation}用于出战变更及CD；pet_target_operation事件={operation}用于收据，均当前envelope。pure receipt见T900，session加epoch,started_ms,cooldown_until，history可加prior_session:true。新login只有只读历史，不确认/重播；终态不被迟pending覆盖。正常终态confirmed/failed/resisted/rejected可释放flight，unconfirmed须同步直到新完整history。最小单测覆盖这些有意义边界及bool/clone/取消零POST/唯一写/其它宠MP不补证；无Chrome/API/外部资源操作。提交后停止待root正常页与实服验收，不标功能完成。

## 子任务交付 · 2026-12-09

状态：模块与合成边界已实现，待root集成、正常I面板及有限实服验收；不标完整功能完成。

仅新增 `web/pet-target-ui.js`、`tests/js/test_pet_target_ui.js` 并更新本记录。构造/API/DOM沿顶部冻结契约。候选来自严格T900能力清单，再与world当前0:slot、variant0、完整存活stats以及motion代际核对；getTarget四字段映射当前monster.entry_generation。预览冻结施法宠/怪物/配置、主人/施法宠/怪物位置和该宠MP，选宠、重选及取消零POST。确认仅一次UUID及固定20lv2/10MP请求；不读取主人CD，不本地修改任何属性，不读99 value、不推伤害或效果时长。

冷却取该候选cooldown_until与live.bridgeNow()，接受有限非负float。当前同宠收据早于state时同时保持该收据的权威cooldown_until；不同宠不继承。收据expected.mp允许服务器写锁时因自然回复更新，归属仍只接受本request/epoch/完整caster/target，不能让主人或其它宠MP补证。confirmed/failed/resisted/rejected释放flight，unconfirmed保留并只读刷新一次；所有终态不被迟pending/HTTP覆盖。HTTP成功本身不作为ACK。

恢复沿真实LiveConnection通知：无id/state本地phase失效预览并保留未决；snapshot→local ready→同context server online不误清视图；旧stream/epoch/序号过滤。新epoch不完整snapshot不解锁，完整快照后旧收据只读历史、迟成功不补ACK。模块不发登录、重连或重试施法。

验证：`node --check web/pet-target-ui.js`；`node tests/js/test_pet_target_ui.js`，21组通过。覆盖完整/ready/共享门禁、布尔值及profile/身份/状态严格校验、三方静止和宠距8边界、冻结预览、独立float CD、复制隔离、唯一发送、所有结果类别/非法证据、终态锁存、其它宠和主人MP不补证、写锁MP自然回复、真实phase顺序、旧HTTP/SSE/快照过滤、新epoch历史及UUID去重。仅Node合成输入，无Chrome/API/网络/SQL/凭据/共享缓存操作。

root剩余：公共HTML/manifest/事件路由/共享锁与getTarget映射，正常I面板可操作检查及单次实服服务器结果；随机拒绝、恢复切点或未实际观察的结果继续留在验收欠项。web目录被现忽略规则覆盖，本模块仅force-add单文件，不修改共享.gitignore。无仅存var的必要产物；验收集成后可按里程碑规则清理本任务worktree。
