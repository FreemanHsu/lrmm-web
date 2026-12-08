# T725 · 火球正常面板组件

状态：待执行。

必读README、docs/CURRENT.md、CONTRACTS.md最后T723–T725、T722-fireball-contract.md与自己所需代码。原证root核19窗口/1075B，当前配置未核；无新实服。root已授权全部测试服虚拟资产，但本任务无任何游戏/API/SQL/网络/浏览器/进程/配置/共享cache操作权。仅隔离树约定文件，其他文件不改；不推送、不删除树，不额外spawn。以本任务提交时共同基线开始，不依赖root未提交改动。实现+有意义专项+diffcheck+本记录交付提交，列失败和未验证边界后停止，由root验收。新文件若被ignore只精确git add -f，不改.gitignore。

范围仅新web/fireball-ui.js、tests/js/test_fireball_ui.js、本记录；不改index/world-player/gameplay/quickbar或其它UI，root后续接线。参考pet-heal-ui、自用UI与现有live-owned上下文，复用模式不要复制宠HP三证。

输出window.FireballUI(view)，需clear/sync(state,generation)/event(e)/paint/select()/cancel()/busy；DOM前缀fireball-，交付具体HTML片段在记录供root接入。view={live,fireballGate,getTarget}，getTarget返回当前正常GameplayUI所选entity对象或null；能力来自state.fireball_capability。POST /api/skill/fireball与收据精确CONTRACTS；固定65MP/8格/3500ms，不接受其它等级/目标。getTarget仅当前world.entities同对象或同key/resource/entry_generation，存活kind4裸id≤1023且cell==target、owner motion0静止有效、无pending。显示目标名/当前HP/MP消耗、预览、确认、取消、权威结果/恢复与失败说明。不会自动接近/普通攻击/自动施放；所有文本安全textContent。

同world/map/owner/epoch/stream隔离；预览冻结MP及目标代际；SSE完成优先于迟到HTTP；重复点击/未知结果不重发；死亡后本次confirmed允许显示（不能要求目标仍存活），换代/移除不影响旧收据为历史但不能误归新目标。收据只是说明，绝不本地扣HP/MP；正反HTTP/旧SSE/重复结果无二次提交。可readonly refresh拿当前state，不能用快照升级ACK；新连接只显示prior_session历史。

专项涵盖选目标/取消零POST、正常唯一POST、缺配置/技能/MP/距离/移动/代际门禁、目标死亡先到+正确收据、移除换代、HTTP晚到与SSE、恢复/未知不重发。片段/接口变化先通知root；不做浏览器/新实服或配置声明。
