# T902 · 首个自有宠技20正常技能面板

目标：正常I技能面板选当前自有活动宠269/208lv16、怪物目标→预览/取消/一次确认20lv2，权威结果和每宠CD显示。基线为root发布本任务提交，已有T900纯模型/T894原证/T899当前部署；公共协议见CONTRACTS顶端T899。必读web/return-scroll-ui.js、fireball-ui.js、pet-heal-ui.js（按实际文件名）以及T899/T900。仅新web/pet-target-ui.js、新tests/js/test_pet_target_ui.js与本记录。root独占index/world-player/live/技能面板/公共门禁；不得改公共文件。

构造PetTargetUI(view)，view{$,live,getTarget,petTargetGate}; getTarget给当前怪target{kind:4,id,generation,resource}或null；gate返回''或原因，缺失failclosed。API精确冻结如下。方法sync(snapshot,generation),event(event,generation),clear(),cancel(),paint(),busy；selectCaster(slot)只选候选，不发送；select()冻结当前caster/目标/profile/位置和完整MP，confirm()一次UUID；DOM pet-target-caster(select),select/confirm/cancel(button),preview/status(text)。root会在正常I面板提供这些元素及按钮、面板关闭cancel。JS全局/CommonJS导出。

从topstate pet_target_capabilities={casters:[{caster,profile,cooldown_until}]}及world.pets的0:slot/最新motion(slot+1)确认当前身份和MP，UI不猜种族/技能/等级；严格限可信profile，所有字段和代际一致；主人及该宠/目标静止、距宠≤8、无combat，complete/ready/epoch/stream/sharing均门禁。HTTP只{epoch,request_id,caster,target,expected:{skill:20,level:2,mp_cost:10}}；不传包/owner/自选skill。root请求前门禁允许本UI自身，不允许其它目标预览。显示server结果confirmed/failed/resisted/rejected/unconfirmed与raw_result但不读value、不假伤害/削弱持续时间；MP服从世界事件，不本地扣；CD用该候选cooldown_until对live.bridgeNow，不用主人CD。预览重选/移动/换宠/连接变失效；迟HTTP/SSE过滤，不补历史ACK、不自动重发。

pet_target_state事件={capabilities,operation}用于出战变更及CD；pet_target_operation事件={operation}用于收据，均当前envelope。pure receipt见T900，session加epoch,started_ms,cooldown_until，history可加prior_session:true。新login只有只读历史，不确认/重播；终态不被迟pending覆盖。正常终态confirmed/failed/resisted/rejected可释放flight，unconfirmed须同步直到新完整history。最小单测覆盖这些有意义边界及bool/clone/取消零POST/唯一写/其它宠MP不补证；无Chrome/API/外部资源操作。提交后停止待root正常页与实服验收，不标功能完成。
